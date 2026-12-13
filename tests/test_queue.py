"""Unit tests for the custom FIFO Queue used for recent search requests."""

import unittest

from src.dsa.queue import Queue


class TestQueue(unittest.TestCase):
    """Test cases for Queue FIFO ordering, bounded capacity, and empty handling."""

    def test_enqueue_dequeue_peek_fifo_order(self) -> None:
        """Queue dequeues search requests in FIFO order."""
        queue: Queue[str] = Queue()
        self.assertTrue(queue.is_empty())

        queue.enqueue("Ali")
        queue.enqueue("0300-123")
        queue.enqueue("Lahore")

        self.assertEqual(len(queue), 3)
        self.assertEqual(queue.peek(), "Ali")
        self.assertEqual(queue.to_list(), ["Ali", "0300-123", "Lahore"])

        self.assertEqual(queue.dequeue(), "Ali")
        self.assertEqual(queue.dequeue(), "0300-123")
        self.assertEqual(queue.dequeue(), "Lahore")
        self.assertTrue(queue.is_empty())

    def test_bounded_recent_search_queue_evicts_oldest(self) -> None:
        """When max_size is reached, enqueue automatically drops the oldest search."""
        recent_searches: Queue[str] = Queue(max_size=3)
        recent_searches.enqueue("q1")
        recent_searches.enqueue("q2")
        recent_searches.enqueue("q3")
        recent_searches.enqueue("q4")

        self.assertEqual(len(recent_searches), 3)
        self.assertEqual(recent_searches.to_list(), ["q2", "q3", "q4"])

    def test_empty_queue_and_invalid_max_size(self) -> None:
        """Empty dequeue/peek raise IndexError; invalid max_size raises ValueError."""
        with self.assertRaises(ValueError):
            Queue(max_size=0)

        queue: Queue[str] = Queue()
        with self.assertRaises(IndexError):
            queue.dequeue()
        with self.assertRaises(IndexError):
            queue.peek()

        queue.enqueue("test")
        queue.clear()
        self.assertTrue(queue.is_empty())
