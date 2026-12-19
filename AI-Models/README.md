# VerityHire — AI Models & Training Pipelines

> **Honesty Disclaimer:** During Phases A–G, the live backend API ran deterministic hybrid NLP + rule-based engines + TF-IDF bigram cosine similarity (**0 custom neural/ML models were trained on real human-labeled data**). This folder now contains **5 complete, runnable scikit-learn training pipelines** and a **clearly labeled synthetic starter dataset generator** so every model can be trained, evaluated, serialized, and replaced with real consented datasets when available.

---

## Trainable Models in `AI-Models/`

| # | Model | Script | Algorithm | Registry Output |
| --- | --- | --- | --- | --- |
| 1 | **Resume Compatibility Scorer** | `resume_scoring/training/train_resume_scorer.py` | `RandomForestRegressor` | `model_registry/resume_scoring/resume_scorer.joblib` |
| 2 | **Skill Evidence Context Classifier** | `skill_extraction/training/train_skill_classifier.py` | `TfidfVectorizer + LogisticRegression` | `model_registry/skill_extraction/skill_context_classifier.joblib` |
| 3 | **Semantic Resume–JD Matcher** | `semantic_matching/model/train_semantic_matcher.py` | `TfidfVectorizer(1,2) + TruncatedSVD` | `model_registry/semantic_matching/semantic_matcher_lsa.joblib` |
| 4 | **Interview Content Rubric Scorer** *(content-only)* | `interview_evaluation/evaluation/train_rubric_scorer.py` | `RidgeRegression` | `model_registry/interview_evaluation/interview_rubric_ridge.joblib` |
| 5 | **Skill Proficiency Estimator** | `proficiency_estimation/inference/train_proficiency_estimator.py` | `GradientBoostingClassifier` | `model_registry/proficiency_estimation/proficiency_estimator_gb.joblib` |

---

## How to Train All 5 Models (Windows PowerShell)

```powershell
Backend\.venv\Scripts\python.exe AI-Models\train_all.py
```

This generates synthetic starter datasets under `AI-Models/datasets/synthetic/`, trains all 5 models, prints real cross-validation/test metrics, and writes `AI-Models/model_registry/training_summary.json`.

## Important Rules
- **Do NOT deploy models trained on synthetic starter data** for real hiring decisions.
- Replace files under `AI-Models/datasets/` with consented, de-identified, human-labeled datasets before production use.
- **Fairness constraint:** Model 4 (`interview_content_rubric_scorer`) uses strictly text/content features — never audio tone, facial analysis, emotion, personality, or demographic attributes.
