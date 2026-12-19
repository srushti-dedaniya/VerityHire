"""Generate clearly labeled SYNTHETIC starter datasets for testing VerityHire ML pipelines.

IMPORTANT DISCLAIMER:
- These datasets are programmatically generated ONLY so the training, evaluation,
  and serialization code in AI-Models/ can be verified end-to-end.
- Replace these files with real, consented, human-labeled datasets before using any
  trained artifact for real-world hiring decisions.
"""

import csv
import json
from pathlib import Path
import random

BASE_DIR = Path(__file__).resolve().parent
SEED = 42


def _ensure_dirs() -> None:
    for sub in ("resume_scoring", "skill_extraction", "semantic_matching", "interview_evaluation", "proficiency_estimation"):
        (BASE_DIR / sub).mkdir(parents=True, exist_ok=True)


def generate_resume_scoring(n: int = 400) -> Path:
    rng = random.Random(SEED)
    out = BASE_DIR / "resume_scoring" / "synthetic_resume_jd_pairs.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "mandatory_skill_ratio",
            "preferred_skill_ratio",
            "experience_ratio",
            "project_relevance",
            "education_match",
            "tfidf_cosine",
            "completeness_score",
            "compatibility_score",
        ])
        for _ in range(n):
            m = rng.uniform(0.0, 1.0)
            p = rng.uniform(0.0, 1.0)
            e = rng.uniform(0.0, 1.0)
            pr = rng.uniform(0.0, 1.0)
            ed = rng.choice([0.0, 0.5, 1.0])
            tf = min(1.0, max(0.0, 0.5 * m + 0.3 * pr + rng.gauss(0.0, 0.12)))
            comp = rng.uniform(0.3, 1.0)
            # Ground-truth synthetic formula aligned with VerityHire Phase B weights + slight noise
            target = (0.35 * m + 0.05 * p + 0.18 * e + 0.17 * pr + 0.10 * ed + 0.10 * tf + 0.05 * comp) * 100
            target = min(100.0, max(0.0, target + rng.gauss(0.0, 2.5)))
            w.writerow([round(x, 4) for x in (m, p, e, pr, ed, tf, comp, target)])
    return out


def generate_skill_extraction(n: int = 360) -> Path:
    rng = random.Random(SEED)
    skills = ["React", "Python", "FastAPI", "PostgreSQL", "Docker", "Tailwind CSS", "JavaScript", "SQL", "Git"]
    demonstrated_templates = [
        "Built a full-stack dashboard using {s} and deployed it for 200+ test users.",
        "Implemented REST APIs and automated tests in {s}, reducing response latency.",
        "Developed reusable responsive components using {s} in a team capstone project.",
        "Designed normalized schemas and optimized indexing queries with {s}.",
    ]
    mentioned_templates = [
        "Skills: {s}, HTML, CSS, teamwork, communication.",
        "Familiar with {s} basics and interested in learning more.",
        "Listed {s} under coursework topics studied last semester.",
        "Exposure to {s} through introductory tutorials.",
    ]
    negative_templates = [
        "Organized annual college cultural festival and coordinated student volunteers.",
        "Strong communication, leadership, and time management across group assignments.",
        "Completed high school diploma with distinction in mathematics and physics.",
        "Interested in reading, photography, and community service initiatives.",
    ]
    out = BASE_DIR / "skill_extraction" / "synthetic_skill_contexts.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for i in range(n):
            label = ["demonstrated", "mentioned", "none"][i % 3]
            s = rng.choice(skills)
            if label == "demonstrated":
                text = rng.choice(demonstrated_templates).format(s=s)
            elif label == "mentioned":
                text = rng.choice(mentioned_templates).format(s=s)
            else:
                text = rng.choice(negative_templates)
            f.write(json.dumps({"text": text, "skill": s if label != "none" else "", "label": label}) + "\n")
    return out


def generate_semantic_matching(n: int = 300) -> Path:
    rng = random.Random(SEED)
    tracks = {
        "frontend": "React TypeScript Tailwind CSS responsive UI components hooks REST API frontend browser",
        "backend": "Python FastAPI PostgreSQL SQLAlchemy REST API authentication migrations backend microservices",
        "data": "SQL Python Pandas NumPy dashboard analytics visualization Power BI reporting data pipeline",
        "devops": "Docker Linux CI/CD GitHub Actions cloud deployment monitoring containers automation",
    }
    keys = list(tracks.keys())
    out = BASE_DIR / "semantic_matching" / "synthetic_jd_resume_similarity.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for _ in range(n):
            t1 = rng.choice(keys)
            same = rng.random() < 0.55
            t2 = t1 if same else rng.choice([k for k in keys if k != t1])
            w1 = rng.sample(tracks[t1].split(), k=rng.randint(5, 8))
            w2 = rng.sample(tracks[t2].split(), k=rng.randint(5, 8))
            sim = round(rng.uniform(0.70, 0.96) if same else rng.uniform(0.05, 0.35), 4)
            f.write(json.dumps({
                "resume_text": "Experience building projects with " + " ".join(w1),
                "jd_text": "Looking for skills in " + " ".join(w2),
                "similarity_label": sim,
            }) + "\n")
    return out


def generate_interview_evaluation(n: int = 240) -> Path:
    rng = random.Random(SEED)
    concepts = [
        ("Explain difference between stack and queue", ["LIFO", "FIFO", "push", "pop", "enqueue", "dequeue"]),
        ("Explain REST API idempotency", ["GET", "PUT", "DELETE", "POST", "repeated", "state"]),
        ("Explain SQL indexing", ["B-tree", "lookup", "query", "write", "overhead", "performance"]),
        ("Explain React state and props", ["immutable", "parent", "component", "re-render", "hook", "useState"]),
    ]
    out = BASE_DIR / "interview_evaluation" / "synthetic_content_rubric.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for _ in range(n):
            q, expected = rng.choice(concepts)
            k = rng.randint(0, len(expected))
            covered = rng.sample(expected, k=k)
            ratio = k / len(expected)
            answer = (
                "In my understanding, " + " and ".join(covered) + " play a key role when answering this question."
                if covered
                else "I am not completely sure about the technical details for this question."
            )
            score = round(min(10.0, max(0.0, ratio * 9.2 + rng.gauss(0.4, 0.4))), 2)
            f.write(json.dumps({
                "question": q,
                "expected_concepts": expected,
                "answer_text": answer,
                "concept_coverage_ratio": round(ratio, 4),
                "word_count": len(answer.split()),
                "content_score_10": score,
            }) + "\n")
    return out


def generate_proficiency_estimation(n: int = 350) -> Path:
    rng = random.Random(SEED)
    out = BASE_DIR / "proficiency_estimation" / "synthetic_evidence_profiles.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "resume_supported",
            "project_count",
            "github_verified_repos",
            "has_readme",
            "has_live_url",
            "has_certificate",
            "proficiency_label",
        ])
        for _ in range(n):
            rs = rng.choice([0, 1])
            pc = rng.randint(0, 4)
            gh = rng.randint(0, 3)
            rm = rng.choice([0, 1]) if gh > 0 else 0
            url = rng.choice([0, 1]) if pc > 0 else 0
            cert = rng.choice([0, 1])
            points = rs * 2 + min(pc, 3) + min(gh, 2) * 1.5 + rm + url + cert * 0.5
            if points < 1.5:
                label = "not_enough_evidence"
            elif points < 3.5:
                label = "beginner"
            elif points < 5.5:
                label = "intermediate"
            elif points < 7.5:
                label = "advanced"
            else:
                label = "strongly_demonstrated"
            w.writerow([rs, pc, gh, rm, url, cert, label])
    return out


def generate_all() -> dict[str, str]:
    _ensure_dirs()
    return {
        "resume_scoring": str(generate_resume_scoring()),
        "skill_extraction": str(generate_skill_extraction()),
        "semantic_matching": str(generate_semantic_matching()),
        "interview_evaluation": str(generate_interview_evaluation()),
        "proficiency_estimation": str(generate_proficiency_estimation()),
    }


if __name__ == "__main__":
    paths = generate_all()
    print("Generated clearly-labeled SYNTHETIC starter datasets:")
    for name, path in paths.items():
        print(f"  - {name}: {path}")
