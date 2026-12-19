"""Backend-aggregated HR hiring analytics service (strictly scoped by recruiter ownership)."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.application import ApplicationStatusHistory, JobApplication
from app.models.assessment import Assessment, AssessmentAssignment
from app.models.interview import Interview
from app.models.job_posting import JobPosting
from app.services.pipeline_service import PIPELINE_STAGES


def _scoped_job_ids(
    db: Session,
    recruiter_id: UUID,
    job_id: UUID | None = None,
) -> list[UUID]:
    stmt = select(JobPosting.id).where(JobPosting.recruiter_id == recruiter_id)
    if job_id is not None:
        stmt = stmt.where(JobPosting.id == job_id)
    return list(db.execute(stmt).scalars().all())


def get_overview_metrics(
    db: Session,
    recruiter_id: UUID,
    *,
    job_id: UUID | None = None,
    days: int | None = None,
) -> dict[str, Any]:
    job_ids = _scoped_job_ids(db, recruiter_id, job_id)
    active_jobs = db.execute(
        select(func.count(JobPosting.id)).where(
            JobPosting.recruiter_id == recruiter_id,
            JobPosting.status == "published",
        )
    ).scalar_one()
    total_jobs = db.execute(
        select(func.count(JobPosting.id)).where(JobPosting.recruiter_id == recruiter_id)
    ).scalar_one()

    if not job_ids:
        return {
            "total_jobs": total_jobs,
            "total_active_jobs": active_jobs,
            "total_applications": 0,
            "applications_this_week": 0,
            "under_review": 0,
            "shortlisted": 0,
            "assessments_pending": 0,
            "interviews_scheduled": 0,
            "interviews_completed": 0,
            "selected": 0,
            "rejected": 0,
            "withdrawn": 0,
        }

    app_stmt = select(JobApplication).where(JobApplication.job_id.in_(job_ids))
    if days is not None and days > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        app_stmt = app_stmt.where(JobApplication.applied_at >= cutoff)
    apps = db.execute(app_stmt).scalars().all()

    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    by_status: dict[str, int] = {}
    this_week = 0
    for a in apps:
        by_status[a.status] = by_status.get(a.status, 0) + 1
        if a.applied_at >= week_ago:
            this_week += 1

    return {
        "total_jobs": total_jobs,
        "total_active_jobs": active_jobs,
        "total_applications": len(apps),
        "applications_this_week": this_week,
        "under_review": by_status.get("under_review", 0),
        "shortlisted": by_status.get("shortlisted", 0),
        "assessments_pending": by_status.get("assessment_pending", 0),
        "interviews_scheduled": by_status.get("interview_scheduled", 0),
        "interviews_completed": by_status.get("interview_completed", 0),
        "selected": by_status.get("selected", 0),
        "rejected": by_status.get("rejected", 0),
        "withdrawn": by_status.get("withdrawn", 0),
    }


def get_applications_timeseries_and_by_job(
    db: Session,
    recruiter_id: UUID,
    *,
    job_id: UUID | None = None,
    days: int = 30,
) -> dict[str, Any]:
    job_ids = _scoped_job_ids(db, recruiter_id, job_id)
    if not job_ids:
        return {"over_time": [], "by_job": []}

    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, days))
    rows = db.execute(
        select(JobApplication.applied_at, JobApplication.job_id)
        .where(JobApplication.job_id.in_(job_ids), JobApplication.applied_at >= cutoff)
    ).all()

    per_day: dict[str, int] = {}
    per_job: dict[UUID, int] = {}
    for applied_at, jid in rows:
        day_key = applied_at.astimezone(timezone.utc).strftime("%Y-%m-%d")
        per_day[day_key] = per_day.get(day_key, 0) + 1
        per_job[jid] = per_job.get(jid, 0) + 1

    job_titles = dict(
        db.execute(select(JobPosting.id, JobPosting.title).where(JobPosting.id.in_(job_ids))).all()
    )
    return {
        "over_time": [{"date": d, "applications": c} for d, c in sorted(per_day.items())],
        "by_job": [
            {"job_id": str(jid), "job_title": job_titles.get(jid, "Job"), "applications": count}
            for jid, count in sorted(per_job.items(), key=lambda x: x[1], reverse=True)
        ],
    }


def get_pipeline_distribution_and_time(
    db: Session,
    recruiter_id: UUID,
    *,
    job_id: UUID | None = None,
) -> dict[str, Any]:
    job_ids = _scoped_job_ids(db, recruiter_id, job_id)
    counts = {stage: 0 for stage in PIPELINE_STAGES}
    if not job_ids:
        return {"stages": [{"stage": s, "count": 0} for s in PIPELINE_STAGES], "avg_hours_in_stage": []}

    apps = db.execute(
        select(JobApplication.id, JobApplication.status).where(JobApplication.job_id.in_(job_ids))
    ).all()
    app_ids = [aid for aid, _ in apps]
    for _, st in apps:
        counts[st] = counts.get(st, 0) + 1

    # Average time spent in each stage from immutable status history
    stage_durations: dict[str, list[float]] = {}
    if app_ids:
        hist_rows = db.execute(
            select(ApplicationStatusHistory)
            .where(ApplicationStatusHistory.application_id.in_(app_ids))
            .order_by(ApplicationStatusHistory.application_id, ApplicationStatusHistory.created_at)
        ).scalars().all()
        prev_by_app: dict[UUID, ApplicationStatusHistory] = {}
        for h in hist_rows:
            prev = prev_by_app.get(h.application_id)
            if prev is not None and prev.new_status:
                hours = max(0.0, (h.created_at - prev.created_at).total_seconds() / 3600.0)
                stage_durations.setdefault(prev.new_status, []).append(hours)
            prev_by_app[h.application_id] = h

    return {
        "stages": [{"stage": s, "count": counts[s]} for s in PIPELINE_STAGES],
        "avg_hours_in_stage": [
            {"stage": s, "avg_hours": round(sum(vals) / len(vals), 2)}
            for s, vals in stage_durations.items()
        ],
    }


def get_conversion_metrics(
    db: Session,
    recruiter_id: UUID,
    *,
    job_id: UUID | None = None,
) -> dict[str, Any]:
    job_ids = _scoped_job_ids(db, recruiter_id, job_id)
    total_apps = 0
    stage_counts: dict[str, int] = {}
    if job_ids:
        rows = db.execute(
            select(JobApplication.status).where(JobApplication.job_id.in_(job_ids))
        ).scalars().all()
        total_apps = len(rows)
        for st in rows:
            stage_counts[st] = stage_counts.get(st, 0) + 1

    # Assessment & interview completion rates scoped to this recruiter
    assign_rows = db.execute(
        select(AssessmentAssignment.status)
        .join(Assessment, AssessmentAssignment.assessment_id == Assessment.id)
        .where(Assessment.recruiter_id == recruiter_id)
    ).scalars().all()
    assmt_completed = sum(1 for s in assign_rows if s == "submitted")
    assmt_rate = round((assmt_completed / len(assign_rows)) * 100.0, 1) if assign_rows else 0.0

    iv_rows = db.execute(
        select(Interview.status).where(Interview.recruiter_id == recruiter_id)
    ).scalars().all()
    iv_completed = sum(1 for s in iv_rows if s == "completed")
    iv_rate = round((iv_completed / len(iv_rows)) * 100.0, 1) if iv_rows else 0.0

    funnel = [
        {"stage": "Applied", "count": total_apps},
        {"stage": "Shortlisted+", "count": sum(stage_counts.get(s, 0) for s in ("shortlisted", "assessment_pending", "assessment_completed", "interview_scheduled", "interview_completed", "selected"))},
        {"stage": "Assessment+", "count": sum(stage_counts.get(s, 0) for s in ("assessment_completed", "interview_scheduled", "interview_completed", "selected"))},
        {"stage": "Interview+", "count": sum(stage_counts.get(s, 0) for s in ("interview_completed", "selected"))},
        {"stage": "Selected", "count": stage_counts.get("selected", 0)},
    ]

    return {
        "funnel": funnel,
        "assessment_total": len(assign_rows),
        "assessment_completed": assmt_completed,
        "assessment_completion_rate": assmt_rate,
        "interview_total": len(iv_rows),
        "interview_completed": iv_completed,
        "interview_completion_rate": iv_rate,
    }
