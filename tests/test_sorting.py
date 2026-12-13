"""Unit tests for manual Merge Sort on contacts."""

import unittest

from src.dsa.sorting import merge_sort, sort_contacts_by_name
from src.models.contact import Contact


class TestSorting(unittest.TestCase):
    """Test cases for Merge Sort ordering, stability, and edge cases."""

    def test_sort_contacts_by_name_ascending_and_descending(self) -> None:
        """sort_contacts_by_name sorts contacts alphabetically without mutating input."""
        contacts = [
            Contact(name="Zara", phone="0300-3"),
            Contact(name="ahmed", phone="0300-1"),
            Contact(name="Bilal", phone="0300-2"),
        ]

        asc = sort_contacts_by_name(contacts)
        self.assertEqual([c.name for c in asc], ["ahmed", "Bilal", "Zara"])
        # Original list must remain untouched
        self.assertEqual([c.name for c in contacts], ["Zara", "ahmed", "Bilal"])

        desc = sort_contacts_by_name(contacts, reverse=True)
        self.assertEqual([c.name for c in desc], ["Zara", "Bilal", "ahmed"])

    def test_merge_sort_stability(self) -> None:
        """merge_sort preserves relative order of contacts with equal names."""
        c1 = Contact(name="Ali", phone="0300-111")
        c2 = Contact(name="Bilal", phone="0300-222")
        c3 = Contact(name="ali", phone="0300-333")

        sorted_list = sort_contacts_by_name([c1, c2, c3])
        self.assertEqual(sorted_list, [c1, c3, c2])

    def test_merge_sort_empty_and_single_element(self) -> None:
        """merge_sort handles empty and single-element inputs cleanly."""
        self.assertEqual(merge_sort([]), [])
        single = [Contact(name="Solo", phone="0300-999")]
        self.assertEqual(merge_sort(single), single)
