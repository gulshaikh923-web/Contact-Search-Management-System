"""Custom Binary Search Tree (BST) for indexing and searching contacts by name.

Contacts are ordered by normalized lowercase name. Each node stores a list of
contacts sharing that exact name so contacts with duplicate names are preserved.

Time Complexity (Big O):
- insert: O(log n) average, O(n) worst-case (skewed tree)
- search: O(log n) average, O(n) worst-case
- delete: O(log n) average, O(n) worst-case
- inorder_traversal / preorder_traversal / postorder_traversal: O(n)
"""

from typing import Any, List, Optional


class BSTNode:
    """Node in a Binary Search Tree storing a lowercase name key and matching contacts."""

    def __init__(self, key: str, contact: Any) -> None:
        self.key: str = key
        self.contacts: List[Any] = [contact]
        self.left: Optional["BSTNode"] = None
        self.right: Optional["BSTNode"] = None


class BinarySearchTree:
    """Custom Binary Search Tree for inserting, searching, and traversing contacts by name."""

    def __init__(self) -> None:
        self.root: Optional[BSTNode] = None
        self._count: int = 0

    def is_empty(self) -> bool:
        """Return True if the tree contains no contacts."""
        return self.root is None

    def __len__(self) -> int:
        """Return the total number of contact records stored in the tree."""
        return self._count

    @staticmethod
    def _extract_key(contact: Any) -> str:
        """Extract normalized lowercase contact name used as the BST key."""
        name = str(getattr(contact, "name", "")).strip().lower()
        if not name:
            raise ValueError("Contact name cannot be empty for BST insertion.")
        return name

    def insert(self, contact: Any) -> None:
        """Insert a contact into the BST ordered by contact name."""
        key = self._extract_key(contact)
        if self.root is None:
            self.root = BSTNode(key, contact)
            self._count += 1
            return

        current = self.root
        while current is not None:
            if key < current.key:
                if current.left is None:
                    current.left = BSTNode(key, contact)
                    self._count += 1
                    return
                current = current.left
            elif key > current.key:
                if current.right is None:
                    current.right = BSTNode(key, contact)
                    self._count += 1
                    return
                current = current.right
            else:
                # Same name key: update if phone matches, otherwise append new contact
                new_phone = str(getattr(contact, "phone", "")).strip()
                for idx, existing in enumerate(current.contacts):
                    if new_phone and str(getattr(existing, "phone", "")).strip() == new_phone:
                        current.contacts[idx] = contact
                        return
                current.contacts.append(contact)
                self._count += 1
                return

    def search(self, name: str) -> List[Any]:
        """Search for contacts matching the exact name (case-insensitive)."""
        target = name.strip().lower()
        if not target:
            return []

        current = self.root
        while current is not None:
            if target == current.key:
                return list(current.contacts)
            if target < current.key:
                current = current.left
            else:
                current = current.right
        return []

    def search_prefix(self, prefix: str) -> List[Any]:
        """Return all contacts whose name starts with `prefix` in alphabetical order."""
        target = prefix.strip().lower()
        if not target:
            return []

        results: List[Any] = []
        self._search_prefix_recursive(self.root, target, results)
        return results

    def _search_prefix_recursive(
        self,
        node: Optional[BSTNode],
        prefix: str,
        results: List[Any],
    ) -> None:
        """Traverse only BST branches that can contain names starting with `prefix`."""
        if node is None:
            return

        # Only explore left subtree if node.key is strictly greater than prefix
        if node.key > prefix:
            self._search_prefix_recursive(node.left, prefix, results)

        if node.key.startswith(prefix):
            results.extend(node.contacts)

        # Explore right subtree if node.key <= prefix or starts with prefix
        if node.key <= prefix or node.key.startswith(prefix):
            self._search_prefix_recursive(node.right, prefix, results)

    def delete(self, name: str, phone: Optional[str] = None) -> bool:
        """Delete contact(s) matching `name` (and optional `phone`).

        Returns True if at least one contact was removed, False otherwise.
        """
        target = name.strip().lower()
        if not target:
            return False

        self.root, removed_count = self._delete_recursive(
            self.root,
            target,
            phone.strip() if phone is not None else None,
        )
        self._count -= removed_count
        return removed_count > 0

    def _delete_recursive(
        self,
        node: Optional[BSTNode],
        key: str,
        phone: Optional[str],
    ) -> tuple[Optional[BSTNode], int]:
        """Recursively delete a matching contact or BST node."""
        if node is None:
            return None, 0

        if key < node.key:
            node.left, removed = self._delete_recursive(node.left, key, phone)
            return node, removed

        if key > node.key:
            node.right, removed = self._delete_recursive(node.right, key, phone)
            return node, removed

        # Found node with matching key
        if phone is not None:
            before = len(node.contacts)
            node.contacts = [
                c for c in node.contacts
                if str(getattr(c, "phone", "")).strip() != phone
            ]
            removed = before - len(node.contacts)
            if removed == 0:
                return node, 0
            if node.contacts:
                return node, removed
        else:
            removed = len(node.contacts)
            node.contacts = []

        # Node has no contacts left: remove node from BST
        if node.left is None:
            return node.right, removed
        if node.right is None:
            return node.left, removed

        # Node has two children: replace with in-order successor (min of right subtree)
        successor = self._find_min(node.right)
        node.key = successor.key
        node.contacts = list(successor.contacts)
        node.right, _ = self._delete_recursive(node.right, successor.key, None)
        return node, removed

    @staticmethod
    def _find_min(node: BSTNode) -> BSTNode:
        """Return the leftmost node (minimum key) in a non-empty subtree."""
        current = node
        while current.left is not None:
            current = current.left
        return current

    def inorder_traversal(self) -> List[Any]:
        """Return contacts in sorted alphabetical order (Left -> Root -> Right)."""
        results: List[Any] = []
        self._inorder(self.root, results)
        return results

    def _inorder(self, node: Optional[BSTNode], results: List[Any]) -> None:
        if node is None:
            return
        self._inorder(node.left, results)
        results.extend(node.contacts)
        self._inorder(node.right, results)

    def preorder_traversal(self) -> List[Any]:
        """Return contacts in pre-order (Root -> Left -> Right)."""
        results: List[Any] = []
        self._preorder(self.root, results)
        return results

    def _preorder(self, node: Optional[BSTNode], results: List[Any]) -> None:
        if node is None:
            return
        results.extend(node.contacts)
        self._preorder(node.left, results)
        self._preorder(node.right, results)

    def postorder_traversal(self) -> List[Any]:
        """Return contacts in post-order (Left -> Right -> Root)."""
        results: List[Any] = []
        self._postorder(self.root, results)
        return results

    def _postorder(self, node: Optional[BSTNode], results: List[Any]) -> None:
        if node is None:
            return
        self._postorder(node.left, results)
        self._postorder(node.right, results)
        results.extend(node.contacts)

    def clear(self) -> None:
        """Remove all nodes from the BST."""
        self.root = None
        self._count = 0

    def height(self) -> int:
        """Return the height of the tree (0 for empty, 1 for single root node)."""
        return self._height_recursive(self.root)

    def _height_recursive(self, node: Optional[BSTNode]) -> int:
        if node is None:
            return 0
        return 1 + max(
            self._height_recursive(node.left),
            self._height_recursive(node.right),
        )

    def build_balanced_from_sorted(self, sorted_contacts: List[Any]) -> None:
        """Rebuild the BST as a height-balanced tree from name-sorted contacts in O(n)."""
        self.clear()
        if not sorted_contacts:
            return

        # Group contacts sharing the same normalized name so each BST node is unique
        grouped: List[tuple[str, List[Any]]] = []
        for contact in sorted_contacts:
            key = self._extract_key(contact)
            if grouped and grouped[-1][0] == key:
                grouped[-1][1].append(contact)
            else:
                grouped.append((key, [contact]))
            self._count += 1

        self.root = self._build_balanced_recursive(grouped, 0, len(grouped) - 1)

    def _build_balanced_recursive(
        self,
        grouped: List[tuple[str, List[Any]]],
        low: int,
        high: int,
    ) -> Optional[BSTNode]:
        if low > high:
            return None
        mid = (low + high) // 2
        key, contacts = grouped[mid]
        node = BSTNode(key, contacts[0])
        node.contacts = list(contacts)
        node.left = self._build_balanced_recursive(grouped, low, mid - 1)
        node.right = self._build_balanced_recursive(grouped, mid + 1, high)
        return node
