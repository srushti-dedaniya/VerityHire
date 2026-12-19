export interface DimensionScore {
  score: number | null
  base_weight: number
  effective_weight: number
  applicable: boolean
  explanation: string
}

export interface SkillEvidenceItem {
  id: string
  skill_name: string
  requirement_type: 'mandatory' | 'preferred' | 'optional' | string
  evidence_text: string | null
  resume_section: string | null
  match_status: 'supported' | 'mentioned' | 'external_verification_pending' | 'not_found' | string
  confidence: number
  score_contribution: number
  explanation: string | null
}

export interface ResumeIssueItem {
  id: string
  issue_type: string
  severity: 'low' | 'medium' | 'high' | string
  description: string
  suggested_improvement: string
}

export interface ImprovementSuggestion {
  id: string
  section: string
  current_content: string
  issue: string
  why_weak: string
  recommendation: string
  improved_example: string
  status: 'pending' | 'accepted' | 'rejected' | string
}

export interface UploadedResume {
  id: string
  original_filename: string
  file_type: 'pdf' | 'docx' | string
  file_size: number
  file_hash: string
  parsing_status: 'parsed' | 'ocr_required' | 'failed' | string
  parsing_error: string | null
  extraction_confidence: number | null
  is_duplicate?: boolean
  created_at: string
}

export interface QualityBreakdown {
  overall_quality_score: number
  formatting_score: number
  readability_score: number
  structure_score: number
  completeness_score: number
  page_count: number
  word_count: number
  estimated_columns: number
  present_sections: string[]
  missing_sections: string[]
  layout_notes: string[]
}

export interface AnalysisDetail {
  id: string
  resume_id: string
  job_description_id: string
  resume_filename: string
  candidate_name: string
  candidate_email: string | null
  job_title: string
  company_name: string | null
  match_score: number
  resume_quality_score: number
  evidence_coverage_score: number
  score_breakdown: {
    dimensions: Record<string, DimensionScore>
    normalization_applied?: boolean
    embedding_model?: string
    mandatory_coverage?: { matched: number; total: number; percent: number }
    quality?: QualityBreakdown
    disclaimer?: string
  }
  strengths: string[]
  weaknesses: string[]
  recommendations: ImprovementSuggestion[]
  processing_status: string
  model_version: string
  created_at: string
  skill_evidence: SkillEvidenceItem[]
  issues: ResumeIssueItem[]
  interview_discussion_areas?: string[]
  candidate_id?: string
  batch_id?: string
}

export interface AnalysisHistoryItem {
  id: string
  resume_id: string
  resume_filename: string
  job_title: string
  match_score: number
  resume_quality_score: number
  evidence_coverage_score: number
  processing_status: string
  model_version: string
  created_at: string
}

export interface BatchSummary {
  id: string
  title: string
  job_title: string
  job_description_id?: string
  status: string
  total_resumes: number
  processed_resumes: number
  failed_resumes: number
  highest_score?: number
  average_score?: number
  created_at?: string
}

export interface CandidateRow {
  rank?: number
  candidate_id: string
  resume_id: string
  analysis_id: string | null
  candidate_name: string
  candidate_email: string | null
  processing_status: string
  error_message: string | null
  match_score: number
  resume_quality_score: number
  evidence_coverage_score: number
  skills_score: number | null
  experience_score: number | null
  projects_score: number | null
  education_score: number | null
  semantic_score: number | null
  mandatory_matched: number
  mandatory_total: number
  matched_skills: string[]
  missing_skills: string[]
  missing_mandatory_skills: string[]
}

export interface BatchResultsResponse {
  batch: BatchSummary
  total: number
  page: number
  page_size: number
  items: CandidateRow[]
}
