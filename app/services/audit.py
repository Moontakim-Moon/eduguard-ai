"""Structured audit trail. Never records passwords, tokens or student input values."""

from __future__ import annotations

from ..db import execute


def log(user_id: int | None, action: str, entity: str = "", entity_id: str | int = "", detail: str = "") -> None:
    execute(
        "INSERT INTO audit_log(user_id, action, entity, entity_id, detail) VALUES (?, ?, ?, ?, ?)",
        (user_id, action, entity, str(entity_id), detail[:300]),
    )
