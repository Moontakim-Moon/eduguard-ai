"""Input schema and server-side validation for one student's model inputs.

The same rules are used by the assessment form, the CSV batch upload and the what-if
API. Consistency rules come from the dataset (they hold for all 4,424 records):
approved, credited and units without evaluations never exceed enrolled units, and an
average grade exists only when at least one unit was approved.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from ..ml import labels

ENROLLED = "Curricular units 1st sem (enrolled)"
APPROVED = "Curricular units 1st sem (approved)"
CREDITED = "Curricular units 1st sem (credited)"
EVALUATIONS = "Curricular units 1st sem (evaluations)"
WITHOUT_EVAL = "Curricular units 1st sem (without evaluations)"
GRADE = "Curricular units 1st sem (grade)"


@dataclass(frozen=True)
class Field:
    key: str            # short HTML/CSV-friendly key
    feature: str        # model feature name
    kind: str           # "category" | "binary" | "int" | "float"
    step: int           # wizard step (1 enrollment, 2 finances, 3 first semester)
    min: float = 0
    max: float = 0


FIELDS: tuple[Field, ...] = (
    Field("course", "Course", "category", 1),
    Field("application_mode", "Application mode", "category", 1),
    Field("application_order", "Application order", "int", 1, 0, 9),
    Field("attendance", "Daytime/evening attendance", "binary", 1),
    Field("previous_qualification", "Previous qualification", "category", 1),
    Field("age", "Age at enrollment", "int", 1, 16, 80),
    Field("displaced", "Displaced", "binary", 1),
    Field("mother_qualification", "Mother's qualification", "category", 1),
    Field("father_qualification", "Father's qualification", "category", 1),
    Field("mother_occupation", "Mother's occupation", "category", 1),
    Field("father_occupation", "Father's occupation", "category", 1),
    Field("tuition_up_to_date", "Tuition fees up to date", "binary", 2),
    Field("debtor", "Debtor", "binary", 2),
    Field("scholarship", "Scholarship holder", "binary", 2),
    Field("units_credited", CREDITED, "int", 3, 0, 30),
    Field("units_enrolled", ENROLLED, "int", 3, 0, 30),
    Field("units_evaluations", EVALUATIONS, "int", 3, 0, 60),
    Field("units_approved", APPROVED, "int", 3, 0, 30),
    Field("grade", GRADE, "float", 3, 0, 20),
    Field("units_without_evaluations", WITHOUT_EVAL, "int", 3, 0, 30),
)
BY_KEY = {f.key: f for f in FIELDS}
BY_FEATURE = {f.feature: f for f in FIELDS}
STEPS = (1, 2, 3)


class ValidationError(Exception):
    def __init__(self, errors: dict[str, str]):
        super().__init__("invalid input")
        self.errors = errors


def _number(raw: Any) -> float | None:
    if raw is None:
        return None
    text = str(raw).strip().replace(",", ".")
    # Accept Bangla digits typed on a Bangla keyboard
    text = text.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    if text == "":
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    if value != value or value in (float("inf"), float("-inf")):
        return None
    return value


def validate(data: Mapping[str, Any], by: str = "key") -> dict[str, float]:
    """Validate raw values. `data` is keyed by short key (forms, API) or by feature name (CSV).

    Returns a dict keyed by model feature name. Raises ValidationError with error codes
    (translated in the interface) keyed by short field key.
    """
    errors: dict[str, str] = {}
    clean: dict[str, float] = {}
    for field in FIELDS:
        raw = data.get(field.key if by == "key" else field.feature)
        value = _number(raw)
        if value is None:
            errors[field.key] = "required"
            continue
        if field.kind == "category":
            if not value.is_integer() or int(value) not in labels.valid_codes(field.feature):
                errors[field.key] = "invalid_option"
                continue
            clean[field.feature] = int(value)
        elif field.kind == "binary":
            if value not in (0, 1):
                errors[field.key] = "invalid_option"
                continue
            clean[field.feature] = int(value)
        elif field.kind == "int":
            if not value.is_integer():
                errors[field.key] = "whole_number"
                continue
            if not field.min <= value <= field.max:
                errors[field.key] = "out_of_range"
                continue
            clean[field.feature] = int(value)
        else:
            if not field.min <= value <= field.max:
                errors[field.key] = "out_of_range"
                continue
            clean[field.feature] = round(value, 4)

    if not errors:
        enrolled = clean[ENROLLED]
        for feat in (APPROVED, CREDITED, WITHOUT_EVAL):
            if clean[feat] > enrolled:
                errors[BY_FEATURE[feat].key] = "more_than_enrolled"
        if clean[APPROVED] == 0 and clean[GRADE] != 0:
            errors["grade"] = "grade_without_approved"
        if clean[APPROVED] > 0 and clean[GRADE] < 9.5:
            errors["grade"] = "grade_below_pass"
    if errors:
        raise ValidationError(errors)
    return clean


def to_keys(features: Mapping[str, Any]) -> dict[str, Any]:
    """Feature-name dict -> short-key dict (for re-filling forms)."""
    return {BY_FEATURE[f].key: v for f, v in features.items() if f in BY_FEATURE}
