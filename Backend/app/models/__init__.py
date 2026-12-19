"""SQLAlchemy ORM model exports for Alembic metadata discovery."""

from app.database.connections.postgres import Base
from app.models.application import ApplicationStatusHistory, HRApplicationNote, JobApplication
from app.models.assessment import (
    Assessment,
    AssessmentAssignment,
    AssessmentQuestion,
    AssessmentSession,
    AssessmentTestCase,
)
from app.models.audit_log import AuditLog
from app.models.batch_screening import BatchScreening
from app.models.candidate_match import CandidateAnalysis
from app.models.coding_submission import AssessmentIntegrityEvent, CodeSubmission, TestCaseResult
from app.models.company import Company
from app.models.github_evidence import GitHubConnection, OAuthState, VerifiedRepository
from app.models.interview import Interview, InterviewConsent, InterviewParticipant, InterviewQuestion
from app.models.interview_report import (
    CandidateAssessmentSummary,
    InterviewEvaluation,
    InterviewTranscript,
)
from app.models.job import JobDescription
from app.models.job_distribution import (
    ExternalApplicationSource,
    ExternalJobPosting,
    ExternalPostingHistory,
    HRPlatformConnection,
    JobDescriptionGeneration,
    JobDistributionRecommendation,
    RecruitmentPlatform,
)
from app.models.job_offer import JobOffer, OfferStatusHistory
from app.models.job_posting import JobPosting, SavedJob
from app.models.learning_roadmap import LearningRoadmap, RoadmapProgress, RoadmapTask, RoadmapWeek
from app.models.notification import Notification, NotificationPreference
from app.models.password_reset_token import PasswordResetToken
from app.models.project_certificate_evidence import CertificateEvidence, ProjectEvidence
from app.models.recording import InterviewRecording
from app.models.recruiter_profile import RecruiterProfile
from app.models.refresh_token import RefreshToken
from app.models.resume import Resume
from app.models.resume_analysis import Analysis
from app.models.resume_issue import ResumeIssue
from app.models.skill_evidence import SkillEvidence
from app.models.skill_gap import SkillGapAnalysis
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.models.user_session import UserSession

__all__ = [
    "Base",
    "User",
    "Company",
    "StudentProfile",
    "RecruiterProfile",
    "UserSession",
    "RefreshToken",
    "PasswordResetToken",
    "AuditLog",
    "Resume",
    "JobDescription",
    "Analysis",
    "BatchScreening",
    "CandidateAnalysis",
    "SkillEvidence",
    "ResumeIssue",
    "SkillGapAnalysis",
    "OAuthState",
    "GitHubConnection",
    "VerifiedRepository",
    "ProjectEvidence",
    "CertificateEvidence",
    "LearningRoadmap",
    "RoadmapWeek",
    "RoadmapTask",
    "RoadmapProgress",
    "Assessment",
    "AssessmentQuestion",
    "AssessmentTestCase",
    "AssessmentAssignment",
    "AssessmentSession",
    "CodeSubmission",
    "TestCaseResult",
    "AssessmentIntegrityEvent",
    "Interview",
    "InterviewParticipant",
    "InterviewConsent",
    "InterviewQuestion",
    "InterviewRecording",
    "InterviewTranscript",
    "InterviewEvaluation",
    "CandidateAssessmentSummary",
    "JobPosting",
    "SavedJob",
    "JobApplication",
    "ApplicationStatusHistory",
    "HRApplicationNote",
    "Notification",
    "NotificationPreference",
    "JobOffer",
    "OfferStatusHistory",
    "JobDescriptionGeneration",
    "RecruitmentPlatform",
    "HRPlatformConnection",
    "JobDistributionRecommendation",
    "ExternalJobPosting",
    "ExternalPostingHistory",
    "ExternalApplicationSource",
]
