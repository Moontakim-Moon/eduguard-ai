"""EduGuard AI web application factory."""

from __future__ import annotations

import logging

import click
from flask import Flask, g, jsonify, render_template, request

from . import db
from .config import build_config
from .i18n import catalog, digits, pct, resolve_lang, translate
from .ml import labels
from .security import check_csrf, csrf_token, load_user, security_headers

THEMES = ("system", "light", "dark")


def _js_strings() -> dict:
    """Strings needed by the browser scripts (subset of the active catalog)."""
    cat = catalog(g.get("lang", "en"))
    strings = dict(cat.get("js", {}))
    for key in ("errors", "bands", "theme", "classes"):
        strings[key] = cat.get(key, {})
    return strings


def create_app(overrides: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=False)
    app.config.update(build_config(overrides))

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    db.init_app(app)

    from .routes import admin, api, assessments, auth, batches, main, profile
    for bp in (main.bp, auth.bp, assessments.bp, batches.bp, api.bp, profile.bp, admin.bp):
        app.register_blueprint(bp)

    @app.before_request
    def _before():
        load_user()
        user = g.user
        g.lang = resolve_lang(user["language"] if user else None)
        cookie_theme = request.cookies.get("theme")
        g.theme = user["theme"] if user else (cookie_theme if cookie_theme in THEMES else "system")
        check_csrf()

    app.after_request(security_headers)

    @app.context_processor
    def _helpers():
        return {
            "t": translate,
            "lang": g.get("lang", "en"),
            "theme": g.get("theme", "system"),
            "current_user": g.get("user"),
            "csrf_token": csrf_token,
            "num": digits,
            "pct": pct,
            "category_label": lambda feature, code: labels.label(feature, code, g.get("lang", "en")),
            "js_strings": _js_strings,
        }

    def _error(code: int):
        def handler(_err):
            if request.path.startswith("/api/"):
                return jsonify(error=str(code)), code
            return render_template("errors/error.html", code=code), code
        return handler

    for code in (400, 403, 404, 405, 413, 429):
        app.register_error_handler(code, _error(code))

    @app.errorhandler(500)
    def _server_error(err):
        app.logger.exception("Unhandled error: %s", err)
        if request.path.startswith("/api/"):
            return jsonify(error="500"), 500
        return render_template("errors/error.html", code=500), 500

    # ---------------------------------------------------------- CLI commands
    @app.cli.command("init-db")
    def init_db_command():
        """Create or upgrade the database schema."""
        applied = db.migrate(app.config["DATABASE"])
        click.echo(f"Database ready at {app.config['DATABASE']} (applied: {applied or 'none'})")

    @app.cli.command("set-role")
    @click.argument("email")
    @click.argument("role", type=click.Choice(["advisor", "admin"]))
    def set_role_command(email: str, role: str):
        """Give an existing account the advisor or admin role."""
        conn = db.connect(app.config["DATABASE"])
        with conn:
            cur = conn.execute("UPDATE users SET role = ? WHERE email = ? COLLATE NOCASE", (role, email.strip()))
            if cur.rowcount:
                conn.execute("INSERT INTO audit_log(user_id, action, entity, entity_id, detail) "
                             "VALUES (NULL, 'admin.role_cli', 'user', ?, ?)", (email.strip().lower(), role))
        conn.close()
        click.echo(f"Updated {cur.rowcount} account(s).")

    return app
