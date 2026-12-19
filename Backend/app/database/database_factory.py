"""Database factory isolating backend selection from the rest of the app."""

from app.core.config import get_settings
from app.database.connections.mongodb import check_mongodb_connection
from app.database.connections.postgres import check_postgres_connection


def get_active_database_type() -> str:
    """Return the configured active database engine name."""
    return get_settings().database_type


def check_database_health() -> dict[str, object]:
    """Check connectivity for the selected database engine."""
    db_type = get_active_database_type()
    if db_type == "postgresql":
        connected, detail = check_postgres_connection()
    elif db_type == "mongodb":
        connected, detail = check_mongodb_connection()
    else:
        connected, detail = False, f"Unsupported DATABASE_TYPE: {db_type}"

    return {
        "type": db_type,
        "connected": connected,
        "detail": detail,
    }
