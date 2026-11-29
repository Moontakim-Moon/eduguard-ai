"""JSON endpoints used by the interface (session authentication + CSRF header)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from flask import Blueprint, abort, g, jsonify, request

from ..i18n import translate as t
from ..security import login_required, rate_limited
from ..services import assessments as svc
from ..services.inputs import ValidationError, validate

bp = Blueprint("api", __name__, url_prefix="/api")
_COHORT = json.loads((Path(__file__).resolve().parents[1] / "ml" / "cohort.json").read_text())
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _localized_factors(factors):
    return [{**f, "label": t(f"features.{f['feature']}")} for f in factors]


@bp.post("/predict")
@login_required
def predict():
    """What-if simulation. Nothing is saved."""
    if rate_limited(f"predict:{g.user['id']}", 600, 3600):
        return jsonify(error="rate_limited"), 429
    payload = request.get_json(silent=True) or {}
    try:
        clean = validate(payload.get("inputs") or {})
    except ValidationError as exc:
        return jsonify(error="invalid", fields={k: t(f"errors.{v}") for k, v in exc.errors.items()}), 400
    result = svc.run_model(clean)
    return jsonify(
        probabilities=result["probabilities"],
        p_dropout=result["p_dropout"],
        risk_band=result["risk_band"],
        risk_label=t(f"bands.{result['risk_band']}"),
        factors=_localized_factors(result["factors"]),
    )


@bp.get("/cohort")
def cohort():
    return jsonify(points=_COHORT["points"])


@bp.post("/assessments/<public_id>/actions")
@login_required
def add_action(public_id: str):
    payload = request.get_json(silent=True) or {}
    due = (payload.get("due_date") or "").strip() or None
    if due and not DATE_RE.match(due):
        return jsonify(error="invalid_date"), 400
    action = svc.add_action(g.user["id"], public_id, str(payload.get("action_key", "")), str(payload.get("note", "")), due)
    if action is None:
        abort(404)
    return jsonify(action=action, label=t(f"actions.{action['action_key']}.title")), 201


@bp.post("/actions/<int:action_id>/status")
@login_required
def action_status(action_id: int):
    payload = request.get_json(silent=True) or {}
    action = svc.set_action_status(g.user["id"], action_id, bool(payload.get("done")))
    if action is None:
        abort(404)
    return jsonify(action=action)


@bp.post("/actions/<int:action_id>/delete")
@login_required
def action_delete(action_id: int):
    if not svc.delete_action(g.user["id"], action_id):
        abort(404)
    return jsonify(ok=True)
