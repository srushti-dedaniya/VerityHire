"""Train the VerityHire Semantic Resume-JD Matcher (Model 3/5).

Fits a CPU-friendly TF-IDF (word + bigram) + TruncatedSVD (LSA) embedding space and
evaluates similarity prediction against labeled pairs using MAE & Pearson correlation.
(Optional upgrade path: sentence-transformers/all-MiniLM-L6-v2 when installed.)
"""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import mean_absolute_error
from sklearn.metrics.pairwise import cosine_similarity

AI_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = AI_ROOT / "datasets" / "synthetic" / "semantic_matching" / "synthetic_jd_resume_similarity.jsonl"
ARTIFACT_DIR = AI_ROOT / "model_registry" / "semantic_matching"


def train(data_path: Path = DATA_PATH) -> dict[str, object]:
    rows = [json.loads(line) for line in data_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    corpus = [r["resume_text"] for r in rows] + [r["jd_text"] for r in rows]

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)
    tfidf_matrix = vectorizer.fit_transform(corpus)
    n_components = min(32, max(2, tfidf_matrix.shape[1] - 1))
    svd = TruncatedSVD(n_components=n_components, random_state=42)
    embeddings = svd.fit_transform(tfidf_matrix)

    half = len(rows)
    res_emb, jd_emb = embeddings[:half], embeddings[half:]
    preds = np.array([float(cosine_similarity([res_emb[i]], [jd_emb[i]])[0][0]) for i in range(half)])
    preds = np.clip(preds, 0.0, 1.0)
    targets = np.array([float(r["similarity_label"]) for r in rows])

    mae = float(mean_absolute_error(targets, preds))
    corr = float(np.corrcoef(targets, preds)[0, 1])

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACT_DIR / "semantic_matcher_lsa.joblib"
    joblib.dump({"vectorizer": vectorizer, "svd": svd}, model_path)

    meta = {
        "model_name": "semantic_resume_jd_matcher_lsa",
        "algorithm": f"TfidfVectorizer(1,2) + TruncatedSVD({n_components})",
        "dataset": str(data_path),
        "dataset_type": "synthetic_starter",
        "samples": len(rows),
        "metrics": {"mae": round(mae, 4), "pearson_r": round(corr, 4)},
        "artifact_path": str(model_path),
    }
    (ARTIFACT_DIR / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
