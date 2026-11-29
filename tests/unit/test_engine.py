"""The portable model must reproduce the trained scikit-learn pipeline exactly."""

import json
from pathlib import Path

import numpy as np
import pytest

from app.ml.engine import Engine, add_engineered_features, get_engine
from app.ml.suggestions import suggestions

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "source_artifacts"


def test_engineered_features_match_notebook():
    row = add_engineered_features({"Curricular units 1st sem (enrolled)": 6, "Curricular units 1st sem (approved)": 3,
                                   "Curricular units 1st sem (without evaluations)": 1})
    assert row["Curricular units 1st sem (approval ratio)"] == pytest.approx(0.5)
    assert row["Curricular units 1st sem (without evaluations share)"] == pytest.approx(1 / 6)
    assert row["Curricular units 1st sem (no units recorded)"] == 0.0
    zero = add_engineered_features({"Curricular units 1st sem (enrolled)": 0, "Curricular units 1st sem (approved)": 0,
                                    "Curricular units 1st sem (without evaluations)": 0})
    assert zero["Curricular units 1st sem (approval ratio)"] == 0.0
    assert zero["Curricular units 1st sem (no units recorded)"] == 1.0


def test_probabilities_match_sklearn_pipeline():
    pd = pytest.importorskip("pandas")
    joblib = pytest.importorskip("joblib")
    pytest.importorskip("sklearn")
    import sklearn.compose._column_transformer as ct
    if not hasattr(ct, "_RemainderColsList"):
        class _RemainderColsList(list):
            pass
        ct._RemainderColsList = _RemainderColsList
    pipe = joblib.load(ARTIFACTS / "final_model.joblib")
    features = json.loads((ARTIFACTS / "risk_thresholds.json").read_text())["features"]
    val = pd.read_csv(ARTIFACTS / "val.csv", index_col="student_id")
    expected = pipe.predict_proba(val[features])
    engine = get_engine()
    got = np.array([engine.predict_proba_row(r) for r in val[features].to_dict("records")])
    assert np.abs(expected - got).max() < 1e-9


def test_unknown_category_goes_to_infrequent_column():
    engine = get_engine()
    raw = {f: 0 for f in engine.raw_features}
    raw.update({"Course": 99, "Application mode": 1, "Previous qualification": 1, "Mother's qualification": 1,
                "Father's qualification": 1, "Mother's occupation": 1, "Father's occupation": 1,
                "Curricular units 1st sem (enrolled)": 5, "Age at enrollment": 20})
    pred = engine.predict(raw)
    assert sum(pred.probabilities.values()) == pytest.approx(1.0)


def test_bands_follow_thresholds():
    engine = get_engine()
    assert engine.band(engine.high) == "high"
    assert engine.band(engine.high - 1e-6) == "medium"
    assert engine.band(engine.medium) == "medium"
    assert engine.band(engine.medium - 1e-6) == "low"


def test_explanation_sums_to_logit_difference():
    engine = get_engine()
    raw = {f: 0 for f in engine.raw_features}
    raw.update({"Course": 12, "Application mode": 1, "Previous qualification": 1, "Mother's qualification": 1,
                "Father's qualification": 1, "Mother's occupation": 10, "Father's occupation": 10,
                "Curricular units 1st sem (enrolled)": 6, "Curricular units 1st sem (approved)": 2,
                "Curricular units 1st sem (grade)": 11, "Age at enrollment": 19, "Application order": 1})
    row = add_engineered_features(raw)
    x = engine.vectorize(row)
    factors, base = engine.explain(x)
    logit = float(x @ engine.coef[0] + engine.intercept[0])
    assert base + sum(f["contribution"] for f in factors) == pytest.approx(logit, abs=1e-2)


def test_suggestions_never_use_sensitive_attributes():
    rules = Engine.load().params["rule_thresholds"]
    raw = {"Curricular units 1st sem (enrolled)": 6, "Curricular units 1st sem (approved)": 1,
           "Curricular units 1st sem (without evaluations)": 2, "Curricular units 1st sem (grade)": 10.5,
           "Debtor": 1, "Tuition fees up to date": 0}
    keys = {s["key"] for s in suggestions(raw, rules, "high")}
    assert keys == {"academic_support", "engagement_followup", "financial_referral"}
    import inspect
    from app.ml import suggestions as module
    source = inspect.getsource(module.suggestions)
    for sensitive in ("Gender", "Nacionality", "Marital", "special needs", "International"):
        assert sensitive not in source


def test_no_units_suggests_record_check():
    rules = Engine.load().params["rule_thresholds"]
    raw = {"Curricular units 1st sem (enrolled)": 0, "Curricular units 1st sem (approved)": 0,
           "Curricular units 1st sem (without evaluations)": 0, "Curricular units 1st sem (grade)": 0,
           "Debtor": 0, "Tuition fees up to date": 1}
    assert [s["key"] for s in suggestions(raw, rules, "high")] == ["verify_records"]
