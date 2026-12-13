"""Unit tests for the custom LIFO Stack used for undo operations."""

import unittest

from src.dsa.stack import Stack, UndoAction
from src.models.contact import Contact


class TestStack(unittest.TestCase):
    """Test cases for Stack LIFO behavior and UndoAction tracking."""

    def test_push_pop_peek_lifo_order(self) -> None:
        """Stack pops items in reverse (LIFO) order."""
        stack: Stack[UndoAction] = Stack()
        self.assertTrue(stack.is_empty())

        a1 = UndoAction(action_type="ADD", contact_after=Contact(name="Ali", phone="0300-1"))
        a2 = UndoAction(
            action_type="DELETE",
            contact_before=Contact(name="Bilal", phone="0300-2"),
        )

        stack.push(a1)
        stack.push(a2)

        self.assertEqual(len(stack), 2)
        self.assertFalse(stack.is_empty())
        self.assertEqual(stack.peek(), a2)
        self.assertEqual(stack.to_list(), [a2, a1])

        self.assertEqual(stack.pop(), a2)
        self.assertEqual(stack.pop(), a1)
        self.assertTrue(stack.is_empty())

    def test_pop_and_peek_on_empty_raise_index_error(self) -> None:
        """pop and peek raise IndexError when the stack is empty."""
        stack: Stack[str] = Stack()
        with self.assertRaises(IndexError):
            stack.pop()
        with self.assertRaises(IndexError):
            stack.peek()

    def test_clear(self) -> None:
        """clear removes all items from the stack."""
        stack: Stack[int] = Stack()
        stack.push(1)
        stack.push(2)
        stack.clear()
        self.assertTrue(stack.is_empty())
        self.assertEqual(len(stack), 0)
