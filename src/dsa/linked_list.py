"""Custom Singly Linked List for sequential contact management.

Time Complexity (Big O):
- insert_at_beginning (prepend): O(1)
- insert / append (at tail with tail pointer): O(1)
- delete_by_phone / delete_by_name: O(n)
- find_by_phone / find_by_name: O(n)
- traverse: O(n)
"""

from typing import Any, Iterator, List, Optional


class ListNode:
    """Node in a singly linked list storing a contact and a pointer to the next node."""

    def __init__(self, data: Any) -> None:
        self.data = data
        self.next: Optional["ListNode"] = None


class LinkedList:
    """Custom Singly Linked List for inserting, deleting, finding, and traversing contacts."""

    def __init__(self) -> None:
        self.head: Optional[ListNode] = None
        self.tail: Optional[ListNode] = None
        self._size: int = 0

    def is_empty(self) -> bool:
        """Return True if the linked list contains no nodes."""
        return self.head is None

    def __len__(self) -> int:
        """Return the number of contacts stored in the linked list."""
        return self._size

    def __iter__(self) -> Iterator[Any]:
        """Allow iteration over contacts from head to tail."""
        current = self.head
        while current is not None:
            yield current.data
            current = current.next

    def insert_at_beginning(self, contact: Any) -> None:
        """Insert a contact at the head of the list in O(1) time."""
        new_node = ListNode(contact)
        if self.head is None:
            self.head = new_node
            self.tail = new_node
        else:
            new_node.next = self.head
            self.head = new_node
        self._size += 1

    def insert(self, contact: Any) -> None:
        """Append a contact to the tail of the list in O(1) time."""
        new_node = ListNode(contact)
        if self.head is None:
            self.head = new_node
            self.tail = new_node
        else:
            assert self.tail is not None
            self.tail.next = new_node
            self.tail = new_node
        self._size += 1

    def delete_by_phone(self, phone: str) -> bool:
        """Delete the first contact matching the given phone number.

        Returns True if a contact was removed, False otherwise.
        """
        target = phone.strip()
        current = self.head
        previous: Optional[ListNode] = None

        while current is not None:
            contact_phone = str(getattr(current.data, "phone", "")).strip()
            if contact_phone == target:
                self._unlink_node(previous, current)
                return True
            previous = current
            current = current.next

        return False

    def delete_by_name(self, name: str) -> bool:
        """Delete the first contact matching the given name (case-insensitive).

        Returns True if a contact was removed, False otherwise.
        """
        target = name.strip().lower()
        current = self.head
        previous: Optional[ListNode] = None

        while current is not None:
            contact_name = str(getattr(current.data, "name", "")).strip().lower()
            if contact_name == target:
                self._unlink_node(previous, current)
                return True
            previous = current
            current = current.next

        return False

    def delete_by_id(self, contact_id: int) -> bool:
        """Delete the contact matching `contact_id`. Returns True if removed."""
        current = self.head
        previous: Optional[ListNode] = None

        while current is not None:
            if getattr(current.data, "contact_id", None) == contact_id:
                self._unlink_node(previous, current)
                return True
            previous = current
            current = current.next

        return False

    def update_by_id(self, contact_id: int, updated_contact: Any) -> bool:
        """Replace contact data in-place for `contact_id`. Returns True if found."""
        current = self.head
        while current is not None:
            if getattr(current.data, "contact_id", None) == contact_id:
                current.data = updated_contact
                return True
            current = current.next
        return False

    def _unlink_node(self, previous: Optional[ListNode], current: ListNode) -> None:
        """Update head, tail, and next pointers to remove `current` from the list."""
        if previous is None:
            # Removing the head node
            self.head = current.next
        else:
            previous.next = current.next

        if current is self.tail:
            # Update tail pointer when removing the last node
            self.tail = previous

        self._size -= 1

    def find_by_phone(self, phone: str) -> Optional[Any]:
        """Find and return the contact with the given phone number, or None."""
        target = phone.strip()
        current = self.head
        while current is not None:
            if str(getattr(current.data, "phone", "")).strip() == target:
                return current.data
            current = current.next
        return None

    def find_by_name(self, name: str, exact: bool = False) -> List[Any]:
        """Find contacts whose name matches the query (case-insensitive).

        When exact=False, performs substring matching; when exact=True, requires full match.
        """
        query = name.strip().lower()
        if not query:
            return []

        matches: List[Any] = []
        current = self.head
        while current is not None:
            contact_name = str(getattr(current.data, "name", "")).strip().lower()
            if (exact and contact_name == query) or (not exact and query in contact_name):
                matches.append(current.data)
            current = current.next
        return matches

    def traverse(self) -> List[Any]:
        """Return all contacts in head-to-tail order as a Python list."""
        result: List[Any] = []
        current = self.head
        while current is not None:
            result.append(current.data)
            current = current.next
        return result

    def clear(self) -> None:
        """Remove all nodes from the linked list."""
        self.head = None
        self.tail = None
        self._size = 0
