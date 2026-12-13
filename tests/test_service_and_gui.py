"""Integration, CSV I/O, Backup/Restore, Undo/Redo, and GUI UAT tests."""

from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from src.database.db_manager import DatabaseManager
from src.gui.app import ContactManagerApp
from src.gui.dialogs import ContactFormDialog
from src.services.contact_service import ContactService


class TestContactServiceIntegration(unittest.TestCase):
    """Verify ContactService integrates SQLite with all DSA structures, Undo/Redo, CSV, and Backup."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "service_test.db"
        self.service = ContactService(db_manager=DatabaseManager(db_path=self.db_path))

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_dsa_search_filters_trie_and_history_queue(self) -> None:
        """Name uses Binary Search, Phone uses Hash Table, Email uses Linear Search, Trie autocompletes."""
        self.service.add_contact(
            name="Zainab Ali",
            phone="0300-1111111",
            email="zainab@uni.edu",
            category="Family",
            is_favorite=True,
        )
        self.service.add_contact(
            name="Ghulam Qadir",
            phone="0300-2222222",
            email="ghulam@uni.edu",
            category="University",
        )
        self.service.add_contact(
            name="Gul Mohammad",
            phone="0300-3333333",
            email="gul@uni.edu",
            category="University",
            is_favorite=True,
        )

        # Trie autocomplete
        auto = self.service.autocomplete_names("ghul")
        self.assertEqual([c.name for c in auto], ["Ghulam Qadir"])

        # Name filter -> Binary Search on Merge-Sorted contacts
        res_name = self.service.search_contacts("Ghulam", filter_by="Name")
        self.assertEqual([c.name for c in res_name.contacts], ["Ghulam Qadir"])
        self.assertIn("Binary Search", res_name.algorithm_used)

        # Phone filter -> Hash Table O(1) lookup
        res_phone = self.service.search_contacts("0300-3333333", filter_by="Phone")
        self.assertEqual([c.name for c in res_phone.contacts], ["Gul Mohammad"])
        self.assertIn("Hash Table", res_phone.algorithm_used)

        # Email filter -> Linear Search
        res_email = self.service.search_contacts("zainab@uni.edu", filter_by="Email")
        self.assertEqual([c.name for c in res_email.contacts], ["Zainab Ali"])
        self.assertIn("Linear Search", res_email.algorithm_used)

        # Category filtering
        uni_contacts = self.service.get_all_contacts(category="University")
        self.assertEqual([c.name for c in uni_contacts], ["Ghulam Qadir", "Gul Mohammad"])

        # Queue tracks recent searches in FIFO order
        history = self.service.get_recent_searches()
        self.assertEqual([h.query for h in history], ["Ghulam", "0300-3333333", "zainab@uni.edu"])

        # Statistics
        self.assertEqual(self.service.get_statistics(), (3, 2, 3))

    def test_merge_sort_and_undo_redo_stacks(self) -> None:
        """Merge Sort orders contacts; Stack supports reliable Undo and Redo across ADD/UPDATE/DELETE."""
        c1 = self.service.add_contact(name="Zara", phone="0300-100", category="Friends")
        c2 = self.service.add_contact(name="Ahmed", phone="0300-200", category="Work")

        ordered = self.service.get_all_contacts(sort_by="name", reverse=False)
        self.assertEqual([c.name for c in ordered], ["Ahmed", "Zara"])

        # Update Ahmed -> Undo Update -> Redo Update
        self.service.update_contact(c2.contact_id, name="Ahmed Khan", category="VIP")  # type: ignore[arg-type]
        self.assertEqual(self.service.get_contact_by_id(c2.contact_id).name, "Ahmed Khan")  # type: ignore[arg-type, union-attr]

        self.assertIsNotNone(self.service.undo_last_action())
        self.assertEqual(self.service.get_contact_by_id(c2.contact_id).name, "Ahmed")  # type: ignore[arg-type, union-attr]
        self.assertTrue(self.service.can_redo())

        self.assertIsNotNone(self.service.redo_last_action())
        reapplied = self.service.get_contact_by_id(c2.contact_id)  # type: ignore[arg-type]
        self.assertEqual(reapplied.name, "Ahmed Khan")  # type: ignore[union-attr]
        self.assertEqual(reapplied.category, "VIP")  # type: ignore[union-attr]

        # Delete Zara -> Undo Delete -> Redo Delete
        self.assertTrue(self.service.delete_contact(c1.contact_id))  # type: ignore[arg-type]
        self.assertEqual(len(self.service.get_all_contacts()), 1)

        self.assertIsNotNone(self.service.undo_last_action())
        self.assertEqual(len(self.service.get_all_contacts()), 2)

        self.assertIsNotNone(self.service.redo_last_action())
        self.assertEqual(len(self.service.get_all_contacts()), 1)

        # Undo Delete back, then add a new contact -> redo stack must clear
        self.service.undo_last_action()
        self.assertTrue(self.service.can_redo())
        self.service.add_contact(name="Bilal", phone="0300-300")
        self.assertFalse(self.service.can_redo())

    def test_sqlite_and_dsa_consistency_across_crud_and_undo_redo(self) -> None:
        """SQLite, LinkedList, HashTable, BST, and Trie stay synchronized across all mutations."""
        c1 = self.service.add_contact(name="Sana", phone="0300-111", email="sana@a.com")
        c2 = self.service.add_contact(name="Bilal", phone="0300-222", email="bilal@b.com")

        def assert_consistent() -> None:
            db_contacts = self.service.db.get_all_contacts()
            ll_contacts = self.service.linked_list.traverse()
            ht_contacts = self.service.phone_table.get_all()
            bst_contacts = self.service.bst.inorder_traversal()

            db_phones = {c.phone for c in db_contacts}
            self.assertEqual({c.phone for c in ll_contacts}, db_phones)
            self.assertEqual({c.phone for c in ht_contacts}, db_phones)
            self.assertEqual({c.phone for c in bst_contacts}, db_phones)
            self.assertEqual(len(self.service.trie), len(db_contacts))

        assert_consistent()

        self.service.update_contact(
            c1.contact_id,  # type: ignore[arg-type]
            name="Sana Tariq",
            phone="0300-999",
        )
        assert_consistent()
        self.assertEqual(len(self.service.autocomplete_names("Sana T")), 1)
        self.assertEqual(self.service.autocomplete_names("Sana "), [self.service.lookup_by_phone("0300-999")])

        self.assertTrue(self.service.delete_contact(c1.contact_id))  # type: ignore[arg-type]
        assert_consistent()
        self.service.undo_last_action()
        assert_consistent()
        self.service.undo_last_action()
        assert_consistent()
        self.service.redo_last_action()
        assert_consistent()
        self.assertIsNotNone(self.service.lookup_by_phone(c2.phone))

    def test_csv_export_import_and_database_backup_restore(self) -> None:
        """CSV import/export and SQLite backup/restore preserve data and rebuild indexes."""
        self.service.add_contact(
            name="Ghulam Qadir",
            phone="0300-1112233",
            email="ghulam@uni.edu",
            address="Lahore",
            category="University",
            is_favorite=True,
        )
        csv_path = Path(self.temp_dir.name) / "contacts.csv"
        exported = self.service.export_contacts_to_csv(csv_path)
        self.assertEqual(exported, 1)

        backup_path = Path(self.temp_dir.name) / "backup.db"
        self.service.backup_database(backup_path)
        self.assertTrue(backup_path.exists())

        # Create a second CSV with 1 duplicate, 1 new valid row, and 1 invalid row
        import_csv = Path(self.temp_dir.name) / "import.csv"
        import_csv.write_text(
            "name,phone,email,address,category,is_favorite\n"
            "Ghulam Qadir,0300-1112233,ghulam@uni.edu,Lahore,University,1\n"
            "Ayesha Khan,0300-7776655,ayesha@uni.edu,Islamabad,Friends,1\n"
            "BadRow,invalid-phone,bad-email,Nowhere,General,0\n",
            encoding="utf-8",
        )
        summary = self.service.import_contacts_from_csv(import_csv, skip_duplicates=True)
        self.assertEqual(summary.imported_count, 1)
        self.assertEqual(summary.skipped_duplicates, 1)
        self.assertEqual(summary.error_count, 1)
        self.assertEqual(len(self.service.get_all_contacts()), 2)

        # Invalid backup file must raise ValueError and leave current DB intact
        bad_backup = Path(self.temp_dir.name) / "invalid.db"
        bad_backup.write_text("not a sqlite database", encoding="utf-8")
        with self.assertRaises(Exception):
            self.service.restore_database(bad_backup)
        self.assertEqual(len(self.service.get_all_contacts()), 2)

        # Valid backup restore reverts DB back to 1 contact and rebuilds Trie/HashTable
        self.service.restore_database(backup_path)
        self.assertEqual(len(self.service.get_all_contacts()), 1)
        self.assertIsNone(self.service.lookup_by_phone("0300-7776655"))
        self.assertEqual([c.name for c in self.service.autocomplete_names("Ghul")], ["Ghulam Qadir"])


class TestTkinterGUI(unittest.TestCase):
    """End-to-end UAT tests for ContactManagerApp pages, Trie autocomplete, Undo/Redo, and Tools."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "gui_test.db"
        self.service = ContactService(db_manager=DatabaseManager(db_path=self.db_path))

        self.service.add_contact(
            name="Ghulam Qadir",
            phone="0300-1112233",
            email="ghulam@example.com",
            address="Lahore",
            category="University",
            is_favorite=True,
            record_undo=False,
        )
        self.service.add_contact(
            name="Gul Mohammad",
            phone="0312-4445566",
            email="gul@example.com",
            address="Karachi",
            category="Friends",
            is_favorite=False,
            record_undo=False,
        )

        self.root = tk.Tk()
        self.root.withdraw()
        self.app = ContactManagerApp(service=self.service, root=self.root)
        self.root.update_idletasks()

    def tearDown(self) -> None:
        self.root.destroy()
        self.temp_dir.cleanup()

    def test_dashboard_stats_and_sidebar_navigation(self) -> None:
        """Dashboard displays live stats and sidebar switches all 5 pages cleanly."""
        self.assertEqual(self.app.total_card.value_var.get(), "2")
        self.assertEqual(self.app.fav_card.value_var.get(), "1")
        self.assertEqual(self.app.recent_search_card.value_var.get(), "0")

        for page_key in ("contacts", "favorites", "history", "tools", "dashboard"):
            self.app.show_page(page_key)
            self.assertEqual(self.app.current_page, page_key)

    def test_trie_autocomplete_filters_sorting_and_history_rerun(self) -> None:
        """Trie autocomplete, Name/Phone/Email filters, Category filter, and Merge Sort work."""
        self.app.show_page("contacts")
        self.root.update_idletasks()

        # Simulate typing "Ghul" for Trie autocomplete
        self.app.filter_var.set("Name")
        self.app.search_var.set("Ghul")
        event = tk.Event()
        event.keysym = "l"
        self.app._on_search_key_release(event)
        self.assertEqual(self.app.autocomplete_listbox.size(), 1)

        # Select suggestion from autocomplete listbox
        self.app.autocomplete_listbox.selection_set(0)
        self.app._apply_autocomplete()
        self.assertEqual(self.app.search_var.get(), "Ghulam Qadir")
        self.assertEqual(len(self.app.contacts_table.tree.get_children()), 1)

        # Category filter
        self.app.clear_search()
        self.app.category_filter_var.set("Friends")
        self.app.handle_category_filter_change()
        self.assertEqual(len(self.app.contacts_table.tree.get_children()), 1)
        self.app.category_filter_var.set("All")
        self.app.handle_category_filter_change()

        # Search by Phone & Email
        self.app.search_var.set("0312-4445566")
        self.app.filter_var.set("Phone")
        self.app.handle_search()
        self.assertEqual(len(self.app.contacts_table.tree.get_children()), 1)

        self.app.search_var.set("ghulam@example.com")
        self.app.filter_var.set("Email")
        self.app.handle_search()
        self.assertEqual(len(self.app.contacts_table.tree.get_children()), 1)

        # Sort descending
        self.app.clear_search()
        self.app.sort_by_var.set("Name")
        self.app.sort_order_var.set("Descending")
        self.app.handle_sort_change()
        rows = self.app.contacts_table.tree.get_children()
        first_name = self.app.contacts_table.tree.item(rows[0], "values")[2]
        self.assertEqual(first_name, "Gul Mohammad")

    def test_favorite_toggle_delete_confirmation_undo_and_redo(self) -> None:
        """Toggling favourite, deleting with confirmation, Undo, and Redo update UI & DB."""
        self.app.show_page("contacts")
        all_rows = self.app.contacts_table.tree.get_children()
        gul_iid = None
        for iid in all_rows:
            if self.app.contacts_table.tree.item(iid, "values")[2] == "Gul Mohammad":
                gul_iid = iid
                break
        self.assertIsNotNone(gul_iid)
        self.app.contacts_table.tree.selection_set(gul_iid)  # type: ignore[arg-type]

        self.app.handle_toggle_favorite(self.app.contacts_table)
        self.assertEqual(self.app.fav_card.value_var.get(), "2")

        self.app.contacts_table.tree.selection_set(gul_iid)  # type: ignore[arg-type]
        with patch("src.gui.app.messagebox.askyesno", return_value=True):
            self.app.handle_delete_selected(self.app.contacts_table)
        self.assertEqual(self.app.total_card.value_var.get(), "1")

        # Undo Delete -> 2 contacts
        self.app.handle_undo()
        self.assertEqual(self.app.total_card.value_var.get(), "2")

        # Redo Delete -> 1 contact
        self.app.handle_redo()
        self.assertEqual(self.app.total_card.value_var.get(), "1")

        # Undo again -> back to 2 contacts
        self.app.handle_undo()
        self.assertEqual(self.app.total_card.value_var.get(), "2")

    def test_contact_form_dialog_validation_and_duplicate_phone(self) -> None:
        """ContactFormDialog validates invalid input and surfaces DuplicatePhoneError."""

        def _submit(name: str, phone: str, email: str, address: str, category: str, is_fav: bool):
            return self.service.add_contact(
                name=name,
                phone=phone,
                email=email,
                address=address,
                category=category,
                is_favorite=is_fav,
            )

        dialog = ContactFormDialog(self.root, on_submit=_submit)

        dialog.name_var.set("")
        dialog.phone_var.set("0300-9999999")
        dialog._handle_save()
        self.assertIn("Full Name", dialog.error_var.get())

        dialog.name_var.set("12345")
        dialog._handle_save()
        self.assertIn("letter", dialog.error_var.get())

        dialog.name_var.set("Test User")
        dialog.phone_var.set("0300-ABC")
        dialog._handle_save()
        self.assertIn("no letters", dialog.error_var.get())

        dialog.phone_var.set("0300-9999999")
        dialog.email_var.set("invalid-email")
        dialog._handle_save()
        self.assertIn("valid email", dialog.error_var.get())

        dialog.email_var.set("test@example.com")
        dialog.phone_var.set("0300-1112233")
        dialog._handle_save()
        self.assertIn("already exists", dialog.error_var.get())
        self.assertIsNone(dialog.result_contact)

        dialog.phone_var.set("0300-8887776")
        dialog.category_var.set("Work")
        dialog.favorite_var.set(True)
        dialog._handle_save()
        self.assertIsNotNone(dialog.result_contact)
        self.assertEqual(dialog.result_contact.category, "Work")  # type: ignore[union-attr]
        self.assertTrue(dialog.result_contact.is_favorite)  # type: ignore[union-attr]

    def test_gui_csv_backup_restore_and_benchmark_page(self) -> None:
        """Tools page handles CSV export/import, SQLite backup/restore, and 1,000-contact benchmark."""
        self.app.show_page("tools")
        csv_path = str(Path(self.temp_dir.name) / "gui_export.csv")
        db_backup_path = str(Path(self.temp_dir.name) / "gui_backup.db")

        with patch("src.gui.app.filedialog.asksaveasfilename", return_value=csv_path), patch(
            "src.gui.app.messagebox.showinfo"
        ):
            self.app.handle_export_csv()
        self.assertTrue(Path(csv_path).exists())

        with patch("src.gui.app.filedialog.asksaveasfilename", return_value=db_backup_path), patch(
            "src.gui.app.messagebox.showinfo"
        ):
            self.app.handle_backup_db()
        self.assertTrue(Path(db_backup_path).exists())

        # Add a 3rd contact, then restore backup to 2 contacts
        self.service.add_contact(name="Extra", phone="0300-9991111")
        self.app.refresh_all_views()
        self.assertEqual(self.app.total_card.value_var.get(), "3")

        with patch("src.gui.app.filedialog.askopenfilename", return_value=db_backup_path), patch(
            "src.gui.app.messagebox.askyesno", return_value=True
        ), patch("src.gui.app.messagebox.showinfo"):
            self.app.handle_restore_db()
        self.assertEqual(self.app.total_card.value_var.get(), "2")

        # Run 1,000-contact benchmark inside GUI
        self.app.benchmark_size_var.set("1000")
        metrics = self.app.handle_run_benchmark()
        self.assertEqual(len(metrics), 6)
        self.assertEqual(len(self.app.benchmark_tree.get_children()), 6)
        self.assertTrue(all(m.verified_correct for m in metrics))

    def test_responsive_window_resize_and_clear_history(self) -> None:
        """Resizing window and clearing search history execute cleanly without errors."""
        self.root.geometry("1280x820")
        self.root.update_idletasks()
        self.root.geometry("980x640")
        self.root.update_idletasks()

        self.app.search_var.set("03001234567")
        self.app.filter_var.set("Phone")
        self.app.handle_search()
        self.assertEqual(len(self.app.history_tree.get_children()), 1)

        hist_iid = self.app.history_tree.get_children()[0]
        self.app.history_tree.selection_set(hist_iid)
        self.app._rerun_history_from_tree(self.app.history_tree)
        self.assertEqual(self.app.search_var.get(), "03001234567")

        with patch("src.gui.app.messagebox.askyesno", return_value=True):
            self.app.handle_clear_history()
        self.assertEqual(len(self.app.history_tree.get_children()), 0)
        self.assertEqual(self.app.recent_search_card.value_var.get(), "0")

    def test_application_restart_persists_data_and_rebuilds_dsa_engines(self) -> None:
        """Closing and restarting ContactManagerApp reloads SQLite data and DSA indexes cleanly."""
        self.service.add_contact(
            name="Ayesha Siddiqui",
            phone="0345-9876543",
            email="ayesha@example.com",
            address="Islamabad",
            category="Work",
            is_favorite=True,
        )
        self.app.refresh_all_views()
        self.assertEqual(self.app.total_card.value_var.get(), "3")

        # Simulate shutting down the first GUI session and starting a new one on the same DB
        root2 = tk.Tk()
        root2.withdraw()
        try:
            restarted_service = ContactService(db_manager=DatabaseManager(db_path=self.db_path))
            restarted_app = ContactManagerApp(service=restarted_service, root=root2)
            root2.update_idletasks()

            self.assertEqual(restarted_app.total_card.value_var.get(), "3")
            self.assertEqual(restarted_app.fav_card.value_var.get(), "2")
            self.assertIsNotNone(restarted_service.lookup_by_phone("0345-9876543"))
            self.assertEqual(
                [c.name for c in restarted_service.autocomplete_names("Ayesha")],
                ["Ayesha Siddiqui"],
            )
            restarted_result = restarted_service.search_contacts("Ayesha Siddiqui", filter_by="Name")
            self.assertEqual(len(restarted_result.contacts), 1)
            self.assertEqual(restarted_result.contacts[0].category, "Work")
            self.assertTrue(restarted_result.contacts[0].is_favorite)
        finally:
            root2.destroy()
