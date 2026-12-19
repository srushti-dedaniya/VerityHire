"""HR & Student coding assessment management, question generation, assignment, and integrity APIs."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.coding_engine.question_generator import recommend_questions
from app.core.dependencies import require_hr, require_student
from app.core.encryption import encrypt_secret
from app.database.connections.postgres import get_db_session
from app.models.assessment import (
    Assessment,
    AssessmentAssignment,
    AssessmentQuestion,
    AssessmentSession,
    AssessmentTestCase,
)
from app.models.coding_submission import AssessmentIntegrityEvent, CodeSubmission
from app.models.user import User

router = APIRouter(tags=["Assessments"])


class TestCaseInput(BaseModel):
    input: str = Field(max_length=20000)
    expected_output: str = Field(max_length=20000)
    is_hidden: bool = True


class CreateAssessmentRequest(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    description: str | None = None
    job_role: str | None = None
    difficulty: str = "medium"
    duration_minutes: int = Field(default=60, ge=5, le=300)
    allowed_languages: list[str] = Field(default_factory=lambda: ["python", "javascript", "java", "cpp"])
    categories: list[str] = Field(default_factory=list)
    max_marks: float = 100.0
    passing_marks: float = 50.0
    negative_marking: float = 0.0
    require_camera_consent: bool = False
    expires_at: datetime | None = None


class AddQuestionRequest(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    description: str = Field(min_length=5)
    category: str = "Problem Solving"
    question_type: str = "coding"
    input_format: str | None = None
    output_format: str | None = None
    constraints: str | None = None
    sample_input: str | None = None
    sample_output: str | None = None
    explanation: str | None = None
    difficulty: str = "medium"
    marks: float = 25.0
    expected_time_complexity: str | None = None
    expected_space_complexity: str | None = None
    test_cases: list[TestCaseInput] = Field(default_factory=list)
    is_ai_suggested: bool = False
    hr_reviewed: bool = True


class GenerateQuestionsRequest(BaseModel):
    required_skills: list[str] = Field(default_factory=list)
    difficulty: str = "medium"
    count: int = Field(default=3, ge=1, le=5)


class AssignAssessmentRequest(BaseModel):
    student_ids: list[str] | None = None
    student_emails: list[str] | None = None
    deadline: datetime | None = None


class StartAssessmentRequest(BaseModel):
    monitoring_consent: bool = True
    camera_consent: bool = False
    microphone_consent: bool = False


class LogIntegrityEventRequest(BaseModel):
    event_type: str = Field(min_length=2, max_length=80)
    event_metadata: dict[str, Any] = Field(default_factory=dict)


def _serialize_question_public(q: AssessmentQuestion) -> dict[str, Any]:
    """Serialize question for STUDENTS — NEVER includes hidden test cases."""
    return {
        "id": str(q.id),
        "title": q.title,
        "category": q.category,
        "question_type": q.question_type,
        "description": q.description,
        "input_format": q.input_format,
        "output_format": q.output_format,
        "constraints": q.constraints,
        "sample_input": q.sample_input,
        "sample_output": q.sample_output,
        "explanation": q.explanation,
        "difficulty": q.difficulty,
        "marks": q.marks,
        "test_case_count": len(q.test_cases),
    }


def _serialize_assessment(a: Assessment, include_questions: bool = False) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": str(a.id),
        "title": a.title,
        "description": a.description,
        "job_role": a.job_role,
        "difficulty": a.difficulty,
        "duration_minutes": a.duration_minutes,
        "allowed_languages": a.allowed_languages,
        "categories": a.categories,
        "max_marks": a.max_marks,
        "passing_marks": a.passing_marks,
        "negative_marking": a.negative_marking,
        "require_camera_consent": a.require_camera_consent,
        "status": a.status,
        "question_count": len(a.questions),
        "published_at": a.published_at.isoformat() if a.published_at else None,
        "expires_at": a.expires_at.isoformat() if a.expires_at else None,
        "created_at": a.created_at.isoformat(),
    }
    if include_questions:
        data["questions"] = [
            {
                **_serialize_question_public(q),
                "is_ai_suggested": q.is_ai_suggested,
                "hr_reviewed": q.hr_reviewed,
                "hidden_test_count": sum(1 for tc in q.test_cases if tc.is_hidden),
                "public_test_count": sum(1 for tc in q.test_cases if not tc.is_hidden),
            }
            for q in a.questions
        ]
    return data


# ---------------- HR Assessment Endpoints ---------------- #

@router.post("/assessments/", status_code=status.HTTP_201_CREATED, summary="Create a draft coding assessment (HR)")
def create_assessment(
    payload: CreateAssessmentRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    a = Assessment(recruiter_id=current_user.id, status="draft", **payload.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return _serialize_assessment(a, include_questions=True)


@router.get("/assessments/", summary="List assessments owned by recruiter (HR)")
def list_assessments(
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(Assessment).where(Assessment.recruiter_id == current_user.id).order_by(desc(Assessment.created_at))
    ).scalars().all()
    return [_serialize_assessment(a) for a in rows]


@router.get("/assessments/{assessment_id}", summary="Get assessment details (HR owner)")
def get_assessment(
    assessment_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    a = db.get(Assessment, assessment_id)
    if a is None or a.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    return _serialize_assessment(a, include_questions=True)


@router.put("/assessments/{assessment_id}", summary="Update assessment draft/metadata (HR owner)")
def update_assessment(
    assessment_id: UUID,
    payload: CreateAssessmentRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    a = db.get(Assessment, assessment_id)
    if a is None or a.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    for k, v in payload.model_dump().items():
        setattr(a, k, v)
    db.add(a)
    db.commit()
    db.refresh(a)
    return _serialize_assessment(a, include_questions=True)


@router.delete("/assessments/{assessment_id}", summary="Delete an owned assessment (HR owner)")
def delete_assessment(
    assessment_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    a = db.get(Assessment, assessment_id)
    if a is None or a.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    db.delete(a)
    db.commit()
    return {"message": "Assessment deleted."}


@router.post("/assessments/generate-questions", summary="Suggest draft coding questions matching JD skills (HR)")
def suggest_questions(
    payload: GenerateQuestionsRequest,
    _current_user: User = Depends(require_hr),
) -> list[dict[str, Any]]:
    return recommend_questions(
        required_skills=payload.required_skills,
        difficulty=payload.difficulty,
        count=payload.count,
    )


@router.post("/assessments/{assessment_id}/questions", status_code=status.HTTP_201_CREATED, summary="Add question & encrypted test cases (HR)")
def add_question(
    assessment_id: UUID,
    payload: AddQuestionRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    a = db.get(Assessment, assessment_id)
    if a is None or a.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    q = AssessmentQuestion(
        assessment_id=a.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category,
        question_type=payload.question_type,
        input_format=payload.input_format,
        output_format=payload.output_format,
        constraints=payload.constraints,
        sample_input=payload.sample_input,
        sample_output=payload.sample_output,
        explanation=payload.explanation,
        difficulty=payload.difficulty,
        marks=payload.marks,
        evaluation_config={
            "expected_time_complexity": payload.expected_time_complexity,
            "expected_space_complexity": payload.expected_space_complexity,
        },
        is_ai_suggested=payload.is_ai_suggested,
        hr_reviewed=payload.hr_reviewed,
    )
    db.add(q)
    db.flush()

    for tc in payload.test_cases:
        db.add(
            AssessmentTestCase(
                question_id=q.id,
                encrypted_input=encrypt_secret(tc.input),
                encrypted_expected_output=encrypt_secret(tc.expected_output),
                is_hidden=tc.is_hidden,
            )
        )
    db.commit()
    db.refresh(q)
    return _serialize_question_public(q)


@router.put("/assessments/{assessment_id}/publish", summary="Publish assessment after adding reviewed questions (HR)")
def publish_assessment(
    assessment_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    a = db.get(Assessment, assessment_id)
    if a is None or a.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    if not a.questions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Add at least one question before publishing.")
    a.status = "published"
    a.published_at = datetime.now(timezone.utc)
    db.add(a)
    db.commit()
    db.refresh(a)
    return _serialize_assessment(a, include_questions=True)


@router.post("/assessments/{assessment_id}/assign", summary="Assign published assessment to students (HR)")
def assign_assessment(
    assessment_id: UUID,
    payload: AssignAssessmentRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    a = db.get(Assessment, assessment_id)
    if a is None or a.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    if a.status != "published":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Publish the assessment before assigning.")

    targets: list[User] = []
    for sid in payload.student_ids or []:
        u = db.get(User, UUID(sid))
        if u and u.role.value == "STUDENT":
            targets.append(u)
    for email in payload.student_emails or []:
        u = db.execute(select(User).where(User.email == email.strip().lower())).scalar_one_or_none()
        if u and u.role.value == "STUDENT":
            targets.append(u)

    created = 0
    for stu in {u.id: u for u in targets}.values():
        existing = db.execute(
            select(AssessmentAssignment).where(
                AssessmentAssignment.assessment_id == a.id,
                AssessmentAssignment.student_id == stu.id,
            )
        ).scalar_one_or_none()
        if existing is None:
            db.add(
                AssessmentAssignment(
                    assessment_id=a.id,
                    student_id=stu.id,
                    status="assigned",
                    deadline=payload.deadline or a.expires_at,
                )
            )
            created += 1
    db.commit()
    return {"assessment_id": str(a.id), "assigned_count": created}


@router.get("/assessments/{assessment_id}/assignments", summary="Monitor candidate assignments and focus events (HR)")
def list_assignments_hr(
    assessment_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    a = db.get(Assessment, assessment_id)
    if a is None or a.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    rows = db.execute(
        select(AssessmentAssignment, User)
        .join(User, AssessmentAssignment.student_id == User.id)
        .where(AssessmentAssignment.assessment_id == a.id)
    ).all()

    out = []
    for assign, stu in rows:
        sess = assign.session
        focus_count = 0
        interruption_count = 0
        if sess:
            evs = db.execute(
                select(AssessmentIntegrityEvent).where(AssessmentIntegrityEvent.session_id == sess.id)
            ).scalars().all()
            focus_count = sum(1 for e in evs if e.event_type in ("tab_hidden", "window_blur", "fullscreen_exit"))
            interruption_count = sum(1 for e in evs if e.event_type in ("network_interruption", "camera_revoked", "mic_revoked"))

        out.append({
            "assignment_id": str(assign.id),
            "student_id": str(stu.id),
            "candidate_name": stu.full_name,
            "candidate_email": stu.email,
            "status": assign.status,
            "deadline": assign.deadline.isoformat() if assign.deadline else None,
            "session_status": sess.session_status if sess else "not_started",
            "score": sess.total_marks_obtained if sess else 0.0,
            "focus_loss_events": focus_count,
            "technical_interruptions": interruption_count,
            "consent_status": sess.consent_status if sess else {},
            "note": "Focus-loss events are informational signals and do NOT constitute proof of cheating.",
        })
    return out


# ---------------- Student Assessment Endpoints ---------------- #

@router.get("/student/assessments", summary="List assessments assigned to authenticated student")
def student_assessments(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(AssessmentAssignment, Assessment)
        .join(Assessment, AssessmentAssignment.assessment_id == Assessment.id)
        .where(AssessmentAssignment.student_id == current_user.id)
        .order_by(desc(AssessmentAssignment.assigned_at))
    ).all()
    return [
        {
            "assignment_id": str(assign.id),
            "assessment_id": str(a.id),
            "title": a.title,
            "job_role": a.job_role,
            "difficulty": a.difficulty,
            "duration_minutes": a.duration_minutes,
            "status": assign.status,
            "deadline": assign.deadline.isoformat() if assign.deadline else None,
            "question_count": len(a.questions),
            "require_camera_consent": a.require_camera_consent,
        }
        for assign, a in rows
    ]


@router.get("/student/assessments/{assignment_id}", summary="Get assigned assessment details & public questions")
def student_assessment_detail(
    assignment_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    assign = db.get(AssessmentAssignment, assignment_id)
    if assign is None or assign.student_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")
    a = assign.assessment
    return {
        "assignment_id": str(assign.id),
        "status": assign.status,
        "deadline": assign.deadline.isoformat() if assign.deadline else None,
        "session_id": str(assign.session.id) if assign.session else None,
        "assessment": {
            "id": str(a.id),
            "title": a.title,
            "description": a.description,
            "duration_minutes": a.duration_minutes,
            "allowed_languages": a.allowed_languages,
            "difficulty": a.difficulty,
            "max_marks": a.max_marks,
            "require_camera_consent": a.require_camera_consent,
            "questions": [_serialize_question_public(q) for q in a.questions],
        },
    }


@router.post("/student/assessments/{assignment_id}/start", summary="Accept instructions/consent and start assessment session")
def start_assessment(
    assignment_id: UUID,
    payload: StartAssessmentRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    assign = db.get(AssessmentAssignment, assignment_id)
    if assign is None or assign.student_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")
    if assign.deadline and assign.deadline <= datetime.now(timezone.utc):
        assign.status = "expired"
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assessment deadline has passed.")

    sess = assign.session
    if sess is None:
        sess = AssessmentSession(
            assignment_id=assign.id,
            session_status="in_progress",
            consent_status=payload.model_dump(),
        )
        assign.status = "in_progress"
        db.add(sess)
        db.commit()
        db.refresh(sess)
    return {"session_id": str(sess.id), "status": sess.session_status, "started_at": sess.started_at.isoformat()}


@router.post("/student/assessments/{assignment_id}/events", summary="Log consent-based browser focus/permission event")
def log_integrity_event(
    assignment_id: UUID,
    payload: LogIntegrityEventRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    assign = db.get(AssessmentAssignment, assignment_id)
    if assign is None or assign.student_id != current_user.id or assign.session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active session not found.")
    db.add(
        AssessmentIntegrityEvent(
            session_id=assign.session.id,
            event_type=payload.event_type,
            event_metadata=payload.event_metadata,
        )
    )
    db.commit()
    return {"status": "logged"}


@router.post("/student/assessments/{assignment_id}/submit", summary="Finalize assessment attempt")
def submit_assessment(
    assignment_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    assign = db.get(AssessmentAssignment, assignment_id)
    if assign is None or assign.student_id != current_user.id or assign.session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active session not found.")
    sess = assign.session
    subs = db.execute(select(CodeSubmission).where(CodeSubmission.session_id == sess.id)).scalars().all()
    best_by_q: dict[UUID, float] = {}
    for s in subs:
        best_by_q[s.question_id] = max(best_by_q.get(s.question_id, 0.0), s.marks_obtained)
    sess.total_marks_obtained = round(sum(best_by_q.values()), 2)
    sess.session_status = "submitted"
    sess.submitted_at = datetime.now(timezone.utc)
    assign.status = "submitted"
    db.commit()
    return {
        "session_id": str(sess.id),
        "status": sess.session_status,
        "total_marks_obtained": sess.total_marks_obtained,
        "submitted_at": sess.submitted_at.isoformat(),
    }


@router.get("/student/assessments/{assignment_id}/result", summary="View own assessment score & qualitative feedback")
def assessment_result(
    assignment_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    assign = db.get(AssessmentAssignment, assignment_id)
    if assign is None or assign.student_id != current_user.id or assign.session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment result not found.")
    sess = assign.session
    subs = db.execute(select(CodeSubmission).where(CodeSubmission.session_id == sess.id)).scalars().all()
    return {
        "assignment_id": str(assign.id),
        "assessment_title": assign.assessment.title,
        "status": sess.session_status,
        "total_marks_obtained": sess.total_marks_obtained,
        "max_marks": assign.assessment.max_marks,
        "submissions": [
            {
                "id": str(s.id),
                "question_id": str(s.question_id),
                "language": s.programming_language,
                "execution_status": s.execution_status,
                "passed_count": s.passed_count,
                "total_count": s.total_count,
                "marks_obtained": s.marks_obtained,
                "qualitative_feedback": s.qualitative_feedback,
            }
            for s in subs
        ],
    }
