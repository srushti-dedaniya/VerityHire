"""Master training runner for all 5 VerityHire ML models in AI-Models/.

Generates clearly-labeled SYNTHETIC starter datasets (for pipeline testing only)
and trains/evaluates every model, saving joblib artifacts and metadata JSON under
AI-Models/model_registry/.

Usage (from repo root on Windows PowerShell):
    Backend\\.venv\\Scripts\\python.exe AI-Models\\train_all.py
"""

import importlib.util
import json
from pathlib import Path
import sys

AI_ROOT = Path(__file__).resolve().parent


def _load_module(name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load module: {file_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    print("1/6 Generating clearly-labeled SYNTHETIC starter datasets...")
    gen = _load_module("vh_gen_synth", AI_ROOT / "datasets" / "synthetic" / "generate_synthetic_datasets.py")
    gen.generate_all()

    trainers = [
        ("2/6 Resume Compatibility Scorer", "vh_t_resume", AI_ROOT / "resume_scoring" / "training" / "train_resume_scorer.py"),
        ("3/6 Skill Context Classifier", "vh_t_skill", AI_ROOT / "skill_extraction" / "training" / "train_skill_classifier.py"),
        ("4/6 Semantic Resume-JD Matcher", "vh_t_sem", AI_ROOT / "semantic_matching" / "model" / "train_semantic_matcher.py"),
        ("5/6 Interview Content Rubric Scorer", "vh_t_iv", AI_ROOT / "interview_evaluation" / "evaluation" / "train_rubric_scorer.py"),
        ("6/6 Skill Proficiency Estimator", "vh_t_prof", AI_ROOT / "proficiency_estimation" / "inference" / "train_proficiency_estimator.py"),
    ]

    summary = []
    for label, mod_name, path in trainers:
        print(f"{label}...")
        mod = _load_module(mod_name, path)
        meta = mod.train()
        summary.append(meta)
        print(f"    -> Saved {meta['artifact_path']} | metrics={meta['metrics']}")

    registry_dir = AI_ROOT / "model_registry"
    registry_dir.mkdir(parents=True, exist_ok=True)
    summary_path = registry_dir / "training_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nDone! Trained 5/5 starter ML models. Summary: {summary_path}")
    print("DISCLAIMER: Trained on synthetic starter data for pipeline verification only.")


if __name__ == "__main__":
    main()
