"""HR Hiring Analytics & Offer Management APIs."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_hr, require_student
from app.database.connections.postgres import get_db_session
from app.models.application import JobApplication
from app.models.job_offer import JobOffer, OfferStatusHistory
from app.models.job_posting import JobPosting
from app.models.user import User
from app.services.analytics_service import (
    get_applications_timeseries_and_by_job,
    get_conversion_metrics,
    get_overview_metrics,
    get_pipeline_distribution_and_time,
)
from app.services.audit_service import record_audit_event
from app.services.notification_service import create_notification

router = APIRouter(tags=["Analytics & Offers"])


class CreateOfferRequest(BaseModel):
    job_title: str | None = Field(default=None, max_length=250)
    compensation_text: str | None = Field(default=None, max_length=200)
    joining_date: datetime | None = None
    offer_notes: str | None = Field(default=None, max_length=3000)
    expires_at: datetime | None = None
    send_immediately: bool = True


class DeclineOfferRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)


def _serialize_offer(db: Session, offer: JobOffer) -> dict[str, Any]:
    cand = db.get(User, offer.candidate_id)
    job = db.get(JobPosting, offer.job_id)
    return {
        "id": str(offer.id),
        "application_id": str(offer.application_id),
        "job_id": str(offer.job_id),
        "company_name": job.company_name if job else "",
        "job_title": offer.job_title,
        "candidate_id": str(offer.candidate_id),
        "candidate_name": cand.full_name if cand else "Candidate",
        "compensation_text": offer.compensation_text,
        "joining_date": offer.joining_date.isoformat() if offer.joining_date else None,
        "offer_notes": offer.offer_notes,
        "expires_at": offer.expires_at.isoformat() if offer.expires_at else None,
        "status": offer.status,
        "decline_reason": offer.decline_reason,
        "responded_at": offer.responded_at.isoformat() if offer.responded_at else None,
        "created_at": offer.created_at.isoformat(),
    }


# ---------------- HR Hiring Analytics ---------------- #

@router.get("/hr/analytics/overview", summary="Overview hiring metrics for authenticated HR")
def analytics_overview(
    job_id: UUID | None = Query(default=None),
    days: int | None = Query(default=None, ge=1, le=365),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    return get_overview_metrics(db, current_user.id, job_id=job_id, days=days)


@router.get("/hr/analytics/applications", summary="Applications over time and per job (HR)")
def analytics_applications(
    job_id: UUID | None = Query(default=None),
    days: int = Query(default=30, ge=1, le=365),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    return get_applications_timeseries_and_by_job(db, current_user.id, job_id=job_id, days=days)


@router.get("/hr/analytics/pipeline", summary="Stage distribution and avg hours per stage (HR)")
def analytics_pipeline(
    job_id: UUID | None = Query(default=None),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    return get_pipeline_distribution_and_time(db, current_user.id, job_id=job_id)


@router.get("/hr/analytics/conversion", summary="Hiring conversion funnel and completion rates (HR)")
def analytics_conversion(
    job_id: UUID | None = Query(default=None),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    return get_conversion_metrics(db, current_user.id, job_id=job_id)


# ---------------- Offer Management ---------------- #

@router.post("/hr/applications/{application_id}/offers", status_code=status.HTTP_201_CREATED, summary="Create and optionally send an offer")
def create_offer(
    application_id: UUID,
    payload: CreateOfferRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    app_obj = db.get(JobApplication, application_id)
    if app_obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    job = db.get(JobPosting, app_obj.job_id)
    if job is None or job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    exp = payload.expires_at
    if exp and exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    join_dt = payload.joining_date
    if join_dt and join_dt.tzinfo is None:
        join_dt = join_dt.replace(tzinfo=timezone.utc)

    initial_status = "sent" if payload.send_immediately else "draft"
    offer = JobOffer(
        application_id=app_obj.id,
        job_id=job.id,
        recruiter_id=current_user.id,
        candidate_id=app_obj.candidate_id,
        job_title=(payload.job_title or job.title).strip(),
        compensation_text=payload.compensation_text,
        joining_date=join_dt,
        offer_notes=payload.offer_notes,
        expires_at=exp,
        status=initial_status,
    )
    db.add(offer)
    db.flush()
    db.add(OfferStatusHistory(offer_id=offer.id, previous_status=None, new_status=initial_status, changed_by_id=current_user.id))
    if initial_status == "sent":
        create_notification(
            db,
            user_id=app_obj.candidate_id,
            event_type="offer.sent",
            title=f"Job Offer Received: {offer.job_title}",
            message=f"{job.company_name} has sent you an offer for {offer.job_title}.",
            action_url="/student/offers",
        )
    record_audit_event(
        db,
        event_type="offer.created",
        user_id=current_user.id,
        resource="job_offers",
        details={"offer_id": str(offer.id), "status": initial_status},
    )
    db.commit()
    db.refresh(offer)
    return _serialize_offer(db, offer)


@router.get("/hr/offers/", summary="List offers issued by authenticated HR")
def list_hr_offers(
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(JobOffer).where(JobOffer.recruiter_id == current_user.id).order_by(desc(JobOffer.created_at))
    ).scalars().all()
    return [_serialize_offer(db, o) for o in rows]


@router.get("/student/offers/", summary="List offers sent to authenticated Student")
def list_student_offers(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(JobOffer)
        .where(JobOffer.candidate_id == current_user.id, JobOffer.status != "draft")
        .order_by(desc(JobOffer.created_at))
    ).scalars().all()
    return [_serialize_offer(db, o) for o in rows]


@router.get("/offers/{offer_id}", summary="Get one offer (candidate or issuing HR only)")
def get_offer(
    offer_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    offer = db.get(JobOffer, offer_id)
    if offer is None or current_user.id not in (offer.candidate_id, offer.recruiter_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found.")
    if offer.status == "draft" and current_user.id != offer.recruiter_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found.")
    return _serialize_offer(db, offer)


@router.post("/student/offers/{offer_id}/accept", summary="Accept a sent offer (Student)")
def accept_offer(
    offer_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    offer = db.get(JobOffer, offer_id)
    if offer is None or offer.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found.")
    if offer.status != "sent":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot accept offer in '{offer.status}' status.")
    if offer.expires_at and offer.expires_at <= datetime.now(timezone.utc):
        offer.status = "expired"
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This offer has expired.")

    offer.status = "accepted"
    offer.responded_at = datetime.now(timezone.utc)
    db.add(OfferStatusHistory(offer_id=offer.id, previous_status="sent", new_status="accepted", changed_by_id=current_user.id))
    create_notification(
        db,
        user_id=offer.recruiter_id,
        event_type="offer.accepted",
        title=f"Offer Accepted: {offer.job_title}",
        message=f"{current_user.full_name} accepted the offer for {offer.job_title}.",
        action_url="/hr/offers",
    )
    db.commit()
    db.refresh(offer)
    return _serialize_offer(db, offer)


@router.post("/student/offers/{offer_id}/decline", summary="Decline a sent offer (Student)")
def decline_offer(
    offer_id: UUID,
    payload: DeclineOfferRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    offer = db.get(JobOffer, offer_id)
    if offer is None or offer.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found.")
    if offer.status != "sent":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot decline offer in '{offer.status}' status.")

    offer.status = "declined"
    offer.decline_reason = payload.reason
    offer.responded_at = datetime.now(timezone.utc)
    db.add(OfferStatusHistory(offer_id=offer.id, previous_status="sent", new_status="declined", changed_by_id=current_user.id, note=payload.reason))
    create_notification(
        db,
        user_id=offer.recruiter_id,
        event_type="offer.declined",
        title=f"Offer Declined: {offer.job_title}",
        message=f"{current_user.full_name} declined the offer for {offer.job_title}.",
        action_url="/hr/offers",
    )
    db.commit()
    db.refresh(offer)
    return _serialize_offer(db, offer)


@router.post("/hr/offers/{offer_id}/withdraw", summary="Withdraw an offer (issuing HR only)")
def withdraw_offer(
    offer_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    offer = db.get(JobOffer, offer_id)
    if offer is None or offer.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found.")
    if offer.status not in ("draft", "sent"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot withdraw offer in '{offer.status}' status.")

    prev = offer.status
    offer.status = "withdrawn"
    db.add(OfferStatusHistory(offer_id=offer.id, previous_status=prev, new_status="withdrawn", changed_by_id=current_user.id))
    if prev == "sent":
        create_notification(
            db,
            user_id=offer.candidate_id,
            event_type="offer.withdrawn",
            title=f"Offer Withdrawn: {offer.job_title}",
            message=f"The offer for {offer.job_title} has been withdrawn.",
            action_url="/student/offers",
        )
    db.commit()
    db.refresh(offer)
    return _serialize_offer(db, offer)
