"""MongoDB connection adapter placeholder.

PostgreSQL is the selected primary database for VerityHire.
This module is kept isolated so MongoDB support can be enabled via
DATABASE_TYPE=mongodb and MONGODB_URL without changing business logic.
"""

from app.core.config import get_settings


def check_mongodb_connection() -> tuple[bool, str]:
    """Report status for the optional MongoDB adapter without requiring pymongo."""
    settings = get_settings()
    if not settings.mongodb_url:
        return False, "MONGODB_URL is not configured."
    return False, "MongoDB adapter is reserved; PostgreSQL is the active selected database."
