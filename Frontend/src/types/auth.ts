export type UserRole = 'STUDENT' | 'HR'

export interface User {
  id: string
  full_name: string
  email: string
  role: UserRole
  is_active: boolean
  is_verified: boolean
  profile_image: string | null
  created_at: string
  updated_at: string
  last_login: string | null
}

export interface StudentProfile {
  id: string
  user_id: string
  university_name: string | null
  college_name: string | null
  degree: string | null
  department: string | null
  graduation_year: number | null
  current_year: number | null
  semester: number | null
  location: string | null
  phone_number: string | null
  linkedin_url: string | null
  github_url: string | null
  portfolio_url: string | null
  bio: string | null
  created_at: string
  updated_at: string
}

export interface RecruiterProfile {
  id: string
  user_id: string
  company_id: string | null
  company_name: string
  company_website: string | null
  company_description: string | null
  company_size: string | null
  industry: string | null
  designation: string | null
  department: string | null
  location: string | null
  phone_number: string | null
  linkedin_url: string | null
  created_at: string
  updated_at: string
}

export interface AuthTokenResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface MeResponse {
  user: User
  student_profile: StudentProfile | null
  recruiter_profile: RecruiterProfile | null
}

export interface LoginPayload {
  email: string
  password: string
  remember_me: boolean
}

export interface StudentRegisterPayload {
  full_name: string
  email: string
  password: string
  confirm_password: string
  university_name: string
  college_name?: string
  degree: string
  department: string
  graduation_year: number
}

export interface HRRegisterPayload {
  full_name: string
  email: string
  password: string
  confirm_password: string
  company_name: string
  company_website?: string
  designation: string
  industry: string
}
