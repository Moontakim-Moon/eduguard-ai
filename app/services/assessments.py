"""Assessments (saved predictions), case follow-up and batches. Every function takes the
owner's user id and only touches that owner's rows."""

from __future__ import annotations

import json
import secrets
from typing import Any, Mapping

from flask import current_app

from ..db import get_db, query, utcnow
from ..ml.engine import get_engine
from ..ml.suggestions import ACTION_KEYS, suggestions
from . import audit

STATUSES = ("new", "in_review", "support_planned", "closed")
BANDS = ("high", "medium", "low")
SORTS = {
    "newest": "a.created_at DESC, a.id DESC",
    "oldest": "a.created_at ASC, a.id ASC",
    "risk_desc": "a.p_dropout DESC, a.id DESC",
    "risk_asc": "a.p_dropout ASC, a.id ASC",
    "ref": "a.student_ref COLLATE NOCASE ASC, a.created_at DESC",
}


def new_public_id() -> str:
    return secrets.token_urlsafe(9)


def clean_ref(value: str) -> str:
    return " ".join((value or "").split())[:40]


def run_model(inputs: Mapping[str, Any]) -> dict[str, Any]:
    engine = get_engine()
    pred = engine.predict(inputs)
    return {
        "probabilities": pred.probabilities,
        "predicted_class": pred.predicted_class,
        "p_dropout": pred.p_dropout,
        "risk_band": pred.risk_band,
        "factors": pred.factors,
        "base_value": pred.base_value,
        "suggestions": suggestions(inputs, engine.params["rule_thresholds"], pred.risk_band),
        "model_version": engine.version,
    }


def _insert(db, owner_id: int, student_ref: str, inputs: Mapping[str, Any], result: Mapping[str, Any],
            batch_id: int | None = None, notes: str = "") -> tuple[int, str]:
    public_id = new_public_id()
    cur = db.execute(
        "INSERT INTO assessments(public_id, owner_id, batch_id, student_ref, inputs_json, predicted_class, "
        "p_dropout, p_enrolled, p_graduate, risk_band, factors_json, model_version, notes) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (public_id, owner_id, batch_id, student_ref, json.dumps(dict(inputs)), result["predicted_class"],
         result["probabilities"]["Dropout"], result["probabilities"]["Enrolled"], result["probabilities"]["Graduate"],
         result["risk_band"], json.dumps(result["factors"]), result["model_version"], notes[:2000]),
    )
    return cur.lastrowid, public_id


def create(owner_id: int, student_ref: str, inputs: Mapping[str, Any], notes: str = "") -> str:
    result = run_model(inputs)
    db = get_db()
    with db:
        _, public_id = _insert(db, owner_id, clean_ref(student_ref), inputs, result, notes=notes)
    audit.log(owner_id, "assessment.created", "assessment", public_id, f"band={result['risk_band']}")
    return public_id


def get(owner_id: int, public_id: str):
    return query("SELECT * FROM assessments WHERE public_id = ? AND owner_id = ?", (public_id, owner_id), one=True)


def update_inputs(owner_id: int, public_id: str, student_ref: str, inputs: Mapping[str, Any]) -> bool:
    row = get(owner_id, public_id)
    if row is None:
        return False
    result = run_model(inputs)
    db = get_db()
    with db:
        db.execute(
            "UPDATE assessments SET student_ref = ?, inputs_json = ?, predicted_class = ?, p_dropout = ?, p_enrolled = ?, "
            "p_graduate = ?, risk_band = ?, factors_json = ?, model_version = ?, updated_at = ? "
            "WHERE id = ? AND owner_id = ?",
            (clean_ref(student_ref), json.dumps(dict(inputs)), result["predicted_class"],
             result["probabilities"]["Dropout"], result["probabilities"]["Enrolled"],
             result["probabilities"]["Graduate"], result["risk_band"], json.dumps(result["factors"]),
             result["model_version"], utcnow(), row["id"], owner_id),
        )
    audit.log(owner_id, "assessment.updated", "assessment", public_id,
              f"band {row['risk_band']}->{result['risk_band']}")
    return True


def update_case(owner_id: int, public_id: str, status: str, notes: str) -> bool:
    if status not in STATUSES:
        return False
    row = get(owner_id, public_id)
    if row is None:
        return False
    get_db().execute("UPDATE assessments SET status = ?, notes = ?, updated_at = ? WHERE id = ? AND owner_id = ?",
                     (status, (notes or "")[:2000], utcnow(), row["id"], owner_id))
    get_db().commit()
    if status != row["status"]:
        audit.log(owner_id, "case.status", "assessment", public_id, f"{row['status']}->{status}")
    return True


def delete(owner_id: int, public_id: str) -> bool:
    row = get(owner_id, public_id)
    if row is None:
        return False
    get_db().execute("DELETE FROM assessments WHERE id = ? AND owner_id = ?", (row["id"], owner_id))
    get_db().commit()
    audit.log(owner_id, "assessment.deleted", "assessment", public_id)
    return True


def search(owner_id: int, q: str = "", band: str = "", status: str = "", batch: str = "",
           sort: str = "newest", page: int = 1, page_size: int | None = None):
    page_size = page_size or current_app.config["PAGE_SIZE"]
    where = ["a.owner_id = ?"]
    params: list[Any] = [owner_id]
    if q:
        where.append("a.student_ref LIKE ? ESCAPE '\\'")
        params.append("%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
    if band in BANDS:
        where.append("a.risk_band = ?")
        params.append(band)
    if status in STATUSES:
        where.append("a.status = ?")
        params.append(status)
    if batch:
        where.append("a.batch_id = (SELECT id FROM batches WHERE public_id = ? AND owner_id = ?)")
        params.extend([batch, owner_id])
    clause = " AND ".join(where)
    total = query(f"SELECT COUNT(*) AS n FROM assessments a WHERE {clause}", params, one=True)["n"]
    order = SORTS.get(sort, SORTS["newest"])
    page = max(1, page)
    rows = query(
        f"SELECT a.*, (SELECT COUNT(*) FROM case_actions c WHERE c.assessment_id = a.id AND c.status = 'planned') "
        f"AS open_actions FROM assessments a WHERE {clause} ORDER BY {order} LIMIT ? OFFSET ?",
        params + [page_size, (page - 1) * page_size],
    )
    return rows, total


def history(owner_id: int, student_ref: str):
    return query("SELECT public_id, p_dropout, risk_band, created_at FROM assessments "
                 "WHERE owner_id = ? AND student_ref = ? COLLATE NOCASE ORDER BY created_at, id",
                 (owner_id, student_ref))


def dashboard(owner_id: int) -> dict[str, Any]:
    bands = {r["risk_band"]: r["n"] for r in query(
        "SELECT risk_band, COUNT(*) AS n FROM assessments WHERE owner_id = ? GROUP BY risk_band", (owner_id,))}
    statuses = {r["status"]: r["n"] for r in query(
        "SELECT status, COUNT(*) AS n FROM assessments WHERE owner_id = ? GROUP BY status", (owner_id,))}
    weekly = query(
        "SELECT strftime('%Y-%W', created_at) AS week, MIN(date(created_at)) AS first_day, COUNT(*) AS n, "
        "SUM(risk_band = 'high') AS high FROM assessments WHERE owner_id = ? "
        "AND created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-56 days') GROUP BY week ORDER BY week",
        (owner_id,))
    attention = query(
        "SELECT public_id, student_ref, p_dropout, risk_band, status, created_at FROM assessments "
        "WHERE owner_id = ? AND risk_band = 'high' AND status IN ('new', 'in_review') "
        "ORDER BY p_dropout DESC LIMIT 6", (owner_id,))
    actions = query(
        "SELECT c.id, c.action_key, c.note, c.due_date, a.public_id, a.student_ref FROM case_actions c "
        "JOIN assessments a ON a.id = c.assessment_id WHERE c.owner_id = ? AND c.status = 'planned' "
        "ORDER BY (c.due_date IS NULL), c.due_date, c.created_at LIMIT 6", (owner_id,))
    action_counts = {r["status"]: r["n"] for r in query(
        "SELECT status, COUNT(*) AS n FROM case_actions WHERE owner_id = ? GROUP BY status", (owner_id,))}
    activity = query("SELECT action, entity_id, detail, created_at FROM audit_log WHERE user_id = ? "
                     "ORDER BY id DESC LIMIT 8", (owner_id,))
    return {
        "total": sum(bands.values()),
        "bands": {b: bands.get(b, 0) for b in BANDS},
        "statuses": {s: statuses.get(s, 0) for s in STATUSES},
        "weekly": [dict(r) for r in weekly],
        "attention": attention,
        "actions": actions,
        "actions_planned": action_counts.get("planned", 0),
        "actions_done": action_counts.get("done", 0),
        "activity": activity,
    }


# ------------------------------------------------------------------ actions
def list_actions(owner_id: int, assessment_id: int):
    return query("SELECT * FROM case_actions WHERE owner_id = ? AND assessment_id = ? ORDER BY status DESC, created_at",
                 (owner_id, assessment_id))


def add_action(owner_id: int, public_id: str, action_key: str, note: str, due_date: str | None) -> dict | None:
    row = get(owner_id, public_id)
    if row is None or action_key not in ACTION_KEYS:
        return None
    db = get_db()
    cur = db.execute("INSERT INTO case_actions(assessment_id, owner_id, action_key, note, due_date) VALUES (?, ?, ?, ?, ?)",
                     (row["id"], owner_id, action_key, (note or "")[:300], due_date or None))
    if row["status"] == "new":
        db.execute("UPDATE assessments SET status = 'support_planned', updated_at = ? WHERE id = ?", (utcnow(), row["id"]))
    db.commit()
    audit.log(owner_id, "action.added", "assessment", public_id, action_key)
    return dict(query("SELECT * FROM case_actions WHERE id = ?", (cur.lastrowid,), one=True))


def set_action_status(owner_id: int, action_id: int, done: bool) -> dict | None:
    row = query("SELECT c.*, a.public_id FROM case_actions c JOIN assessments a ON a.id = c.assessment_id "
                "WHERE c.id = ? AND c.owner_id = ?", (action_id, owner_id), one=True)
    if row is None:
        return None
    get_db().execute("UPDATE case_actions SET status = ?, completed_at = ? WHERE id = ? AND owner_id = ?",
                     ("done" if done else "planned", utcnow() if done else None, action_id, owner_id))
    get_db().commit()
    audit.log(owner_id, "action.done" if done else "action.reopened", "assessment", row["public_id"], row["action_key"])
    return dict(query("SELECT * FROM case_actions WHERE id = ?", (action_id,), one=True))


def delete_action(owner_id: int, action_id: int) -> bool:
    row = query("SELECT c.id, a.public_id, c.action_key FROM case_actions c JOIN assessments a ON a.id = c.assessment_id "
                "WHERE c.id = ? AND c.owner_id = ?", (action_id, owner_id), one=True)
    if row is None:
        return False
    get_db().execute("DELETE FROM case_actions WHERE id = ? AND owner_id = ?", (action_id, owner_id))
    get_db().commit()
    audit.log(owner_id, "action.deleted", "assessment", row["public_id"], row["action_key"])
    return True


# ------------------------------------------------------------------ batches
def create_batch(owner_id: int, filename: str, rows: list[tuple[str, dict]], error_count: int) -> str:
    """Insert all valid rows in one transaction."""
    db = get_db()
    public_id = new_public_id()
    with db:
        cur = db.execute("INSERT INTO batches(public_id, owner_id, filename, row_count, error_count) VALUES (?, ?, ?, ?, ?)",
                         (public_id, owner_id, filename[:120], len(rows), error_count))
        batch_id = cur.lastrowid
        for ref, inputs in rows:
            _insert(db, owner_id, clean_ref(ref), inputs, run_model(inputs), batch_id=batch_id)
    audit.log(owner_id, "batch.created", "batch", public_id, f"rows={len(rows)} errors={error_count}")
    return public_id


def get_batch(owner_id: int, public_id: str):
    return query("SELECT * FROM batches WHERE public_id = ? AND owner_id = ?", (public_id, owner_id), one=True)


def list_batches(owner_id: int):
    return query("SELECT b.*, (SELECT COUNT(*) FROM assessments a WHERE a.batch_id = b.id AND a.risk_band = 'high') "
                 "AS high FROM batches b WHERE owner_id = ? ORDER BY created_at DESC, id DESC", (owner_id,))


def batch_summary(owner_id: int, batch_id: int) -> dict[str, int]:
    rows = query("SELECT risk_band, COUNT(*) AS n FROM assessments WHERE owner_id = ? AND batch_id = ? GROUP BY risk_band",
                 (owner_id, batch_id))
    counts = {r["risk_band"]: r["n"] for r in rows}
    return {b: counts.get(b, 0) for b in BANDS}


def delete_batch(owner_id: int, public_id: str, with_assessments: bool) -> bool:
    batch = get_batch(owner_id, public_id)
    if batch is None:
        return False
    db = get_db()
    with db:
        if with_assessments:
            db.execute("DELETE FROM assessments WHERE batch_id = ? AND owner_id = ?", (batch["id"], owner_id))
        db.execute("DELETE FROM batches WHERE id = ? AND owner_id = ?", (batch["id"], owner_id))
    audit.log(owner_id, "batch.deleted", "batch", public_id, "with_assessments" if with_assessments else "")
    return True
