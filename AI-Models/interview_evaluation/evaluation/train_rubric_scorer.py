"""Train the VerityHire Content-Only Interview Rubric Scorer (Model 4/5).

FAIRNESS GUARD:
- Uses ONLY answer text concept coverage and length features.
- Strictly excludes audio tone, facial analysis, emotion, personality, or demographic traits.
"""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

AI_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = AI_ROOT / "datasets" / "synthetic" / "interview_evaluation" / "synthetic_content_rubric.jsonl"
ARTIFACT_DIR = AI_ROOT / "model_registry" / "interview_evaluation"


def train(data_path: Path = DATA_PATH) -> dict[str, object]:
    rows = [json.loads(line) for line in data_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    X = np.array([[float(r["concept_coverage_ratio"]), float(r["word_count"])] for r in rows], dtype=np.float64)
    y = np.array([float(r["content_score_10"]) for r in rows], dtype=np.float64)

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = Ridge(alpha=1.0)
    model.fit(X_train, y_train)
    preds = np.clip(model.predict(X_test), 0.0, 10.0)

    mae = float(mean_absolute_error(y_test, preds))
    r2 = float(r2_score(y_test, preds))

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACT_DIR / "interview_rubric_ridge.joblib"
    joblib.dump({"model": model, "features": ["concept_coverage_ratio", "word_count"]}, model_path)

    meta = {
        "model_name": "interview_content_rubric_scorer",
        "algorithm": "RidgeRegression (content-only)",
        "dataset": str(data_path),
        "dataset_type": "synthetic_starter",
        "samples": len(rows),
        "metrics": {"mae_out_of_10": round(mae, 3), "r2": round(r2, 4)},
        "artifact_path": str(model_path),
    }
    (ARTIFACT_DIR / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
