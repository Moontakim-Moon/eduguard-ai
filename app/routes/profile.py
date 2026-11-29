"""Account area: profile, preferences, password, recovery code, data export, deletion."""

from __future__ import annotations

import json

from flask import Blueprint, Response, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from ..db import query
from ..i18n import LANGS
from ..i18n import translate as t
from ..security import login_required, login_user
from ..services import audit, users

bp = Blueprint("profile", __name__)
THEMES = ("system", "light", "dark")


@bp.get("/profile")
@login_required
def view():
    counts = query("SELECT (SELECT COUNT(*) FROM assessments WHERE owner_id = ?) AS assessments, "
                   "(SELECT COUNT(*) FROM batches WHERE owner_id = ?) AS batches, "
                   "(SELECT COUNT(*) FROM case_actions WHERE owner_id = ?) AS actions",
                   (g.user["id"],) * 3, one=True)
    return render_template("pages/profile.html", counts=counts, errors={})


@bp.post("/profile")
@login_required
def update():
    name = request.form.get("full_name", "").strip()
    lang = request.form.get("language", g.lang)
    theme = request.form.get("theme", g.theme)
    if not 2 <= len(name) <= 80 or lang not in LANGS or theme not in THEMES:
        flash(t("flash.fix_errors"), "error")
        return redirect(url_for("profile.view"))
    users.update_profile(g.user["id"], name, lang, theme)
    audit.log(g.user["id"], "profile.updated", "user", g.user["id"])
    flash(t("flash.profile_saved", lang=lang), "success")
    return redirect(url_for("profile.view"))


@bp.post("/profile/password")
@login_required
def change_password():
    current = request.form.get("current_password", "")
    new = request.form.get("password", "")
    confirm = request.form.get("confirm", "")
    if not check_password_hash(g.user["password_hash"], current):
        flash(t("errors.current_password_wrong"), "error")
        return redirect(url_for("profile.view") + "#security")
    errors = users.validate_password(new, confirm)
    if errors:
        flash(t(f"errors.{next(iter(errors.values()))}"), "error")
        return redirect(url_for("profile.view") + "#security")
    users.set_password(g.user["id"], new)
    audit.log(g.user["id"], "auth.password_changed", "user", g.user["id"])
    login_user(query("SELECT * FROM users WHERE id = ?", (g.user["id"],), one=True))
    flash(t("flash.password_changed"), "success")
    return redirect(url_for("profile.view") + "#security")


@bp.post("/profile/recovery-code")
@login_required
def recovery_code():
    if not check_password_hash(g.user["password_hash"], request.form.get("current_password", "")):
        flash(t("errors.current_password_wrong"), "error")
        return redirect(url_for("profile.view") + "#security")
    code = users.regenerate_recovery_code(g.user["id"])
    audit.log(g.user["id"], "auth.recovery_code_regenerated", "user", g.user["id"])
    return render_template("auth/recovery_code.html", code=code, first_time=False)


@bp.get("/profile/export.json")
@login_required
def export_data():
    data = users.export_user_data(g.user["id"])
    audit.log(g.user["id"], "profile.exported", "user", g.user["id"])
    return Response(json.dumps(data, indent=2, ensure_ascii=False), mimetype="application/json",
                    headers={"Content-Disposition": "attachment; filename=eduguard_my_data.json"})


@bp.post("/profile/delete")
@login_required
def delete_account():
    password_ok = check_password_hash(g.user["password_hash"], request.form.get("current_password", ""))
    confirmed = request.form.get("confirm_text", "").strip().upper() in ("DELETE", "মুছুন")
    if not (password_ok and confirmed):
        flash(t("errors.delete_confirm_failed"), "error")
        return redirect(url_for("profile.view") + "#danger")
    if g.user["role"] == "admin":
        admins = query("SELECT COUNT(*) AS n FROM users WHERE role = 'admin' AND is_active = 1", one=True)["n"]
        if admins <= 1:
            flash(t("errors.last_admin"), "error")
            return redirect(url_for("profile.view") + "#danger")
    lang = g.lang
    users.delete_user(g.user["id"])
    session.clear()
    flash(t("flash.account_deleted", lang=lang), "success")
    return redirect(url_for("main.index"))
