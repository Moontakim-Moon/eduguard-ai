"""Configuration from environment variables (optionally loaded from a .env file)."""

from __future__ import annotations

import os
import secrets
import warnings
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_dotenv(path: Path = ROOT / ".env") -> None:
    """Minimal .env loader (KEY=VALUE lines). Existing environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _resolve(path: str) -> str:
    """Relative paths are relative to the project folder, not the server's working directory."""
    p = Path(path)
    return str(p if p.is_absolute() else ROOT / p)


def build_config(overrides: dict | None = None) -> dict:
    load_dotenv()
    env = os.environ.get("EDUGUARD_ENV", "development")
    production = env == "production"

    secret = os.environ.get("SECRET_KEY", "")
    if not secret:
        if production:
            raise RuntimeError("SECRET_KEY must be set in production (see .env.example)")
        warnings.warn("SECRET_KEY not set; using a temporary development key", stacklevel=2)
        secret = secrets.token_hex(32)

    config = {
        "ENV_NAME": env,
        "SECRET_KEY": secret,
        "DATABASE": _resolve(os.environ.get("DATABASE_PATH", "instance/eduguard.sqlite3")),
        "SESSION_COOKIE_NAME": "eduguard_session",
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": production,
        "PERMANENT_SESSION_LIFETIME": timedelta(days=7),
        "MAX_CONTENT_LENGTH": 1 * 1024 * 1024,  # 1 MB (CSV uploads)
        "BATCH_MAX_ROWS": 500,
        "PAGE_SIZE": 20,
        "RATELIMIT_ENABLED": os.environ.get("RATELIMIT_ENABLED", "1") == "1",
        "TESTING": False,
    }
    if overrides:
        config.update(overrides)
    return config
