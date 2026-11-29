"""Administration: account management, system summary and audit log.

Administrators see account details and aggregate counts only. They never see other
users' student assessments, inputs or notes.
"""

from __future__ import annotations

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for

from ..db import execute, query, utcnow
from ..i18n import translate as t
from ..security import admin_required
from ..services import audit

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.get("/")
@admin_required
def index():
    q = request.args.get("q", "").strip()[:80]
    try:
        page = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page = 1
    size = current_app.config["PAGE_SIZE"]
    where, params = "", []
    if q:
        where = "WHERE u.email LIKE ? OR u.full_name LIKE ?"
        params = [f"%{q}%", f"%{q}%"]
    total = query(f"SELECT COUNT(*) AS n FROM users u {where}", params, one=True)["n"]
    rows = query(
        f"SELECT u.id, u.full_name, u.email, u.role, u.is_active, u.created_at, u.last_login_at, "
        f"(SELECT COUNT(*) FROM assessments a WHERE a.owner_id = u.id) AS assessments "
        f"FROM users u {where} ORDER BY u.created_at DESC LIMIT ? OFFSET ?", params + [size, (page - 1) * size])
    stats = query(
        "SELECT (SELECT COUNT(*) FROM users) AS users, (SELECT COUNT(*) FROM users WHERE is_active = 1) AS active, "
        "(SELECT COUNT(*) FROM assessments) AS assessments, (SELECT COUNT(*) FROM batches) AS batches, "
        "(SELECT COUNT(*) FROM assessments WHERE created_at >= strftime('%Y-%m-%dT%H:%M:%SZ','now','-7 days')) AS week",
        one=True)
    bands = {r["risk_band"]: r["n"] for r in query("SELECT risk_band, COUNT(*) AS n FROM assessments GROUP BY risk_band")}
    return render_template("admin/index.html", rows=rows, total=total, page=page,
                           pages=max(1, -(-total // size)), q=q, stats=stats, bands=bands)


def _target(user_id: int):
    user = query("SELECT * FROM users WHERE id = ?", (user_id,), one=True)
    if user is None:
        abort(404)
    if user["id"] == g.user["id"]:
        flash(t("admin.cannot_change_self"), "error")
        return None
    return user


@bp.post("/users/<int:user_id>/active")
@admin_required
def toggle_active(user_id: int):
    user = _target(user_id)
    if user is not None:
        new_state = 0 if user["is_active"] else 1
        execute("UPDATE users SET is_active = ?, session_version = session_version + 1, updated_at = ? WHERE id = ?",
                (new_state, utcnow(), user_id))
        audit.log(g.user["id"], "admin.user_activated" if new_state else "admin.user_deactivated", "user", user_id)
        flash(t("admin.user_updated"), "success")
    return redirect(request.referrer if (request.referrer or "").startswith(request.host_url) else url_for("admin.index"))


@bp.post("/users/<int:user_id>/role")
@admin_required
def set_role(user_id: int):
    role = request.form.get("role")
    if role not in ("advisor", "admin"):
        abort(400)
    user = _target(user_id)
    if user is not None:
        execute("UPDATE users SET role = ?, updated_at = ? WHERE id = ?", (role, utcnow(), user_id))
        audit.log(g.user["id"], "admin.role_changed", "user", user_id, role)
        flash(t("admin.user_updated"), "success")
    return redirect(url_for("admin.index"))


@bp.get("/audit")
@admin_required
def audit_view():
    try:
        page = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page = 1
    action = request.args.get("action", "").strip()[:60]
    size = 50
    where, params = "", []
    if action:
        where, params = "WHERE l.action LIKE ?", [f"{action}%"]
    total = query(f"SELECT COUNT(*) AS n FROM audit_log l {where}", params, one=True)["n"]
    rows = query(f"SELECT l.*, u.email FROM audit_log l LEFT JOIN users u ON u.id = l.user_id {where} "
                 f"ORDER BY l.id DESC LIMIT ? OFFSET ?", params + [size, (page - 1) * size])
    return render_template("admin/audit.html", rows=rows, page=page, pages=max(1, -(-total // size)), action=action)
