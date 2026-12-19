import { Navigate, Route, Routes } from 'react-router-dom'

import AuthLayout from '@/layouts/AuthLayout'
import HRLayout from '@/layouts/HRLayout'
import PublicLayout from '@/layouts/PublicLayout'
import StudentLayout from '@/layouts/StudentLayout'

import ProtectedRoute from '@/routes/ProtectedRoute'
import RoleBasedRoute from '@/routes/RoleBasedRoute'

import AboutPage from '@/pages/public/AboutPage'
import ContactPage from '@/pages/public/ContactPage'
import FeaturesPage from '@/pages/public/FeaturesPage'
import LandingPage from '@/pages/public/LandingPage'
import NotFoundPage from '@/pages/public/NotFoundPage'

import ForgotPasswordPage from '@/pages/auth/ForgotPasswordPage'
import HRRegistrationPage from '@/pages/auth/HRRegistrationPage'
import LoginPage from '@/pages/auth/LoginPage'
import ResetPasswordPage from '@/pages/auth/ResetPasswordPage'
import RoleSelectionPage from '@/pages/auth/RoleSelectionPage'
import StudentRegistrationPage from '@/pages/auth/StudentRegistrationPage'

import AnalysisHistory from '@/pages/student/AnalysisHistory'
import ApplicationTracker from '@/pages/student/ApplicationTracker'
import CertificateVerification from '@/pages/student/CertificateVerification'
import CodingAssessments from '@/pages/student/CodingAssessments'
import CodingWorkspace from '@/pages/student/CodingWorkspace'
import EvidenceDashboard from '@/pages/student/EvidenceDashboard'
import GitHubConnect from '@/pages/student/GitHubConnect'
import JDMatcher from '@/pages/student/JDMatcher'
import LearningRoadmap from '@/pages/student/LearningRoadmap'
import MyInterviews from '@/pages/student/MyInterviews'
import ProjectVerification from '@/pages/student/ProjectVerification'
import ResumeAnalysisResult from '@/pages/student/ResumeAnalysisResult'
import ResumeAnalyzer from '@/pages/student/ResumeAnalyzer'
import ResumeImprover from '@/pages/student/ResumeImprover'
import RoadmapDetails from '@/pages/student/RoadmapDetails'
import SkillDetails from '@/pages/student/SkillDetails'
import SkillGapAnalysis from '@/pages/student/SkillGapAnalysis'
import StudentDashboard from '@/pages/student/StudentDashboard'
import StudentInterviewFeedback from '@/pages/student/InterviewFeedback'
import StudentInterviewRoom from '@/pages/student/InterviewRoom'

import AssessmentBuilder from '@/pages/hr/AssessmentBuilder'
import BatchResumeUpload from '@/pages/hr/BatchResumeUpload'
import CandidateComparison from '@/pages/hr/CandidateComparison'
import CandidateDetails from '@/pages/hr/CandidateDetails'
import CandidateRanking from '@/pages/hr/CandidateRanking'
import CompanyProfile from '@/pages/hr/CompanyProfile'
import CreateJob from '@/pages/hr/CreateJob'
import EvidenceReports from '@/pages/hr/EvidenceReports'
import HRDashboard from '@/pages/hr/HRDashboard'
import HRInterviewRoom from '@/pages/hr/InterviewRoom'
import InterviewScheduling from '@/pages/hr/InterviewScheduling'
import RecruitmentAnalytics from '@/pages/hr/RecruitmentAnalytics'

export default function AppRoutes() {
  return (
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
            <Route path="create-job" element={<CreateJob />} />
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
  )
}
