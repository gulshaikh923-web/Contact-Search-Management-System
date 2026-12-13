"""Unit tests for the SQLite DatabaseManager and ContactService backend."""

from pathlib import Path
import sqlite3
import tempfile
import unittest

from src.database.db_manager import DatabaseError, DatabaseManager, DuplicatePhoneError
from src.services.contact_service import ContactService


class TestDatabaseManager(unittest.TestCase):
    """Test cases for SQLite schema, CRUD operations, search, and error handling."""

    def setUp(self) -> None:
        """Create an isolated temporary SQLite database for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_contacts.db"
        self.db = DatabaseManager(db_path=self.db_path)

    def tearDown(self) -> None:
        """Clean up temporary directory after each test."""
        self.temp_dir.cleanup()

    def test_schema_creates_contacts_table_with_expected_columns(self) -> None:
        """Database initialization creates contacts table with required columns."""
        self.assertTrue(self.db_path.exists())
        conn = sqlite3.connect(self.db_path)
        try:
            columns = conn.execute("PRAGMA table_info(contacts);").fetchall()
        finally:
            conn.close()

        column_names = [col[1] for col in columns]
        self.assertEqual(
            column_names,
            ["id", "name", "phone", "email", "address", "created_at"],
        )
        # id should be primary key (pk flag == 1)
        id_col = [col for col in columns if col[1] == "id"][0]
        self.assertEqual(id_col[5], 1)

    def test_add_contact_persists_and_returns_contact(self) -> None:
        """add_contact trims whitespace, persists fields, and sets id and created_at."""
        contact = self.db.add_contact(
            name="  Ghulam Qadir  ",
            phone=" 0300-1112233 ",
            email=" ghulam@example.com ",
            address=" Lahore, Pakistan ",
        )

        self.assertIsNotNone(contact.contact_id)
        self.assertEqual(contact.id, contact.contact_id)
        self.assertEqual(contact.name, "Ghulam Qadir")
        self.assertEqual(contact.phone, "0300-1112233")
        self.assertEqual(contact.email, "ghulam@example.com")
        self.assertEqual(contact.address, "Lahore, Pakistan")
        self.assertIsNotNone(contact.created_at)

    def test_add_contact_duplicate_phone_raises_error(self) -> None:
        """Inserting a duplicate phone number raises DuplicatePhoneError."""
        self.db.add_contact(name="Alice", phone="0300-9998887")
        with self.assertRaises(DuplicatePhoneError):
            self.db.add_contact(name="Bob", phone="0300-9998887")

    def test_add_contact_empty_required_fields_raises_value_error(self) -> None:
        """Empty or whitespace-only name or phone raises ValueError."""
        with self.assertRaises(ValueError):
            self.db.add_contact(name="   ", phone="0300-1234567")
        with self.assertRaises(ValueError):
            self.db.add_contact(name="Alice", phone="   ")

    def test_get_all_contacts_returns_sorted_list(self) -> None:
        """get_all_contacts returns all contacts sorted alphabetically by name."""
        self.assertEqual(self.db.get_all_contacts(), [])

        self.db.add_contact(name="Zain", phone="0301-1111111")
        self.db.add_contact(name="Ali", phone="0302-2222222")
        self.db.add_contact(name="bilal", phone="0303-3333333")

        contacts = self.db.get_all_contacts()
        self.assertEqual([c.name for c in contacts], ["Ali", "bilal", "Zain"])

    def test_get_contact_by_id(self) -> None:
        """get_contact_by_id returns matching Contact, None if missing, or ValueError if invalid."""
        created = self.db.add_contact(name="Gul Mohammad", phone="0312-4445566")
        fetched = self.db.get_contact_by_id(created.contact_id)  # type: ignore[arg-type]

        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.name, "Gul Mohammad")  # type: ignore[union-attr]
        self.assertEqual(fetched.phone, "0312-4445566")  # type: ignore[union-attr]
        self.assertIsNone(self.db.get_contact_by_id(9999))

        with self.assertRaises(ValueError):
            self.db.get_contact_by_id(0)
        with self.assertRaises(ValueError):
            self.db.get_contact_by_id(True)  # type: ignore[arg-type]

    def test_update_contact_partial_and_full(self) -> None:
        """update_contact updates provided fields while preserving unspecified fields."""
        created = self.db.add_contact(
            name="Sara",
            phone="0300-5550001",
            email="sara@example.com",
            address="Karachi",
        )

        updated = self.db.update_contact(
            created.contact_id,  # type: ignore[arg-type]
            name="Sara Khan",
            address="Islamabad",
        )
        self.assertIsNotNone(updated)
        self.assertEqual(updated.name, "Sara Khan")  # type: ignore[union-attr]
        self.assertEqual(updated.phone, "0300-5550001")  # type: ignore[union-attr]
        self.assertEqual(updated.email, "sara@example.com")  # type: ignore[union-attr]
        self.assertEqual(updated.address, "Islamabad")  # type: ignore[union-attr]

        # Non-existent ID returns None
        self.assertIsNone(self.db.update_contact(9999, name="Ghost"))

    def test_update_contact_duplicate_phone_raises_error(self) -> None:
        """Updating a contact's phone to another contact's phone raises DuplicatePhoneError."""
        c1 = self.db.add_contact(name="User One", phone="0300-1000001")
        c2 = self.db.add_contact(name="User Two", phone="0300-1000002")

        with self.assertRaises(DuplicatePhoneError):
            self.db.update_contact(c2.contact_id, phone=c1.phone)  # type: ignore[arg-type]

        # Updating other fields while keeping own phone works
        same_phone_update = self.db.update_contact(
            c2.contact_id,  # type: ignore[arg-type]
            name="User Two Updated",
            phone=c2.phone,
        )
        self.assertIsNotNone(same_phone_update)
        self.assertEqual(same_phone_update.name, "User Two Updated")  # type: ignore[union-attr]

    def test_delete_contact(self) -> None:
        """delete_contact removes existing contact and returns False for missing ID."""
        created = self.db.add_contact(name="Temp User", phone="0300-7778899")
        deleted = self.db.delete_contact(created.contact_id)  # type: ignore[arg-type]

        self.assertTrue(deleted)
        self.assertIsNone(self.db.get_contact_by_id(created.contact_id))  # type: ignore[arg-type]
        self.assertFalse(self.db.delete_contact(created.contact_id))  # type: ignore[arg-type]

        with self.assertRaises(ValueError):
            self.db.delete_contact(-1)

    def test_search_contact_across_fields_and_wildcards(self) -> None:
        """search_contact matches across name, phone, email, address and escapes wildcards."""
        self.db.add_contact(
            name="Ahmed Raza",
            phone="0300-1234567",
            email="ahmed@uni.edu",
            address="Hostel Block A",
        )
        self.db.add_contact(
            name="100% Real",
            phone="0345-7654321",
            email="real_user@uni.edu",
            address="Street 5",
        )

        self.assertEqual(len(self.db.search_contact("ahmed")), 1)
        self.assertEqual(len(self.db.search_contact("7654")), 1)
        self.assertEqual(len(self.db.search_contact("uni.edu")), 2)
        self.assertEqual(len(self.db.search_contact("Hostel")), 1)

        # Wildcard characters '%' and '_' should match literally, not match all rows
        percent_matches = self.db.search_contact("%")
        self.assertEqual([c.name for c in percent_matches], ["100% Real"])

        underscore_matches = self.db.search_contact("_")
        self.assertEqual([c.name for c in underscore_matches], ["100% Real"])

        self.assertEqual(self.db.search_contact("   "), [])

    def test_corrupted_database_raises_database_error(self) -> None:
        """Invalid SQLite file content triggers DatabaseError instead of leaking sqlite3.Error."""
        bad_db_path = Path(self.temp_dir.name) / "corrupted.db"
        bad_db_path.write_text("this is not a valid sqlite file", encoding="utf-8")

        with self.assertRaises(DatabaseError):
            DatabaseManager(db_path=bad_db_path)

    def test_sql_injection_is_prevented_by_parameterized_queries(self) -> None:
        """SQL injection payloads are treated strictly as literal data."""
        self.db.add_contact(name="Normal User", phone="0300-0000001")
        payload = "'; DROP TABLE contacts; --"
        injected = self.db.add_contact(name=payload, phone="0300-0000002")

        self.assertEqual(injected.name, payload)
        self.assertEqual(len(self.db.get_all_contacts()), 2)
        self.assertEqual(len(self.db.search_contact(payload)), 1)

    def test_contact_service_delegates_to_database_manager(self) -> None:
        """ContactService exposes CRUD and search operations using DatabaseManager."""
        service = ContactService(db_manager=self.db)
        added = service.add_contact(name="Service User", phone="0321-1112223")
        self.assertEqual(len(service.get_all_contacts()), 1)
        self.assertIsNotNone(service.get_contact_by_id(added.contact_id))  # type: ignore[arg-type]
        self.assertEqual(len(service.search_contact("Service")), 1)
        updated = service.update_contact(added.contact_id, email="svc@example.com")  # type: ignore[arg-type]
        self.assertEqual(updated.email, "svc@example.com")  # type: ignore[union-attr]
        self.assertTrue(service.delete_contact(added.contact_id))  # type: ignore[arg-type]
