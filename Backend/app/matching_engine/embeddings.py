"""Pluggable CPU-friendly semantic similarity providers.

Default baseline: scikit-learn TF-IDF (word + bigram, sublinear TF) cosine similarity.
Optional upgrade: sentence-transformers/all-MiniLM-L6-v2 when installed locally
and configured with EMBEDDING_PROVIDER=sentence-transformers.
"""

import logging
from typing import Protocol

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class SimilarityProvider(Protocol):
    model_id: str

    def similarity(self, text_a: str, text_b: str) -> float:
        ...


class TfIdfSemanticProvider:
    """Fast, deterministic CPU baseline using sublinear TF-IDF cosine similarity."""

    model_id = "tfidf-bigram-cosine-v1"

    def similarity(self, text_a: str, text_b: str) -> float:
        a = (text_a or "").strip()
        b = (text_b or "").strip()
        if not a or not b:
            return 0.0
        try:
            vectorizer = TfidfVectorizer(
                lowercase=True,
                stop_words="english",
                ngram_range=(1, 2),
                sublinear_tf=True,
                max_features=4000,
            )
            matrix = vectorizer.fit_transform([a, b])
            score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
            return round(max(0.0, min(1.0, score)), 4)
        except ValueError:
            return 0.0


class SentenceTransformerProvider:
    """Optional lazy loader for local sentence-transformers embeddings."""

    def __init__(self, model_name: str) -> None:
        self.model_id = model_name
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

            self._model = SentenceTransformer(self.model_id, device="cpu")
        return self._model

    def similarity(self, text_a: str, text_b: str) -> float:
        a = (text_a or "").strip()
        b = (text_b or "").strip()
        if not a or not b:
            return 0.0
        model = self._load()
        vecs = model.encode([a, b], normalize_embeddings=True)
        score = float((vecs[0] @ vecs[1]))
        return round(max(0.0, min(1.0, (score + 1.0) / 2.0 if score < 0 else score)), 4)


def get_similarity_provider() -> SimilarityProvider:
    """Return configured similarity provider, gracefully falling back to TF-IDF baseline."""
    settings = get_settings()
    if settings.embedding_provider == "sentence-transformers":
        try:
            import sentence_transformers  # noqa: F401  # type: ignore[import-not-found]

            return SentenceTransformerProvider(settings.embedding_model_name)
        except ImportError:
            logger.warning(
                "sentence-transformers is not installed; falling back to TF-IDF cosine baseline."
            )
    return TfIdfSemanticProvider()
