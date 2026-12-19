export interface ProficiencyEstimate {
  level: string
  confidence: number
  reasoning: string
  source_count: number
  missing_information: string
}

export interface LearningResource {
  title: string
  provider: string
  url: string | null
  resource_type: string
  cost: string
  verified_resource: boolean
  skill?: string
}

export interface SkillGapItem {
  skill_name: string
  requirement_type: string
  category: string
  proficiency: ProficiencyEstimate
  resume_status: string
  resume_evidence: string | null
  external_verification_status: string
  related_skills_owned: string[]
  next_action: string
  resources: LearningResource[]
}

export interface SkillGapAnalysisRecord {
  id: string
  target_role: string
  required_skills: SkillGapItem[]
  demonstrated_skills: SkillGapItem[]
  partially_matched_skills: SkillGapItem[]
  missing_skills: SkillGapItem[]
  additional_skills: Array<{ skill_name: string; category: string; proficiency: ProficiencyEstimate; resume_status: string }>
  summary_stats: {
    total_required: number
    strong_count: number
    demonstrated_count: number
    mentioned_only_count: number
    partial_count: number
    missing_mandatory_count: number
    missing_preferred_count: number
    external_evidence_count: number
    additional_count: number
  }
  created_at: string
}

export interface GitHubAccountInfo {
  connected: boolean
  oauth_configured: boolean
  account: {
    github_username: string
    avatar_url: string | null
    profile_url: string | null
    scopes: string
    connected_at: string
    last_synced_at: string | null
  } | null
}

export interface VerifiedRepositoryItem {
  id: string
  repository_name: string
  repository_url: string
  description: string | null
  primary_language: string | null
  is_private: boolean
  stars_count: number
  forks_count: number
  topics: string[]
  readme_summary: string | null
  detected_technologies: string[]
  verification_status: string
  shared_with_hr: boolean
  last_checked_at: string
}

export interface ProjectEvidenceItem {
  id: string
  project_title: string | null
  project_url: string
  source_type: string
  extracted_information: {
    http_status?: number | null
    reachable?: boolean
    page_title?: string | null
    page_description?: string | null
    detected_technologies?: string[]
    note?: string
  }
  verification_status: string
  shared_with_hr: boolean
  created_at: string
}

export interface CertificateEvidenceItem {
  id: string
  certificate_name: string
  issuer: string | null
  certificate_id: string | null
  issue_date: string | null
  expiry_date: string | null
  verification_url: string | null
  verification_status: string
  related_skills: string[]
  shared_with_hr: boolean
  created_at: string
}

export interface UnifiedEvidenceItem {
  id: string
  source: 'github' | 'project' | 'certificate' | 'resume'
  title: string
  url: string | null
  skills: string[]
  status: string
  summary: string
  last_checked_at: string
  shared_with_hr: boolean
}

export interface RoadmapTaskItem {
  id: string
  skill_name: string
  title: string
  description: string
  task_type: string
  resource_links: LearningResource[]
  estimated_duration_minutes: number
  status: 'pending' | 'in_progress' | 'completed'
  completed_at: string | null
  notes: string | null
}

export interface RoadmapWeekItem {
  id: string
  week_number: number
  title: string
  description: string | null
  completion_status: string
  tasks: RoadmapTaskItem[]
}

export interface RoadmapProgressSummary {
  roadmap_id: string
  total_tasks: number
  completed_tasks: number
  in_progress_tasks: number
  overall_percent: number
  weeks: Array<{ week_number: number; title: string; total: number; completed: number; percent: number }>
  notes_count: number
}

export interface LearningRoadmapRecord {
  id: string
  title: string
  target_role: string
  duration_weeks: number
  daily_learning_minutes: number
  status: string
  created_at: string
  progress: RoadmapProgressSummary
  weeks?: RoadmapWeekItem[]
}

export interface HRCandidateEvidence {
  candidate_id: string
  candidate_name: string
  resume_supported_skills: Array<{ skill_name: string; section: string | null; evidence_text: string | null; confidence: number }>
  declared_skills_only: string[]
  missing_skills: Array<{ skill_name: string; requirement_type: string }>
  shared_github_evidence: Array<{ repository_name: string; repository_url: string; detected_technologies: string[]; verification_status: string }>
  shared_project_evidence: Array<{ project_title: string | null; project_url: string; verification_status: string }>
  shared_certificate_evidence: Array<{ certificate_name: string; issuer: string | null; verification_status: string }>
  privacy_note: string
}
