"""Isolated code run, submit, and submission retrieval APIs (Judge0 adapter)."""

from pathlib import Path
from typing import Any
import uuid
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.coding_engine.code_executor import (
    ExecutionProviderUnavailable,
    execute_code_sandboxed,
    is_execution_provider_configured,
)
from app.coding_engine.coding_scorer import generate_qualitative_code_feedback
from app.core.config import get_settings
from app.core.dependencies import get_current_user, require_student
from app.core.encryption import decrypt_secret
from app.database.connections.postgres import get_db_session
from app.models.assessment import AssessmentAssignment, AssessmentQuestion, AssessmentSession
from app.models.coding_submission import CodeSubmission, TestCaseResult
from app.models.user import User

router = APIRouter(prefix="/code", tags=["Code Execution"])


class CodeRunRequest(BaseModel):
    language: str = Field(min_length=1, max_length=30)
    source_code: str = Field(min_length=1, max_length=50000)
    stdin: str = Field(default="", max_length=10000)


class CodeSubmitRequest(BaseModel):
    session_id: UUID
    question_id: UUID
    language: str = Field(min_length=1, max_length=30)
    source_code: str = Field(min_length=1, max_length=50000)


def _save_code_privately(source_code: str, language: str) -> str:
    base_dir = Path(__file__).resolve().parents[4] / get_settings().storage_root_dir / "submissions"
    base_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{language.lower()[:8]}.txt"
    (base_dir / name).write_text(source_code, encoding="utf-8")
    return f"submissions/{name}"


@router.get("/provider-status", summary="Check whether an isolated execution provider is configured")
def provider_status(_user: User = Depends(get_current_user)) -> dict[str, Any]:
    configured = is_execution_provider_configured()
    return {
        "configured": configured,
        "provider": "judge0" if configured else "unconfigured",
        "languages": ["python", "javascript", "java", "cpp"],
    }


@router.post("/run", summary="Execute code safely against custom stdin via isolated provider")
def run_code(
    payload: CodeRunRequest,
    _current_user: User = Depends(require_student),
) -> dict[str, Any]:
    try:
        return execute_code_sandboxed(
            language=payload.language,
            source_code=payload.source_code,
            stdin=payload.stdin,
        )
    except ExecutionProviderUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/submit", status_code=status.HTTP_201_CREATED, summary="Submit solution for public + hidden evaluation")
def submit_code(
    payload: CodeSubmitRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    sess = db.get(AssessmentSession, payload.session_id)
    if sess is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    assign = db.get(AssessmentAssignment, sess.assignment_id)
    if assign is None or assign.student_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this session.")
    question = db.get(AssessmentQuestion, payload.question_id)
    if question is None or question.assessment_id != assign.assessment_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found in assessment.")

    storage_ref = _save_code_privately(payload.source_code, payload.language)
    qualitative = generate_qualitative_code_feedback(payload.source_code, payload.language)

    submission = CodeSubmission(
        session_id=sess.id,
        question_id=question.id,
        programming_language=payload.language.lower(),
        source_code_reference=storage_ref,
        execution_status="pending",
        qualitative_feedback=qualitative,
    )
    db.add(submission)
    db.flush()

    test_cases = question.test_cases
    passed = 0
    total = len(test_cases)
    results_out: list[dict[str, Any]] = []

    if not is_execution_provider_configured():
        submission.execution_status = "execution_provider_unconfigured"
        submission.total_count = total
        db.commit()
        db.refresh(submission)
        return {
            "id": str(submission.id),
            "execution_status": submission.execution_status,
            "passed_count": 0,
            "total_count": total,
            "marks_obtained": 0.0,
            "qualitative_feedback": qualitative,
            "test_results": [],
            "message": "Submission saved. Configure JUDGE0_API_URL for isolated test case execution.",
        }

    for tc in test_cases:
        tc_input = decrypt_secret(tc.encrypted_input)
        expected = decrypt_secret(tc.encrypted_expected_output).strip()
        exec_res = execute_code_sandboxed(
            language=payload.language,
            source_code=payload.source_code,
            stdin=tc_input,
        )
        stdout = str(exec_res.get("stdout", "")).strip()
        status_desc = exec_res.get("status", "Error")
        if status_desc == "Accepted" and stdout == expected:
            res_status = "Accepted"
            passed += 1
        elif status_desc == "Accepted":
            res_status = "Wrong Answer"
        else:
            res_status = status_desc

        db.add(
            TestCaseResult(
                submission_id=submission.id,
                test_case_id=tc.id,
                result_status=res_status,
                execution_time_ms=exec_res.get("execution_time_ms"),
                memory_usage_kb=exec_res.get("memory_usage_kb"),
                error_message=None if tc.is_hidden else (exec_res.get("stderr") or exec_res.get("compile_output") or None),
            )
        )
        # NEVER send hidden test case input/expected output to student!
        results_out.append({
            "is_hidden": tc.is_hidden,
            "result_status": res_status,
            "execution_time_ms": exec_res.get("execution_time_ms"),
            "memory_usage_kb": exec_res.get("memory_usage_kb"),
        })

    submission.passed_count = passed
    submission.total_count = total
    submission.marks_obtained = round((passed / total) * question.marks, 2) if total > 0 else 0.0
    submission.execution_status = "accepted" if total > 0 and passed == total else "evaluated"
    db.commit()
    db.refresh(submission)

    return {
        "id": str(submission.id),
        "execution_status": submission.execution_status,
        "passed_count": passed,
        "total_count": total,
        "marks_obtained": submission.marks_obtained,
        "qualitative_feedback": qualitative,
        "test_results": results_out,
    }


@router.get("/submissions/{submission_id}", summary="Get submission status (owner or owning recruiter)")
def get_submission(
    submission_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    sub = db.get(CodeSubmission, submission_id)
    if sub is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found.")
    sess = db.get(AssessmentSession, sub.session_id)
    assign = db.get(AssessmentAssignment, sess.assignment_id) if sess else None
    if assign is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found.")
    if current_user.role.value == "STUDENT" and assign.student_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    if current_user.role.value == "HR" and assign.assessment.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    return {
        "id": str(sub.id),
        "session_id": str(sub.session_id),
        "question_id": str(sub.question_id),
        "programming_language": sub.programming_language,
        "execution_status": sub.execution_status,
        "passed_count": sub.passed_count,
        "total_count": sub.total_count,
        "marks_obtained": sub.marks_obtained,
        "qualitative_feedback": sub.qualitative_feedback,
        "submitted_at": sub.submitted_at.isoformat(),
    }
