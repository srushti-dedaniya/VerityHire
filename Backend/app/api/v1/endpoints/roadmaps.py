"""Personalized Learning Roadmap & Progress Tracking APIs (Student private)."""

from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.dependencies import require_student
from app.database.connections.postgres import get_db_session
from app.models.job import JobDescription
from app.models.learning_roadmap import LearningRoadmap, RoadmapProgress, RoadmapTask
from app.models.skill_gap import SkillGapAnalysis
from app.models.user import User
from app.services.roadmap_service import (
    compute_roadmap_progress,
    generate_learning_roadmap,
    regenerate_preserving_progress,
    update_task_progress,
)

router = APIRouter(prefix="/roadmaps", tags=["Learning Roadmaps"])


class GenerateRoadmapRequest(BaseModel):
    target_role: str = Field(min_length=2, max_length=200)
    duration_weeks: int = Field(default=4, ge=1, le=16)
    daily_learning_minutes: int = Field(default=60, ge=15, le=360)
    skill_gap_id: str | None = None
    job_description_id: str | None = None


class UpdateRoadmapRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=250)
    daily_learning_minutes: int | None = Field(default=None, ge=15, le=360)
    status: Literal["active", "paused", "completed"] | None = None


class UpdateTaskRequest(BaseModel):
    status: Literal["pending", "in_progress", "completed"]
    notes: str | None = Field(default=None, max_length=3000)
    attached_evidence: dict[str, Any] | None = None


def _serialize_roadmap(db: Session, roadmap: LearningRoadmap) -> dict[str, Any]:
    prog_rows = db.execute(
        select(RoadmapProgress).where(RoadmapProgress.roadmap_id == roadmap.id)
    ).scalars().all()
    prog_by_task = {str(p.task_id): p for p in prog_rows}

    return {
        "id": str(roadmap.id),
        "title": roadmap.title,
        "target_role": roadmap.target_role,
        "duration_weeks": roadmap.duration_weeks,
        "daily_learning_minutes": roadmap.daily_learning_minutes,
        "status": roadmap.status,
        "metadata_json": roadmap.metadata_json,
        "created_at": roadmap.created_at.isoformat(),
        "updated_at": roadmap.updated_at.isoformat(),
        "progress": compute_roadmap_progress(db, roadmap),
        "weeks": [
            {
                "id": str(w.id),
                "week_number": w.week_number,
                "title": w.title,
                "description": w.description,
                "completion_status": w.completion_status,
                "tasks": [
                    {
                        "id": str(t.id),
                        "skill_name": t.skill_name,
                        "title": t.title,
                        "description": t.description,
                        "task_type": t.task_type,
                        "resource_links": t.resource_links,
                        "estimated_duration_minutes": t.estimated_duration_minutes,
                        "status": t.status,
                        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
                        "notes": prog_by_task[str(t.id)].notes if str(t.id) in prog_by_task else None,
                        "attached_evidence": (
                            prog_by_task[str(t.id)].attached_evidence if str(t.id) in prog_by_task else None
                        ),
                    }
                    for t in w.tasks
                ],
            }
            for w in roadmap.weeks
        ],
    }


@router.post("/generate", status_code=status.HTTP_201_CREATED, summary="Generate a personalized learning roadmap")
def generate_roadmap(
    payload: GenerateRoadmapRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    skill_gap: SkillGapAnalysis | None = None
    if payload.skill_gap_id:
        try:
            sg_id = UUID(payload.skill_gap_id)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid skill_gap_id.")
        skill_gap = db.get(SkillGapAnalysis, sg_id)
        if skill_gap is None or skill_gap.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill gap analysis not found.")
    else:
        skill_gap = db.execute(
            select(SkillGapAnalysis)
            .where(SkillGapAnalysis.user_id == current_user.id)
            .order_by(desc(SkillGapAnalysis.created_at))
            .limit(1)
        ).scalar_one_or_none()

    jd: JobDescription | None = None
    if payload.job_description_id:
        try:
            jid = UUID(payload.job_description_id)
            found = db.get(JobDescription, jid)
            if found and found.owner_id == current_user.id:
                jd = found
        except ValueError:
            pass

    roadmap = generate_learning_roadmap(
        db,
        user_id=current_user.id,
        target_role=payload.target_role,
        duration_weeks=payload.duration_weeks,
        daily_learning_minutes=payload.daily_learning_minutes,
        job_description=jd,
        skill_gap=skill_gap,
    )
    return _serialize_roadmap(db, roadmap)


@router.get("/", summary="List student's private learning roadmaps")
def list_roadmaps(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(LearningRoadmap)
        .where(LearningRoadmap.user_id == current_user.id)
        .order_by(desc(LearningRoadmap.created_at))
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "title": r.title,
            "target_role": r.target_role,
            "duration_weeks": r.duration_weeks,
            "daily_learning_minutes": r.daily_learning_minutes,
            "status": r.status,
            "progress": compute_roadmap_progress(db, r),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/{roadmap_id}", summary="Get full roadmap details and weekly tasks (owner only)")
def get_roadmap(
    roadmap_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    roadmap = db.get(LearningRoadmap, roadmap_id)
    if roadmap is None or roadmap.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")
    return _serialize_roadmap(db, roadmap)


@router.put("/{roadmap_id}", summary="Update roadmap title, pace, or status (owner only)")
def update_roadmap(
    roadmap_id: UUID,
    payload: UpdateRoadmapRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    roadmap = db.get(LearningRoadmap, roadmap_id)
    if roadmap is None or roadmap.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")
    if payload.title is not None:
        roadmap.title = payload.title.strip()
    if payload.daily_learning_minutes is not None:
        roadmap.daily_learning_minutes = payload.daily_learning_minutes
    if payload.status is not None:
        roadmap.status = payload.status
    db.add(roadmap)
    db.commit()
    db.refresh(roadmap)
    return _serialize_roadmap(db, roadmap)


@router.patch("/{roadmap_id}/tasks/{task_id}", summary="Update task completion, notes, or attached evidence")
def patch_task(
    roadmap_id: UUID,
    task_id: UUID,
    payload: UpdateTaskRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    roadmap = db.get(LearningRoadmap, roadmap_id)
    if roadmap is None or roadmap.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")
    task = db.get(RoadmapTask, task_id)
    if task is None or task.week.roadmap_id != roadmap.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found in roadmap.")

    update_task_progress(
        db,
        user_id=current_user.id,
        roadmap=roadmap,
        task=task,
        status_value=payload.status,
        notes=payload.notes,
        attached_evidence=payload.attached_evidence,
    )
    return _serialize_roadmap(db, roadmap)


@router.get("/{roadmap_id}/progress", summary="Get roadmap completion summary (owner only)")
def get_roadmap_progress(
    roadmap_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    roadmap = db.get(LearningRoadmap, roadmap_id)
    if roadmap is None or roadmap.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")
    return compute_roadmap_progress(db, roadmap)


@router.post("/{roadmap_id}/regenerate", summary="Append fresh milestones for remaining gaps without erasing progress")
def regenerate_roadmap(
    roadmap_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    roadmap = db.get(LearningRoadmap, roadmap_id)
    if roadmap is None or roadmap.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")
    latest_gap = db.execute(
        select(SkillGapAnalysis)
        .where(SkillGapAnalysis.user_id == current_user.id)
        .order_by(desc(SkillGapAnalysis.created_at))
        .limit(1)
    ).scalar_one_or_none()
    updated = regenerate_preserving_progress(db, roadmap=roadmap, skill_gap=latest_gap)
    return _serialize_roadmap(db, updated)
