"""Compatibility unit tests for `src.dsa.binary_search`."""

import unittest

from src.dsa.binary_search import binary_search
from src.dsa.sorting import sort_contacts_by_name
from src.models.contact import Contact


class TestBinarySearch(unittest.TestCase):
    """Verify binary_search re-export works on sorted contacts."""

    def test_binary_search_compat_import(self) -> None:
        contacts = sort_contacts_by_name(
            [
                Contact(name="Omar", phone="0300-2"),
                Contact(name="Ayesha", phone="0300-1"),
                Contact(name="Tariq", phone="0300-3"),
            ]
        )
        idx = binary_search(contacts, "omar")
        self.assertEqual(idx, 1)
