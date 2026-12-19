"""Train the VerityHire Evidence-Based Skill Proficiency Estimator (Model 5/5).

Maps multi-source evidence indicators to:
not_enough_evidence | beginner | intermediate | advanced | strongly_demonstrated
"""

import csv
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

AI_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = AI_ROOT / "datasets" / "synthetic" / "proficiency_estimation" / "synthetic_evidence_profiles.csv"
ARTIFACT_DIR = AI_ROOT / "model_registry" / "proficiency_estimation"

FEATURES = [
    "resume_supported",
    "project_count",
    "github_verified_repos",
    "has_readme",
    "has_live_url",
    "has_certificate",
]


def train(data_path: Path = DATA_PATH) -> dict[str, object]:
    with data_path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    X = np.array([[float(r[c]) for c in FEATURES] for r in rows], dtype=np.float64)
    y = [r["proficiency_label"] for r in rows]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    model = GradientBoostingClassifier(n_estimators=80, max_depth=3, random_state=42)
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    acc = float(accuracy_score(y_test, preds))
    macro_f1 = float(f1_score(y_test, preds, average="macro"))

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACT_DIR / "proficiency_estimator_gb.joblib"
    joblib.dump({"model": model, "features": FEATURES}, model_path)

    meta = {
        "model_name": "skill_proficiency_estimator_gb",
        "algorithm": "GradientBoostingClassifier",
        "dataset": str(data_path),
        "dataset_type": "synthetic_starter",
        "samples": len(rows),
        "metrics": {"accuracy": round(acc, 4), "macro_f1": round(macro_f1, 4)},
        "artifact_path": str(model_path),
    }
    (ARTIFACT_DIR / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
