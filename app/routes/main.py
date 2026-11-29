"""Public pages: landing, model card, cohort map, preferences, health check."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, make_response, redirect, render_template, request, url_for

from ..db import execute, query, utcnow
from ..i18n import LANGS
from ..ml.engine import get_engine
from ..security import safe_next

bp = Blueprint("main", __name__)
THEMES = ("system", "light", "dark")


@bp.get("/")
def index():
    if g.user:
        return redirect(url_for("assessments.dashboard"))
    return render_template("pages/landing.html", params=get_engine().params)


@bp.get("/about")
def about():
    return render_template("pages/about.html", params=get_engine().params)


@bp.get("/cohort")
def cohort():
    return render_template("pages/cohort.html", params=get_engine().params)


@bp.post("/preferences")
def preferences():
    """Save language and/or theme. Logged-in users keep them in their profile; visitors in cookies."""
    lang = request.form.get("lang")
    theme = request.form.get("theme")
    lang = lang if lang in LANGS else None
    theme = theme if theme in THEMES else None
    if g.user and (lang or theme):
        execute("UPDATE users SET language = COALESCE(?, language), theme = COALESCE(?, theme), updated_at = ? "
                "WHERE id = ?", (lang, theme, utcnow(), g.user["id"]))
    target = safe_next(request.form.get("next")) or url_for("main.index")
    if request.headers.get("X-Requested-With") == "fetch":
        resp = make_response(jsonify(ok=True))
    else:
        resp = make_response(redirect(target))
    secure = bool(request.is_secure)
    if lang:
        resp.set_cookie("lang", lang, max_age=31536000, samesite="Lax", secure=secure, httponly=True)
    if theme:
        resp.set_cookie("theme", theme, max_age=31536000, samesite="Lax", secure=secure, httponly=True)
    return resp


@bp.get("/health")
def health():
    ok_db = query("SELECT 1 AS ok", one=True)["ok"] == 1
    return jsonify(status="ok" if ok_db else "degraded", database=ok_db, model=get_engine().version)
