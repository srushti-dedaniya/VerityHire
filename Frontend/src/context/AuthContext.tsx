import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react'
import { registerAuthFailureHandler, setAccessToken } from '@/services/api/client'
import { authService } from '@/services/auth/authService'
import type {
  HRRegisterPayload,
  LoginPayload,
  MeResponse,
  RecruiterProfile,
  StudentProfile,
  StudentRegisterPayload,
  User,
  UserRole,
} from '@/types/auth'

interface AuthContextValue {
  user: User | null
  studentProfile: StudentProfile | null
  recruiterProfile: RecruiterProfile | null
  isAuthenticated: boolean
  isInitializing: boolean
  login: (payload: LoginPayload) => Promise<User>
  registerStudent: (payload: StudentRegisterPayload) => Promise<User>
  registerHR: (payload: HRRegisterPayload) => Promise<User>
  logout: () => Promise<void>
  refreshProfile: () => Promise<void>
  getDashboardPath: (role?: UserRole) => string
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function getDashboardPathForRole(role: UserRole): string {
  return role === 'HR' ? '/hr/dashboard' : '/student/dashboard'
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [studentProfile, setStudentProfile] = useState<StudentProfile | null>(null)
  const [recruiterProfile, setRecruiterProfile] = useState<RecruiterProfile | null>(null)
  const [isInitializing, setIsInitializing] = useState(true)
  const initPromiseRef = useRef<Promise<MeResponse> | null>(null)

  const clearSession = useCallback(() => {
    setAccessToken(null)
    setUser(null)
    setStudentProfile(null)
    setRecruiterProfile(null)
  }, [])

  const loadMe = useCallback(async () => {
    const me = await authService.getMe()
    setUser(me.user)
    setStudentProfile(me.student_profile)
    setRecruiterProfile(me.recruiter_profile)
    return me.user
  }, [])

  useEffect(() => {
    registerAuthFailureHandler(clearSession)
    return () => registerAuthFailureHandler(null)
  }, [clearSession])

  useEffect(() => {
    // Share a single in-flight refresh promise across React StrictMode remounts
    // so we never trigger duplicate refresh-token rotation AND always update
    // state on the live mounted component.
    if (!initPromiseRef.current) {
      initPromiseRef.current = authService.refresh().then(() => authService.getMe())
    }

    let active = true
    initPromiseRef.current
      .then((me) => {
        if (!active) return
        setUser(me.user)
        setStudentProfile(me.student_profile)
        setRecruiterProfile(me.recruiter_profile)
      })
      .catch(() => {
        if (!active) return
        clearSession()
      })
      .finally(() => {
        if (active) setIsInitializing(false)
      })

    return () => {
      active = false
    }
  }, [clearSession])

  const login = useCallback(
    async (payload: LoginPayload) => {
      const tokenResp = await authService.login(payload)
      setUser(tokenResp.user)
      return loadMe()
    },
    [loadMe],
  )

  const registerStudent = useCallback(
    async (payload: StudentRegisterPayload) => {
      const tokenResp = await authService.registerStudent(payload)
      setUser(tokenResp.user)
      return loadMe()
    },
    [loadMe],
  )

  const registerHR = useCallback(
    async (payload: HRRegisterPayload) => {
      const tokenResp = await authService.registerHR(payload)
      setUser(tokenResp.user)
      return loadMe()
    },
    [loadMe],
  )

  const logout = useCallback(async () => {
    try {
      await authService.logout()
    } finally {
      clearSession()
    }
  }, [clearSession])

  const refreshProfile = useCallback(async () => {
    await loadMe()
  }, [loadMe])

  const getDashboardPath = useCallback(
    (role?: UserRole) => getDashboardPathForRole(role ?? user?.role ?? 'STUDENT'),
    [user?.role],
  )

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      studentProfile,
      recruiterProfile,
      isAuthenticated: Boolean(user),
      isInitializing,
      login,
      registerStudent,
      registerHR,
      logout,
      refreshProfile,
      getDashboardPath,
    }),
    [
      user,
      studentProfile,
      recruiterProfile,
      isInitializing,
      login,
      registerStudent,
      registerHR,
      logout,
      refreshProfile,
      getDashboardPath,
    ],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used inside <AuthProvider>.')
  }
  return ctx
}
