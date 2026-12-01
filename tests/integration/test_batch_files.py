import io

import pytest

from app.db import connect
from app.services.csv_io import example_values, template_csv

openpyxl = pytest.importorskip("openpyxl")


def test_new_pages_require_login(client):
    for path in ("/batches/template.xlsx", "/batches/template.csv", "/batches/code-guide", "/batches/code-guide.csv"):
        r = client.get(path)
        assert r.status_code == 302 and "/login" in r.headers["Location"], path


def test_templates_and_code_guide_when_logged_in(make_user):
    user = make_user()
    r = user.client.get("/batches/template.xlsx")
    assert r.status_code == 200 and r.mimetype.endswith("spreadsheetml.sheet")
    assert openpyxl.load_workbook(io.BytesIO(r.data))["Students"]["B2"].value == "Nursing"
    r = user.client.get("/batches/template.csv")
    assert r.status_code == 200 and "EXAMPLE-001" in r.get_data(as_text=True)
    page = user.client.get("/batches/code-guide").get_data(as_text=True)
    assert "Veterinary Nursing" in page and "ভেটেরিনারি নার্সিং" in page and 'id="col-course"' in page
    csv_text = user.client.get("/batches/code-guide.csv").get_data(as_text=True)
    assert csv_text.splitlines()[0].lstrip("﻿") == "field,code,label_en,label_bn"
    upload_page = user.client.get("/batches/new").get_data(as_text=True)
    assert "/batches/template.xlsx" in upload_page and "/batches/code-guide" in upload_page


def test_bangla_template_uses_bangla_names(make_user):
    user = make_user()
    user.post("/preferences", {"lang": "bn"})
    wb = openpyxl.load_workbook(io.BytesIO(user.client.get("/batches/template.xlsx").data))
    assert wb["Students"]["B2"].value == "নার্সিং"
    assert "নার্সিং" in user.client.get("/batches/template.csv").get_data(as_text=True)


def test_xlsx_upload_with_labels_creates_batch(app, make_user):
    user = make_user()
    wb = openpyxl.load_workbook(io.BytesIO(user.client.get("/batches/template.xlsx").data))
    ws = wb["Students"]
    ws.delete_rows(2)
    for i, row in enumerate([["XL-1"] + example_values("en")[1:], ["XL-2"] + example_values("bn")[1:]], start=2):
        for j, value in enumerate(row, start=1):
            ws.cell(row=i, column=j, value=value)
    buf = io.BytesIO()
    wb.save(buf)
    r = user.post("/batches/new", {"file": (io.BytesIO(buf.getvalue()), "group.xlsx")},
                  content_type="multipart/form-data")
    assert r.status_code == 302
    page = user.client.get(r.headers["Location"]).get_data(as_text=True)
    assert "XL-1" in page and "XL-2" in page
    assert connect(app.config["DATABASE"]).execute("SELECT COUNT(*) FROM assessments").fetchone()[0] == 2


def test_csv_upload_with_names_and_helpful_errors(make_user):
    user = make_user()
    good = ",".join(f'"{v}"' for v in ["N-1"] + example_values("en")[1:])
    bad_values = ["N-2"] + example_values("en")[1:]
    bad_values[1] = "Nurse"
    bad = ",".join(f'"{v}"' for v in bad_values)
    raw = (template_csv(example=False) + good + "\n" + bad + "\n").encode("utf-8")
    r = user.post("/batches/new", {"file": (io.BytesIO(raw), "names.csv")}, content_type="multipart/form-data")
    assert r.status_code == 200
    page = r.get_data(as_text=True)
    assert "&#39;Nurse&#39; is not a valid option." in page
    assert "Did you mean: Nursing, Veterinary Nursing?" in page


def test_wrong_file_types_are_rejected(make_user):
    user = make_user()
    for name, data in (("x.xls", b"old excel"), ("x.xlsm", b"PK macro"), ("x.txt", b"text")):
        r = user.post("/batches/new", {"file": (io.BytesIO(data), name)}, content_type="multipart/form-data")
        assert r.status_code == 400, name
    r = user.post("/batches/new", {"file": (io.BytesIO(b"PK\x03\x04junk"), "x.xlsx")},
                  content_type="multipart/form-data")
    assert r.status_code == 400 and "could not be read" in r.get_data(as_text=True)
