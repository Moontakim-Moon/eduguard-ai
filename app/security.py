"""Authentication helpers, CSRF protection, rate limiting and security headers."""

from __future__ import annotations

import hmac
import secrets
import time
from functools import wraps
from typing import Callable

from flask import abort, current_app, flash, g, jsonify, make_response, redirect, request, session, url_for

from .db import get_db, query
from .i18n import translate as t

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


# --------------------------------------------------------------------- CSRF
def csrf_token() -> str:
    token = session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf"] = token
    return token


def check_csrf() -> None:
    if request.method in SAFE_METHODS:
        return
    sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
    expected = session.get("csrf", "")
    if not expected or not sent or not hmac.compare_digest(sent, expected):
        if request.path.startswith("/api/"):
            abort(make_response(jsonify(error="csrf"), 400))
        abort(400)


# ---------------------------------------------------------------- Sessions
def load_user() -> None:
    g.user = None
    uid = session.get("uid")
    if uid is None:
        return
    user = query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
    if user is None or not user["is_active"] or user["session_version"] != session.get("sv"):
        session.clear()
        return
    g.user = user


def login_user(user) -> None:
    csrf = secrets.token_urlsafe(32)
    session.clear()
    session.permanent = True
    session["uid"] = user["id"]
    session["sv"] = user["session_version"]
    session["csrf"] = csrf


def login_required(view: Callable) -> Callable:
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            if request.path.startswith("/api/"):
                return jsonify(error="auth_required"), 401
            flash(t("flash.login_required"), "info")
            return redirect(url_for("auth.login", next=request.full_path if request.method == "GET" else None))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view: Callable) -> Callable:
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def safe_next(target: str | None) -> str | None:
    """Only allow relative redirects within this site."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return None


# ------------------------------------------------------------- Rate limits
def client_ip() -> str:
    return (request.headers.get("X-Real-IP") or request.remote_addr or "unknown").split(",")[0].strip()


def rate_limited(bucket: str, limit: int, window_seconds: int) -> bool:
    """Return True when the bucket has exceeded `limit` hits in the current window."""
    if not current_app.config.get("RATELIMIT_ENABLED", True):
        return False
    now = int(time.time())
    db = get_db()
    row = db.execute("SELECT window_start, hits FROM rate_limits WHERE bucket = ?", (bucket,)).fetchone()
    if row is None or now - row["window_start"] >= window_seconds:
        db.execute("INSERT OR REPLACE INTO rate_limits(bucket, window_start, hits) VALUES (?, ?, 1)", (bucket, now))
        db.commit()
        return False
    db.execute("UPDATE rate_limits SET hits = hits + 1 WHERE bucket = ?", (bucket,))
    db.commit()
    return row["hits"] + 1 > limit


# ----------------------------------------------------------- HTTP headers
CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


def security_headers(response):
    response.headers.setdefault("Content-Security-Policy", CSP)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    if current_app.config.get("SESSION_COOKIE_SECURE"):
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    if g.get("user") is not None:
        response.headers.setdefault("Cache-Control", "no-store")
    return response
