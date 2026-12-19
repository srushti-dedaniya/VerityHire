import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'

import FullPageLoader from '@/components/common/FullPageLoader'
import AuthLayout from '@/layouts/AuthLayout'
import HRLayout from '@/layouts/HRLayout'
import PublicLayout from '@/layouts/PublicLayout'
import StudentLayout from '@/layouts/StudentLayout'

import ProtectedRoute from '@/routes/ProtectedRoute'
import RoleBasedRoute from '@/routes/RoleBasedRoute'

// Public & entry pages kept eager for instant initial load
import LandingPage from '@/pages/public/LandingPage'
import LoginPage from '@/pages/auth/LoginPage'
import RoleSelectionPage from '@/pages/auth/RoleSelectionPage'

// Lazy-loaded public & auth secondary routes
const AboutPage = lazy(() => import('@/pages/public/AboutPage'))
const ContactPage = lazy(() => import('@/pages/public/ContactPage'))
const FeaturesPage = lazy(() => import('@/pages/public/FeaturesPage'))
const NotFoundPage = lazy(() => import('@/pages/public/NotFoundPage'))

const ForgotPasswordPage = lazy(() => import('@/pages/auth/ForgotPasswordPage'))
const HRRegistrationPage = lazy(() => import('@/pages/auth/HRRegistrationPage'))
const ResetPasswordPage = lazy(() => import('@/pages/auth/ResetPasswordPage'))
const StudentRegistrationPage = lazy(() => import('@/pages/auth/StudentRegistrationPage'))

const NotificationsPage = lazy(() => import('@/pages/common/NotificationsPage'))

// Lazy-loaded Student Portal (isolates Monaco, Recharts & WebRTC from initial bundle)
const AnalysisHistory = lazy(() => import('@/pages/student/AnalysisHistory'))
const ApplicationTracker = lazy(() => import('@/pages/student/ApplicationTracker'))
const CertificateVerification = lazy(() => import('@/pages/student/CertificateVerification'))
const CodingAssessments = lazy(() => import('@/pages/student/CodingAssessments'))
const CodingWorkspace = lazy(() => import('@/pages/student/CodingWorkspace'))
const EvidenceDashboard = lazy(() => import('@/pages/student/EvidenceDashboard'))
const GitHubConnect = lazy(() => import('@/pages/student/GitHubConnect'))
const JDMatcher = lazy(() => import('@/pages/student/JDMatcher'))
const JobDiscovery = lazy(() => import('@/pages/student/JobDiscovery'))
const LearningRoadmap = lazy(() => import('@/pages/student/LearningRoadmap'))
const MyInterviews = lazy(() => import('@/pages/student/MyInterviews'))
const MyOffers = lazy(() => import('@/pages/student/MyOffers'))
const ProjectVerification = lazy(() => import('@/pages/student/ProjectVerification'))
const ResumeAnalysisResult = lazy(() => import('@/pages/student/ResumeAnalysisResult'))
const ResumeAnalyzer = lazy(() => import('@/pages/student/ResumeAnalyzer'))
const ResumeImprover = lazy(() => import('@/pages/student/ResumeImprover'))
const RoadmapDetails = lazy(() => import('@/pages/student/RoadmapDetails'))
const SavedJobs = lazy(() => import('@/pages/student/SavedJobs'))
const SkillDetails = lazy(() => import('@/pages/student/SkillDetails'))
const SkillGapAnalysis = lazy(() => import('@/pages/student/SkillGapAnalysis'))
const StudentDashboard = lazy(() => import('@/pages/student/StudentDashboard'))
const StudentInterviewFeedback = lazy(() => import('@/pages/student/InterviewFeedback'))
const StudentInterviewRoom = lazy(() => import('@/pages/student/InterviewRoom'))

// Lazy-loaded HR Portal
const AIJobAssistant = lazy(() => import('@/pages/hr/AIJobAssistant'))
const ApplicationReview = lazy(() => import('@/pages/hr/ApplicationReview'))
const AssessmentBuilder = lazy(() => import('@/pages/hr/AssessmentBuilder'))
const BatchResumeUpload = lazy(() => import('@/pages/hr/BatchResumeUpload'))
const CandidateComparison = lazy(() => import('@/pages/hr/CandidateComparison'))
const CandidateDetails = lazy(() => import('@/pages/hr/CandidateDetails'))
const CandidateRanking = lazy(() => import('@/pages/hr/CandidateRanking'))
const CompanyProfile = lazy(() => import('@/pages/hr/CompanyProfile'))
const CreateJob = lazy(() => import('@/pages/hr/CreateJob'))
const EvidenceReports = lazy(() => import('@/pages/hr/EvidenceReports'))
const HRDashboard = lazy(() => import('@/pages/hr/HRDashboard'))
const HRInterviewRoom = lazy(() => import('@/pages/hr/InterviewRoom'))
const InterviewScheduling = lazy(() => import('@/pages/hr/InterviewScheduling'))
const JobManagement = lazy(() => import('@/pages/hr/JobManagement'))
const OfferManagement = lazy(() => import('@/pages/hr/OfferManagement'))
const RecruitmentAnalytics = lazy(() => import('@/pages/hr/RecruitmentAnalytics'))
const RecruitmentPipeline = lazy(() => import('@/pages/hr/RecruitmentPipeline'))

export default function AppRoutes() {
  return (
    <Suspense fallback={<FullPageLoader message="Loading workspace…" />}>
      <Routes>
        {/* Public Portal */}
        <Route element={<PublicLayout />}>
          <Route path="/" element={<LandingPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/features" element={<FeaturesPage />} />
          <Route path="/contact" element={<ContactPage />} />
        </Route>

        {/* Authentication Flows */}
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RoleSelectionPage />} />
          <Route path="/select-role" element={<RoleSelectionPage />} />
          <Route path="/register/student" element={<StudentRegistrationPage />} />
          <Route path="/register/hr" element={<HRRegistrationPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
        </Route>

        {/* Student Portal (RBAC: STUDENT only) */}
        <Route element={<ProtectedRoute />}>
          <Route element={<RoleBasedRoute allowedRoles={['STUDENT']} />}>
            <Route path="/student" element={<StudentLayout />}>
              <Route index element={<Navigate to="/student/dashboard" replace />} />
              <Route path="dashboard" element={<StudentDashboard />} />
              <Route path="resume-analyzer" element={<ResumeAnalyzer />} />
              <Route path="analysis/:analysisId" element={<ResumeAnalysisResult />} />
              <Route path="history" element={<AnalysisHistory />} />
              <Route path="jd-matcher" element={<JDMatcher />} />
              <Route path="resume-improver" element={<ResumeImprover />} />
              <Route path="project-verification" element={<ProjectVerification />} />
              <Route path="github" element={<GitHubConnect />} />
              <Route path="certificates" element={<CertificateVerification />} />
              <Route path="evidence" element={<EvidenceDashboard />} />
              <Route path="skill-gap" element={<SkillGapAnalysis />} />
              <Route path="skills/:skillName" element={<SkillDetails />} />
              <Route path="roadmap" element={<LearningRoadmap />} />
              <Route path="roadmaps/:roadmapId" element={<RoadmapDetails />} />
              <Route path="coding-assessments" element={<CodingAssessments />} />
              <Route path="coding-assessments/:assignmentId" element={<CodingWorkspace />} />
              <Route path="interviews" element={<MyInterviews />} />
              <Route path="interviews/:interviewId/room" element={<StudentInterviewRoom />} />
              <Route path="interview-room" element={<StudentInterviewRoom />} />
              <Route path="interview-feedback" element={<StudentInterviewFeedback />} />
              <Route path="applications" element={<ApplicationTracker />} />
              <Route path="applications/:applicationId" element={<ApplicationTracker />} />
              <Route path="jobs" element={<JobDiscovery />} />
              <Route path="saved-jobs" element={<SavedJobs />} />
              <Route path="offers" element={<MyOffers />} />
              <Route path="notifications" element={<NotificationsPage />} />
            </Route>
          </Route>
        </Route>

        {/* HR Portal (RBAC: HR only) */}
        <Route element={<ProtectedRoute />}>
          <Route element={<RoleBasedRoute allowedRoles={['HR']} />}>
            <Route path="/hr" element={<HRLayout />}>
              <Route index element={<Navigate to="/hr/dashboard" replace />} />
              <Route path="dashboard" element={<HRDashboard />} />
              <Route path="company-profile" element={<CompanyProfile />} />
              <Route path="ai-job-assistant" element={<AIJobAssistant />} />
              <Route path="create-job" element={<CreateJob />} />
              <Route path="jobs" element={<JobManagement />} />
              <Route path="jobs/:jobId/pipeline" element={<RecruitmentPipeline />} />
              <Route path="applications/:applicationId" element={<ApplicationReview />} />
              <Route path="offers" element={<OfferManagement />} />
              <Route path="notifications" element={<NotificationsPage />} />
              <Route path="batch-upload" element={<BatchResumeUpload />} />
              <Route path="batches/:batchId/ranking" element={<CandidateRanking />} />
              <Route path="batches/:batchId/candidates/:candidateId" element={<CandidateDetails />} />
              <Route path="batches/:batchId/compare" element={<CandidateComparison />} />
              <Route path="candidate-ranking" element={<CandidateRanking />} />
              <Route path="candidates/:candidateId" element={<CandidateDetails />} />
              <Route path="candidate-comparison" element={<CandidateComparison />} />
              <Route path="evidence-reports" element={<EvidenceReports />} />
              <Route path="interviews" element={<InterviewScheduling />} />
              <Route path="interviews/:interviewId/room" element={<HRInterviewRoom />} />
              <Route path="assessment-builder" element={<AssessmentBuilder />} />
              <Route path="interview-room" element={<HRInterviewRoom />} />
              <Route path="analytics" element={<RecruitmentAnalytics />} />
            </Route>
          </Route>
        </Route>

        {/* Fallback */}
        <Route element={<PublicLayout />}>
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </Suspense>
  )
}
