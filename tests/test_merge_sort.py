"""Compatibility unit tests for `src.dsa.merge_sort`."""

import unittest

from src.dsa.merge_sort import merge_sort
from src.models.contact import Contact


class TestMergeSort(unittest.TestCase):
    """Verify merge_sort re-export sorts contacts by name."""

    def test_merge_sort_compat_import(self) -> None:
        contacts = [
            Contact(name="Tariq", phone="0300-3"),
            Contact(name="Ayesha", phone="0300-1"),
        ]
        sorted_contacts = merge_sort(contacts)
        self.assertEqual([c.name for c in sorted_contacts], ["Ayesha", "Tariq"])
