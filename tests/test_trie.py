"""Unit tests for the custom ContactTrie prefix search structure."""

import unittest

from src.dsa.trie import ContactTrie
from src.models.contact import Contact


class TestContactTrie(unittest.TestCase):
    """Test cases for ContactTrie insertion, prefix autocomplete, and deletion."""

    def setUp(self) -> None:
        self.trie = ContactTrie()
        self.contacts = [
            Contact(name="Ghulam Qadir", phone="0300-1"),
            Contact(name="Gul Mohammad", phone="0300-2"),
            Contact(name="Ghulam Abbas", phone="0300-3"),
            Contact(name="Ali Raza", phone="0300-4"),
            Contact(name="Ali Khan", phone="0300-5"),
        ]
        for c in self.contacts:
            self.trie.insert(c)

    def test_insert_and_alphabetical_prefix_autocomplete(self) -> None:
        """search_prefix returns matching contacts alphabetically up to limit."""
        self.assertFalse(self.trie.is_empty())
        self.assertEqual(len(self.trie), 5)

        gh_matches = self.trie.search_prefix("ghul")
        self.assertEqual([c.name for c in gh_matches], ["Ghulam Abbas", "Ghulam Qadir"])

        g_limited = self.trie.search_prefix("g", limit=2)
        self.assertEqual([c.name for c in g_limited], ["Ghulam Abbas", "Ghulam Qadir"])

        self.assertEqual(self.trie.search_prefix("xyz"), [])
        self.assertEqual(self.trie.search_prefix("   "), [])

    def test_duplicate_name_different_phones_and_delete_pruning(self) -> None:
        """Trie stores multiple contacts with identical names and prunes on delete."""
        dup_ali = Contact(name="Ali Khan", phone="0300-99")
        self.trie.insert(dup_ali)
        self.assertEqual(len(self.trie), 6)
        self.assertEqual(len(self.trie.search_prefix("ali khan")), 2)

        # Delete only one Ali Khan by phone
        self.assertTrue(self.trie.delete("Ali Khan", phone="0300-5"))
        remaining = self.trie.search_prefix("ali khan")
        self.assertEqual([c.phone for c in remaining], ["0300-99"])

        # Delete remaining Ali Khan and verify missing returns False
        self.assertTrue(self.trie.delete("Ali Khan", phone="0300-99"))
        self.assertFalse(self.trie.delete("Ali Khan"))
        self.assertEqual(self.trie.search_prefix("ali khan"), [])

        self.trie.clear()
        self.assertTrue(self.trie.is_empty())
