"""Interview Scheduling, Conflict Detection, WebRTC Signaling, Consent Recording & AI Analysis APIs."""

from datetime import datetime, timedelta, timezone
from typing import Any
import uuid
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import get_current_user, require_hr
from app.core.security import decode_access_token
from app.database.connections.postgres import get_db_session
from app.interview_engine.interview_analyzer import (
    check_transcription_provider,
    evaluate_transcript_against_question,
)
from app.interview_engine.signaling import signaling_manager
from app.models.interview import Interview, InterviewConsent, InterviewParticipant, InterviewQuestion
from app.models.interview_report import InterviewEvaluation, InterviewTranscript
from app.models.recording import InterviewRecording
from app.models.user import User
from app.services.email_service import send_email
from app.services.notification_service import create_notification

router = APIRouter(prefix="/interviews", tags=["Interviews"])


class ScheduleInterviewRequest(BaseModel):
    candidate_email: str | None = None
    candidate_name: str | None = Field(default=None, max_length=200)
    candidate_id: str | None = None
    job_id: str | None = None
    interview_type: str = "Technical Interview"
    scheduled_at: datetime
    duration_minutes: int = Field(default=45, ge=15, le=180)
    instructions: str | None = None
    questions: list[dict[str, Any]] = Field(default_factory=list)


class RescheduleRequest(BaseModel):
    scheduled_at: datetime
    duration_minutes: int | None = Field(default=None, ge=15, le=180)


class CancelRequest(BaseModel):
    reason: str | None = None


class ConsentRequest(BaseModel):
    recording_consent: bool
    monitoring_consent: bool = False


class TranscriptRequest(BaseModel):
    transcript_text: str = Field(min_length=1, max_length=100000)


class NotesRequest(BaseModel):
    interviewer_notes: str = Field(max_length=10000)


def _check_access(db: Session, interview_id: UUID, user: User) -> Interview:
    iv = db.get(Interview, interview_id)
    if iv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found.")
    is_external_match = bool(
        iv.external_candidate_email
        and user.email
        and iv.external_candidate_email.lower() == user.email.lower()
    )
    if user.id not in (iv.recruiter_id, iv.candidate_id) and not is_external_match:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this interview.")
    return iv


def _has_slot_conflict(
    db: Session,
    recruiter_id: UUID,
    start: datetime,
    duration_minutes: int,
    exclude_interview_id: UUID | None = None,
) -> bool:
    start_utc = start.astimezone(timezone.utc) if start.tzinfo else start.replace(tzinfo=timezone.utc)
    end_utc = start_utc + timedelta(minutes=duration_minutes)
    existing = db.execute(
        select(Interview).where(
            Interview.recruiter_id == recruiter_id,
            Interview.status.in_(["scheduled", "accepted", "in_progress"]),
        )
    ).scalars().all()
    for iv in existing:
        if exclude_interview_id and iv.id == exclude_interview_id:
            continue
        ev_start = iv.scheduled_at.astimezone(timezone.utc)
        ev_end = ev_start + timedelta(minutes=iv.duration_minutes)
        if start_utc < ev_end and ev_start < end_utc:
            return True
    return False


def _serialize_interview(
    db: Session,
    iv: Interview,
    email_notification: dict[str, str] | None = None,
) -> dict[str, Any]:
    cand = db.get(User, iv.candidate_id) if iv.candidate_id else None
    rec = db.get(User, iv.recruiter_id)
    consents = db.execute(select(InterviewConsent).where(InterviewConsent.interview_id == iv.id)).scalars().all()
    is_external = cand is None
    display_name = (
        cand.full_name
        if cand
        else (iv.external_candidate_name or (iv.external_candidate_email.split("@")[0].replace(".", " ").title() if iv.external_candidate_email else "Invited Candidate"))
    )
    display_email = cand.email if cand else iv.external_candidate_email
    data: dict[str, Any] = {
        "id": str(iv.id),
        "candidate_id": str(iv.candidate_id) if iv.candidate_id else None,
        "candidate_name": display_name,
        "candidate_email": display_email,
        "is_external_invite": is_external,
        "recruiter_id": str(iv.recruiter_id),
        "recruiter_name": rec.full_name if rec else "Recruiter",
        "interview_type": iv.interview_type,
        "scheduled_at": iv.scheduled_at.isoformat(),
        "duration_minutes": iv.duration_minutes,
        "status": iv.status,
        "instructions": iv.instructions,
        "meeting_reference": iv.meeting_reference,
        "questions": [
            {"id": str(q.id), "question_text": q.question_text, "evaluation_rubric": q.evaluation_rubric, "sequence_number": q.sequence_number}
            for q in iv.questions
        ],
        "consents": [
            {
                "user_id": str(c.user_id),
                "recording_consent": c.recording_consent,
                "monitoring_consent": c.monitoring_consent,
            }
            for c in consents
        ],
    }
    if email_notification is not None:
        data["email_notification"] = email_notification
    return data


@router.post("/", status_code=status.HTTP_201_CREATED, summary="Schedule an interview for registered or external student email (HR)")
def schedule_interview(
    payload: ScheduleInterviewRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    candidate: User | None = None
    ext_email: str | None = None
    ext_name: str | None = None

    if payload.candidate_id:
        candidate = db.get(User, UUID(payload.candidate_id))
        if candidate is None or candidate.role.value != "STUDENT":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student candidate not found.")
    elif payload.candidate_email and payload.candidate_email.strip():
        normalized_email = payload.candidate_email.strip().lower()
        if "@" not in normalized_email or "." not in normalized_email.split("@")[-1]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a valid candidate email address.")
        found = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()
        if found is not None and found.role.value == "STUDENT":
            candidate = found
        elif found is not None and found.role.value != "STUDENT":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="That email belongs to a non-student account.")
        else:
            # Allow inviting any external student who isn't registered on VerityHire yet!
            ext_email = normalized_email
            ext_name = (payload.candidate_name or "").strip() or normalized_email.split("@")[0].replace(".", " ").replace("_", " ").title()
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide either candidate_id or candidate_email.")

    start_utc = payload.scheduled_at.astimezone(timezone.utc) if payload.scheduled_at.tzinfo else payload.scheduled_at.replace(tzinfo=timezone.utc)
    if _has_slot_conflict(db, current_user.id, start_utc, payload.duration_minutes):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Scheduling conflict: another interview overlaps this time slot.",
        )

    iv = Interview(
        candidate_id=candidate.id if candidate else None,
        external_candidate_email=ext_email,
        external_candidate_name=ext_name,
        recruiter_id=current_user.id,
        job_id=UUID(payload.job_id) if payload.job_id else None,
        interview_type=payload.interview_type,
        scheduled_at=start_utc,
        duration_minutes=payload.duration_minutes,
        status="scheduled",
        instructions=payload.instructions,
        meeting_reference=f"vh-room-{uuid.uuid4().hex[:12]}",
    )
    db.add(iv)
    db.flush()

    db.add(InterviewParticipant(interview_id=iv.id, user_id=current_user.id, participant_role="recruiter", attendance_status="accepted"))
    if candidate is not None:
        db.add(InterviewParticipant(interview_id=iv.id, user_id=candidate.id, participant_role="candidate", attendance_status="invited"))
        create_notification(
            db,
            user_id=candidate.id,
            event_type="interview.scheduled",
            title=f"Interview Scheduled: {iv.interview_type}",
            message=f"{current_user.full_name} scheduled a {iv.interview_type} for {start_utc.strftime('%Y-%m-%d %H:%M UTC')}.",
            action_url=f"/student/interviews/{iv.id}/room",
        )

    for idx, q in enumerate(payload.questions, start=1):
        db.add(
            InterviewQuestion(
                interview_id=iv.id,
                question_text=str(q.get("question_text", "")).strip(),
                evaluation_rubric=q.get("evaluation_rubric") or {"expected_concepts": q.get("expected_concepts", [])},
                sequence_number=idx,
            )
        )

    db.commit()
    db.refresh(iv)

    # Always prepare and attempt email notification (real SMTP if configured, else safe dev log + mailto)
    settings = get_settings()
    target_email = candidate.email if candidate else (ext_email or "")
    target_name = candidate.full_name if candidate else (ext_name or "Candidate")
    join_url = f"{settings.frontend_url.rstrip('/')}/student/interviews/{iv.id}/room"
    signup_url = f"{settings.frontend_url.rstrip('/')}/register/student"
    email_subject = f"VerityHire Interview Invitation: {iv.interview_type}"
    email_body = (
        f"Hello {target_name},\n\n"
        f"{current_user.full_name} has invited you to a {iv.interview_type} via VerityHire.\n\n"
        f"Date & Time (UTC): {start_utc.strftime('%Y-%m-%d %H:%M UTC')}\n"
        f"Duration: {iv.duration_minutes} minutes\n"
        f"Room Reference: {iv.meeting_reference}\n"
        + (f"\nInstructions:\n{iv.instructions}\n" if iv.instructions else "")
        + f"\nJoin Interview Room: {join_url}\n"
        + (
            f"\nNew to VerityHire? Create a free Student account using this exact email ({target_email}) "
            f"to access the interview room:\n{signup_url}\n"
            if candidate is None
            else ""
        )
        + "\nBest regards,\nVerityHire Scheduling"
    )
    email_result = send_email(target_email, email_subject, email_body)
    return _serialize_interview(db, iv, email_notification=email_result)


@router.get("/", summary="List scheduled interviews for authenticated HR or Student")
def list_interviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    if current_user.role.value == "HR":
        stmt = select(Interview).where(Interview.recruiter_id == current_user.id)
    else:
        stmt = select(Interview).where(
            or_(
                Interview.candidate_id == current_user.id,
                Interview.external_candidate_email == current_user.email.lower(),
            )
        )
    rows = db.execute(stmt.order_by(desc(Interview.scheduled_at))).scalars().all()
    return [_serialize_interview(db, iv) for iv in rows]


@router.get("/{interview_id}", summary="Get interview details (participants only)")
def get_interview(
    interview_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    return _serialize_interview(db, iv)


@router.put("/{interview_id}/notes", summary="Save private interviewer notes (HR only)")
def save_notes(
    interview_id: UUID,
    payload: NotesRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    iv = _check_access(db, interview_id, current_user)
    iv.interviewer_notes = payload.interviewer_notes
    db.commit()
    return {"message": "Notes saved."}


@router.post("/{interview_id}/accept", summary="Accept interview invitation (Student)")
def accept_interview(
    interview_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    iv.status = "accepted"
    db.commit()
    return _serialize_interview(db, iv)


@router.post("/{interview_id}/reschedule", summary="Reschedule interview with conflict detection")
def reschedule_interview(
    interview_id: UUID,
    payload: RescheduleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    dur = payload.duration_minutes or iv.duration_minutes
    start_utc = payload.scheduled_at.astimezone(timezone.utc) if payload.scheduled_at.tzinfo else payload.scheduled_at.replace(tzinfo=timezone.utc)
    if _has_slot_conflict(db, iv.recruiter_id, start_utc, dur, exclude_interview_id=iv.id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Conflicting interview slot.")
    iv.scheduled_at = start_utc
    iv.duration_minutes = dur
    iv.status = "scheduled"
    db.commit()
    return _serialize_interview(db, iv)


@router.post("/{interview_id}/cancel", summary="Cancel interview with optional reason")
def cancel_interview(
    interview_id: UUID,
    payload: CancelRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    iv.status = "cancelled"
    iv.cancellation_reason = payload.reason
    db.commit()
    return _serialize_interview(db, iv)


@router.post("/{interview_id}/join", summary="Return room reference and ICE server config for WebRTC join")
def join_interview(
    interview_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    if iv.status == "cancelled":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot join a cancelled interview.")
    settings = get_settings()
    ice_servers: list[dict[str, Any]] = [
        {"urls": [u.strip() for u in settings.webrtc_stun_urls.split(",") if u.strip()]}
    ]
    if settings.webrtc_turn_url.strip():
        ice_servers.append({
            "urls": settings.webrtc_turn_url.strip(),
            "username": settings.webrtc_turn_username,
            "credential": settings.webrtc_turn_credential,
        })
    return {
        "interview_id": str(iv.id),
        "meeting_reference": iv.meeting_reference,
        "ice_servers": ice_servers,
        "signaling_path": f"/api/v1/interviews/{iv.id}/signaling",
    }


@router.websocket("/{interview_id}/signaling")
async def webrtc_signaling_ws(
    websocket: WebSocket,
    interview_id: UUID,
    token: str = Query(...),
    db: Session = Depends(get_db_session),
) -> None:
    """Authenticated WebSocket relay for WebRTC SDP offers, answers, and ICE candidates."""
    try:
        payload = decode_access_token(token)
        user_id = UUID(str(payload["sub"]))
    except Exception:
        await websocket.close(code=1008)
        return

    iv = db.get(Interview, interview_id)
    if iv is None:
        await websocket.close(code=1008)
        return
    is_allowed = user_id in (iv.recruiter_id, iv.candidate_id)
    if not is_allowed and iv.external_candidate_email:
        u = db.get(User, user_id)
        is_allowed = bool(u and u.email.lower() == iv.external_candidate_email.lower())
    if not is_allowed:
        await websocket.close(code=1008)
        return

    room_id = str(iv.id)
    uid_str = str(user_id)
    await signaling_manager.join(room_id, uid_str, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            await signaling_manager.broadcast(room_id, sender_id=uid_str, message=data)
    except WebSocketDisconnect:
        signaling_manager.leave(room_id, uid_str)
        await signaling_manager.broadcast(room_id, sender_id=uid_str, message={"type": "peer_left", "user_id": uid_str})


@router.post("/{interview_id}/consent", summary="Record explicit participant consent for recording/monitoring")
def submit_consent(
    interview_id: UUID,
    payload: ConsentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    existing = db.execute(
        select(InterviewConsent).where(
            InterviewConsent.interview_id == iv.id,
            InterviewConsent.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if existing:
        existing.recording_consent = payload.recording_consent
        existing.monitoring_consent = payload.monitoring_consent
        existing.consent_timestamp = datetime.now(timezone.utc)
    else:
        db.add(
            InterviewConsent(
                interview_id=iv.id,
                user_id=current_user.id,
                recording_consent=payload.recording_consent,
                monitoring_consent=payload.monitoring_consent,
            )
        )
    db.commit()
    return {"interview_id": str(iv.id), "recording_consent": payload.recording_consent}


@router.post("/{interview_id}/recording/start", summary="Start recording metadata ONLY when all required participants consented")
def start_recording(
    interview_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    consents = db.execute(select(InterviewConsent).where(InterviewConsent.interview_id == iv.id)).scalars().all()
    consented_users = {c.user_id for c in consents if c.recording_consent}
    if not {iv.recruiter_id, iv.candidate_id}.issubset(consented_users):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Explicit recording consent is required from both recruiter and candidate before recording.",
        )

    retention = datetime.now(timezone.utc) + timedelta(days=get_settings().recording_retention_days)
    rec = InterviewRecording(
        interview_id=iv.id,
        storage_reference=f"recordings/{iv.id}/{uuid.uuid4().hex}.webm",
        recording_status="recording",
        retention_until=retention,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {
        "recording_id": str(rec.id),
        "recording_status": rec.recording_status,
        "retention_until": rec.retention_until.isoformat() if rec.retention_until else None,
    }


@router.post("/{interview_id}/recording/stop", summary="Stop active recording metadata session")
def stop_recording(
    interview_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    rec = db.execute(
        select(InterviewRecording)
        .where(InterviewRecording.interview_id == iv.id, InterviewRecording.recording_status == "recording")
        .order_by(desc(InterviewRecording.created_at))
        .limit(1)
    ).scalar_one_or_none()
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active recording session.")
    rec.recording_status = "stopped"
    db.commit()
    return {"recording_id": str(rec.id), "recording_status": rec.recording_status}


@router.get("/{interview_id}/recording", summary="Get recording metadata (participants only; never public)")
def get_recording_meta(
    interview_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    iv = _check_access(db, interview_id, current_user)
    rows = db.execute(select(InterviewRecording).where(InterviewRecording.interview_id == iv.id)).scalars().all()
    return [
        {
            "id": str(r.id),
            "recording_status": r.recording_status,
            "retention_until": r.retention_until.isoformat() if r.retention_until else None,
            "deleted_at": r.deleted_at.isoformat() if r.deleted_at else None,
        }
        for r in rows
    ]


@router.post("/{interview_id}/transcribe", summary="Save reviewed transcript or check transcription provider status")
def transcribe_interview(
    interview_id: UUID,
    payload: TranscriptRequest | None = None,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    if payload and payload.transcript_text.strip():
        tr = InterviewTranscript(
            interview_id=iv.id,
            transcript_text=payload.transcript_text.strip(),
            transcription_status="completed",
            provider_used="hr_reviewed",
        )
        db.add(tr)
        db.commit()
        db.refresh(tr)
        return {"id": str(tr.id), "transcription_status": tr.transcription_status, "provider_used": tr.provider_used}
    return check_transcription_provider()


@router.get("/{interview_id}/transcript", summary="Get latest interview transcript (HR owner)")
def get_transcript(
    interview_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    tr = db.execute(
        select(InterviewTranscript)
        .where(InterviewTranscript.interview_id == iv.id)
        .order_by(desc(InterviewTranscript.created_at))
        .limit(1)
    ).scalar_one_or_none()
    if tr is None:
        return {"transcript_text": "", "transcription_status": "missing"}
    return {
        "id": str(tr.id),
        "transcript_text": tr.transcript_text,
        "transcription_status": tr.transcription_status,
        "provider_used": tr.provider_used,
    }


@router.post("/{interview_id}/analyze", summary="Run content-only rubric AI evaluation on interview transcript (HR)")
def analyze_interview(
    interview_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    tr = db.execute(
        select(InterviewTranscript)
        .where(InterviewTranscript.interview_id == iv.id)
        .order_by(desc(InterviewTranscript.created_at))
        .limit(1)
    ).scalar_one_or_none()
    transcript_text = tr.transcript_text if tr else ""

    questions = iv.questions
    evaluations: list[dict[str, Any]] = []
    if not questions:
        ev_res = evaluate_transcript_against_question(
            question_text=iv.interview_type,
            rubric={"expected_concepts": []},
            transcript_text=transcript_text,
        )
        ev = InterviewEvaluation(interview_id=iv.id, **ev_res)
        db.add(ev)
        evaluations.append({"question_text": iv.interview_type, **ev_res})
    else:
        for q in questions:
            ev_res = evaluate_transcript_against_question(
                question_text=q.question_text,
                rubric=q.evaluation_rubric or {},
                transcript_text=transcript_text,
            )
            db.add(InterviewEvaluation(interview_id=iv.id, question_id=q.id, **ev_res))
            evaluations.append({"question_id": str(q.id), "question_text": q.question_text, **ev_res})

    db.commit()
    return {
        "interview_id": str(iv.id),
        "evaluations": evaluations,
        "fairness_note": (
            "Content-only evaluation based strictly on transcript excerpts and HR rubric concepts. "
            "No facial expressions, accent, emotion, or voice characteristics are analyzed."
        ),
    }


@router.get("/{interview_id}/analysis", summary="Get saved interview evaluations (HR owner or candidate feedback)")
def get_interview_analysis(
    interview_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    iv = _check_access(db, interview_id, current_user)
    rows = db.execute(select(InterviewEvaluation).where(InterviewEvaluation.interview_id == iv.id)).scalars().all()
    return {
        "interview_id": str(iv.id),
        "evaluations": [
            {
                "id": str(r.id),
                "question_id": str(r.question_id) if r.question_id else None,
                "technical_score": r.technical_score,
                "communication_content_score": r.communication_content_score,
                "explanation": r.explanation,
                "evidence_excerpt": r.evidence_excerpt,
                "missing_concepts": r.missing_concepts,
                "evaluator_type": r.evaluator_type,
            }
            for r in rows
        ],
    }
