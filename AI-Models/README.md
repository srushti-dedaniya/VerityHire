# VerityHire — AI-Models Workspace (Phase B Expanded)

All model code, offline evaluation scripts, training pipelines, and datasets stay strictly isolated from `Backend/app/` runtime code.

> **Evaluation & Honesty Policy:**
> - Phase B ships a deterministic, explainable **baseline** (`verityhire-hybrid-v1+tfidf-bigram-cosine-v1`) using curated skill normalization and `scikit-learn` TF-IDF cosine similarity.
> - We do **not** claim a pretrained neural model was trained specifically for VerityHire.
> - Never advertise precision/recall/F1 or ranking accuracy without running benchmarks on a properly labeled, legally obtained dataset.

## Structure

- `resume_scoring/` — `training/`, `inference/`, `evaluation/`
- `skill_extraction/` — `training/`, `inference/`, `evaluation/`
- `semantic_matching/` — `embeddings/`, `training/`, `evaluation/`
- `resume_quality/` — `analysis/`, `evaluation/`
- `datasets/` — `resumes/`, `job_descriptions/`, `skill_taxonomy/`, `synthetic/` (private datasets gitignored)
- `notebooks/`, `experiments/`, `model_registry/`

## Optional Neural Embeddings Upgrade

To test `sentence-transformers/all-MiniLM-L6-v2` locally later (CPU-compatible, requires ~250MB+ PyTorch download):

```powershell
cd Backend
.\.venv\Scripts\Activate.ps1
pip install sentence-transformers
# Then set EMBEDDING_PROVIDER=sentence-transformers in Backend/.env
```
