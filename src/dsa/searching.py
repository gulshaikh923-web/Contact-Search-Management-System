"""Manual Linear Search and Binary Search algorithms for contacts.

Time Complexity (Big O):
- linear_search / linear_search_contacts: O(n) time, O(1) auxiliary space
- binary_search (on sorted data): O(log n) time, O(1) iterative space
- binary_search_all_by_name: O(log n + k) time (k = number of matching contacts)
"""

from typing import Callable, List, Optional, Sequence, TypeVar

T = TypeVar("T")


def _default_name_key(item: T) -> str:
    """Extract normalized contact name for string-based searching."""
    return str(getattr(item, "name", item)).strip().lower()


def linear_search(
    items: Sequence[T],
    target: str,
    key: Optional[Callable[[T], str]] = None,
) -> Optional[int]:
    """Perform manual Linear Search on a sequence for an exact match.

    Returns the index of the first matching item, or None if not found.
    Works on both sorted and unsorted contact lists in O(n) time.
    """
    key_fn = key if key is not None else _default_name_key
    normalized_target = target.strip().lower()

    for index in range(len(items)):
        if key_fn(items[index]).strip().lower() == normalized_target:
            return index

    return None


def linear_search_contacts(contacts: Sequence[T], query: str) -> List[T]:
    """Perform manual Linear Search across name, phone, and email fields.

    Supports partial (substring) matching on unsorted contact collections.
    """
    normalized_query = query.strip().lower()
    if not normalized_query:
        return []

    matches: List[T] = []
    for contact in contacts:
        name = str(getattr(contact, "name", "")).lower()
        phone = str(getattr(contact, "phone", "")).lower()
        email = str(getattr(contact, "email", "")).lower()
        if (
            normalized_query in name
            or normalized_query in phone
            or normalized_query in email
        ):
            matches.append(contact)

    return matches


def binary_search(
    sorted_items: Sequence[T],
    target: str,
    key: Optional[Callable[[T], str]] = None,
) -> Optional[int]:
    """Perform manual iterative Binary Search on a sorted sequence.

    Precondition: `sorted_items` must be sorted in ascending order by `key`.
    Returns the index of a matching element in O(log n) time, or None if absent.
    """
    key_fn = key if key is not None else _default_name_key
    normalized_target = target.strip().lower()

    low = 0
    high = len(sorted_items) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_value = key_fn(sorted_items[mid]).strip().lower()

        if mid_value == normalized_target:
            return mid
        if mid_value < normalized_target:
            low = mid + 1
        else:
            high = mid - 1

    return None


def binary_search_all_by_name(
    sorted_contacts: Sequence[T],
    name: str,
) -> List[T]:
    """Find all contacts with an exact name match from a name-sorted list.

    Uses Binary Search to locate the leftmost match in O(log n), then collects
    adjacent duplicates in O(k).
    """
    normalized_target = name.strip().lower()
    if not normalized_target or not sorted_contacts:
        return []

    # Step 1: Binary search for the leftmost (first) matching index
    low = 0
    high = len(sorted_contacts) - 1
    first_index: Optional[int] = None

    while low <= high:
        mid = (low + high) // 2
        mid_name = _default_name_key(sorted_contacts[mid])
        if mid_name == normalized_target:
            first_index = mid
            high = mid - 1  # Keep searching left half for earlier duplicates
        elif mid_name < normalized_target:
            low = mid + 1
        else:
            high = mid - 1

    if first_index is None:
        return []

    # Step 2: Collect all contiguous contacts sharing the same name
    matches: List[T] = []
    idx = first_index
    while idx < len(sorted_contacts) and _default_name_key(sorted_contacts[idx]) == normalized_target:
        matches.append(sorted_contacts[idx])
        idx += 1

    return matches


def binary_search_prefix(
    sorted_contacts: Sequence[T],
    prefix: str,
) -> List[T]:
    """Find all contacts whose name starts with `prefix` using Binary Search.

    Locates the lower bound index where names >= prefix in O(log n), then
    collects contiguous prefix matches in O(k).
    """
    normalized_prefix = prefix.strip().lower()
    if not normalized_prefix or not sorted_contacts:
        return []

    low = 0
    high = len(sorted_contacts) - 1
    first_index: Optional[int] = None

    while low <= high:
        mid = (low + high) // 2
        mid_name = _default_name_key(sorted_contacts[mid])
        if mid_name >= normalized_prefix:
            first_index = mid
            high = mid - 1
        else:
            low = mid + 1

    if first_index is None:
        return []

    matches: List[T] = []
    idx = first_index
    while idx < len(sorted_contacts):
        candidate_name = _default_name_key(sorted_contacts[idx])
        if not candidate_name.startswith(normalized_prefix):
            break
        matches.append(sorted_contacts[idx])
        idx += 1

    return matches


def linear_search_by_field(
    contacts: Sequence[T],
    query: str,
    field: str = "email",
) -> List[T]:
    """Perform manual Linear Search matching `query` inside a specific Contact field."""
    normalized_query = query.strip().lower()
    if not normalized_query:
        return []

    matches: List[T] = []
    for contact in contacts:
        field_value = str(getattr(contact, field, "")).lower()
        if normalized_query in field_value:
            matches.append(contact)
    return matches
