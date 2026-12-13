"""Unit tests for the custom Binary Search Tree (BST) contact index."""

import unittest

from src.dsa.tree import BinarySearchTree
from src.models.contact import Contact


class TestTree(unittest.TestCase):
    """Test cases for BinarySearchTree insert, search, delete, and traversals."""

    def setUp(self) -> None:
        self.bst = BinarySearchTree()
        self.contacts = [
            Contact(name="Hamza", phone="0300-3"),
            Contact(name="Bilal", phone="0300-2"),
            Contact(name="Zain", phone="0300-5"),
            Contact(name="Ali", phone="0300-1"),
            Contact(name="Danyal", phone="0300-4"),
        ]
        for contact in self.contacts:
            self.bst.insert(contact)

    def test_insert_and_inorder_traversal_sorted(self) -> None:
        """In-order traversal returns contacts sorted alphabetically by name."""
        self.assertFalse(self.bst.is_empty())
        self.assertEqual(len(self.bst), 5)
        ordered = self.bst.inorder_traversal()
        self.assertEqual([c.name for c in ordered], ["Ali", "Bilal", "Danyal", "Hamza", "Zain"])

    def test_preorder_and_postorder_traversals(self) -> None:
        """Pre-order and post-order traversals visit all nodes in expected order."""
        preorder = [c.name for c in self.bst.preorder_traversal()]
        postorder = [c.name for c in self.bst.postorder_traversal()]

        self.assertEqual(preorder, ["Hamza", "Bilal", "Ali", "Danyal", "Zain"])
        self.assertEqual(postorder, ["Ali", "Danyal", "Bilal", "Zain", "Hamza"])

    def test_search_and_prefix_search(self) -> None:
        """search finds exact name matches; search_prefix returns matching prefixes."""
        found = self.bst.search("danyal")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].phone, "0300-4")
        self.assertEqual(self.bst.search("Missing"), [])

        # Duplicate name insertion should store both contacts
        dup_ali = Contact(name="Ali", phone="0300-99")
        self.bst.insert(dup_ali)
        self.assertEqual(len(self.bst), 6)
        self.assertEqual(len(self.bst.search("Ali")), 2)

        prefix_matches = self.bst.search_prefix("ha")
        self.assertEqual([c.name for c in prefix_matches], ["Hamza"])

    def test_delete_leaf_single_child_and_two_children(self) -> None:
        """delete correctly restructures the BST across all node deletion cases."""
        # Delete leaf ('Ali')
        self.assertTrue(self.bst.delete("Ali"))
        self.assertEqual(self.bst.search("Ali"), [])

        # Delete node with two children ('Hamza' root)
        self.assertTrue(self.bst.delete("Hamza"))
        self.assertEqual(self.bst.search("Hamza"), [])

        remaining = [c.name for c in self.bst.inorder_traversal()]
        self.assertEqual(remaining, ["Bilal", "Danyal", "Zain"])
        self.assertFalse(self.bst.delete("DoesNotExist"))

    def test_build_balanced_from_sorted_keeps_logarithmic_height(self) -> None:
        """build_balanced_from_sorted creates a balanced tree of O(log n) height."""
        sorted_contacts = [
            Contact(name=f"Contact {i:02d}", phone=f"0300-{i:04d}")
            for i in range(1, 32)
        ]
        balanced_bst = BinarySearchTree()
        balanced_bst.build_balanced_from_sorted(sorted_contacts)

        self.assertEqual(len(balanced_bst), 31)
        self.assertEqual(balanced_bst.height(), 5)
        self.assertEqual(
            [c.name for c in balanced_bst.inorder_traversal()],
            [c.name for c in sorted_contacts],
        )
