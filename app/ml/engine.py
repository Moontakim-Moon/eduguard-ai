"""Portable inference engine for the EduGuard AI model.

The final model is a multinomial Logistic Regression with one-hot encoding and
standard scaling (see the tuning notebook). All learned parameters are stored in
`model_params.json`, so predictions need only NumPy. Results are verified to match
the original scikit-learn pipeline to within 1e-9 (scripts/export_model.py and
tests/unit/test_engine.py).

Explanations use the exact linear SHAP formula used by `shap.LinearExplainer`
(independent masker): contribution_j = coef[Dropout, j] * (x_j - background_mean_j).
Contributions of the one-hot columns that belong to the same original feature are
added together so advisors see one value per feature.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import numpy as np

PARAMS_PATH = Path(__file__).with_name("model_params.json")

APPROVAL_RATIO = "Curricular units 1st sem (approval ratio)"
WITHOUT_EVAL_SHARE = "Curricular units 1st sem (without evaluations share)"
NO_UNITS = "Curricular units 1st sem (no units recorded)"
ENGINEERED = (APPROVAL_RATIO, WITHOUT_EVAL_SHARE, NO_UNITS)

ENROLLED = "Curricular units 1st sem (enrolled)"
APPROVED = "Curricular units 1st sem (approved)"
WITHOUT_EVAL = "Curricular units 1st sem (without evaluations)"

DROPOUT_INDEX = 0


def add_engineered_features(raw: Mapping[str, Any]) -> dict[str, float]:
    """Recreate the three engineered features exactly as the preprocessing notebook."""
    data = {k: float(v) for k, v in raw.items()}
    enrolled = data[ENROLLED]
    if enrolled > 0:
        data[APPROVAL_RATIO] = data[APPROVED] / enrolled
        data[WITHOUT_EVAL_SHARE] = data[WITHOUT_EVAL] / enrolled
    else:
        data[APPROVAL_RATIO] = 0.0
        data[WITHOUT_EVAL_SHARE] = 0.0
    data[NO_UNITS] = 1.0 if enrolled == 0 else 0.0
    return data


@dataclass
class Prediction:
    probabilities: dict[str, float]
    predicted_class: str
    p_dropout: float
    risk_band: str
    factors: list[dict[str, Any]] = field(default_factory=list)
    base_value: float = 0.0


class Engine:
    def __init__(self, params: Mapping[str, Any]):
        self.params = params
        self.classes: list[str] = list(params["classes"])
        self.features: list[str] = list(params["features"])
        self.raw_features: list[str] = [f for f in self.features if f not in ENGINEERED]
        self.coef = np.asarray(params["coef"], dtype=float)
        self.intercept = np.asarray(params["intercept"], dtype=float)
        self.background = np.asarray(params["background_mean"], dtype=float)
        self.high = float(params["thresholds"]["high"])
        self.medium = float(params["thresholds"]["medium"])
        self.version: str = params["model_version"]

        # Column layout of the transformed vector
        self._columns: list[tuple[str, str, Any]] = []  # (feature, kind, extra)
        self._owner: list[str] = []
        for block in params["nominal"]:
            for cat in block["frequent"]:
                self._columns.append((block["feature"], "onehot", cat))
            if block["infrequent"]:
                self._columns.append((block["feature"], "infrequent", set(block["infrequent"]) | {"__unknown__"}))
        for feat in params["binary"]:
            self._columns.append((feat, "pass", None))
        for block in params["numeric"]:
            self._columns.append((block["feature"], "scale", (block["mean"], block["scale"])))
        self._owner = [c[0] for c in self._columns]
        self._known = {b["feature"]: set(b["categories"]) for b in params["nominal"]}
        if len(self._columns) != self.coef.shape[1]:
            raise ValueError("Model parameter layout does not match coefficients")

    @classmethod
    def load(cls, path: Path = PARAMS_PATH) -> "Engine":
        return cls(json.loads(path.read_text()))

    # ------------------------------------------------------------------
    def vectorize(self, row: Mapping[str, Any]) -> np.ndarray:
        """Transform one full row (raw + engineered features) into the model's input vector."""
        x = np.zeros(len(self._columns))
        for i, (feat, kind, extra) in enumerate(self._columns):
            value = row[feat]
            if kind == "onehot":
                x[i] = 1.0 if int(value) == extra else 0.0
            elif kind == "infrequent":
                code = int(value)
                is_unknown = code not in self._known[feat]
                x[i] = 1.0 if (code in extra or is_unknown) else 0.0
            elif kind == "pass":
                x[i] = float(value)
            else:
                mean, scale = extra
                x[i] = (float(value) - mean) / scale
        return x

    def _softmax(self, logits: np.ndarray) -> np.ndarray:
        shifted = logits - logits.max()
        exp = np.exp(shifted)
        return exp / exp.sum()

    def predict_proba_row(self, row: Mapping[str, Any]) -> np.ndarray:
        return self._softmax(self.vectorize(row) @ self.coef.T + self.intercept)

    def band(self, p_dropout: float) -> str:
        if p_dropout >= self.high:
            return "high"
        if p_dropout >= self.medium:
            return "medium"
        return "low"

    def explain(self, x: np.ndarray, top: int | None = None) -> tuple[list[dict[str, Any]], float]:
        contributions = self.coef[DROPOUT_INDEX] * (x - self.background)
        grouped: dict[str, float] = {}
        for owner, value in zip(self._owner, contributions):
            grouped[owner] = grouped.get(owner, 0.0) + float(value)
        base = float(self.coef[DROPOUT_INDEX] @ self.background + self.intercept[DROPOUT_INDEX])
        items = [
            {"feature": feat, "contribution": round(val, 4)}
            for feat, val in sorted(grouped.items(), key=lambda kv: abs(kv[1]), reverse=True)
            if not math.isclose(val, 0.0, abs_tol=1e-6)
        ]
        return (items[:top] if top else items), base

    def predict(self, raw_inputs: Mapping[str, Any], top_factors: int = 8) -> Prediction:
        row = add_engineered_features({k: raw_inputs[k] for k in self.raw_features})
        x = self.vectorize(row)
        probs = self._softmax(x @ self.coef.T + self.intercept)
        factors, base = self.explain(x, top=top_factors)
        p_dropout = float(probs[DROPOUT_INDEX])
        return Prediction(
            probabilities={c: float(p) for c, p in zip(self.classes, probs)},
            predicted_class=self.classes[int(np.argmax(probs))],
            p_dropout=p_dropout,
            risk_band=self.band(p_dropout),
            factors=factors,
            base_value=base,
        )


_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = Engine.load()
    return _engine
