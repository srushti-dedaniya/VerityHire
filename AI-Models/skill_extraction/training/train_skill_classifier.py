"""Train the VerityHire Skill Evidence Context Classifier (Model 2/5).

Classifies resume lines into:
- 'demonstrated' (backed by project/work action context)
- 'mentioned'    (listed without proof of usage)
- 'none'         (non-technical / irrelevant statement)
"""

import json
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

AI_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = AI_ROOT / "datasets" / "synthetic" / "skill_extraction" / "synthetic_skill_contexts.jsonl"
ARTIFACT_DIR = AI_ROOT / "model_registry" / "skill_extraction"


def train(data_path: Path = DATA_PATH) -> dict[str, object]:
    rows = [json.loads(line) for line in data_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    texts = [r["text"] for r in rows]
    labels = [r["label"] for r in rows]

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )
    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=3000)),
        ("clf", LogisticRegression(max_iter=1000, random_state=42)),
    ])
    pipe.fit(X_train, y_train)
    preds = pipe.predict(X_test)
    macro_f1 = float(f1_score(y_test, preds, average="macro"))
    report = classification_report(y_test, preds, output_dict=True)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACT_DIR / "skill_context_classifier.joblib"
    joblib.dump(pipe, model_path)

    meta = {
        "model_name": "skill_evidence_context_classifier",
        "algorithm": "TfidfVectorizer + LogisticRegression",
        "dataset": str(data_path),
        "dataset_type": "synthetic_starter",
        "samples": len(rows),
        "metrics": {"macro_f1": round(macro_f1, 4), "accuracy": round(float(report["accuracy"]), 4)},
        "artifact_path": str(model_path),
    }
    (ARTIFACT_DIR / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
