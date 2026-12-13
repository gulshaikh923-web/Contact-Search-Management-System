"""Unit tests for manual Linear Search and Binary Search algorithms."""

import unittest

from src.dsa.searching import (
    binary_search,
    binary_search_all_by_name,
    binary_search_prefix,
    linear_search,
    linear_search_by_field,
    linear_search_contacts,
)
from src.dsa.sorting import sort_contacts_by_name
from src.models.contact import Contact


class TestSearching(unittest.TestCase):
    """Test cases for Linear Search and Binary Search on contact collections."""

    def setUp(self) -> None:
        self.unsorted_contacts = [
            Contact(name="Zain", phone="0300-3333333", email="zain@uni.edu"),
            Contact(name="Ali", phone="0300-1111111", email="ali@uni.edu"),
            Contact(name="Bilal", phone="0300-2222222", email="bilal@uni.edu"),
            Contact(name="Ali", phone="0300-4444444", email="ali2@uni.edu"),
        ]
        self.sorted_contacts = sort_contacts_by_name(self.unsorted_contacts)

    def test_linear_search_exact_on_unsorted(self) -> None:
        """linear_search locates exact target index in unsorted lists."""
        idx = linear_search(self.unsorted_contacts, "bilal")
        self.assertEqual(idx, 2)
        self.assertIsNone(linear_search(self.unsorted_contacts, "Unknown"))
        self.assertIsNone(linear_search([], "Ali"))

    def test_linear_search_contacts_multi_field(self) -> None:
        """linear_search_contacts finds partial matches across name, phone, and email."""
        self.assertEqual(len(linear_search_contacts(self.unsorted_contacts, "ali")), 2)
        self.assertEqual(len(linear_search_contacts(self.unsorted_contacts, "2222")), 1)
        self.assertEqual(len(linear_search_contacts(self.unsorted_contacts, "uni.edu")), 4)
        self.assertEqual(linear_search_contacts(self.unsorted_contacts, "   "), [])

    def test_binary_search_on_sorted_contacts(self) -> None:
        """binary_search locates exact target in sorted contacts in O(log n)."""
        idx = binary_search(self.sorted_contacts, "Zain")
        self.assertIsNotNone(idx)
        self.assertEqual(self.sorted_contacts[idx].name, "Zain")  # type: ignore[index]

        self.assertIsNone(binary_search(self.sorted_contacts, "Sana"))
        self.assertIsNone(binary_search([], "Ali"))

    def test_binary_search_all_by_name_handles_duplicates(self) -> None:
        """binary_search_all_by_name returns all sorted contacts sharing the same name."""
        matches = binary_search_all_by_name(self.sorted_contacts, "ali")
        self.assertEqual(len(matches), 2)
        self.assertEqual({c.phone for c in matches}, {"0300-1111111", "0300-4444444"})
        self.assertEqual(binary_search_all_by_name(self.sorted_contacts, "Missing"), [])

    def test_binary_search_prefix_and_linear_search_by_field(self) -> None:
        """binary_search_prefix and linear_search_by_field locate expected subsets."""
        prefix_hits = binary_search_prefix(self.sorted_contacts, "bi")
        self.assertEqual([c.name for c in prefix_hits], ["Bilal"])

        email_hits = linear_search_by_field(self.unsorted_contacts, "ali2@", field="email")
        self.assertEqual(len(email_hits), 1)
        self.assertEqual(email_hits[0].phone, "0300-4444444")
