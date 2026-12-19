"""Train the VerityHire Resume Compatibility Scorer (Model 1/5).

Uses scikit-learn RandomForestRegressor over structured matching features and logs
real 5-fold cross-validation metrics (MAE, RMSE, R^2).
"""

import csv
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score, train_test_split

AI_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = AI_ROOT / "datasets" / "synthetic" / "resume_scoring" / "synthetic_resume_jd_pairs.csv"
ARTIFACT_DIR = AI_ROOT / "model_registry" / "resume_scoring"

FEATURES = [
    "mandatory_skill_ratio",
    "preferred_skill_ratio",
    "experience_ratio",
    "project_relevance",
    "education_match",
    "tfidf_cosine",
    "completeness_score",
]


def train(data_path: Path = DATA_PATH) -> dict[str, object]:
    with data_path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    X = np.array([[float(r[c]) for c in FEATURES] for r in rows], dtype=np.float64)
    y = np.array([float(r["compatibility_score"]) for r in rows], dtype=np.float64)

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = RandomForestRegressor(n_estimators=120, max_depth=10, random_state=42, n_jobs=1)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    mae = float(mean_absolute_error(y_test, preds))
    rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
    r2 = float(r2_score(y_test, preds))
    cv_r2 = float(cross_val_score(model, X, y, cv=KFold(n_splits=5, shuffle=True, random_state=42), scoring="r2").mean())

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACT_DIR / "resume_scorer.joblib"
    joblib.dump({"model": model, "features": FEATURES}, model_path)

    meta = {
        "model_name": "resume_compatibility_scorer_rf",
        "algorithm": "RandomForestRegressor",
        "dataset": str(data_path),
        "dataset_type": "synthetic_starter",
        "samples": len(rows),
        "metrics": {"mae": round(mae, 3), "rmse": round(rmse, 3), "r2": round(r2, 4), "cv5_r2": round(cv_r2, 4)},
        "artifact_path": str(model_path),
    }
    (ARTIFACT_DIR / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
