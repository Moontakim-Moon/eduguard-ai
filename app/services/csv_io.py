"""CSV import (batch risk screening) and export helpers."""

from __future__ import annotations

import csv
import io
from typing import Any, Iterable

from .inputs import BY_FEATURE, BY_KEY, FIELDS, ValidationError, validate

REF_COLUMNS = ("student_ref", "student reference", "ref", "id")


class CsvError(Exception):
    def __init__(self, code: str, **info: Any):
        super().__init__(code)
        self.code = code
        self.info = info


def template_csv() -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["student_ref"] + [f.feature for f in FIELDS])
    return buf.getvalue()


def parse_upload(raw: bytes, max_rows: int) -> tuple[list[tuple[str, dict]], list[dict[str, Any]]]:
    """Return (valid rows as (student_ref, features)), (row errors). Raises CsvError for file-level problems."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise CsvError("encoding") from None
    if "\x00" in text:
        raise CsvError("not_csv")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    try:
        header = next(reader)
    except StopIteration:
        raise CsvError("empty") from None

    columns: dict[str, int] = {}
    ref_index = None
    for i, name in enumerate(header):
        clean = name.strip()
        if clean.lower() in REF_COLUMNS and ref_index is None:
            ref_index = i
        elif clean in BY_FEATURE:
            columns[clean] = i
        elif clean in BY_KEY:
            columns[BY_KEY[clean].feature] = i
    missing = [f.feature for f in FIELDS if f.feature not in columns]
    if ref_index is None:
        missing.insert(0, "student_ref")
    if missing:
        raise CsvError("missing_columns", columns=", ".join(missing))

    assert ref_index is not None
    valid: list[tuple[str, dict]] = []
    errors: list[dict[str, Any]] = []
    for line_no, row in enumerate(reader, start=2):
        if not any(cell.strip() for cell in row):
            continue
        if len(valid) + len(errors) >= max_rows:
            raise CsvError("too_many_rows", max_rows=max_rows)
        ref = row[ref_index].strip() if ref_index < len(row) else ""
        values = {feat: (row[idx] if idx < len(row) else "") for feat, idx in columns.items()}
        try:
            if not ref or len(ref) > 40:
                raise ValidationError({"student_ref": "ref_invalid"})
            features = validate(values, by="feature")
        except ValidationError as exc:
            errors.append({"line": line_no, "ref": ref[:40], "errors": exc.errors})
            continue
        valid.append((ref, features))
    if not valid and not errors:
        raise CsvError("no_rows")
    return valid, errors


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
