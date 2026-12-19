"""API v1 root router registering Phase A, B, C, D, and E routers."""

from fastapi import APIRouter

from app.api.v1.endpoints.ai_jobs_distribution import router as ai_jobs_dist_router
from app.api.v1.endpoints.analytics_offers import router as analytics_offers_router
from app.api.v1.endpoints.applications import router as applications_router
from app.api.v1.endpoints.assessments import router as assessments_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.candidate_matching import router as screening_router
from app.api.v1.endpoints.candidate_reports import router as candidate_reports_router
from app.api.v1.endpoints.coding import router as coding_router
from app.api.v1.endpoints.evidence_verification import router as evidence_router
from app.api.v1.endpoints.github import router as github_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.hr_evidence import router as hr_evidence_router
from app.api.v1.endpoints.interviews import router as interviews_router
from app.api.v1.endpoints.job_postings import router as job_postings_router
from app.api.v1.endpoints.jobs import router as jobs_router
from app.api.v1.endpoints.notifications import router as notifications_router
from app.api.v1.endpoints.recruiter import router as recruiter_router
from app.api.v1.endpoints.resume_analysis import router as analysis_router
from app.api.v1.endpoints.resumes import router as resumes_router
from app.api.v1.endpoints.roadmaps import router as roadmaps_router
from app.api.v1.endpoints.skills import router as skills_router
from app.api.v1.endpoints.student import router as student_router
from app.api.v1.endpoints.users import router as users_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(student_router)
api_router.include_router(recruiter_router)
api_router.include_router(resumes_router)
api_router.include_router(jobs_router)
api_router.include_router(analysis_router)
api_router.include_router(screening_router)
api_router.include_router(skills_router)
api_router.include_router(github_router)
api_router.include_router(evidence_router)
api_router.include_router(roadmaps_router)
api_router.include_router(hr_evidence_router)
api_router.include_router(assessments_router)
api_router.include_router(coding_router)
api_router.include_router(interviews_router)
api_router.include_router(candidate_reports_router)
api_router.include_router(job_postings_router)
api_router.include_router(applications_router)
api_router.include_router(notifications_router)
api_router.include_router(analytics_offers_router)
api_router.include_router(ai_jobs_dist_router)
