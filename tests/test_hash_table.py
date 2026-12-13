"""Unit tests for the custom Hash Table with chaining."""

import unittest

from src.dsa.hash_table import HashTable
from src.models.contact import Contact


class TestHashTable(unittest.TestCase):
    """Test cases for HashTable insert, search, delete, collisions, and rehashing."""

    def test_insert_search_update_and_delete(self) -> None:
        """HashTable inserts, updates existing phone keys, searches, and deletes."""
        ht = HashTable(initial_capacity=8)
        c1 = Contact(name="Ghulam Qadir", phone="0300-1112233")
        c2 = Contact(name="Gul Mohammad", phone="0312-4445566")

        ht.insert(c1.phone, c1)
        ht.insert(c2.phone, c2)

        self.assertEqual(len(ht), 2)
        self.assertIn("0300-1112233", ht)
        self.assertEqual(ht.search(" 0300-1112233 "), c1)
        self.assertEqual(ht.search("0312-4445566"), c2)
        self.assertIsNone(ht.search("0300-0000000"))

        # Update existing phone key
        c1_updated = Contact(name="Ghulam Qadir Updated", phone="0300-1112233")
        ht.insert(c1_updated.phone, c1_updated)
        self.assertEqual(len(ht), 2)
        self.assertEqual(ht.search("0300-1112233"), c1_updated)

        # Delete
        self.assertTrue(ht.delete("0300-1112233"))
        self.assertEqual(len(ht), 1)
        self.assertIsNone(ht.search("0300-1112233"))
        self.assertFalse(ht.delete("0300-1112233"))

    def test_collision_handling_with_small_capacity(self) -> None:
        """Separate chaining preserves all items even when multiple keys collide."""
        # Capacity 2 forces collisions before rehashing triggers
        ht = HashTable(initial_capacity=2)
        c1 = Contact(name="A", phone="1001")
        c2 = Contact(name="B", phone="1003")
        c3 = Contact(name="C", phone="1005")

        ht.insert(c1.phone, c1)
        ht.insert(c2.phone, c2)
        ht.insert(c3.phone, c3)

        self.assertEqual(len(ht), 3)
        self.assertEqual(ht.search("1001"), c1)
        self.assertEqual(ht.search("1003"), c2)
        self.assertEqual(ht.search("1005"), c3)

    def test_automatic_rehashing_scales_capacity(self) -> None:
        """Inserting beyond load factor 0.75 doubles bucket capacity without data loss."""
        ht = HashTable(initial_capacity=4)
        contacts = [Contact(name=f"User {i}", phone=f"0300-0000{i:03d}") for i in range(20)]

        for contact in contacts:
            ht.insert(contact.phone, contact)

        self.assertEqual(len(ht), 20)
        self.assertGreater(ht.capacity, 4)
        self.assertLessEqual(ht.load_factor(), HashTable.LOAD_FACTOR_THRESHOLD)

        for contact in contacts:
            self.assertEqual(ht.search(contact.phone), contact)

        self.assertEqual(len(ht.get_all()), 20)

    def test_invalid_keys_and_capacity(self) -> None:
        """Invalid capacity or empty phone keys raise ValueError."""
        with self.assertRaises(ValueError):
            HashTable(initial_capacity=0)

        ht = HashTable()
        with self.assertRaises(ValueError):
            ht.insert("   ", Contact(name="Bad", phone=""))
        with self.assertRaises(ValueError):
            ht.search("")
