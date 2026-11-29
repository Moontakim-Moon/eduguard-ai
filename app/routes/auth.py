"""Sign up, sign in, sign out and password recovery (recovery codes; no e-mail needed)."""

from __future__ import annotations

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from ..db import query
from ..i18n import translate as t
from ..security import client_ip, login_required, login_user, rate_limited, safe_next
from ..services import audit, users

bp = Blueprint("auth", __name__)


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if g.user:
        return redirect(url_for("assessments.dashboard"))
    form = {"full_name": "", "email": ""}
    errors: dict[str, str] = {}
    if request.method == "POST":
        form = {"full_name": request.form.get("full_name", ""), "email": request.form.get("email", "")}
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        if rate_limited(f"signup:{client_ip()}", 8, 3600):
            flash(t("flash.too_many_attempts"), "error")
            return render_template("auth/signup.html", form=form, errors=errors), 429
        errors = users.validate_signup(form["full_name"], form["email"], password, confirm)
        if not request.form.get("consent"):
            errors["consent"] = "consent_required"
        if not errors and users.email_exists(form["email"]):
            errors["email"] = "email_taken"
        if not errors:
            uid, code = users.create_user(form["full_name"], form["email"], password, g.lang, g.theme)
            user = query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
            login_user(user)
            users.record_login(uid)
            session["new_recovery_code"] = code
            return redirect(url_for("auth.welcome"))
    return render_template("auth/signup.html", form=form, errors=errors), (400 if errors else 200)


@bp.get("/welcome")
@login_required
def welcome():
    code = session.pop("new_recovery_code", None)
    if not code:
        return redirect(url_for("assessments.dashboard"))
    return render_template("auth/recovery_code.html", code=code, first_time=True)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("assessments.dashboard"))
    email = ""
    error = None
    status = 200
    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        bucket = f"login:{client_ip()}:{users.normalize_email(email)}"
        if rate_limited(bucket, 8, 900) or rate_limited(f"login-ip:{client_ip()}", 40, 900):
            error, status = "too_many_attempts", 429
        else:
            user = users.authenticate(email, password)
            if user is None:
                error, status = "invalid_credentials", 400
                audit.log(None, "auth.login_failed", "user", "", "")
            elif not user["is_active"]:
                error, status = "account_disabled", 403
            else:
                login_user(user)
                users.record_login(user["id"])
                flash(t("flash.welcome_back", name=user["full_name"]), "success")
                return redirect(safe_next(request.args.get("next")) or url_for("assessments.dashboard"))
    return render_template("auth/login.html", email=email, error=error), status


@bp.post("/logout")
def logout():
    if g.user:
        audit.log(g.user["id"], "auth.logout", "user", g.user["id"])
    lang = g.lang
    session.clear()
    flash(t("flash.signed_out", lang=lang), "success")
    return redirect(url_for("main.index"))


@bp.route("/recover", methods=["GET", "POST"])
def recover():
    if g.user:
        return redirect(url_for("profile.view"))
    errors: dict[str, str] = {}
    email = ""
    status = 200
    if request.method == "POST":
        email = request.form.get("email", "")
        code = request.form.get("code", "")
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        if rate_limited(f"recover:{client_ip()}", 6, 900):
            errors["form"] = "too_many_attempts"
            status = 429
        else:
            errors = users.validate_password(password, confirm)
            user = users.verify_recovery(email, code) if not errors else None
            if not errors and user is None:
                errors["form"] = "recovery_invalid"
            if not errors and user is not None:
                users.set_password(user["id"], password)
                new_code = users.regenerate_recovery_code(user["id"])
                audit.log(user["id"], "auth.password_recovered", "user", user["id"])
                fresh = query("SELECT * FROM users WHERE id = ?", (user["id"],), one=True)
                login_user(fresh)
                session["new_recovery_code"] = new_code
                flash(t("flash.password_reset"), "success")
                return redirect(url_for("auth.welcome"))
            status = 400
    return render_template("auth/recover.html", email=email, errors=errors), status
