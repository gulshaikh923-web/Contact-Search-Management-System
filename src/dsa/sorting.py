"""Manual Merge Sort implementation for sorting contacts by name.

Time Complexity (Big O):
- Best Case: O(n log n)
- Average Case: O(n log n)
- Worst Case: O(n log n)
- Space Complexity: O(n) for temporary left/right merge arrays
- Stability: Stable (preserves relative order of equal keys)
"""

from typing import Any, Callable, List, Optional, Sequence, TypeVar

T = TypeVar("T")


def _default_name_key(item: Any) -> str:
    """Return case-insensitive contact name for alphabetical sorting."""
    return str(getattr(item, "name", item)).strip().lower()


def merge_sort(
    items: Sequence[T],
    key: Optional[Callable[[T], Any]] = None,
    reverse: bool = False,
) -> List[T]:
    """Sort a sequence manually using the divide-and-conquer Merge Sort algorithm.

    Does not use Python's built-in `sorted()` or `list.sort()`.
    """
    if len(items) <= 1:
        return list(items)

    key_fn = key if key is not None else _default_name_key
    mid = len(items) // 2

    # Divide step: recursively sort left and right halves
    left_half = merge_sort(items[:mid], key=key_fn, reverse=reverse)
    right_half = merge_sort(items[mid:], key=key_fn, reverse=reverse)

    # Conquer step: merge the two sorted halves
    return _merge(left_half, right_half, key_fn=key_fn, reverse=reverse)


def _merge(
    left: List[T],
    right: List[T],
    key_fn: Callable[[T], Any],
    reverse: bool,
) -> List[T]:
    """Merge two already-sorted lists into a single sorted list."""
    merged: List[T] = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        left_key = key_fn(left[i])
        right_key = key_fn(right[j])

        # Use <= / >= so equal keys come from left first (preserves stability)
        take_left = left_key >= right_key if reverse else left_key <= right_key
        if take_left:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    # Append any remaining elements from left or right
    while i < len(left):
        merged.append(left[i])
        i += 1

    while j < len(right):
        merged.append(right[j])
        j += 1

    return merged


def sort_contacts_by_name(contacts: Sequence[T], reverse: bool = False) -> List[T]:
    """Convenience helper to sort Contact objects alphabetically by name using Merge Sort."""
    return merge_sort(contacts, key=_default_name_key, reverse=reverse)
