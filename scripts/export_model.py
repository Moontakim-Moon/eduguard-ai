"""Export the trained EduGuard AI pipeline to a portable JSON file.

The web application does not load the scikit-learn pickle at runtime. Instead, this
script reads the final pipeline produced by the tuning notebook
(`final_model.joblib`) and writes every learned parameter to
`app/ml/model_params.json`:

* one-hot encoder categories and the categories grouped as "infrequent"
* standard-scaler means and scales
* logistic-regression coefficients and intercepts
* the mean of every transformed training column (the SHAP background)
* the risk thresholds from `risk_thresholds.json`
* data-driven thresholds for the rule-based support suggestions (training set only)

It also exports the validation cohort used by the 3D cohort map.

Usage (from the project root):

    python scripts/export_model.py

Requirements for this script only: numpy, pandas, scikit-learn, joblib.
The exported predictions are verified against the original pipeline before writing.
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "source_artifacts"
OUT_DIR = ROOT / "app" / "ml"

sys.path.insert(0, str(ROOT))


def load_pipeline():
    """Load the joblib pipeline. Newer scikit-learn versions renamed a private
    helper class used inside ColumnTransformer pickles; a small alias keeps the
    file loadable for parameter extraction only."""
    import sklearn.compose._column_transformer as ct

    if not hasattr(ct, "_RemainderColsList"):
        class _RemainderColsList(list):
            pass

        ct._RemainderColsList = _RemainderColsList
    warnings.filterwarnings("ignore")
    return joblib.load(ARTIFACTS / "final_model.joblib")


def to_py(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    return value


def main() -> None:
    pipe = load_pipeline()
    thresholds = json.loads((ARTIFACTS / "risk_thresholds.json").read_text())
    features = thresholds["features"]

    pre = pipe.named_steps["preprocess"]
    lr = pipe.named_steps["model"]

    blocks = {name: (transformer, cols) for name, transformer, cols in pre.transformers_}
    encoder, nominal_cols = blocks["nominal"]
    _, binary_cols = blocks["binary"]
    scaler, numeric_cols = blocks["numeric"]

    nominal = []
    for col, cats, infrequent in zip(nominal_cols, encoder.categories_, encoder.infrequent_categories_):
        infrequent = [] if infrequent is None else [int(v) for v in infrequent]
        frequent = [int(v) for v in cats if int(v) not in infrequent]
        nominal.append({
            "feature": col,
            "categories": [int(v) for v in cats],
            "frequent": frequent,
            "infrequent": infrequent,
        })

    numeric = [
        {"feature": col, "mean": float(m), "scale": float(s)}
        for col, m, s in zip(numeric_cols, scaler.mean_, scaler.scale_)
    ]

    feature_names_out = [name.split("__", 1)[1] for name in pre.get_feature_names_out()]

    train = pd.read_csv(ARTIFACTS / "train.csv", index_col="student_id")
    val = pd.read_csv(ARTIFACTS / "val.csv", index_col="student_id")

    background_mean = pre.transform(train[features]).mean(axis=0)

    # Data-driven thresholds for suggestion rules (training set only)
    enrolled = train["Curricular units 1st sem (enrolled)"]
    active = train[enrolled > 0]
    passed = train[train["Curricular units 1st sem (approved)"] > 0]
    rule_thresholds = {
        "approval_ratio_low": round(float(active["Curricular units 1st sem (approval ratio)"].quantile(0.25)), 4),
        "grade_low": round(float(passed["Curricular units 1st sem (grade)"].quantile(0.25)), 4),
        "without_eval_share_high": round(float(active["Curricular units 1st sem (without evaluations share)"].quantile(0.90)), 4),
        "source": "Quantiles of the training set: 25th percentile approval ratio (students with enrolled units), "
                  "25th percentile grade (students with approved units), 90th percentile share of units without evaluations.",
    }

    params = {
        "model_version": "lr-stage-b-v1",
        "model_name": thresholds["final_model"],
        "stage": thresholds["stage"],
        "tuned_settings": thresholds["tuned_settings"],
        "trained_with": {"sklearn": thresholds["sklearn_version"]},
        "classes": thresholds["class_names"],
        "features": features,
        "nominal": nominal,
        "binary": list(binary_cols),
        "numeric": numeric,
        "feature_names_out": feature_names_out,
        "coef": lr.coef_.tolist(),
        "intercept": lr.intercept_.tolist(),
        "background_mean": background_mean.tolist(),
        "thresholds": {
            "high": thresholds["high_threshold"],
            "medium": thresholds["medium_threshold"],
            "high_precision_target": thresholds["high_precision_target"],
            "medium_recall_target": thresholds["medium_recall_target"],
        },
        "rule_thresholds": rule_thresholds,
        "validation_metrics": {
            "macro_f1": 0.669,
            "dropout_recall": 0.685,
            "roc_auc_ovr": 0.854,
            "brier_dropout": 0.1198,
            "note": "Validation set (664 students) from the tuning notebook. The test set has not been used.",
        },
    }

    # ---- Verify the portable implementation against the original pipeline ----
    from app.ml.engine import Engine

    engine = Engine(params)
    for name, frame in [("train", train), ("validation", val)]:
        expected = pipe.predict_proba(frame[features])
        got = np.array([engine.predict_proba_row(row) for row in frame[features].to_dict("records")])
        diff = float(np.abs(expected - got).max())
        print(f"{name}: max probability difference = {diff:.2e}")
        if diff > 1e-9:
            raise SystemExit("Portable model does not match the original pipeline")

    (OUT_DIR / "model_params.json").write_text(json.dumps(params, indent=1))

    # ---- Validation cohort for the 3D map (no test data) ----
    probs = pipe.predict_proba(val[features])
    cohort = {
        "description": "Validation students (public UCI dataset copy). x = 1st-semester approval ratio, "
                       "y = 1st-semester average grade (0-20), z = predicted Dropout probability.",
        "points": [
            [
                round(float(r), 3), round(float(g), 2), round(float(p), 3), int(t),
            ]
            for r, g, p, t in zip(
                val["Curricular units 1st sem (approval ratio)"],
                val["Curricular units 1st sem (grade)"],
                probs[:, 0],
                val["Target"],
            )
        ],
    }
    (OUT_DIR / "cohort.json").write_text(json.dumps(cohort, separators=(",", ":")))

    # Sample CSV for the batch page (validation rows, raw inputs only, no outcomes)
    raw_inputs = [f for f in features if f not in (
        "Curricular units 1st sem (approval ratio)",
        "Curricular units 1st sem (without evaluations share)",
        "Curricular units 1st sem (no units recorded)",
    )]
    sample = val[raw_inputs].head(25).copy()
    sample.insert(0, "student_ref", [f"VAL-{i:03d}" for i in range(1, len(sample) + 1)])
    sample.to_csv(ROOT / "app" / "static" / "sample_students.csv", index=False)

    print("Wrote", OUT_DIR / "model_params.json")
    print("Wrote", OUT_DIR / "cohort.json")
    print("Rule thresholds:", rule_thresholds)


if __name__ == "__main__":
    main()
