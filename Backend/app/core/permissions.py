"""Role-based access control (RBAC) definitions for VerityHire."""

from enum import Enum


class UserRole(str, Enum):
    """Supported primary portal roles persisted in PostgreSQL."""

    STUDENT = "STUDENT"
    HR = "HR"


ROLE_PERMISSIONS: dict[UserRole, frozenset[str]] = {
    UserRole.STUDENT: frozenset(
        {
            "student:dashboard:read",
            "student:profile:read",
            "student:profile:write",
            "user:self:read",
            "user:self:write",
            "resume:own:read",
            "resume:own:write",
            "assessment:own:read",
            "interview:own:read",
        }
    ),
    UserRole.HR: frozenset(
        {
            "hr:dashboard:read",
            "hr:profile:read",
            "hr:profile:write",
            "user:self:read",
            "user:self:write",
            "company:own:read",
            "company:own:write",
            "job:own:write",
            "candidate:authorized:read",
            "interview:manage",
        }
    ),
}


def has_permission(role: UserRole, permission: str) -> bool:
    """Check whether a role grants the named permission."""
    return permission in ROLE_PERMISSIONS.get(role, frozenset())
