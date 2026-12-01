"""Readable option names, Excel template/upload, code guide and helpful errors."""

import io

import pytest

from app.ml import labels
from app.services import category_lookup as lookup
from app.services.csv_io import CsvError, code_guide_rows, example_values, parse_upload, parse_xlsx, template_csv
from app.services.inputs import FIELDS
from app.services.xlsx_template import build_template

openpyxl = pytest.importorskip("openpyxl")


# ----------------------------------------------------------------- lookup
def test_normalize_handles_case_spaces_dashes_and_bangla_digits():
    assert lookup.normalize("  1st Phase — General   CONTINGENT ") == "1st phase-general contingent"
    assert lookup.normalize("১২") == "12"
    assert lookup.normalize(None) == ""


@pytest.mark.parametrize("raw", ["12", "12.0", "১২", "Nursing", "nursing", "  NURSING  ", "নার্সিং"])
def test_course_accepts_code_english_and_bangla(raw):
    assert lookup.resolve("course", raw) == 12


@pytest.mark.parametrize("raw", ["1st phase – general contingent", "1st phase - general contingent",
                                 "1ST PHASE—GENERAL CONTINGENT", "১ম ধাপ – সাধারণ কোটা", "১ম ধাপ - সাধারণ কোটা"])
def test_dash_and_case_variants(raw):
    assert lookup.resolve("application_mode", raw) == 1


@pytest.mark.parametrize("raw,expected", [("Yes", 1), ("y", 1), ("TRUE", 1), ("1", 1), ("হ্যাঁ", 1),
                                          ("No", 0), ("n", 0), ("false", 0), ("0", 0), ("না", 0), ("০", 0)])
def test_yes_no_columns(raw, expected):
    assert lookup.resolve("debtor", raw) == expected


@pytest.mark.parametrize("raw,expected", [("Daytime", 1), ("day", 1), ("দিনের বেলা", 1), ("1", 1),
                                          ("Evening", 0), ("সন্ধ্যা", 0), ("0", 0)])
def test_attendance_words(raw, expected):
    assert lookup.resolve("attendance", raw) == expected


def test_unknown_values_and_passthrough():
    assert lookup.resolve("course", "Nurse") is None
    assert lookup.resolve("course", "99") is None
    assert lookup.resolve("attendance", "yes") is None  # attendance is daytime/evening, not yes/no
    assert lookup.resolve("debtor", "maybe") is None
    assert lookup.resolve("course", "") == ""            # empty -> reported as "required" later
    assert lookup.resolve("age", "19") == "19"           # number columns are untouched


def test_every_option_name_maps_back_to_its_code():
    for feature, rows in labels.CATEGORY_LABELS.items():
        for code, _uci, en, bn in rows:
            assert lookup.resolve(feature, en) == code
            assert lookup.resolve(feature, bn) == code
            assert lookup.resolve(feature, str(code)) == code


def test_option_names_are_unique_within_each_column():
    for feature, rows in labels.CATEGORY_LABELS.items():
        for idx in (2, 3):
            names = [lookup.normalize(r[idx]) for r in rows]
            assert len(names) == len(set(names)), feature


def test_suggestions():
    assert lookup.suggest("course", "Nurse", "en") == ["Nursing", "Veterinary Nursing"]
    assert lookup.suggest("course", "Manegement", "en")[0] == "Management"
    assert lookup.suggest("mother_occupation", "teacher", "en") == ["Teachers"]
    assert lookup.suggest("course", "নার্স", "bn")[0] == "নার্সিং"
    assert lookup.suggest("course", "xyz", "en") == []
    assert lookup.suggest("debtor", "maybe", "en") == ["Yes", "No"]
    assert lookup.suggest("age", "abc", "en") == []


# ----------------------------------------------------------------- CSV
def _csv(rows):
    header = template_csv(example=False)
    return (header + "".join(",".join(map(str, r)) + "\n" for r in rows)).encode("utf-8")


def test_csv_with_readable_names_in_both_languages():
    en_row = ["S-EN"] + [f'"{v}"' if isinstance(v, str) and "," in v else v for v in example_values("en")[1:]]
    bn_row = ["S-BN"] + [f'"{v}"' if isinstance(v, str) and "," in v else v for v in example_values("bn")[1:]]
    valid, errors = parse_upload(_csv([en_row, bn_row]), max_rows=10)
    assert errors == []
    assert [ref for ref, _ in valid] == ["S-EN", "S-BN"]
    assert valid[0][1] == valid[1][1]
    assert valid[0][1]["Course"] == 12 and valid[0][1]["Mother's occupation"] == 5


def test_template_contains_example_row_that_parses():
    for lang in ("en", "bn"):
        text = template_csv(lang)
        assert text.startswith("﻿") and "EXAMPLE-001" in text
        valid, errors = parse_upload(text.encode("utf-8"), max_rows=10, lang=lang)
        assert len(valid) == 1 and errors == []


def test_codes_still_work():
    row = ["S-CODES"] + [12, 1, 1, 1, 1, 19, 1, 1, 1, 5, 10, 1, 0, 0, 0, 6, 7, 5, 13.2, 0]
    valid, errors = parse_upload(_csv([row]), max_rows=10)
    assert errors == [] and valid[0][1]["Course"] == 12


def test_error_rows_include_value_and_suggestions():
    values = example_values("en")
    values[0] = "S-BAD"
    values[1] = "Nurse"            # Course
    values[3] = 1
    values[8] = '"Secondary education – 12th year or equiv."'
    values[9] = '"Secondary education – 12th year or equiv."'
    values[13] = "Maybe"           # Debtor
    _, errors = parse_upload(_csv([values]), max_rows=10)
    row = errors[0]
    assert row["errors"]["course"] == "invalid_option"
    assert row["details"]["course"] == {"value": "Nurse", "suggestions": ["Nursing", "Veterinary Nursing"]}
    assert row["details"]["debtor"]["suggestions"] == ["Yes", "No"]


def test_header_matching_ignores_case_and_accepts_short_keys():
    keys = ["STUDENT_REF"] + [f.key.upper() for f in FIELDS]
    row = ["S-1"] + [12, 1, 1, 1, 1, 19, 1, 1, 1, 5, 10, 1, 0, 0, 0, 6, 7, 5, 13.2, 0]
    raw = (",".join(keys) + "\n" + ",".join(map(str, row)) + "\n").encode()
    valid, errors = parse_upload(raw, max_rows=10)
    assert len(valid) == 1 and errors == []


# ----------------------------------------------------------------- Excel
def _fill_template(lang="en", rows=None):
    wb = openpyxl.load_workbook(io.BytesIO(build_template(lang)))
    ws = wb["Students"]
    for i, row in enumerate(rows or [], start=3):
        for j, value in enumerate(row, start=1):
            ws.cell(row=i, column=j, value=value)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_xlsx_template_structure():
    wb = openpyxl.load_workbook(io.BytesIO(build_template("en")))
    assert wb.sheetnames[0] == "Students"
    assert {"Students", "How to use", "Code guide", "Lists"} <= set(wb.sheetnames)
    assert wb["Lists"].sheet_state == "hidden"
    ws = wb["Students"]
    assert ws.cell(row=1, column=1).value == "student_ref"
    assert [c.value for c in ws[1]][1:] == [f.feature for f in FIELDS]
    assert ws.cell(row=2, column=2).value == "Nursing"
    validations = ws.data_validations.dataValidation
    assert len(validations) == len(FIELDS)
    lists = [dv for dv in validations if dv.type == "list"]
    assert len(lists) == sum(f.kind in ("category", "binary") for f in FIELDS)
    assert all(dv.formula1.startswith("Lists!$") for dv in lists)
    assert all(str(dv.sqref).endswith("501") for dv in validations)


def test_xlsx_round_trip_with_labels():
    values = example_values("en")
    raw = _fill_template("en", [["S-X1"] + values[1:], ["S-X2"] + example_values("bn")[1:]])
    valid, errors = parse_xlsx(raw, max_rows=10)
    assert errors == []
    assert [ref for ref, _ in valid] == ["EXAMPLE-001", "S-X1", "S-X2"]


def test_xlsx_numbers_from_excel_cells():
    row = ["S-NUM", 12, 1, 1.0, 1, 1, 19.0, 1, 1, 1, 5, 10, True, False, 0, 0, 6, 7, 5, 13.2, 0]
    valid, errors = parse_xlsx(_fill_template("en", [row]), max_rows=10)
    assert errors == [] and valid[-1][1]["Age at enrollment"] == 19


def test_corrupt_or_fake_xlsx_is_rejected():
    for raw in (b"not an excel file", b"PK\x03\x04broken zip", template_csv().encode()):
        with pytest.raises(CsvError) as exc:
            parse_xlsx(raw, max_rows=10)
        assert exc.value.code == "xlsx_invalid"


def test_xlsx_row_limit_and_missing_columns():
    rows = [["S-%d" % i] + example_values("en")[1:] for i in range(5)]
    with pytest.raises(CsvError) as exc:
        parse_xlsx(_fill_template("en", rows), max_rows=3)
    assert exc.value.code == "too_many_rows"
    wb = openpyxl.Workbook()
    wb.active.append(["student_ref", "Course"])
    buf = io.BytesIO()
    wb.save(buf)
    with pytest.raises(CsvError) as exc:
        parse_xlsx(buf.getvalue(), max_rows=3)
    assert exc.value.code == "missing_columns"


def test_xlsx_formulas_are_not_executed():
    wb = openpyxl.load_workbook(io.BytesIO(build_template("en")))
    wb["Students"]["A3"] = "=1+1"
    buf = io.BytesIO()
    wb.save(buf)
    valid, errors = parse_xlsx(buf.getvalue(), max_rows=10)
    # Formula cells have no cached value when saved by openpyxl, so the row is not trusted
    assert [ref for ref, _ in valid] == ["EXAMPLE-001"]


# ----------------------------------------------------------------- code guide
def test_code_guide_rows_cover_every_option():
    rows = code_guide_rows()
    expected = sum(len(v) for v in labels.CATEGORY_LABELS.values()) + 2 * sum(f.kind == "binary" for f in FIELDS)
    assert len(rows) == expected
    assert ["Course", 12, "Nursing", "নার্সিং"] in rows
    assert ["Debtor", 1, "Yes", "হ্যাঁ"] in rows
