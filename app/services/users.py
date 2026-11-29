"""User accounts: registration, password checks, recovery codes, deletion."""

from __future__ import annotations

import re
import secrets
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from ..db import execute, get_db, query, utcnow
from . import audit

EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,}$")
# Used to keep login timing similar when the email does not exist
_DUMMY_HASH = generate_password_hash("not-a-real-password-0")


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def validate_signup(full_name: str, email: str, password: str, confirm: str) -> dict[str, str]:
    errors: dict[str, str] = {}
    name = (full_name or "").strip()
    if not 2 <= len(name) <= 80:
        errors["full_name"] = "name_length"
    if not EMAIL_RE.match(normalize_email(email)):
        errors["email"] = "email_invalid"
    errors.update(validate_password(password, confirm))
    return errors


def validate_password(password: str, confirm: str) -> dict[str, str]:
    if len(password or "") < 10 or len(password) > 128:
        return {"password": "password_length"}
    if not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        return {"password": "password_mix"}
    if password != confirm:
        return {"confirm": "password_mismatch"}
    return {}


def new_recovery_code() -> str:
    raw = secrets.token_hex(8).upper()
    return "-".join(raw[i:i + 4] for i in range(0, 16, 4))


def create_user(full_name: str, email: str, password: str, language: str, theme: str) -> tuple[int, str]:
    code = new_recovery_code()
    uid = execute(
        "INSERT INTO users(full_name, email, password_hash, recovery_code_hash, language, theme) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (full_name.strip(), normalize_email(email), generate_password_hash(password),
         generate_password_hash(code), language, theme),
    )
    audit.log(uid, "account.created", "user", uid)
    return uid, code


def email_exists(email: str) -> bool:
    return query("SELECT 1 FROM users WHERE email = ?", (normalize_email(email),), one=True) is not None


def authenticate(email: str, password: str):
    user = query("SELECT * FROM users WHERE email = ?", (normalize_email(email),), one=True)
    if user is None:
        check_password_hash(_DUMMY_HASH, password or "")
        return None
    if not check_password_hash(user["password_hash"], password or ""):
        return None
    return user


def record_login(user_id: int) -> None:
    execute("UPDATE users SET last_login_at = ? WHERE id = ?", (utcnow(), user_id))
    audit.log(user_id, "auth.login", "user", user_id)


def set_password(user_id: int, password: str) -> None:
    """Change the password and sign out every other session."""
    execute(
        "UPDATE users SET password_hash = ?, session_version = session_version + 1, updated_at = ? WHERE id = ?",
        (generate_password_hash(password), utcnow(), user_id),
    )


def regenerate_recovery_code(user_id: int) -> str:
    code = new_recovery_code()
    execute("UPDATE users SET recovery_code_hash = ?, updated_at = ? WHERE id = ?",
            (generate_password_hash(code), utcnow(), user_id))
    return code


def verify_recovery(email: str, code: str):
    user = query("SELECT * FROM users WHERE email = ?", (normalize_email(email),), one=True)
    cleaned = (code or "").strip().upper()
    if user is None or not user["recovery_code_hash"]:
        check_password_hash(_DUMMY_HASH, cleaned)
        return None
    if not check_password_hash(user["recovery_code_hash"], cleaned):
        return None
    return user


def update_profile(user_id: int, full_name: str, language: str, theme: str) -> None:
    execute("UPDATE users SET full_name = ?, language = ?, theme = ?, updated_at = ? WHERE id = ?",
            (full_name.strip(), language, theme, utcnow(), user_id))


def export_user_data(user_id: int) -> dict[str, Any]:
    user = query("SELECT id, email, full_name, role, language, theme, created_at, last_login_at FROM users WHERE id = ?",
                 (user_id,), one=True)
    assessments = query(
        "SELECT public_id, student_ref, inputs_json, predicted_class, p_dropout, p_enrolled, p_graduate, risk_band, "
        "factors_json, model_version, status, notes, created_at, updated_at, "
        "(SELECT public_id FROM batches b WHERE b.id = a.batch_id) AS batch FROM assessments a "
        "WHERE owner_id = ? ORDER BY created_at", (user_id,))
    actions = query(
        "SELECT a.public_id AS assessment, c.action_key, c.note, c.status, c.due_date, c.created_at, c.completed_at "
        "FROM case_actions c JOIN assessments a ON a.id = c.assessment_id WHERE c.owner_id = ? ORDER BY c.created_at",
        (user_id,))
    batches = query("SELECT public_id, filename, row_count, error_count, created_at FROM batches WHERE owner_id = ?",
                    (user_id,))
    import json as _json
    return {
        "exported_at": utcnow(),
        "profile": dict(user),
        "assessments": [
            {**{k: r[k] for k in r.keys() if k not in ("inputs_json", "factors_json")},
             "inputs": _json.loads(r["inputs_json"]), "factors": _json.loads(r["factors_json"])}
            for r in assessments
        ],
        "actions": [dict(r) for r in actions],
        "batches": [dict(r) for r in batches],
    }


def delete_user(user_id: int) -> None:
    """Delete the account and all of its records (cascades). The audit entry keeps no personal data."""
    db = get_db()
    with db:
        db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        db.execute("INSERT INTO audit_log(user_id, action, entity, entity_id) VALUES (NULL, 'account.deleted', 'user', ?)",
                   (str(user_id),))
