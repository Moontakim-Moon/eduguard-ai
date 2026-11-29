"""Rule-based support suggestions (project proposal, Table 3).

Rules use only first-semester academic results and financial status. They never use
gender, nationality, marital status, special needs or international status (these are
not even collected by the application). Thresholds come from the training set
(`rule_thresholds` in model_params.json), not from arbitrary numbers.

Suggestions are prompts for human review. They are not claimed to prevent dropout.
"""

from __future__ import annotations

from typing import Any, Mapping

from .engine import APPROVAL_RATIO, APPROVED, ENROLLED, WITHOUT_EVAL_SHARE, add_engineered_features

GRADE = "Curricular units 1st sem (grade)"


def suggestions(raw: Mapping[str, Any], rule_thresholds: Mapping[str, float], risk_band: str) -> list[dict[str, Any]]:
    data = add_engineered_features(raw)
    out: list[dict[str, Any]] = []

    enrolled = data[ENROLLED]
    if enrolled == 0:
        out.append({"key": "verify_records", "priority": 1,
                    "evidence": {}})
    else:
        ratio = data[APPROVAL_RATIO]
        grade = data[GRADE]
        low_ratio = ratio < rule_thresholds["approval_ratio_low"]
        low_grade = data[APPROVED] > 0 and grade < rule_thresholds["grade_low"]
        if low_ratio or low_grade:
            out.append({"key": "academic_support", "priority": 1,
                        "evidence": {"approval_ratio": round(ratio, 2), "grade": round(grade, 2),
                                     "ratio_threshold": rule_thresholds["approval_ratio_low"],
                                     "grade_threshold": round(rule_thresholds["grade_low"], 2)}})
        if data[WITHOUT_EVAL_SHARE] > rule_thresholds["without_eval_share_high"]:
            out.append({"key": "engagement_followup", "priority": 2,
                        "evidence": {"share": round(data[WITHOUT_EVAL_SHARE], 2)}})

    if int(data["Debtor"]) == 1 or int(data["Tuition fees up to date"]) == 0:
        out.append({"key": "financial_referral", "priority": 1,
                    "evidence": {"debtor": int(data["Debtor"]), "tuition_up_to_date": int(data["Tuition fees up to date"])}})

    if risk_band == "high" and not out:
        out.append({"key": "advisor_meeting", "priority": 1, "evidence": {}})
    if risk_band == "low" and not out:
        out.append({"key": "routine_checkin", "priority": 3, "evidence": {}})

    return sorted(out, key=lambda s: s["priority"])


ACTION_KEYS = ("academic_support", "engagement_followup", "financial_referral", "verify_records",
               "advisor_meeting", "routine_checkin", "custom")
