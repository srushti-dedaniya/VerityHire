import { Navigate, Outlet } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { getDashboardPathForRole, useAuth } from '@/context/AuthContext'
import type { UserRole } from '@/types/auth'

interface RoleBasedRouteProps {
  allowedRoles: UserRole[]
}

export default function RoleBasedRoute({ allowedRoles }: RoleBasedRouteProps) {
  const { user, isInitializing } = useAuth()

  if (isInitializing) {
    return <FullPageLoader message="Checking workspace permissions…" />
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  if (!allowedRoles.includes(user.role)) {
    return <Navigate to={getDashboardPathForRole(user.role)} replace />
  }

  return <Outlet />
}
