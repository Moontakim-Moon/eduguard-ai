"""Batch risk screening from a CSV file."""

from __future__ import annotations

import json

from flask import Blueprint, Response, abort, current_app, flash, g, redirect, render_template, request, url_for

from ..i18n import translate as t
from ..security import login_required, rate_limited
from ..services import assessments as svc
from ..services.csv_io import CsvError, parse_upload, template_csv, to_csv
from ..services.inputs import FIELDS

bp = Blueprint("batches", __name__)


@bp.get("/batches")
@login_required
def list_view():
    return render_template("pages/batches.html", batches=svc.list_batches(g.user["id"]))


@bp.route("/batches/new", methods=["GET", "POST"])
@login_required
def new():
    result = None
    if request.method == "POST":
        upload = request.files.get("file")
        if rate_limited(f"batch:{g.user['id']}", 20, 3600):
            flash(t("flash.too_many_attempts"), "error")
            return render_template("pages/batch_new.html", result=None), 429
        if upload is None or not upload.filename:
            flash(t("batch.error.no_file"), "error")
            return render_template("pages/batch_new.html", result=None), 400
        if not upload.filename.lower().endswith(".csv"):
            flash(t("batch.error.not_csv"), "error")
            return render_template("pages/batch_new.html", result=None), 400
        raw = upload.read(current_app.config["MAX_CONTENT_LENGTH"] + 1)
        try:
            valid, errors = parse_upload(raw, current_app.config["BATCH_MAX_ROWS"])
        except CsvError as exc:
            flash(t(f"batch.error.{exc.code}", **exc.info), "error")
            return render_template("pages/batch_new.html", result=None), 400
        if not valid:
            return render_template("pages/batch_new.html", result={"errors": errors, "saved": 0}), 400
        public_id = svc.create_batch(g.user["id"], upload.filename, valid, len(errors))
        if errors:
            flash(t("batch.saved_with_errors", saved=len(valid), errors=len(errors)), "warning")
            return render_template("pages/batch_new.html",
                                   result={"errors": errors, "saved": len(valid), "public_id": public_id})
        flash(t("batch.saved", saved=len(valid)), "success")
        return redirect(url_for("batches.detail", public_id=public_id))
    return render_template("pages/batch_new.html", result=result)


@bp.get("/batches/template.csv")
@login_required
def template():
    return Response(template_csv(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=eduguard_batch_template.csv"})


@bp.get("/batches/<public_id>")
@login_required
def detail(public_id: str):
    batch = svc.get_batch(g.user["id"], public_id)
    if batch is None:
        abort(404)
    rows, total = svc.search(g.user["id"], batch=public_id, sort="risk_desc", page=1, page_size=1000)
    return render_template("pages/batch_detail.html", batch=batch, rows=rows, total=total,
                           summary=svc.batch_summary(g.user["id"], batch["id"]))


@bp.get("/batches/<public_id>/export.csv")
@login_required
def export(public_id: str):
    batch = svc.get_batch(g.user["id"], public_id)
    if batch is None:
        abort(404)
    rows, _ = svc.search(g.user["id"], batch=public_id, sort="risk_desc", page=1, page_size=100000)
    header = ["rank", "student_ref", "risk_band", "p_dropout", "predicted_class", "status"] + [f.feature for f in FIELDS]
    body = []
    for i, r in enumerate(rows, start=1):
        inputs = json.loads(r["inputs_json"])
        body.append([i, r["student_ref"], r["risk_band"], round(r["p_dropout"], 4), r["predicted_class"], r["status"]]
                    + [inputs.get(f.feature, "") for f in FIELDS])
    return Response(to_csv(header, body), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=eduguard_batch_{public_id}.csv"})


@bp.post("/batches/<public_id>/delete")
@login_required
def delete(public_id: str):
    with_assessments = request.form.get("with_assessments") == "1"
    if not svc.delete_batch(g.user["id"], public_id, with_assessments):
        abort(404)
    flash(t("flash.batch_deleted"), "success")
    return redirect(url_for("batches.list_view"))
