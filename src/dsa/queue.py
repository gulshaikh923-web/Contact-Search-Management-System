"""Custom FIFO Queue implementation for recent search requests.

Implemented manually using singly linked nodes with front and rear pointers
so both enqueue and dequeue run in guaranteed O(1) time.

Time Complexity (Big O):
- enqueue: O(1)
- dequeue: O(1)
- peek: O(1)
- is_empty / __len__: O(1)
- to_list: O(n)
"""

from typing import Generic, List, Optional, TypeVar

T = TypeVar("T")


class _QueueNode(Generic[T]):
    """Internal linked node storing a queued item and pointer to the next node."""

    def __init__(self, data: T) -> None:
        self.data: T = data
        self.next: Optional["_QueueNode[T]"] = None


class Queue(Generic[T]):
    """Custom First-In, First-Out (FIFO) Queue for recent search requests."""

    def __init__(self, max_size: Optional[int] = None) -> None:
        if max_size is not None and max_size <= 0:
            raise ValueError("max_size must be a positive integer.")
        self.max_size = max_size
        self._front: Optional[_QueueNode[T]] = None
        self._rear: Optional[_QueueNode[T]] = None
        self._size: int = 0

    def is_empty(self) -> bool:
        """Return True if the queue contains no items."""
        return self._front is None

    def __len__(self) -> int:
        """Return the number of items currently in the queue."""
        return self._size

    def enqueue(self, item: T) -> None:
        """Add an item to the rear of the queue in O(1) time.

        If `max_size` is configured and reached, the oldest item at the front
        is automatically dequeued first (useful for bounded recent searches).
        """
        if self.max_size is not None and self._size >= self.max_size:
            self.dequeue()

        new_node = _QueueNode(item)
        if self._rear is None:
            self._front = new_node
            self._rear = new_node
        else:
            self._rear.next = new_node
            self._rear = new_node
        self._size += 1

    def dequeue(self) -> T:
        """Remove and return the front item from the queue in O(1) time.

        Raises IndexError if the queue is empty.
        """
        if self._front is None:
            raise IndexError("Cannot dequeue from an empty queue.")

        front_node = self._front
        self._front = front_node.next
        if self._front is None:
            # Queue became empty, so reset rear pointer as well
            self._rear = None
        self._size -= 1
        return front_node.data

    def peek(self) -> T:
        """Return the front item without removing it in O(1) time.

        Raises IndexError if the queue is empty.
        """
        if self._front is None:
            raise IndexError("Cannot peek at an empty queue.")
        return self._front.data

    def clear(self) -> None:
        """Remove all items from the queue."""
        self._front = None
        self._rear = None
        self._size = 0

    def to_list(self) -> List[T]:
        """Return all queued items from front (oldest) to rear (newest)."""
        items: List[T] = []
        current = self._front
        while current is not None:
            items.append(current.data)
            current = current.next
        return items
