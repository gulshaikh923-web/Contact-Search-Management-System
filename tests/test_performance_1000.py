"""Performance and consistency tests using >= 1,000 generated sample contacts."""

from pathlib import Path
import sqlite3
import tempfile
import unittest

from src.database.db_manager import DatabaseManager
from src.services.benchmark import generate_sample_contacts, run_dsa_benchmarks
from src.services.contact_service import ContactService


class TestScaleAndPerformance1000(unittest.TestCase):
    """Verify DSA performance and SQLite<->in-memory consistency with 1,000+ contacts."""

    def test_1000_contacts_sqlite_and_dsa_consistency(self) -> None:
        """Load 1,000 contacts into SQLite and verify all DSA structures match DB state."""
        sample_contacts = generate_sample_contacts(count=1000)

        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "scale_1000.db"
            db = DatabaseManager(db_path=db_path)

            # Bulk-insert 1,000 contacts into SQLite cleanly, then initialize ContactService
            conn = sqlite3.connect(db_path)
            try:
                with conn:
                    conn.executemany(
                        "INSERT INTO contacts (name, phone, email, address) VALUES (?, ?, ?, ?);",
                        [(c.name, c.phone, c.email, c.address) for c in sample_contacts],
                    )
                    rows = conn.execute("SELECT id FROM contacts;").fetchall()
                    conn.executemany(
                        "INSERT INTO contact_categories (contact_id, category) VALUES (?, ?);",
                        [(row[0], sample_contacts[idx].category) for idx, row in enumerate(rows)],
                    )
            finally:
                conn.close()

            service = ContactService(db_manager=db)

            self.assertEqual(len(service.get_all_contacts()), 1000)
            self.assertEqual(len(service.linked_list), 1000)
            self.assertEqual(len(service.phone_table), 1000)
            self.assertEqual(len(service.bst), 1000)
            self.assertEqual(len(service.trie), 1000)
            # Balanced BST height for 1,000 distinct/grouped nodes must be <= 12 (log2(1000) ~ 10)
            self.assertLessEqual(service.bst.height(), 12)

            # Verify Binary Search, Hash Table, and Trie all resolve a sample contact
            probe = sample_contacts[500]
            self.assertEqual(service.lookup_by_phone(probe.phone).name, probe.name)  # type: ignore[union-attr]
            name_hits = service.search_contacts(probe.name, filter_by="Name", record_history=False)
            self.assertEqual(len(name_hits.contacts), 1)
            self.assertEqual(name_hits.contacts[0].phone, probe.phone)

            auto_hits = service.autocomplete_names(probe.name[:8], limit=10)
            self.assertTrue(any(c.phone == probe.phone for c in auto_hits))

    def test_1000_contact_dsa_performance_benchmarks(self) -> None:
        """Measure actual execution time for Linear/Binary Search, Hash Table, Merge Sort, BST, Trie."""
        metrics = run_dsa_benchmarks(count=1000, lookups=200)
        self.assertEqual(len(metrics), 6)
        for metric in metrics:
            self.assertTrue(metric.verified_correct, f"Benchmark failed verification: {metric}")
            self.assertGreaterEqual(metric.duration_ms, 0.0)
