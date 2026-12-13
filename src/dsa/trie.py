"""Custom Trie (Prefix Tree) implementation for contact search autocomplete.

Time Complexity (Big O):
- insert: O(L), where L is the length of the contact name
- search_prefix (autocomplete): O(L + M), where M is total nodes in the prefix subtree
- delete: O(L)
"""

from typing import Any, Dict, List, Optional

from src.dsa.sorting import merge_sort


class TrieNode:
    """Node in a Prefix Tree storing child character links and matching contacts."""

    def __init__(self) -> None:
        self.children: Dict[str, "TrieNode"] = {}
        self.is_end_of_word: bool = False
        self.contacts: List[Any] = []


class ContactTrie:
    """Custom Trie data structure supporting fast prefix autocomplete for contacts."""

    def __init__(self) -> None:
        self.root = TrieNode()
        self._count: int = 0

    def __len__(self) -> int:
        """Return total number of contact entries indexed in the Trie."""
        return self._count

    def is_empty(self) -> bool:
        """Return True if no contacts are indexed in the Trie."""
        return self._count == 0

    @staticmethod
    def _normalize_name(name: str) -> str:
        return name.strip().lower()

    def clear(self) -> None:
        """Reset the Trie to an empty state."""
        self.root = TrieNode()
        self._count = 0

    def insert(self, contact: Any) -> None:
        """Insert a contact into the Trie keyed by its normalized name."""
        raw_name = str(getattr(contact, "name", "")).strip()
        key = self._normalize_name(raw_name)
        if not key:
            raise ValueError("Contact name cannot be empty for Trie insertion.")

        node = self.root
        for char in key:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]

        node.is_end_of_word = True
        new_phone = str(getattr(contact, "phone", "")).strip()
        for idx, existing in enumerate(node.contacts):
            if new_phone and str(getattr(existing, "phone", "")).strip() == new_phone:
                node.contacts[idx] = contact
                return

        node.contacts.append(contact)
        self._count += 1

    def search_prefix(self, prefix: str, limit: int = 10) -> List[Any]:
        """Return up to `limit` contacts whose name starts with `prefix` in alphabetical order."""
        normalized = self._normalize_name(prefix)
        if not normalized or limit <= 0:
            return []

        node = self.root
        for char in normalized:
            if char not in node.children:
                return []
            node = node.children[char]

        results: List[Any] = []
        self._collect_contacts(node, results, limit)
        return results

    def _collect_contacts(
        self,
        node: TrieNode,
        results: List[Any],
        limit: int,
    ) -> None:
        """Depth-first alphabetical traversal collecting contacts up to `limit`."""
        if len(results) >= limit:
            return

        if node.is_end_of_word:
            for contact in node.contacts:
                results.append(contact)
                if len(results) >= limit:
                    return

        # Visit child characters in sorted order using custom Merge Sort
        for char in merge_sort(list(node.children.keys()), key=lambda ch: ch):
            self._collect_contacts(node.children[char], results, limit)
            if len(results) >= limit:
                return

    def delete(self, name: str, phone: Optional[str] = None) -> bool:
        """Remove contact(s) matching `name` (and optional `phone`) from the Trie."""
        key = self._normalize_name(name)
        if not key:
            return False

        target_phone = phone.strip() if phone is not None else None
        removed_count = self._delete_recursive(self.root, key, 0, target_phone)
        self._count -= removed_count
        return removed_count > 0

    def _delete_recursive(
        self,
        node: TrieNode,
        key: str,
        depth: int,
        phone: Optional[str],
    ) -> int:
        if depth == len(key):
            if not node.is_end_of_word:
                return 0

            if phone is not None:
                before = len(node.contacts)
                node.contacts = [
                    c for c in node.contacts
                    if str(getattr(c, "phone", "")).strip() != phone
                ]
                removed = before - len(node.contacts)
            else:
                removed = len(node.contacts)
                node.contacts = []

            if not node.contacts:
                node.is_end_of_word = False
            return removed

        char = key[depth]
        child = node.children.get(char)
        if child is None:
            return 0

        removed = self._delete_recursive(child, key, depth + 1, phone)
        if removed > 0 and not child.is_end_of_word and not child.children:
            del node.children[char]
        return removed
