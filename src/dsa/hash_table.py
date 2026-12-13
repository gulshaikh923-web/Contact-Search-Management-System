"""Custom Hash Table for fast contact lookup using phone numbers as keys.

Collisions are resolved manually using separate chaining (singly linked nodes per bucket).
Includes automatic rehashing when the load factor exceeds 0.75.

Time Complexity (Big O):
- insert / search / delete (average): O(1)
- insert / search / delete (worst-case when all keys collide): O(n)
- rehash (occasional resize): O(n)
"""

from typing import Any, List, Optional


class HashNode:
    """Node inside a hash bucket chain storing a phone key, contact value, and next link."""

    def __init__(self, key: str, value: Any) -> None:
        self.key = key
        self.value = value
        self.next: Optional["HashNode"] = None


class HashTable:
    """Custom Hash Table indexed by phone numbers with separate chaining."""

    LOAD_FACTOR_THRESHOLD = 0.75

    def __init__(self, initial_capacity: int = 16) -> None:
        if initial_capacity <= 0:
            raise ValueError("initial_capacity must be positive.")
        self.capacity = initial_capacity
        self.buckets: List[Optional[HashNode]] = [None] * self.capacity
        self._size: int = 0

    def __len__(self) -> int:
        """Return the number of contacts stored in the hash table."""
        return self._size

    def __contains__(self, phone: str) -> bool:
        """Support `phone in hash_table` checks."""
        return self.search(phone) is not None

    def load_factor(self) -> float:
        """Return the current load factor (size / capacity)."""
        return self._size / self.capacity

    @staticmethod
    def _normalize_key(phone: str) -> str:
        """Normalize phone key by stripping surrounding whitespace."""
        if not isinstance(phone, str) or not phone.strip():
            raise ValueError("Phone key must be a non-empty string.")
        return phone.strip()

    def _hash(self, key: str, capacity: Optional[int] = None) -> int:
        """Compute bucket index manually using a polynomial rolling hash."""
        cap = capacity if capacity is not None else self.capacity
        hash_value = 0
        prime_base = 31
        for char in key:
            hash_value = (hash_value * prime_base + ord(char)) % cap
        return hash_value

    def _rehash(self) -> None:
        """Double bucket capacity and redistribute all existing nodes."""
        old_buckets = self.buckets
        self.capacity *= 2
        self.buckets = [None] * self.capacity
        self._size = 0

        for head in old_buckets:
            current = head
            while current is not None:
                self.insert(current.key, current.value)
                current = current.next

    def insert(self, phone: str, contact: Any) -> None:
        """Insert or update a contact using its phone number as the hash key."""
        key = self._normalize_key(phone)

        if (self._size + 1) / self.capacity > self.LOAD_FACTOR_THRESHOLD:
            self._rehash()

        index = self._hash(key)
        current = self.buckets[index]

        # Update value if phone key already exists in the chain
        while current is not None:
            if current.key == key:
                current.value = contact
                return
            current = current.next

        # Insert new node at the head of the bucket's chain (O(1))
        new_node = HashNode(key, contact)
        new_node.next = self.buckets[index]
        self.buckets[index] = new_node
        self._size += 1

    def search(self, phone: str) -> Optional[Any]:
        """Look up a contact by exact phone number. Returns Contact or None."""
        key = self._normalize_key(phone)
        index = self._hash(key)
        current = self.buckets[index]

        while current is not None:
            if current.key == key:
                return current.value
            current = current.next

        return None

    def delete(self, phone: str) -> bool:
        """Delete a contact by phone number. Returns True if removed, False if not found."""
        key = self._normalize_key(phone)
        index = self._hash(key)
        current = self.buckets[index]
        previous: Optional[HashNode] = None

        while current is not None:
            if current.key == key:
                if previous is None:
                    self.buckets[index] = current.next
                else:
                    previous.next = current.next
                self._size -= 1
                return True
            previous = current
            current = current.next

        return False

    def get_all(self) -> List[Any]:
        """Return all contacts currently stored across all buckets."""
        results: List[Any] = []
        for head in self.buckets:
            current = head
            while current is not None:
                results.append(current.value)
                current = current.next
        return results
