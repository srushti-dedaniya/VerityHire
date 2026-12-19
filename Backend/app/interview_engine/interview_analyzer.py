"""Content-only interview transcription & rubric evaluation engine.

FAIRNESS & ETHICS:
- Evaluates ONLY job-related transcript content against HR-defined rubric concepts.
- NEVER evaluates facial expressions, accent, appearance, emotion, or voice tone.
- If transcript evidence is insufficient, returns 'Insufficient evidence to evaluate.'
"""

from typing import Any

from app.core.config import get_settings
from app.matching_engine.embeddings import TfIdfSemanticProvider

INSUFFICIENT_EVIDENCE_MSG = "Insufficient evidence to evaluate."


def check_transcription_provider() -> dict[str, Any]:
    """Report live availability of the configured transcription provider."""
    provider = get_settings().transcription_provider
    if provider == "none":
        return {
            "configured": False,
            "provider": "none",
            "message": (
                "No automatic speech-to-text provider is configured (TRANSCRIPTION_PROVIDER=none). "
                "HR can paste or upload a reviewed transcript directly to run AI rubric evaluation."
            ),
        }
    return {"configured": True, "provider": provider, "message": f"Configured provider: {provider}"}


def evaluate_transcript_against_question(
    *,
    question_text: str,
    rubric: dict[str, Any],
    transcript_text: str,
) -> dict[str, Any]:
    """Score answer content against expected rubric concepts citing exact transcript excerpts."""
    cleaned = (transcript_text or "").strip()
    if len(cleaned.split()) < 10:
        return {
            "technical_score": None,
            "communication_content_score": None,
            "explanation": INSUFFICIENT_EVIDENCE_MSG,
            "evidence_excerpt": None,
            "missing_concepts": list(rubric.get("expected_concepts", [])),
            "evaluator_type": "rubric_content_v1",
        }

    expected_concepts: list[str] = [
        str(c).strip() for c in rubric.get("expected_concepts", []) if str(c).strip()
    ]
    low_transcript = cleaned.lower()

    matched_concepts = [c for c in expected_concepts if c.lower() in low_transcript]
    missing_concepts = [c for c in expected_concepts if c.lower() not in low_transcript]

    # Locate the most relevant verbatim excerpt from the transcript
    sentences = [s.strip() for s in cleaned.replace("\n", ". ").split(".") if len(s.strip()) >= 12]
    sim = TfIdfSemanticProvider()
    best_excerpt = None
    best_sim = -1.0
    for sent in sentences:
        sc = sim.similarity(question_text + " " + " ".join(expected_concepts), sent)
        if sc > best_sim:
            best_sim = sc
            best_excerpt = sent[:300]

    if expected_concepts:
        concept_ratio = len(matched_concepts) / len(expected_concepts)
        tech_score = round((0.75 * concept_ratio + 0.25 * max(0.0, best_sim)) * 100.0, 1)
    else:
        tech_score = round(min(100.0, max(25.0, sim.similarity(question_text, cleaned) * 140.0)), 1)

    # Communication-content score reflects answer structure & completeness ONLY (no voice/accent!)
    word_count = len(cleaned.split())
    has_example_marker = any(tok in low_transcript for tok in ("for example", "such as", "e.g.", "when i built", "in my project"))
    comm_score = min(100.0, round(
        (55.0 if word_count >= 25 else 35.0)
        + (25.0 if has_example_marker else 10.0)
        + (20.0 * (len(matched_concepts) / max(1, len(expected_concepts))) if expected_concepts else 10.0),
        1,
    ))

    explanation = (
        f"Content matched {len(matched_concepts)}/{len(expected_concepts)} rubric concept(s)"
        if expected_concepts
        else "Evaluated semantic relevance of the transcript excerpt to the interview question."
    )
    if missing_concepts:
        explanation += f"; missing concept(s): {', '.join(missing_concepts[:5])}."
    else:
        explanation += "."

    return {
        "technical_score": tech_score,
        "communication_content_score": comm_score,
        "explanation": explanation,
        "evidence_excerpt": best_excerpt,
        "missing_concepts": missing_concepts,
        "evaluator_type": "rubric_content_v1",
    }
