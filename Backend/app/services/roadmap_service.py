"""Personalized Learning Roadmap generator and non-destructive progress service."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_engine.skill_relations import get_verified_resources
from app.models.job import JobDescription
from app.models.learning_roadmap import LearningRoadmap, RoadmapProgress, RoadmapTask, RoadmapWeek
from app.models.skill_gap import SkillGapAnalysis


def _prioritized_skills_from_gap(gap: SkillGapAnalysis) -> list[dict[str, Any]]:
    """Order skills: missing mandatory -> mentioned/partial -> missing preferred."""
    ordered: list[dict[str, Any]] = []
    for bucket_name in (
        "Missing Mandatory Skills",
        "Mentioned but Not Demonstrated",
        "Partially Matched Skills",
        "Missing Preferred Skills",
    ):
        for item in gap.required_skills or []:
            if item.get("category") == bucket_name:
                ordered.append(item)
    return ordered


def _build_tasks_for_skill(skill: str, category: str, daily_minutes: int) -> list[dict[str, Any]]:
    resources = get_verified_resources(skill)
    base_time = max(30, min(120, daily_minutes))
    return [
        {
            "skill_name": skill,
            "title": f"Review core concepts of {skill}",
            "description": f"Study foundational {skill} documentation to address '{category}'.",
            "task_type": "learn",
            "resource_links": resources,
            "estimated_duration_minutes": base_time,
        },
        {
            "skill_name": skill,
            "title": f"Build a small hands-on {skill} practice module",
            "description": f"Create a focused exercise or feature applying {skill} and document it in a README.",
            "task_type": "project",
            "resource_links": resources,
            "estimated_duration_minutes": max(45, base_time * 2),
        },
    ]


def generate_learning_roadmap(
    db: Session,
    *,
    user_id: UUID,
    target_role: str,
    duration_weeks: int,
    daily_learning_minutes: int,
    job_description: JobDescription | None,
    skill_gap: SkillGapAnalysis | None,
) -> LearningRoadmap:
    """Create a structured weekly learning roadmap adapted to the student's actual skill gaps."""
    duration_weeks = max(1, min(16, duration_weeks))
    daily_learning_minutes = max(15, min(360, daily_learning_minutes))

    roadmap = LearningRoadmap(
        user_id=user_id,
        target_role=target_role.strip(),
        job_description_id=job_description.id if job_description else None,
        title=f"{target_role.strip()} — {duration_weeks}-Week Roadmap",
        duration_weeks=duration_weeks,
        daily_learning_minutes=daily_learning_minutes,
        status="active",
        metadata_json={
            "source_skill_gap_id": str(skill_gap.id) if skill_gap else None,
            "generator_version": "verityhire-roadmap-v1",
        },
    )
    db.add(roadmap)
    db.flush()

    skills_queue = _prioritized_skills_from_gap(skill_gap) if skill_gap else []
    if not skills_queue:
        # Honest fallback when no skill gap analysis exists yet
        week = RoadmapWeek(
            roadmap_id=roadmap.id,
            week_number=1,
            title="Baseline Assessment & Skill Discovery",
            description="Run a resume analysis and skill gap check so your roadmap adapts to real gaps.",
            completion_status="pending",
        )
        db.add(week)
        db.flush()
        db.add(
            RoadmapTask(
                week_id=week.id,
                skill_name="Career Readiness",
                title="Complete Resume & Skill Gap Analysis",
                description="Upload your latest resume and a target JD to populate skill-specific milestones.",
                task_type="checkpoint",
                resource_links=[],
                estimated_duration_minutes=30,
                status="pending",
            )
        )
    else:
        for w in range(1, duration_weeks + 1):
            slice_skills = skills_queue[(w - 1) :: duration_weeks] or [skills_queue[min(w - 1, len(skills_queue) - 1)]]
            primary_names = ", ".join(s["skill_name"] for s in slice_skills[:2])
            week = RoadmapWeek(
                roadmap_id=roadmap.id,
                week_number=w,
                title=f"Week {w}: Focus on {primary_names}",
                description=f"Structured around {daily_learning_minutes} min/day for {target_role}.",
                completion_status="pending",
            )
            db.add(week)
            db.flush()
            for s in slice_skills[:2]:
                for t in _build_tasks_for_skill(s["skill_name"], s.get("category", "Skill Gap"), daily_learning_minutes):
                    db.add(RoadmapTask(week_id=week.id, **t, status="pending"))

    db.commit()
    db.refresh(roadmap)
    return roadmap


def regenerate_preserving_progress(
    db: Session,
    *,
    roadmap: LearningRoadmap,
    skill_gap: SkillGapAnalysis | None,
) -> LearningRoadmap:
    """Append fresh milestones for remaining gaps WITHOUT erasing completed tasks/notes."""
    completed_skills = set()
    max_week = 0
    for week in roadmap.weeks:
        max_week = max(max_week, week.week_number)
        for task in week.tasks:
            if task.status == "completed":
                completed_skills.add(task.skill_name)

    if skill_gap:
        remaining = [
            s for s in _prioritized_skills_from_gap(skill_gap) if s["skill_name"] not in completed_skills
        ]
    else:
        remaining = []

    if remaining:
        next_week = RoadmapWeek(
            roadmap_id=roadmap.id,
            week_number=max_week + 1,
            title=f"Week {max_week + 1}: Updated Gap Priorities",
            description="Generated from your latest skill gap profile while preserving all completed progress.",
            completion_status="pending",
        )
        db.add(next_week)
        db.flush()
        for s in remaining[:3]:
            for t in _build_tasks_for_skill(s["skill_name"], s.get("category", "Skill Gap"), roadmap.daily_learning_minutes):
                db.add(RoadmapTask(week_id=next_week.id, **t, status="pending"))
        roadmap.duration_weeks = max_week + 1
        db.add(roadmap)
        db.commit()
        db.refresh(roadmap)

    return roadmap


def compute_roadmap_progress(db: Session, roadmap: LearningRoadmap) -> dict[str, Any]:
    """Compute weekly and overall task completion metrics."""
    total_tasks = 0
    completed_tasks = 0
    in_progress_tasks = 0
    weekly_stats: list[dict[str, Any]] = []

    notes_rows = db.execute(
        select(RoadmapProgress).where(RoadmapProgress.roadmap_id == roadmap.id)
    ).scalars().all()
    notes_by_task = {str(p.task_id): p for p in notes_rows}

    for week in roadmap.weeks:
        w_total = len(week.tasks)
        w_done = sum(1 for t in week.tasks if t.status == "completed")
        w_prog = sum(1 for t in week.tasks if t.status == "in_progress")
        total_tasks += w_total
        completed_tasks += w_done
        in_progress_tasks += w_prog
        weekly_stats.append({
            "week_number": week.week_number,
            "title": week.title,
            "total": w_total,
            "completed": w_done,
            "percent": round((w_done / w_total) * 100.0, 1) if w_total else 0.0,
        })

    return {
        "roadmap_id": str(roadmap.id),
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "in_progress_tasks": in_progress_tasks,
        "overall_percent": round((completed_tasks / total_tasks) * 100.0, 1) if total_tasks else 0.0,
        "weeks": weekly_stats,
        "notes_count": sum(1 for p in notes_by_task.values() if p.notes),
    }


def update_task_progress(
    db: Session,
    *,
    user_id: UUID,
    roadmap: LearningRoadmap,
    task: RoadmapTask,
    status_value: str,
    notes: str | None = None,
    attached_evidence: dict[str, Any] | None = None,
) -> RoadmapTask:
    """Update task status and save private student notes/evidence without auto-inflating proficiency."""
    task.status = status_value
    if status_value == "completed":
        task.completed_at = datetime.now(timezone.utc)
    elif status_value in ("pending", "in_progress"):
        task.completed_at = None
    db.add(task)

    prog = db.execute(
        select(RoadmapProgress).where(
            RoadmapProgress.user_id == user_id,
            RoadmapProgress.task_id == task.id,
        )
    ).scalar_one_or_none()
    if prog is None:
        prog = RoadmapProgress(
            user_id=user_id,
            roadmap_id=roadmap.id,
            task_id=task.id,
        )
    prog.progress_status = status_value
    if notes is not None:
        prog.notes = notes
    if attached_evidence is not None:
        prog.attached_evidence = attached_evidence
    db.add(prog)

    # Refresh parent week completion status
    week = task.week
    all_done = all(t.status == "completed" for t in week.tasks)
    any_started = any(t.status in ("completed", "in_progress") for t in week.tasks)
    week.completion_status = "completed" if all_done else ("in_progress" if any_started else "pending")
    db.add(week)

    db.commit()
    db.refresh(task)
    return task
