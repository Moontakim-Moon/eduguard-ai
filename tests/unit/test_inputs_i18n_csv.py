import json
import re
from pathlib import Path

import pytest

from app.i18n import flatten
from app.ml import labels
from app.services.csv_io import CsvError, parse_upload, template_csv, to_csv
from app.services.inputs import FIELDS, ValidationError, validate

from tests.conftest import VALID_FORM

ROOT = Path(__file__).resolve().parents[2]


def test_valid_inputs_are_converted_to_features():
    clean = validate(VALID_FORM)
    assert clean["Course"] == 12
    assert clean["Curricular units 1st sem (grade)"] == 11.0
    assert len(clean) == len(FIELDS) == 20


@pytest.mark.parametrize("change,key,code", [
    ({"units_approved": "7"}, "units_approved", "more_than_enrolled"),
    ({"units_credited": "9"}, "units_credited", "more_than_enrolled"),
    ({"units_without_evaluations": "7"}, "units_without_evaluations", "more_than_enrolled"),
    ({"units_approved": "0", "grade": "12"}, "grade", "grade_without_approved"),
    ({"grade": "5"}, "grade", "grade_below_pass"),
    ({"age": "200"}, "age", "out_of_range"),
    ({"age": "20.5"}, "age", "whole_number"),
    ({"course": "99"}, "course", "invalid_option"),
    ({"debtor": "2"}, "debtor", "invalid_option"),
    ({"course": ""}, "course", "required"),
    ({"age": "abc"}, "age", "required"),
])
def test_invalid_inputs_are_rejected(change, key, code):
    with pytest.raises(ValidationError) as exc:
        validate(dict(VALID_FORM, **change))
    assert exc.value.errors[key] == code


def test_bangla_digits_are_accepted():
    clean = validate(dict(VALID_FORM, age="১৯"))
    assert clean["Age at enrollment"] == 19


def test_translation_catalogs_have_identical_keys_and_placeholders():
    en = flatten(json.loads((ROOT / "app/translations/en.json").read_text(encoding="utf-8")))
    bn = flatten(json.loads((ROOT / "app/translations/bn.json").read_text(encoding="utf-8")))
    assert set(en) == set(bn)
    for key in en:
        assert set(re.findall(r"\{(\w+)\}", en[key])) == set(re.findall(r"\{(\w+)\}", bn[key])), key
        assert bn[key].strip(), key


def test_every_static_template_key_exists():
    en = flatten(json.loads((ROOT / "app/translations/en.json").read_text(encoding="utf-8")))
    missing = set()
    for template in (ROOT / "app/templates").rglob("*.html"):
        for key in re.findall(r"t\('([a-z_]+\.[A-Za-z0-9_.]+)'\s*[,)]", template.read_text(encoding="utf-8")):
            if key not in en:
                missing.add(f"{template.name}: {key}")
    assert not missing, missing


def test_every_category_label_has_both_languages():
    for feature, rows in labels.CATEGORY_LABELS.items():
        codes = [r[0] for r in rows]
        assert codes == list(range(1, len(rows) + 1)), feature
        for _, _, en, bn in rows:
            assert en and bn and en != bn or en.startswith("(")


def test_csv_template_round_trip():
    header = template_csv(example=False)
    row = "S-9," + ",".join(VALID_FORM[f.key] for f in FIELDS)
    valid, errors = parse_upload((header + row + "\n").encode(), max_rows=10)
    assert errors == [] and valid[0][0] == "S-9"


def test_csv_reports_row_errors_and_missing_columns():
    header = template_csv(example=False)
    bad = "S-1," + ",".join(VALID_FORM[f.key] for f in FIELDS).replace(",2,11,", ",9,11,", 1)
    valid, errors = parse_upload((header + bad + "\n").encode(), max_rows=10)
    assert not valid and errors[0]["line"] == 2
    with pytest.raises(CsvError) as exc:
        parse_upload(b"student_ref,Course\nS-1,3\n", max_rows=10)
    assert exc.value.code == "missing_columns"
    with pytest.raises(CsvError):
        parse_upload(b"\xff\xfe\x00bad", max_rows=10)


def test_csv_row_limit():
    header = template_csv(example=False)
    row = ",".join(VALID_FORM[f.key] for f in FIELDS)
    body = "".join(f"S-{i},{row}\n" for i in range(5))
    with pytest.raises(CsvError) as exc:
        parse_upload((header + body).encode(), max_rows=3)
    assert exc.value.code == "too_many_rows"


def test_csv_export_neutralises_formulas():
    out = to_csv(["a"], [["=HYPERLINK(\"x\")"], ["normal"]])
    assert "'=HYPERLINK" in out and "\nnormal" in out.replace("\r", "")
