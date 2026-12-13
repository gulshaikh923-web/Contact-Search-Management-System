"""SQLite database manager for the Contact Search Management System.

Handles SQLite connection lifecycle, schema initialization, parameterized
CRUD operations, search queries, duplicate phone validation, and error mapping.
"""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator, List, Optional, Union

from src.models.contact import Contact
from src.models.validation import normalize_category


DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "contacts.db"


class DatabaseError(Exception):
    """Raised when an unexpected SQLite database error occurs."""


class DuplicatePhoneError(DatabaseError):
    """Raised when attempting to store a phone number that already exists."""


class DatabaseManager:
    """Handles persistent storage of contacts using SQLite."""

    def __init__(self, db_path: Optional[Union[Path, str]] = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.initialize_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a SQLite connection with row mapping and guaranteed cleanup."""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to connect to database: {exc}") from exc

        try:
            with conn:
                yield conn
        except sqlite3.IntegrityError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError(f"Database operation failed: {exc}") from exc
        finally:
            conn.close()

    @staticmethod
    def _row_to_contact(row: sqlite3.Row) -> Contact:
        """Convert a SQLite row into a Contact model instance."""
        keys = row.keys()
        is_favorite = bool(row["is_favorite"]) if "is_favorite" in keys else False
        category = (row["category"] or "General") if "category" in keys else "General"
        return Contact(
            contact_id=row["id"],
            name=row["name"],
            phone=row["phone"],
            email=row["email"] or "",
            address=row["address"] or "",
            category=category,
            is_favorite=is_favorite,
            created_at=row["created_at"],
        )

    @staticmethod
    def _validate_required_text(value: str, field_name: str) -> str:
        """Normalize and validate non-empty string fields."""
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be a string.")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(f"{field_name} cannot be empty.")
        return cleaned

    @staticmethod
    def _escape_like(value: str) -> str:
        """Escape SQL LIKE wildcard characters so user input matches literally."""
        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    def initialize_schema(self) -> None:
        """Create the contacts, favorites, and contact_categories tables if missing."""
        create_contacts_sql = """
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL DEFAULT '',
            address TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );
        """
        create_favorites_sql = """
        CREATE TABLE IF NOT EXISTS favorites (
            contact_id INTEGER PRIMARY KEY,
            added_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (contact_id) REFERENCES contacts(id) ON DELETE CASCADE
        );
        """
        create_categories_sql = """
        CREATE TABLE IF NOT EXISTS contact_categories (
            contact_id INTEGER PRIMARY KEY,
            category TEXT NOT NULL DEFAULT 'General',
            FOREIGN KEY (contact_id) REFERENCES contacts(id) ON DELETE CASCADE
        );
        """
        with self._connect() as conn:
            conn.execute(create_contacts_sql)
            conn.execute(create_favorites_sql)
            conn.execute(create_categories_sql)

    def add_contact(
        self,
        name: str,
        phone: str,
        email: str = "",
        address: str = "",
        category: str = "General",
        is_favorite: bool = False,
    ) -> Contact:
        """Insert a new contact and return the saved Contact record."""
        clean_name = self._validate_required_text(name, "Name")
        clean_phone = self._validate_required_text(phone, "Phone")
        clean_email = (email or "").strip()
        clean_address = (address or "").strip()
        clean_category = normalize_category(category)

        insert_sql = """
        INSERT INTO contacts (name, phone, email, address)
        VALUES (?, ?, ?, ?);
        """
        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    insert_sql,
                    (clean_name, clean_phone, clean_email, clean_address),
                )
                new_id = cursor.lastrowid
                if new_id is not None:
                    conn.execute(
                        "INSERT OR REPLACE INTO contact_categories (contact_id, category) VALUES (?, ?);",
                        (new_id, clean_category),
                    )
                    if is_favorite:
                        conn.execute(
                            "INSERT OR IGNORE INTO favorites (contact_id) VALUES (?);",
                            (new_id,),
                        )
        except sqlite3.IntegrityError as exc:
            if "phone" in str(exc).lower() or "unique" in str(exc).lower():
                raise DuplicatePhoneError(
                    f"A contact with phone number '{clean_phone}' already exists."
                ) from exc
            raise DatabaseError(f"Integrity error while adding contact: {exc}") from exc

        created = self.get_contact_by_id(new_id)
        if created is None:
            raise DatabaseError("Contact was inserted but could not be retrieved.")
        return created

    def get_all_contacts(self) -> List[Contact]:
        """Return all contacts ordered alphabetically by name, then id."""
        query_sql = """
        SELECT
            c.id,
            c.name,
            c.phone,
            c.email,
            c.address,
            c.created_at,
            COALESCE(cat.category, 'General') AS category,
            CASE WHEN f.contact_id IS NOT NULL THEN 1 ELSE 0 END AS is_favorite
        FROM contacts c
        LEFT JOIN favorites f ON f.contact_id = c.id
        LEFT JOIN contact_categories cat ON cat.contact_id = c.id
        ORDER BY LOWER(c.name) ASC, c.id ASC;
        """
        with self._connect() as conn:
            rows = conn.execute(query_sql).fetchall()
        return [self._row_to_contact(row) for row in rows]

    def get_favorite_contacts(self) -> List[Contact]:
        """Return all contacts marked as favourites ordered alphabetically."""
        query_sql = """
        SELECT
            c.id,
            c.name,
            c.phone,
            c.email,
            c.address,
            c.created_at,
            COALESCE(cat.category, 'General') AS category,
            1 AS is_favorite
        FROM contacts c
        INNER JOIN favorites f ON f.contact_id = c.id
        LEFT JOIN contact_categories cat ON cat.contact_id = c.id
        ORDER BY LOWER(c.name) ASC, c.id ASC;
        """
        with self._connect() as conn:
            rows = conn.execute(query_sql).fetchall()
        return [self._row_to_contact(row) for row in rows]

    def get_contact_by_id(self, contact_id: int) -> Optional[Contact]:
        """Return a single contact by its primary key, or None if not found."""
        if isinstance(contact_id, bool) or not isinstance(contact_id, int) or contact_id <= 0:
            raise ValueError("contact_id must be a positive integer.")

        query_sql = """
        SELECT
            c.id,
            c.name,
            c.phone,
            c.email,
            c.address,
            c.created_at,
            COALESCE(cat.category, 'General') AS category,
            CASE WHEN f.contact_id IS NOT NULL THEN 1 ELSE 0 END AS is_favorite
        FROM contacts c
        LEFT JOIN favorites f ON f.contact_id = c.id
        LEFT JOIN contact_categories cat ON cat.contact_id = c.id
        WHERE c.id = ?;
        """
        with self._connect() as conn:
            row = conn.execute(query_sql, (contact_id,)).fetchone()
        return self._row_to_contact(row) if row is not None else None

    def update_contact(
        self,
        contact_id: int,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        address: Optional[str] = None,
        category: Optional[str] = None,
        is_favorite: Optional[bool] = None,
    ) -> Optional[Contact]:
        """Update an existing contact and return it, or None if not found."""
        existing = self.get_contact_by_id(contact_id)
        if existing is None:
            return None

        updated_name = (
            self._validate_required_text(name, "Name")
            if name is not None
            else existing.name
        )
        updated_phone = (
            self._validate_required_text(phone, "Phone")
            if phone is not None
            else existing.phone
        )
        updated_email = email.strip() if email is not None else existing.email
        updated_address = address.strip() if address is not None else existing.address
        updated_category = (
            normalize_category(category)
            if category is not None
            else existing.category
        )

        update_sql = """
        UPDATE contacts
        SET name = ?, phone = ?, email = ?, address = ?
        WHERE id = ?;
        """
        try:
            with self._connect() as conn:
                conn.execute(
                    update_sql,
                    (updated_name, updated_phone, updated_email, updated_address, contact_id),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO contact_categories (contact_id, category) VALUES (?, ?);",
                    (contact_id, updated_category),
                )
                if is_favorite is True:
                    conn.execute(
                        "INSERT OR IGNORE INTO favorites (contact_id) VALUES (?);",
                        (contact_id,),
                    )
                elif is_favorite is False:
                    conn.execute(
                        "DELETE FROM favorites WHERE contact_id = ?;",
                        (contact_id,),
                    )
        except sqlite3.IntegrityError as exc:
            if "phone" in str(exc).lower() or "unique" in str(exc).lower():
                raise DuplicatePhoneError(
                    f"A contact with phone number '{updated_phone}' already exists."
                ) from exc
            raise DatabaseError(f"Integrity error while updating contact: {exc}") from exc

        return self.get_contact_by_id(contact_id)

    def set_favorite(self, contact_id: int, is_favorite: bool) -> Optional[Contact]:
        """Update only the favourite flag of a contact."""
        return self.update_contact(contact_id=contact_id, is_favorite=is_favorite)

    def delete_contact(self, contact_id: int) -> bool:
        """Delete a contact by id. Returns True if deleted, False if not found."""
        if isinstance(contact_id, bool) or not isinstance(contact_id, int) or contact_id <= 0:
            raise ValueError("contact_id must be a positive integer.")

        delete_sql = "DELETE FROM contacts WHERE id = ?;"
        with self._connect() as conn:
            cursor = conn.execute(delete_sql, (contact_id,))
            return cursor.rowcount > 0

    def search_contact(self, query: str) -> List[Contact]:
        """Search contacts by name, phone, email, or address using parameterized LIKE."""
        if not isinstance(query, str):
            raise ValueError("Search query must be a string.")
        cleaned = query.strip()
        if not cleaned:
            return []

        pattern = f"%{self._escape_like(cleaned)}%"
        search_sql = """
        SELECT
            c.id,
            c.name,
            c.phone,
            c.email,
            c.address,
            c.created_at,
            COALESCE(cat.category, 'General') AS category,
            CASE WHEN f.contact_id IS NOT NULL THEN 1 ELSE 0 END AS is_favorite
        FROM contacts c
        LEFT JOIN favorites f ON f.contact_id = c.id
        LEFT JOIN contact_categories cat ON cat.contact_id = c.id
        WHERE c.name LIKE ? ESCAPE '\\'
           OR c.phone LIKE ? ESCAPE '\\'
           OR c.email LIKE ? ESCAPE '\\'
           OR c.address LIKE ? ESCAPE '\\'
        ORDER BY LOWER(c.name) ASC, c.id ASC;
        """
        with self._connect() as conn:
            rows = conn.execute(
                search_sql,
                (pattern, pattern, pattern, pattern),
            ).fetchall()
        return [self._row_to_contact(row) for row in rows]

    def backup_database(self, backup_path: Union[Path, str]) -> Path:
        """Create a consistent SQLite backup copy at `backup_path`."""
        target = Path(backup_path)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with self._connect() as source_conn:
                dest_conn = sqlite3.connect(target)
                try:
                    source_conn.backup(dest_conn)
                finally:
                    dest_conn.close()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Database backup failed: {exc}") from exc
        return target

    def restore_database(self, backup_path: Union[Path, str]) -> None:
        """Validate a SQLite backup file and restore it into the active database."""
        source = Path(backup_path)
        if not source.exists() or not source.is_file():
            raise ValueError("Selected backup file does not exist.")
        if source.resolve() == self.db_path.resolve():
            raise ValueError("Cannot restore database from the currently active database file.")

        try:
            source_conn = sqlite3.connect(source)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Could not open backup file: {exc}") from exc

        try:
            # Verify the backup is a valid SQLite DB with expected contacts table
            table_check = source_conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='contacts';"
            ).fetchone()
            if table_check is None:
                raise ValueError("Invalid backup file: 'contacts' table was not found.")

            cols = {
                row[1]
                for row in source_conn.execute("PRAGMA table_info(contacts);").fetchall()
            }
            required_cols = {"id", "name", "phone", "email", "address", "created_at"}
            if not required_cols.issubset(cols):
                raise ValueError("Invalid backup file: contacts schema does not match.")

            dest_conn = sqlite3.connect(self.db_path)
            try:
                source_conn.backup(dest_conn)
            finally:
                dest_conn.close()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Database restore failed: {exc}") from exc
        finally:
            source_conn.close()

        # Ensure supporting tables (favorites, contact_categories) exist after restore
        self.initialize_schema()
