"""Advisor workspace: dashboard, assessments (cases) and exports."""

from __future__ import annotations

import json

from flask import Blueprint, Response, abort, current_app, flash, g, redirect, render_template, request, url_for

from ..i18n import translate as t
from ..ml import labels
from ..ml.engine import add_engineered_features, get_engine
from ..ml.suggestions import suggestions
from ..security import login_required
from ..services import assessments as svc
from ..services.csv_io import to_csv
from ..services.inputs import BY_FEATURE, FIELDS, ValidationError, to_keys, validate

bp = Blueprint("assessments", __name__)


def _form_context(values: dict, errors: dict, ref: str, notes: str, mode: str, public_id: str | None = None):
    lang = g.lang
    options = {f.key: labels.options(f.feature, lang) for f in FIELDS if f.kind == "category"}
    return dict(fields=FIELDS, values=values, errors=errors, ref=ref, notes=notes, options=options,
                mode=mode, public_id=public_id)


@bp.get("/dashboard")
@login_required
def dashboard():
    data = svc.dashboard(g.user["id"])
    return render_template("pages/dashboard.html", d=data, params=get_engine().params)


@bp.route("/assessments/new", methods=["GET", "POST"])
@login_required
def new():
    values, errors, ref, notes = {}, {}, "", ""
    if request.method == "POST":
        values = {f.key: request.form.get(f.key, "") for f in FIELDS}
        ref = request.form.get("student_ref", "").strip()
        notes = request.form.get("notes", "")
        try:
            if not ref or len(ref) > 40:
                raise ValidationError({"student_ref": "ref_invalid"})
            clean = validate(values)
        except ValidationError as exc:
            errors = exc.errors
            flash(t("flash.fix_errors"), "error")
            return render_template("pages/assessment_form.html", **_form_context(values, errors, ref, notes, "new")), 400
        public_id = svc.create(g.user["id"], ref, clean, notes)
        flash(t("flash.assessment_saved"), "success")
        return redirect(url_for("assessments.detail", public_id=public_id))
    return render_template("pages/assessment_form.html", **_form_context(values, errors, ref, notes, "new"))


@bp.get("/assessments/<public_id>")
@login_required
def detail(public_id: str):
    row = svc.get(g.user["id"], public_id)
    if row is None:
        abort(404)
    inputs = json.loads(row["inputs_json"])
    engine = get_engine()
    suggestion_list = suggestions(inputs, engine.params["rule_thresholds"], row["risk_band"])
    return render_template(
        "pages/assessment_detail.html",
        a=row,
        inputs=inputs,
        input_keys=to_keys(inputs),
        row=add_engineered_features(inputs),
        by_feature=BY_FEATURE,
        factors=json.loads(row["factors_json"]),
        suggestions=suggestion_list,
        actions=svc.list_actions(g.user["id"], row["id"]),
        history=svc.history(g.user["id"], row["student_ref"]),
        fields=FIELDS,
        params=engine.params,
        statuses=svc.STATUSES,
    )


@bp.route("/assessments/<public_id>/edit", methods=["GET", "POST"])
@login_required
def edit(public_id: str):
    row = svc.get(g.user["id"], public_id)
    if row is None:
        abort(404)
    if request.method == "POST":
        values = {f.key: request.form.get(f.key, "") for f in FIELDS}
        ref = request.form.get("student_ref", "").strip()
        try:
            if not ref or len(ref) > 40:
                raise ValidationError({"student_ref": "ref_invalid"})
            clean = validate(values)
        except ValidationError as exc:
            flash(t("flash.fix_errors"), "error")
            ctx = _form_context(values, exc.errors, ref, "", "edit", public_id)
            return render_template("pages/assessment_form.html", **ctx), 400
        svc.update_inputs(g.user["id"], public_id, ref, clean)
        flash(t("flash.assessment_updated"), "success")
        return redirect(url_for("assessments.detail", public_id=public_id))
    values = to_keys(json.loads(row["inputs_json"]))
    return render_template("pages/assessment_form.html",
                           **_form_context(values, {}, row["student_ref"], "", "edit", public_id))


@bp.post("/assessments/<public_id>/case")
@login_required
def update_case(public_id: str):
    ok = svc.update_case(g.user["id"], public_id, request.form.get("status", ""), request.form.get("notes", ""))
    if not ok:
        abort(404)
    flash(t("flash.case_updated"), "success")
    return redirect(url_for("assessments.detail", public_id=public_id) + "#case")


@bp.post("/assessments/<public_id>/delete")
@login_required
def delete(public_id: str):
    if not svc.delete(g.user["id"], public_id):
        abort(404)
    flash(t("flash.assessment_deleted"), "success")
    return redirect(url_for("assessments.list_view"))


def _filters():
    return {
        "q": request.args.get("q", "").strip()[:40],
        "band": request.args.get("band", ""),
        "status": request.args.get("status", ""),
        "batch": request.args.get("batch", ""),
        "sort": request.args.get("sort", "newest"),
    }


@bp.get("/assessments")
@login_required
def list_view():
    filters = _filters()
    try:
        page = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page = 1
    rows, total = svc.search(g.user["id"], page=page, **filters)
    pages = max(1, -(-total // current_app.config["PAGE_SIZE"]))
    return render_template("pages/assessments.html", rows=rows, total=total, page=page, pages=pages,
                           filters=filters, statuses=svc.STATUSES, bands=svc.BANDS, sorts=list(svc.SORTS))


@bp.get("/assessments/export.csv")
@login_required
def export_csv():
    filters = _filters()
    rows, _ = svc.search(g.user["id"], page=1, page_size=100000, **filters)
    header = ["student_ref", "created_at", "risk_band", "p_dropout", "p_enrolled", "p_graduate", "predicted_class",
              "status", "notes", "model_version"] + [f.feature for f in FIELDS]
    body = []
    for r in rows:
        inputs = json.loads(r["inputs_json"])
        body.append([r["student_ref"], r["created_at"], r["risk_band"], round(r["p_dropout"], 4),
                     round(r["p_enrolled"], 4), round(r["p_graduate"], 4), r["predicted_class"], r["status"],
                     r["notes"], r["model_version"]] + [inputs.get(f.feature, "") for f in FIELDS])
    return Response(to_csv(header, body), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=eduguard_assessments.csv"})
