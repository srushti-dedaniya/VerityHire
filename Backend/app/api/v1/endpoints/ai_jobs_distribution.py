"""Phase G APIs: AI Job Description Assistant, Platform Registry, OAuth Connections & Multi-Platform Publishing."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import require_hr
from app.core.encryption import encrypt_secret
from app.core.rate_limit import rate_limit_scope
from app.core.security import hash_opaque_token
from app.database.connections.postgres import get_db_session
from app.models.github_evidence import OAuthState
from app.models.job_distribution import (
    ExternalApplicationSource,
    ExternalJobPosting,
    ExternalPostingHistory,
    HRPlatformConnection,
    JobDescriptionGeneration,
    JobDistributionRecommendation,
    RecruitmentPlatform,
)
from app.models.job_posting import JobPosting
from app.models.recruiter_profile import RecruiterProfile
from app.models.user import User
from app.services.ai_jd_service import (
    generate_screening_questions,
    generate_structured_jd,
    improve_structured_jd,
    render_jd_plain_text,
    suggest_alternative_titles,
)
from app.services.audit_service import record_audit_event
from app.services.platform_registry_service import (
    ensure_platform_registry,
    format_job_for_platform,
    recommend_platforms,
)

router = APIRouter(tags=["AI Job Assistant & Multi-Platform Publishing"])


# ---------------- Request Schemas ---------------- #

class GenerateJDRequest(BaseModel):
    prompt_text: str = Field(min_length=15, max_length=6000)
    company_name: str | None = Field(default=None, max_length=200)
    overrides: dict[str, Any] = Field(default_factory=dict)


class ImproveJDRequest(BaseModel):
    structured_jd: dict[str, Any]
    action: str = Field(
        pattern="^(detailed|concise|professional_tone|add_responsibilities|improve_skills|regenerate)$"
    )


class SuggestTitlesRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    skills: list[str] = Field(default_factory=list)
    employment_type: str = "full_time"


class ScreeningQuestionsRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    mandatory_skills: list[str] = Field(default_factory=list)
    employment_type: str = "full_time"


class RecommendPlatformsRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    employment_type: str = "full_time"
    experience_level: str = "entry"
    skills: list[str] = Field(default_factory=list)
    work_mode: str = "hybrid"
    location: str = ""
    job_id: UUID | None = None


class DistributionPreviewRequest(BaseModel):
    platforms: list[str] = Field(min_length=1, max_length=15)


class DistributionPublishRequest(BaseModel):
    platforms: list[str] = Field(min_length=1, max_length=15)
    confirmed_by_hr: bool = False
    formatted_overrides: dict[str, dict[str, str]] = Field(default_factory=dict)


class ManualConfirmRequest(BaseModel):
    external_posting_url: str | None = Field(default=None, max_length=1000)
    external_posting_id: str | None = Field(default=None, max_length=200)
    note: str | None = Field(default=None, max_length=500)


class ApplicationSourceRequest(BaseModel):
    source_platform: str = Field(min_length=2, max_length=50)
    external_application_ref: str | None = Field(default=None, max_length=200)


def _owned_job(db: Session, job_id: UUID, recruiter_id: UUID) -> JobPosting:
    job = db.get(JobPosting, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")
    if job.recruiter_id != recruiter_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to manage this job posting.")
    return job


def _serialize_posting(p: ExternalJobPosting, platform_map: dict[str, RecruitmentPlatform]) -> dict[str, Any]:
    meta = platform_map.get(p.platform_slug)
    return {
        "id": str(p.id),
        "job_id": str(p.job_id),
        "platform_slug": p.platform_slug,
        "platform_name": meta.name if meta else p.platform_slug.title(),
        "official_posting_url": meta.official_posting_url if meta else None,
        "publishing_method": p.publishing_method,
        "supports_direct_api": meta.supports_direct_api if meta else False,
        "supports_updates": meta.supports_updates if meta else False,
        "supports_close": meta.supports_close if meta else False,
        "status": p.status,
        "formatted_title": p.formatted_title,
        "formatted_description": p.formatted_description,
        "external_posting_id": p.external_posting_id,
        "external_posting_url": p.external_posting_url,
        "error_detail": p.error_detail,
        "published_at": p.published_at.isoformat() if p.published_at else None,
        "last_synced_at": p.last_synced_at.isoformat() if p.last_synced_at else None,
        "updated_at": p.updated_at.isoformat(),
    }


# ---------------- AI Job Assistant Endpoints ---------------- #

@router.post(
    "/hr/ai/jobs/generate",
    dependencies=[Depends(rate_limit_scope("ai_jd_generate", max_requests=25, window_seconds=60))],
    summary="Generate a structured job description from natural language (HR)",
)
def ai_generate_jd(
    payload: GenerateJDRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    rec = db.execute(select(RecruiterProfile).where(RecruiterProfile.user_id == current_user.id)).scalar_one_or_none()
    company_name = payload.company_name or (rec.company_name if rec else None)
    result = generate_structured_jd(
        payload.prompt_text,
        company_name=company_name,
        overrides=payload.overrides,
    )
    gen = JobDescriptionGeneration(
        recruiter_id=current_user.id,
        prompt_text=payload.prompt_text.strip(),
        structured_jd=result["structured_jd"],
        skill_analysis=result["skill_analysis"],
        missing_fields=result["missing_fields"],
        follow_up_questions=result["follow_up_questions"],
        alternative_titles=result["alternative_titles"],
        screening_questions=result["screening_questions"],
        provider_used=result["provider_used"],
    )
    db.add(gen)
    db.commit()
    db.refresh(gen)
    result["generation_id"] = str(gen.id)
    result["plain_text_description"] = render_jd_plain_text(result["structured_jd"])
    return result


@router.post("/hr/ai/jobs/improve", summary="Refine an AI-generated job description section (HR)")
def ai_improve_jd(
    payload: ImproveJDRequest,
    _current_user: User = Depends(require_hr),
) -> dict[str, Any]:
    improved = improve_structured_jd(payload.structured_jd, payload.action)
    return {
        "structured_jd": improved,
        "plain_text_description": render_jd_plain_text(improved),
    }


@router.post("/hr/ai/jobs/suggest-titles", summary="Suggest alternative job titles (HR)")
def ai_suggest_titles(
    payload: SuggestTitlesRequest,
    _current_user: User = Depends(require_hr),
) -> dict[str, Any]:
    return {"titles": suggest_alternative_titles(payload.title, payload.skills, payload.employment_type)}


@router.post("/hr/ai/jobs/screening-questions", summary="Suggest screening questions requiring HR approval")
def ai_screening_questions(
    payload: ScreeningQuestionsRequest,
    _current_user: User = Depends(require_hr),
) -> dict[str, Any]:
    return {
        "questions": generate_screening_questions(
            payload.title, payload.mandatory_skills, payload.employment_type
        ),
        "note": "All suggested questions require explicit HR approval and never auto-reject candidates.",
    }


@router.post("/hr/ai/jobs/recommend-platforms", summary="Recommend external recruitment platforms with explainable scores")
def ai_recommend_platforms(
    payload: RecommendPlatformsRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    recs = recommend_platforms(
        db,
        title=payload.title,
        employment_type=payload.employment_type,
        experience_level=payload.experience_level,
        skills=payload.skills,
        work_mode=payload.work_mode,
        location=payload.location,
    )
    if payload.job_id:
        job = _owned_job(db, payload.job_id, current_user.id)
        for r in recs:
            existing = db.execute(
                select(JobDistributionRecommendation).where(
                    JobDistributionRecommendation.job_id == job.id,
                    JobDistributionRecommendation.platform_slug == r["slug"],
                )
            ).scalar_one_or_none()
            if existing:
                existing.relevance_score = r["relevance_score"]
                existing.rationale = r["rationale"]
                existing.scoring_factors = r["scoring_factors"]
            else:
                db.add(
                    JobDistributionRecommendation(
                        job_id=job.id,
                        platform_slug=r["slug"],
                        relevance_score=r["relevance_score"],
                        rationale=r["rationale"],
                        scoring_factors=r["scoring_factors"],
                    )
                )
        db.commit()
    return {"recommendations": recs}


# ---------------- Platform Registry & OAuth Connections ---------------- #

@router.get("/hr/platforms/", summary="List configurable recruitment platforms and honest API capabilities")
def list_platforms(
    _current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    platforms = ensure_platform_registry(db)
    return [
        {
            "slug": p.slug,
            "name": p.name,
            "official_posting_url": p.official_posting_url,
            "target_audience": p.target_audience,
            "suitable_job_types": p.suitable_job_types,
            "suitable_experience_levels": p.suitable_experience_levels,
            "publishing_method": p.publishing_method,
            "supports_oauth": p.supports_oauth,
            "supports_direct_api": p.supports_direct_api,
            "supports_updates": p.supports_updates,
            "supports_close": p.supports_close,
            "api_eligibility_note": p.api_eligibility_note,
            "char_limit_description": p.char_limit_description,
        }
        for p in platforms
    ]


@router.get("/hr/platforms/connections", summary="List authenticated HR user's external platform connections")
def list_connections(
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(HRPlatformConnection).where(HRPlatformConnection.recruiter_id == current_user.id)
    ).scalars().all()
    return [
        {
            "id": str(c.id),
            "platform_slug": c.platform_slug,
            "account_label": c.account_label,
            "scopes": c.scopes,
            "status": c.status,
            "connected_at": c.connected_at.isoformat() if c.connected_at else None,
            "token_expires_at": c.token_expires_at.isoformat() if c.token_expires_at else None,
        }
        for c in rows
    ]


@router.get("/hr/platforms/{platform_slug}/connect", summary="Initiate OAuth connection (or report manual-only status)")
def connect_platform(
    platform_slug: str,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    platforms = {p.slug: p for p in ensure_platform_registry(db)}
    platform = platforms.get(platform_slug)
    if platform is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown recruitment platform.")
    if not platform.supports_oauth:
        return {
            "platform_slug": platform.slug,
            "status": "manual_publishing_required",
            "supports_oauth": False,
            "official_posting_url": platform.official_posting_url,
            "message": platform.api_eligibility_note,
        }
    # Real OAuth would redirect here once partner credentials are approved
    return {
        "platform_slug": platform.slug,
        "status": "external_approval_required",
        "supports_oauth": True,
        "official_posting_url": platform.official_posting_url,
        "message": platform.api_eligibility_note,
    }


@router.get("/hr/platforms/{platform_slug}/callback", summary="Validate OAuth state callback for a platform connection")
def platform_oauth_callback(
    platform_slug: str,
    state: str = Query(...),
    code: str | None = Query(default=None),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    state_hash = hash_opaque_token(state)
    oauth_row = db.execute(
        select(OAuthState).where(
            OAuthState.state_hash == state_hash,
            OAuthState.provider == platform_slug,
            OAuthState.used_at.is_(None),
        )
    ).scalar_one_or_none()
    if oauth_row is None or oauth_row.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OAuth state token.")
    if not code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing OAuth authorization code.")
    existing_conn = db.execute(
        select(HRPlatformConnection).where(
            HRPlatformConnection.recruiter_id == oauth_row.user_id,
            HRPlatformConnection.platform_slug == platform_slug,
        )
    ).scalar_one_or_none()
    if existing_conn:
        existing_conn.encrypted_access_token = encrypt_secret(code)
        existing_conn.status = "connected"
        existing_conn.connected_at = datetime.now(timezone.utc)
    else:
        db.add(
            HRPlatformConnection(
                recruiter_id=oauth_row.user_id,
                platform_slug=platform_slug,
                encrypted_access_token=encrypt_secret(code),
                status="connected",
                connected_at=datetime.now(timezone.utc),
            )
        )
    oauth_row.used_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "connected", "platform_slug": platform_slug}


@router.delete("/hr/platforms/{platform_slug}/connection", summary="Disconnect an owned external platform connection")
def disconnect_platform(
    platform_slug: str,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    conn = db.execute(
        select(HRPlatformConnection).where(
            HRPlatformConnection.recruiter_id == current_user.id,
            HRPlatformConnection.platform_slug == platform_slug,
        )
    ).scalar_one_or_none()
    if conn is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found.")
    conn.status = "disconnected"
    conn.encrypted_access_token = None
    conn.encrypted_refresh_token = None
    db.commit()
    return {"message": f"Disconnected from {platform_slug}."}


# ---------------- Multi-Platform Publishing & Tracker ---------------- #

@router.post("/hr/jobs/{job_id}/distribution/preview", summary="Preview platform-formatted job descriptions")
def preview_distribution(
    job_id: UUID,
    payload: DistributionPreviewRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = _owned_job(db, job_id, current_user.id)
    settings = get_settings()
    apply_url = f"{settings.frontend_url.rstrip('/')}/student/jobs"
    platform_map = {p.slug: p for p in ensure_platform_registry(db)}
    previews = []
    for slug in dict.fromkeys(payload.platforms):
        p = platform_map.get(slug)
        if p is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported platform: {slug}")
        previews.append(
            format_job_for_platform(
                title=job.title,
                description=job.description,
                required_skills=list(job.required_skills or []),
                preferred_skills=list(job.preferred_skills or []),
                location=job.location,
                work_mode=job.work_mode,
                apply_url=apply_url,
                platform=p,
            )
        )
    return {"job_id": str(job.id), "previews": previews}


@router.post("/hr/jobs/{job_id}/distribution/publish", summary="Publish job to VerityHire and initiate external distribution drafts")
def publish_distribution(
    job_id: UUID,
    payload: DistributionPublishRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    if not payload.confirmed_by_hr:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit HR confirmation is required before publishing.",
        )
    job = _owned_job(db, job_id, current_user.id)
    settings = get_settings()
    apply_url = f"{settings.frontend_url.rstrip('/')}/student/jobs"
    platform_map = {p.slug: p for p in ensure_platform_registry(db)}
    now = datetime.now(timezone.utc)
    results = []

    for slug in dict.fromkeys(payload.platforms):
        p = platform_map.get(slug)
        if p is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported platform: {slug}")

        formatted = format_job_for_platform(
            title=job.title,
            description=job.description,
            required_skills=list(job.required_skills or []),
            preferred_skills=list(job.preferred_skills or []),
            location=job.location,
            work_mode=job.work_mode,
            apply_url=apply_url,
            platform=p,
        )
        ov = payload.formatted_overrides.get(slug) or {}
        final_title = ov.get("title") or formatted["formatted_title"]
        final_desc = ov.get("description") or formatted["formatted_description"]

        if p.slug == "verityhire":
            job.status = "published"
            job.published_at = now
            new_status = "published"
            ext_url = apply_url
            published_at = now
        elif not p.supports_direct_api:
            # Never claim "published" for manual-assisted platforms!
            new_status = "manual_publishing_required"
            ext_url = p.official_posting_url
            published_at = None
        else:
            new_status = "connection_required"
            ext_url = None
            published_at = None

        existing = db.execute(
            select(ExternalJobPosting).where(
                ExternalJobPosting.job_id == job.id,
                ExternalJobPosting.platform_slug == slug,
            )
        ).scalar_one_or_none()

        prev_status = existing.status if existing else None
        if existing:
            existing.formatted_title = final_title
            existing.formatted_description = final_desc
            existing.status = new_status
            existing.publishing_method = p.publishing_method
            existing.external_posting_url = ext_url
            existing.error_detail = None
            existing.last_synced_at = now
            if published_at:
                existing.published_at = published_at
            posting = existing
        else:
            posting = ExternalJobPosting(
                job_id=job.id,
                recruiter_id=current_user.id,
                platform_slug=slug,
                publishing_method=p.publishing_method,
                status=new_status,
                formatted_title=final_title,
                formatted_description=final_desc,
                external_posting_url=ext_url,
                published_at=published_at,
                last_synced_at=now,
            )
            db.add(posting)
            db.flush()

        db.add(
            ExternalPostingHistory(
                posting_id=posting.id,
                actor_id=current_user.id,
                event_type="publish_initiated",
                previous_status=prev_status,
                new_status=new_status,
                detail="HR confirmed publishing workflow.",
            )
        )
        results.append(_serialize_posting(posting, platform_map))

    record_audit_event(
        db,
        event_type="job.distribution_initiated",
        user_id=current_user.id,
        resource="external_job_postings",
        details={"job_id": str(job.id), "platforms": list(dict.fromkeys(payload.platforms))},
    )
    db.commit()
    return {"job_id": str(job.id), "postings": results}


@router.get("/hr/jobs/{job_id}/distribution", summary="Get external posting statuses for an owned job")
def get_job_distribution(
    job_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    job = _owned_job(db, job_id, current_user.id)
    platform_map = {p.slug: p for p in ensure_platform_registry(db)}
    rows = db.execute(
        select(ExternalJobPosting)
        .where(ExternalJobPosting.job_id == job.id)
        .order_by(desc(ExternalJobPosting.updated_at))
    ).scalars().all()
    return [_serialize_posting(r, platform_map) for r in rows]


@router.get("/hr/jobs/{job_id}/distribution/history", summary="Immutable distribution audit history for an owned job")
def get_distribution_history(
    job_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    job = _owned_job(db, job_id, current_user.id)
    rows = db.execute(
        select(ExternalPostingHistory, ExternalJobPosting.platform_slug)
        .join(ExternalJobPosting, ExternalPostingHistory.posting_id == ExternalJobPosting.id)
        .where(ExternalJobPosting.job_id == job.id)
        .order_by(desc(ExternalPostingHistory.created_at))
    ).all()
    return [
        {
            "id": str(h.id),
            "platform_slug": slug,
            "event_type": h.event_type,
            "previous_status": h.previous_status,
            "new_status": h.new_status,
            "detail": h.detail,
            "created_at": h.created_at.isoformat(),
        }
        for h, slug in rows
    ]


@router.post("/hr/jobs/{job_id}/distribution/{posting_id}/manual-confirm", summary="HR confirms external job was published manually")
def manual_confirm_posting(
    job_id: UUID,
    posting_id: UUID,
    payload: ManualConfirmRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = _owned_job(db, job_id, current_user.id)
    posting = db.get(ExternalJobPosting, posting_id)
    if posting is None or posting.job_id != job.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="External posting record not found.")

    prev = posting.status
    posting.status = "manually_confirmed"
    posting.confirmed_by_id = current_user.id
    posting.published_at = datetime.now(timezone.utc)
    posting.last_synced_at = datetime.now(timezone.utc)
    if payload.external_posting_url:
        posting.external_posting_url = payload.external_posting_url.strip()
    if payload.external_posting_id:
        posting.external_posting_id = payload.external_posting_id.strip()

    db.add(
        ExternalPostingHistory(
            posting_id=posting.id,
            actor_id=current_user.id,
            event_type="manual_confirmed",
            previous_status=prev,
            new_status="manually_confirmed",
            detail=payload.note or "Confirmed manually by HR (not API-verified).",
        )
    )
    db.commit()
    db.refresh(posting)
    platform_map = {p.slug: p for p in ensure_platform_registry(db)}
    return _serialize_posting(posting, platform_map)


@router.post("/hr/jobs/{job_id}/distribution/{posting_id}/retry", summary="Retry a failed external posting record")
def retry_posting(
    job_id: UUID,
    posting_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = _owned_job(db, job_id, current_user.id)
    posting = db.get(ExternalJobPosting, posting_id)
    if posting is None or posting.job_id != job.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="External posting record not found.")

    platform_map = {p.slug: p for p in ensure_platform_registry(db)}
    p = platform_map.get(posting.platform_slug)
    prev = posting.status
    if p and p.slug == "verityhire":
        posting.status = "published"
    elif p and not p.supports_direct_api:
        posting.status = "manual_publishing_required"
    else:
        posting.status = "connection_required"
    posting.error_detail = None
    posting.last_synced_at = datetime.now(timezone.utc)

    db.add(
        ExternalPostingHistory(
            posting_id=posting.id,
            actor_id=current_user.id,
            event_type="retry",
            previous_status=prev,
            new_status=posting.status,
            detail="Retry triggered by HR.",
        )
    )
    db.commit()
    db.refresh(posting)
    return _serialize_posting(posting, platform_map)


@router.post("/hr/jobs/{job_id}/distribution/{posting_id}/close", summary="Mark an external posting as closed")
def close_posting(
    job_id: UUID,
    posting_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = _owned_job(db, job_id, current_user.id)
    posting = db.get(ExternalJobPosting, posting_id)
    if posting is None or posting.job_id != job.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="External posting record not found.")
    prev = posting.status
    posting.status = "closed"
    posting.last_synced_at = datetime.now(timezone.utc)
    db.add(
        ExternalPostingHistory(
            posting_id=posting.id,
            actor_id=current_user.id,
            event_type="closed",
            previous_status=prev,
            new_status="closed",
            detail="Posting marked closed in VerityHire tracker.",
        )
    )
    db.commit()
    db.refresh(posting)
    platform_map = {p.slug: p for p in ensure_platform_registry(db)}
    return _serialize_posting(posting, platform_map)


@router.post("/hr/applications/{application_id}/source", summary="Record external application source platform")
def set_application_source(
    application_id: UUID,
    payload: ApplicationSourceRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    from app.models.application import JobApplication

    app_obj = db.get(JobApplication, application_id)
    if app_obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    _owned_job(db, app_obj.job_id, current_user.id)
    src = db.execute(
        select(ExternalApplicationSource).where(ExternalApplicationSource.application_id == app_obj.id)
    ).scalar_one_or_none()
    if src:
        src.source_platform = payload.source_platform.lower()
        src.external_application_ref = payload.external_application_ref
    else:
        src = ExternalApplicationSource(
            application_id=app_obj.id,
            source_platform=payload.source_platform.lower(),
            external_application_ref=payload.external_application_ref,
        )
        db.add(src)
    db.commit()
    return {
        "application_id": str(app_obj.id),
        "source_platform": src.source_platform,
        "external_application_ref": src.external_application_ref,
    }
