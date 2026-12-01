"""Batch upload (CSV and Excel) and CSV export helpers.

Uploaded files may use dataset codes or readable option names (English or Bangla) in
category and yes/no columns; see services/category_lookup.py. CSV and Excel files go
through the same row parser, so limits, validation and error reporting are identical.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from datetime import date, datetime
from typing import Any, Iterable, Iterator

from ..ml import labels
from . import category_lookup
from .inputs import BY_FEATURE, BY_KEY, FIELDS, ValidationError, validate

REF_COLUMNS = ("student_ref", "student reference", "ref", "id")
XLSX_SHEET = "Students"

# One realistic example row for the templates (dataset codes; shown as readable names)
EXAMPLE_REF = "EXAMPLE-001"
EXAMPLE_ROW: dict[str, Any] = {
    "course": 12, "application_mode": 1, "application_order": 1, "attendance": 1, "previous_qualification": 1,
    "age": 19, "displaced": 1, "mother_qualification": 1, "father_qualification": 1, "mother_occupation": 5,
    "father_occupation": 10, "tuition_up_to_date": 1, "debtor": 0, "scholarship": 0, "units_credited": 0,
    "units_enrolled": 6, "units_evaluations": 7, "units_approved": 5, "grade": 13.2,
    "units_without_evaluations": 0,
}


class CsvError(Exception):
    """A problem with the whole file (not with individual rows)."""

    def __init__(self, code: str, **info: Any):
        super().__init__(code)
        self.code = code
        self.info = info


def example_values(lang: str) -> list[Any]:
    """The example row in template column order, with readable option names in `lang`."""
    row: list[Any] = [EXAMPLE_REF]
    for f in FIELDS:
        value = EXAMPLE_ROW[f.key]
        row.append(category_lookup.readable(f, value, lang) if f.kind in ("category", "binary") else value)
    return row


def template_csv(lang: str = "en", example: bool = True) -> str:
    """Header row (+ one example row with readable names). Starts with a BOM so Excel shows Bangla correctly."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["student_ref"] + [f.feature for f in FIELDS])
    if example:
        writer.writerow(example_values(lang))
    return "﻿" + buf.getvalue()


def _header_key(name: Any) -> str:
    return re.sub(r"\s+", " ", str(name or "").replace("﻿", "")).strip().casefold()


_HEADER_LOOKUP: dict[str, str] = {}
for _f in FIELDS:
    _HEADER_LOOKUP[_header_key(_f.feature)] = _f.feature
    _HEADER_LOOKUP[_header_key(_f.key)] = _f.feature


def _parse_rows(rows: Iterator[list[str]], max_rows: int, lang: str) -> tuple[list[tuple[str, dict]], list[dict[str, Any]]]:
    """Shared row parser. `rows` yields lists of cell texts; the first row is the header."""
    try:
        header = next(rows)
    except StopIteration:
        raise CsvError("empty") from None

    columns: dict[str, int] = {}
    ref_index = None
    for i, name in enumerate(header):
        key = _header_key(name)
        if key in REF_COLUMNS and ref_index is None:
            ref_index = i
        elif key in _HEADER_LOOKUP and _HEADER_LOOKUP[key] not in columns:
            columns[_HEADER_LOOKUP[key]] = i
    missing = [f.feature for f in FIELDS if f.feature not in columns]
    if ref_index is None:
        missing.insert(0, "student_ref")
    if missing:
        raise CsvError("missing_columns", columns=", ".join(missing))

    assert ref_index is not None
    valid: list[tuple[str, dict]] = []
    errors: list[dict[str, Any]] = []
    for line_no, row in enumerate(rows, start=2):
        if not any(str(cell).strip() for cell in row):
            continue
        if len(valid) + len(errors) >= max_rows:
            raise CsvError("too_many_rows", max_rows=max_rows)
        ref = str(row[ref_index]).strip() if ref_index < len(row) else ""

        row_errors: dict[str, str] = {}
        details: dict[str, dict[str, Any]] = {}
        values: dict[str, Any] = {}
        for feature, idx in columns.items():
            field = BY_FEATURE[feature]
            raw = row[idx] if idx < len(row) else ""
            resolved = category_lookup.resolve(field, raw)
            if resolved is None:
                row_errors[field.key] = "invalid_option"
                details[field.key] = {"value": str(raw).strip()[:60],
                                      "suggestions": category_lookup.suggest(field, raw, lang)}
                values[feature] = ""
            else:
                values[feature] = resolved

        if not ref or len(ref) > 40:
            row_errors["student_ref"] = "ref_invalid"
        features: dict = {}
        try:
            features = validate(values, by="feature")
        except ValidationError as exc:
            for key, code in exc.errors.items():
                row_errors.setdefault(key, code)  # keep the more specific "invalid_option" message
        if row_errors:
            errors.append({"line": line_no, "ref": ref[:40], "errors": row_errors, "details": details})
            continue
        valid.append((ref, features))
    if not valid and not errors:
        raise CsvError("no_rows")
    return valid, errors


def parse_upload(raw: bytes, max_rows: int, lang: str = "en") -> tuple[list[tuple[str, dict]], list[dict[str, Any]]]:
    """Parse a CSV file. Returns (valid rows as (student_ref, features), row errors)."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise CsvError("encoding") from None
    if "\x00" in text:
        raise CsvError("not_csv")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    return _parse_rows(iter(csv.reader(io.StringIO(text), dialect)), max_rows, lang)


def _cell_text(value: Any) -> str:
    """Excel cell value -> text, the way a user would read it."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else f"{value:.4f}".rstrip("0").rstrip(".")
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value)


def parse_xlsx(raw: bytes, max_rows: int, lang: str = "en") -> tuple[list[tuple[str, dict]], list[dict[str, Any]]]:
    """Parse an Excel (.xlsx) file: the "Students" sheet, or the first sheet if there is none.

    Formulas are not evaluated (cached values only) and macros are never run.
    """
    from openpyxl import load_workbook
    from openpyxl.utils.exceptions import InvalidFileException

    if not raw.startswith(b"PK"):
        raise CsvError("xlsx_invalid")
    try:
        workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    except (zipfile.BadZipFile, InvalidFileException, KeyError, OSError, ValueError, TypeError):
        raise CsvError("xlsx_invalid") from None
    try:
        sheet = workbook[XLSX_SHEET] if XLSX_SHEET in workbook.sheetnames else workbook.worksheets[0]
        width = len(FIELDS) + 10  # ignore stray cells far to the right

        def rows() -> Iterator[list[str]]:
            for values in sheet.iter_rows(values_only=True):
                yield [_cell_text(v) for v in values[:width]]

        return _parse_rows(rows(), max_rows, lang)
    except CsvError:
        raise
    except Exception:  # corrupt or unusual workbook content
        raise CsvError("xlsx_invalid") from None
    finally:
        workbook.close()


def _safe(value: Any) -> Any:
    """Neutralise spreadsheet formulas in exported text cells."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def to_csv(header: Iterable[str], rows: Iterable[Iterable[Any]]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(list(header))
    for row in rows:
        writer.writerow([_safe(v) for v in row])
    return "﻿" + buf.getvalue()


def code_guide_rows() -> list[list[Any]]:
    """field, code, label_en, label_bn for every category and yes/no column."""
    rows: list[list[Any]] = []
    for f in category_lookup.CATEGORY_AND_BINARY:
        if f.kind == "binary":
            for code in (1, 0):
                rows.append([f.feature, code, category_lookup.readable(f, code, "en"),
                             category_lookup.readable(f, code, "bn")])
        else:
            for code, _uci, en, bn in labels.CATEGORY_LABELS[f.feature]:
                rows.append([f.feature, code, en, bn])
    return rows
