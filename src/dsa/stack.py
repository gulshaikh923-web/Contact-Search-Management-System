"""Custom LIFO Stack implementation for Undo operations.

Implemented manually using singly linked nodes so push, pop, and peek
all run in guaranteed O(1) time.

Time Complexity (Big O):
- push: O(1)
- pop: O(1)
- peek: O(1)
- is_empty / __len__: O(1)
- to_list: O(n)
"""

from dataclasses import dataclass
from typing import Any, Generic, List, Optional, TypeVar

T = TypeVar("T")


@dataclass
class UndoAction:
    """Represents a reversible contact operation stored in the undo stack."""

    action_type: str  # e.g., "ADD", "UPDATE", "DELETE"
    contact_before: Optional[Any] = None
    contact_after: Optional[Any] = None


class _StackNode(Generic[T]):
    """Internal linked node storing an item and reference to the node below it."""

    def __init__(self, data: T, next_node: Optional["_StackNode[T]"] = None) -> None:
        self.data: T = data
        self.next: Optional["_StackNode[T]"] = next_node


class Stack(Generic[T]):
    """Custom Last-In, First-Out (LIFO) Stack for managing undo history."""

    def __init__(self) -> None:
        self._top: Optional[_StackNode[T]] = None
        self._size: int = 0

    def is_empty(self) -> bool:
        """Return True if the stack has no items."""
        return self._top is None

    def __len__(self) -> int:
        """Return the number of items in the stack."""
        return self._size

    def push(self, item: T) -> None:
        """Push an item onto the top of the stack in O(1) time."""
        self._top = _StackNode(data=item, next_node=self._top)
        self._size += 1

    def pop(self) -> T:
        """Remove and return the top item from the stack in O(1) time.

        Raises IndexError if the stack is empty.
        """
        if self._top is None:
            raise IndexError("Cannot pop from an empty stack.")
        top_node = self._top
        self._top = top_node.next
        self._size -= 1
        return top_node.data

    def peek(self) -> T:
        """Return the top item without removing it in O(1) time.

        Raises IndexError if the stack is empty.
        """
        if self._top is None:
            raise IndexError("Cannot peek at an empty stack.")
        return self._top.data

    def clear(self) -> None:
        """Remove all items from the stack."""
        self._top = None
        self._size = 0

    def to_list(self) -> List[T]:
        """Return stack items from top (most recent) to bottom."""
        items: List[T] = []
        current = self._top
        while current is not None:
            items.append(current.data)
            current = current.next
        return items
