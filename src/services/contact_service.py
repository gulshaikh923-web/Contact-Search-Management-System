"""Contact service layer coordinating SQLite persistence with DSA engines.

Integrates:
- LinkedList: Dynamic in-memory sequential contact storage
- HashTable: O(1) average-case exact lookup by phone number
- Merge Sort: Deterministic O(n log n) sorting by name, phone, email, category, or date
- Binary Search: O(log n) search on Merge-Sorted names
- Linear Search: O(n) substring search for email and partial phone queries
- Stack (Undo & Redo): LIFO history for reversible contact actions
- Queue: FIFO buffer for recent search history
- BinarySearchTree: Height-balanced alphabetical contact indexing
- ContactTrie: Prefix Tree for real-time name autocomplete
"""

import csv
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, List, Optional, Tuple, Union

from src.database.db_manager import DatabaseManager, DuplicatePhoneError
from src.dsa.hash_table import HashTable
from src.dsa.linked_list import LinkedList
from src.dsa.queue import Queue
from src.dsa.searching import (
    binary_search_all_by_name,
    binary_search_prefix,
    linear_search_by_field,
    linear_search_contacts,
)
from src.dsa.sorting import merge_sort
from src.dsa.stack import Stack, UndoAction
from src.dsa.tree import BinarySearchTree
from src.dsa.trie import ContactTrie
from src.models.contact import Contact
from src.models.validation import DEFAULT_CATEGORIES, normalize_category, validate_contact_inputs


@dataclass
class SearchHistoryEntry:
    """Represents a search request recorded in the FIFO search history Queue."""

    query: str
    filter_by: str
    result_count: int
    algorithm_used: str
    timestamp: str


@dataclass
class SearchResult:
    """Encapsulates search matches and metadata about the DSA algorithm used."""

    contacts: List[Contact]
    algorithm_used: str


@dataclass
class CsvImportResult:
    """Summary of importing contacts from a CSV file."""

    imported_count: int = 0
    skipped_duplicates: int = 0
    error_count: int = 0
    errors: List[str] = field(default_factory=list)


class ContactService:
    """Backend service integrating SQLite persistence and custom DSA structures."""

    CSV_HEADERS = (
        "id",
        "name",
        "phone",
        "email",
        "address",
        "category",
        "is_favorite",
        "created_at",
    )

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        max_search_history: int = 25,
    ) -> None:
        self.db = db_manager or DatabaseManager()
        self.linked_list = LinkedList()
        self.phone_table = HashTable()
        self.bst = BinarySearchTree()
        self.trie = ContactTrie()
        self.undo_stack: Stack[UndoAction] = Stack()
        self.redo_stack: Stack[UndoAction] = Stack()
        self.search_history: Queue[SearchHistoryEntry] = Queue(max_size=max_search_history)
        self.refresh_indexes()

    def refresh_indexes(self) -> None:
        """Reload all contacts from SQLite and rebuild balanced in-memory DSA structures."""
        contacts = self.db.get_all_contacts()
        sorted_contacts = merge_sort(contacts, key=lambda c: c.name.strip().lower())

        self.linked_list = LinkedList()
        self.phone_table = HashTable()
        self.trie = ContactTrie()

        for contact in sorted_contacts:
            self.linked_list.insert(contact)
            self.phone_table.insert(contact.phone, contact)
            self.trie.insert(contact)

        # Build a height-balanced BST from sorted contacts (avoids skewed O(n) chains)
        self.bst = BinarySearchTree()
        self.bst.build_balanced_from_sorted(sorted_contacts)

    def _index_added_contact(self, contact: Contact) -> None:
        """Incrementally insert a newly saved contact into in-memory DSA structures."""
        self.linked_list.insert(contact)
        self.phone_table.insert(contact.phone, contact)
        self.bst.insert(contact)
        self.trie.insert(contact)

    def _index_updated_contact(self, before: Contact, after: Contact) -> None:
        """Incrementally update an edited contact across in-memory DSA structures."""
        if after.contact_id is not None:
            if not self.linked_list.update_by_id(after.contact_id, after):
                self.linked_list.insert(after)
        else:
            self.linked_list.delete_by_phone(before.phone)
            self.linked_list.insert(after)

        if before.phone.strip() != after.phone.strip():
            self.phone_table.delete(before.phone)
        self.phone_table.insert(after.phone, after)

        self.bst.delete(before.name, before.phone)
        self.bst.insert(after)

        self.trie.delete(before.name, before.phone)
        self.trie.insert(after)

    def _index_deleted_contact(self, before: Contact) -> None:
        """Incrementally remove a deleted contact from in-memory DSA structures."""
        removed = False
        if before.contact_id is not None:
            removed = self.linked_list.delete_by_id(before.contact_id)
        if not removed:
            self.linked_list.delete_by_phone(before.phone)

        self.phone_table.delete(before.phone)
        self.bst.delete(before.name, before.phone)
        self.trie.delete(before.name, before.phone)

    def add_contact(
        self,
        name: str,
        phone: str,
        email: str = "",
        address: str = "",
        category: str = "General",
        is_favorite: bool = False,
        record_undo: bool = True,
    ) -> Contact:
        """Persist a new contact, update DSA indexes, and push Undo action to Stack."""
        created = self.db.add_contact(
            name=name,
            phone=phone,
            email=email,
            address=address,
            category=category,
            is_favorite=is_favorite,
        )
        self._index_added_contact(created)
        if record_undo:
            self.undo_stack.push(UndoAction(action_type="ADD", contact_after=created))
            self.redo_stack.clear()
        return created

    def get_all_contacts(
        self,
        sort_by: str = "name",
        reverse: bool = False,
        category: Optional[str] = None,
    ) -> List[Contact]:
        """Return all contacts (optionally filtered by category) sorted via Merge Sort."""
        contacts = self.linked_list.traverse()
        if category and category.strip().lower() != "all":
            target_cat = category.strip().lower()
            contacts = [c for c in contacts if c.category.strip().lower() == target_cat]
        key_fn = self._get_sort_key(sort_by)
        return merge_sort(contacts, key=key_fn, reverse=reverse)

    def get_favorite_contacts(
        self,
        sort_by: str = "name",
        reverse: bool = False,
        category: Optional[str] = None,
    ) -> List[Contact]:
        """Return favourite contacts sorted via manual Merge Sort."""
        favorites = [c for c in self.linked_list.traverse() if c.is_favorite]
        if category and category.strip().lower() != "all":
            target_cat = category.strip().lower()
            favorites = [c for c in favorites if c.category.strip().lower() == target_cat]
        key_fn = self._get_sort_key(sort_by)
        return merge_sort(favorites, key=key_fn, reverse=reverse)

    def get_categories(self) -> List[str]:
        """Return distinct categories merged with default categories using Merge Sort."""
        seen = {cat.lower(): cat for cat in DEFAULT_CATEGORIES}
        for contact in self.linked_list.traverse():
            cat = normalize_category(contact.category)
            if cat.lower() not in seen:
                seen[cat.lower()] = cat
        return merge_sort(list(seen.values()), key=lambda s: s.lower())

    def get_contact_by_id(self, contact_id: int) -> Optional[Contact]:
        """Retrieve a contact by its primary key."""
        return self.db.get_contact_by_id(contact_id)

    def lookup_by_phone(self, phone: str) -> Optional[Contact]:
        """Perform O(1) average-case exact phone lookup via the Hash Table."""
        cleaned = phone.strip()
        if not cleaned:
            return None
        return self.phone_table.search(cleaned)

    def autocomplete_names(self, prefix: str, limit: int = 8) -> List[Contact]:
        """Return autocomplete suggestions using the custom ContactTrie."""
        return self.trie.search_prefix(prefix, limit=limit)

    def update_contact(
        self,
        contact_id: int,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        address: Optional[str] = None,
        category: Optional[str] = None,
        is_favorite: Optional[bool] = None,
        record_undo: bool = True,
    ) -> Optional[Contact]:
        """Update an existing contact, update DSA indexes, and push Undo state to Stack."""
        before = self.db.get_contact_by_id(contact_id)
        if before is None:
            return None

        updated = self.db.update_contact(
            contact_id=contact_id,
            name=name,
            phone=phone,
            email=email,
            address=address,
            category=category,
            is_favorite=is_favorite,
        )
        if updated is not None:
            self._index_updated_contact(before, updated)
            if record_undo:
                self.undo_stack.push(
                    UndoAction(
                        action_type="UPDATE",
                        contact_before=before,
                        contact_after=updated,
                    )
                )
                self.redo_stack.clear()
        return updated

    def toggle_favorite(self, contact_id: int) -> Optional[Contact]:
        """Toggle a contact's favourite status and record the action for Undo."""
        existing = self.db.get_contact_by_id(contact_id)
        if existing is None:
            return None
        return self.update_contact(
            contact_id=contact_id,
            is_favorite=not existing.is_favorite,
        )

    def delete_contact(self, contact_id: int, record_undo: bool = True) -> bool:
        """Delete a contact by ID, update DSA indexes, and push Undo action to Stack."""
        before = self.db.get_contact_by_id(contact_id)
        if before is None:
            return False

        deleted = self.db.delete_contact(contact_id)
        if deleted:
            self._index_deleted_contact(before)
            if record_undo:
                self.undo_stack.push(
                    UndoAction(action_type="DELETE", contact_before=before)
                )
                self.redo_stack.clear()
        return deleted

    def search_contacts(
        self,
        query: str,
        filter_by: str = "Name",
        sort_by: str = "name",
        reverse: bool = False,
        category: Optional[str] = None,
        record_history: bool = True,
    ) -> SearchResult:
        """Search contacts using the appropriate DSA engine for the selected filter."""
        cleaned_query = query.strip()
        normalized_filter = filter_by.strip().lower()

        if not cleaned_query:
            return SearchResult(
                contacts=self.get_all_contacts(
                    sort_by=sort_by,
                    reverse=reverse,
                    category=category,
                ),
                algorithm_used="Merge Sort (O(n log n))",
            )

        all_contacts = self.linked_list.traverse()
        if category and category.strip().lower() != "all":
            target_cat = category.strip().lower()
            scoped_contacts = [
                c for c in all_contacts if c.category.strip().lower() == target_cat
            ]
        else:
            scoped_contacts = all_contacts

        if normalized_filter == "phone":
            exact = self.lookup_by_phone(cleaned_query)
            if exact is not None and (
                not category
                or category.strip().lower() == "all"
                or exact.category.strip().lower() == category.strip().lower()
            ):
                matches = [exact]
                algo = "Hash Table Lookup (O(1))"
            else:
                matches = linear_search_by_field(scoped_contacts, cleaned_query, field="phone")
                algo = "Hash Table + Linear Partial Phone Scan (O(n))"
        elif normalized_filter == "email":
            matches = linear_search_by_field(scoped_contacts, cleaned_query, field="email")
            algo = "Linear Search on Email (O(n))"
        elif normalized_filter == "name":
            sorted_by_name = merge_sort(
                scoped_contacts,
                key=lambda c: c.name.strip().lower(),
            )
            exact_matches = binary_search_all_by_name(sorted_by_name, cleaned_query)
            if exact_matches:
                matches = exact_matches
                algo = "Merge Sort + Binary Search Exact Match (O(log n))"
            else:
                prefix_matches = binary_search_prefix(sorted_by_name, cleaned_query)
                if prefix_matches:
                    matches = prefix_matches
                    algo = "Merge Sort + Binary Search Prefix (O(log n + k))"
                else:
                    matches = linear_search_by_field(sorted_by_name, cleaned_query, field="name")
                    algo = "Binary Search + Name Substring Scan (O(n))"
        else:
            matches = linear_search_contacts(scoped_contacts, cleaned_query)
            algo = "Linear Search (O(n))"

        sorted_matches = merge_sort(
            matches,
            key=self._get_sort_key(sort_by),
            reverse=reverse,
        )

        if record_history:
            self.search_history.enqueue(
                SearchHistoryEntry(
                    query=cleaned_query,
                    filter_by=filter_by.strip() or "Name",
                    result_count=len(sorted_matches),
                    algorithm_used=algo,
                    timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                )
            )

        return SearchResult(contacts=sorted_matches, algorithm_used=algo)

    def search_contact(self, query: str) -> List[Contact]:
        """Backward-compatible search helper searching across all fields."""
        return self.search_contacts(query=query, filter_by="All", record_history=False).contacts

    # ------------------------------------------------------------------
    # Undo / Redo Stack Operations
    # ------------------------------------------------------------------

    def can_undo(self) -> bool:
        """Return True if there is at least one reversible action on the Undo Stack."""
        return not self.undo_stack.is_empty()

    def can_redo(self) -> bool:
        """Return True if there is at least one action on the Redo Stack."""
        return not self.redo_stack.is_empty()

    def peek_undo_label(self) -> Optional[str]:
        """Return a human-readable description of the next Undo action, or None."""
        if self.undo_stack.is_empty():
            return None
        action = self.undo_stack.peek()
        target = action.contact_after or action.contact_before
        name = getattr(target, "name", "Contact")
        return f"{action.action_type.title()}: {name}"

    def peek_redo_label(self) -> Optional[str]:
        """Return a human-readable description of the next Redo action, or None."""
        if self.redo_stack.is_empty():
            return None
        action = self.redo_stack.peek()
        target = action.contact_after or action.contact_before
        name = getattr(target, "name", "Contact")
        return f"{action.action_type.title()}: {name}"

    def undo_last_action(self) -> Optional[str]:
        """Pop the latest action from Undo Stack, revert it, and push onto Redo Stack."""
        if self.undo_stack.is_empty():
            return None

        action = self.undo_stack.pop()
        if action.action_type == "ADD" and action.contact_after is not None:
            target = action.contact_after
            deleted = self._delete_with_phone_fallback(target)
            if deleted is not None:
                self.redo_stack.push(UndoAction(action_type="ADD", contact_after=deleted))
            return f"Undid Add: removed '{target.name}'."

        if action.action_type == "DELETE" and action.contact_before is not None:
            c = action.contact_before
            restored = self.db.add_contact(
                name=c.name,
                phone=c.phone,
                email=c.email,
                address=c.address,
                category=c.category,
                is_favorite=c.is_favorite,
            )
            self._index_added_contact(restored)
            self.redo_stack.push(UndoAction(action_type="DELETE", contact_before=restored))
            return f"Undid Delete: restored '{restored.name}'."

        if action.action_type == "UPDATE" and action.contact_before is not None:
            before = action.contact_before
            after = action.contact_after
            current_record = self._find_current_record(before, after)
            if current_record is not None and current_record.contact_id is not None:
                reverted = self.db.update_contact(
                    contact_id=current_record.contact_id,
                    name=before.name,
                    phone=before.phone,
                    email=before.email,
                    address=before.address,
                    category=before.category,
                    is_favorite=before.is_favorite,
                )
                if reverted is not None:
                    self._index_updated_contact(current_record, reverted)
                    self.redo_stack.push(
                        UndoAction(
                            action_type="UPDATE",
                            contact_before=reverted,
                            contact_after=current_record,
                        )
                    )
            return f"Undid Update: restored '{before.name}'."

        return None

    def redo_last_action(self) -> Optional[str]:
        """Pop the latest undone action from Redo Stack, re-apply it, and push to Undo Stack."""
        if self.redo_stack.is_empty():
            return None

        action = self.redo_stack.pop()
        if action.action_type == "ADD" and action.contact_after is not None:
            c = action.contact_after
            recreated = self.db.add_contact(
                name=c.name,
                phone=c.phone,
                email=c.email,
                address=c.address,
                category=c.category,
                is_favorite=c.is_favorite,
            )
            self._index_added_contact(recreated)
            self.undo_stack.push(UndoAction(action_type="ADD", contact_after=recreated))
            return f"Redid Add: restored '{recreated.name}'."

        if action.action_type == "DELETE" and action.contact_before is not None:
            target = action.contact_before
            deleted = self._delete_with_phone_fallback(target)
            if deleted is not None:
                self.undo_stack.push(UndoAction(action_type="DELETE", contact_before=deleted))
            return f"Redid Delete: removed '{target.name}'."

        if action.action_type == "UPDATE" and action.contact_after is not None:
            before = action.contact_before
            after = action.contact_after
            current_record = self._find_current_record(before, after)
            if current_record is not None and current_record.contact_id is not None:
                reapplied = self.db.update_contact(
                    contact_id=current_record.contact_id,
                    name=after.name,
                    phone=after.phone,
                    email=after.email,
                    address=after.address,
                    category=after.category,
                    is_favorite=after.is_favorite,
                )
                if reapplied is not None:
                    self._index_updated_contact(current_record, reapplied)
                    self.undo_stack.push(
                        UndoAction(
                            action_type="UPDATE",
                            contact_before=current_record,
                            contact_after=reapplied,
                        )
                    )
            return f"Redid Update: applied '{after.name}'."

        return None

    def _delete_with_phone_fallback(self, target: Contact) -> Optional[Contact]:
        """Delete `target` by ID or phone fallback and remove it from DSA indexes."""
        existing = (
            self.db.get_contact_by_id(target.contact_id)
            if target.contact_id is not None
            else None
        )
        if existing is None:
            existing = self.phone_table.search(target.phone)
        if existing is None or existing.contact_id is None:
            return None

        if self.db.delete_contact(existing.contact_id):
            self._index_deleted_contact(existing)
            return existing
        return None

    def _find_current_record(
        self,
        primary: Optional[Contact],
        secondary: Optional[Contact],
    ) -> Optional[Contact]:
        """Locate live contact by ID or phone fallback across undo/redo transitions."""
        for candidate in (secondary, primary):
            if candidate is not None and candidate.contact_id is not None:
                found = self.db.get_contact_by_id(candidate.contact_id)
                if found is not None:
                    return found
        for candidate in (secondary, primary):
            if candidate is not None:
                found = self.phone_table.search(candidate.phone)
                if found is not None:
                    return found
        return None

    # ------------------------------------------------------------------
    # CSV Import / Export & SQLite Backup / Restore
    # ------------------------------------------------------------------

    def export_contacts_to_csv(
        self,
        file_path: Union[Path, str],
        contacts: Optional[List[Contact]] = None,
    ) -> int:
        """Export contacts to a CSV file and return the number of rows written."""
        target = Path(file_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        rows = contacts if contacts is not None else self.get_all_contacts(sort_by="name")

        with target.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=self.CSV_HEADERS)
            writer.writeheader()
            for contact in rows:
                writer.writerow(
                    {
                        "id": contact.contact_id or "",
                        "name": contact.name,
                        "phone": contact.phone,
                        "email": contact.email,
                        "address": contact.address,
                        "category": contact.category,
                        "is_favorite": "1" if contact.is_favorite else "0",
                        "created_at": contact.created_at or "",
                    }
                )
        return len(rows)

    def import_contacts_from_csv(
        self,
        file_path: Union[Path, str],
        skip_duplicates: bool = True,
    ) -> CsvImportResult:
        """Import contacts from a CSV file, validating each row and refreshing DSA indexes."""
        source = Path(file_path)
        if not source.exists() or not source.is_file():
            raise ValueError("Selected CSV file does not exist.")

        summary = CsvImportResult()
        with source.open("r", newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise ValueError("CSV file is empty or missing headers.")

            normalized_headers = {h.strip().lower(): h for h in reader.fieldnames if h}
            if "name" not in normalized_headers or "phone" not in normalized_headers:
                raise ValueError("CSV file must include 'name' and 'phone' columns.")

            for row_num, raw_row in enumerate(reader, start=2):
                row = {
                    k.strip().lower(): (v or "")
                    for k, v in raw_row.items()
                    if k is not None
                }
                raw_fav = row.get("is_favorite", "").strip().lower()
                is_fav = raw_fav in ("1", "true", "yes", "y", "★")

                try:
                    name, phone, email, address, category = validate_contact_inputs(
                        name=row.get("name", ""),
                        phone=row.get("phone", ""),
                        email=row.get("email", ""),
                        address=row.get("address", ""),
                        category=row.get("category", "General"),
                        require_two_char_name=False,
                    )
                    self.add_contact(
                        name=name,
                        phone=phone,
                        email=email,
                        address=address,
                        category=category,
                        is_favorite=is_fav,
                        record_undo=False,
                    )
                    summary.imported_count += 1
                except DuplicatePhoneError:
                    if skip_duplicates:
                        summary.skipped_duplicates += 1
                    else:
                        summary.error_count += 1
                        summary.errors.append(f"Row {row_num}: duplicate phone number.")
                except ValueError as exc:
                    summary.error_count += 1
                    summary.errors.append(f"Row {row_num}: {exc}")

        return summary

    def backup_database(self, backup_path: Union[Path, str]) -> Path:
        """Create a consistent SQLite database backup at `backup_path`."""
        return self.db.backup_database(backup_path)

    def restore_database(self, backup_path: Union[Path, str]) -> None:
        """Restore SQLite database from `backup_path` and rebuild DSA indexes."""
        self.db.restore_database(backup_path)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.refresh_indexes()

    # ------------------------------------------------------------------
    # Search History & Statistics
    # ------------------------------------------------------------------

    def get_recent_searches(self) -> List[SearchHistoryEntry]:
        """Return recent search requests from the FIFO Queue."""
        return self.search_history.to_list()

    def clear_search_history(self) -> None:
        """Clear all entries from the search history Queue."""
        self.search_history.clear()

    def get_statistics(self) -> Tuple[int, int, int]:
        """Return (total_contacts, favorite_contacts, recent_searches_count)."""
        contacts = self.linked_list.traverse()
        total = len(contacts)
        favorites = sum(1 for c in contacts if c.is_favorite)
        recent_searches = len(self.search_history)
        return total, favorites, recent_searches

    @staticmethod
    def _get_sort_key(sort_by: str) -> Callable[[Contact], object]:
        """Return a Merge Sort key extractor for the requested contact field."""
        normalized = sort_by.strip().lower()
        if normalized == "phone":
            return lambda c: c.phone.strip().lower()
        if normalized == "email":
            return lambda c: c.email.strip().lower()
        if normalized == "category":
            return lambda c: c.category.strip().lower()
        if normalized == "created_at":
            return lambda c: (c.created_at or "")
        return lambda c: c.name.strip().lower()
