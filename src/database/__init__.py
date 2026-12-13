"""SQLite database persistence package."""

from src.database.db_manager import (
    DEFAULT_DB_PATH,
    DatabaseError,
    DatabaseManager,
    DuplicatePhoneError,
)

__all__ = [
    "DEFAULT_DB_PATH",
    "DatabaseError",
    "DatabaseManager",
    "DuplicatePhoneError",
]
