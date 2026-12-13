"""Unit tests for the custom Singly Linked List implementation."""

import unittest

from src.dsa.linked_list import LinkedList
from src.models.contact import Contact


class TestLinkedList(unittest.TestCase):
    """Test cases for LinkedList insert, delete, find, and traverse operations."""

    def setUp(self) -> None:
        self.ll = LinkedList()
        self.c1 = Contact(name="Ali", phone="0300-1111111")
        self.c2 = Contact(name="Bilal", phone="0300-2222222")
        self.c3 = Contact(name="Zainab", phone="0300-3333333")

    def test_insert_and_traverse_order(self) -> None:
        """insert appends to tail and insert_at_beginning prepends to head."""
        self.assertTrue(self.ll.is_empty())
        self.ll.insert(self.c2)
        self.ll.insert(self.c3)
        self.ll.insert_at_beginning(self.c1)

        self.assertFalse(self.ll.is_empty())
        self.assertEqual(len(self.ll), 3)
        self.assertEqual(self.ll.traverse(), [self.c1, self.c2, self.c3])
        self.assertEqual(list(self.ll), [self.c1, self.c2, self.c3])

    def test_find_by_phone_and_name(self) -> None:
        """find_by_phone returns exact match; find_by_name supports partial and exact search."""
        self.ll.insert(self.c1)
        self.ll.insert(self.c2)
        self.ll.insert(self.c3)

        self.assertEqual(self.ll.find_by_phone(" 0300-2222222 "), self.c2)
        self.assertIsNone(self.ll.find_by_phone("0399-0000000"))

        self.assertEqual(self.ll.find_by_name("ali"), [self.c1])
        self.assertEqual(self.ll.find_by_name("ai"), [self.c3])
        self.assertEqual(self.ll.find_by_name("ai", exact=True), [])
        self.assertEqual(self.ll.find_by_name("   "), [])

    def test_delete_by_phone_head_middle_tail(self) -> None:
        """delete_by_phone correctly updates head and tail pointers."""
        self.ll.insert(self.c1)
        self.ll.insert(self.c2)
        self.ll.insert(self.c3)

        # Delete middle node
        self.assertTrue(self.ll.delete_by_phone("0300-2222222"))
        self.assertEqual(self.ll.traverse(), [self.c1, self.c3])

        # Delete head node
        self.assertTrue(self.ll.delete_by_phone("0300-1111111"))
        self.assertEqual(self.ll.traverse(), [self.c3])
        self.assertEqual(self.ll.head, self.ll.tail)

        # Delete tail (last remaining node)
        self.assertTrue(self.ll.delete_by_phone("0300-3333333"))
        self.assertTrue(self.ll.is_empty())
        self.assertIsNone(self.ll.head)
        self.assertIsNone(self.ll.tail)
        self.assertFalse(self.ll.delete_by_phone("0300-3333333"))

    def test_delete_by_name_and_clear(self) -> None:
        """delete_by_name removes matching node; clear empties the list."""
        self.ll.insert(self.c1)
        self.ll.insert(self.c2)

        self.assertTrue(self.ll.delete_by_name("BILAL"))
        self.assertEqual(self.ll.traverse(), [self.c1])
        self.assertFalse(self.ll.delete_by_name("Unknown"))

        self.ll.clear()
        self.assertEqual(len(self.ll), 0)
        self.assertTrue(self.ll.is_empty())

    def test_update_by_id_and_delete_by_id(self) -> None:
        """update_by_id and delete_by_id keep node order and pointers accurate."""
        a = Contact(contact_id=10, name="A", phone="0300-10")
        b = Contact(contact_id=20, name="B", phone="0300-20")
        self.ll.insert(a)
        self.ll.insert(b)

        b_updated = Contact(contact_id=20, name="B Updated", phone="0300-200")
        self.assertTrue(self.ll.update_by_id(20, b_updated))
        self.assertFalse(self.ll.update_by_id(999, b_updated))
        self.assertEqual(self.ll.traverse(), [a, b_updated])

        self.assertTrue(self.ll.delete_by_id(10))
        self.assertFalse(self.ll.delete_by_id(10))
        self.assertEqual(self.ll.traverse(), [b_updated])
