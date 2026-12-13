"""Performance benchmark utilities for all custom DSA modules.

Generates deterministic sample contacts (default >= 1,000) and measures actual
execution times for Linear Search, Binary Search, Hash Table, Merge Sort,
Binary Search Tree, and Trie autocomplete.
"""

from dataclasses import dataclass
import random
import time
from typing import List

from src.dsa.hash_table import HashTable
from src.dsa.searching import binary_search, linear_search
from src.dsa.sorting import merge_sort
from src.dsa.tree import BinarySearchTree
from src.dsa.trie import ContactTrie
from src.models.contact import Contact
from src.models.validation import DEFAULT_CATEGORIES


FIRST_NAMES = (
    "Aarav", "Ahmed", "Ali", "Amna", "Ayesha", "Bilal", "Danyal", "Fatima",
    "Ghulam", "Gul", "Hamza", "Hassan", "Hina", "Ibrahim", "Kamran", "Khadija",
    "Mahmood", "Mariam", "Nadia", "Omar", "Qadir", "Raza", "Saad", "Sana",
    "Sara", "Tariq", "Usman", "Yasir", "Zain", "Zainab",
)

LAST_NAMES = (
    "Abbasi", "Afridi", "Ahmad", "Akram", "Ansari", "Baig", "Butt", "Chaudhry",
    "Farooq", "Gillani", "Hashmi", "Javed", "Khan", "Malik", "Mirza", "Mohammad",
    "Niazi", "Qureshi", "Raza", "Saeed", "Shah", "Sheikh", "Siddiqui", "Tariq",
)

CITIES = ("Lahore", "Karachi", "Islamabad", "Peshawar", "Quetta", "Multan", "Faisalabad")


@dataclass
class BenchmarkMetric:
    """Single timing result from running a DSA benchmark."""

    algorithm: str
    operation: str
    dataset_size: int
    duration_ms: float
    complexity: str
    verified_correct: bool


def generate_sample_contacts(count: int = 1000, seed: int = 42) -> List[Contact]:
    """Generate `count` deterministic unique sample Contact records."""
    if count <= 0:
        raise ValueError("count must be a positive integer.")

    rng = random.Random(seed)
    contacts: List[Contact] = []

    for idx in range(count):
        first = FIRST_NAMES[idx % len(FIRST_NAMES)]
        last = LAST_NAMES[(idx // len(FIRST_NAMES)) % len(LAST_NAMES)]
        # Append zero-padded index so names stay distinct for exact binary/BST search
        name = f"{first} {last} {idx:04d}"
        phone = f"0300-{1000000 + idx:07d}"
        email = f"{first.lower()}.{last.lower()}.{idx}@example.com"
        address = f"Street {(idx % 50) + 1}, {CITIES[idx % len(CITIES)]}"
        category = DEFAULT_CATEGORIES[idx % len(DEFAULT_CATEGORIES)]
        contacts.append(
            Contact(
                contact_id=idx + 1,
                name=name,
                phone=phone,
                email=email,
                address=address,
                category=category,
                is_favorite=(idx % 10 == 0),
            )
        )

    rng.shuffle(contacts)
    return contacts


def run_dsa_benchmarks(count: int = 1000, lookups: int = 200) -> List[BenchmarkMetric]:
    """Run real timing benchmarks on `count` contacts for all required DSA engines."""
    unsorted_contacts = generate_sample_contacts(count=count)
    sample_targets = [
        unsorted_contacts[(i * max(1, count // lookups)) % count]
        for i in range(min(lookups, count))
    ]
    results: List[BenchmarkMetric] = []

    # 1. Merge Sort (O(n log n))
    t0 = time.perf_counter()
    sorted_contacts = merge_sort(unsorted_contacts, key=lambda c: c.name.lower())
    t1 = time.perf_counter()
    is_sorted = all(
        sorted_contacts[i].name.lower() <= sorted_contacts[i + 1].name.lower()
        for i in range(len(sorted_contacts) - 1)
    )
    results.append(
        BenchmarkMetric(
            algorithm="Merge Sort",
            operation=f"Sort {count} contacts by name",
            dataset_size=count,
            duration_ms=(t1 - t0) * 1000.0,
            complexity="O(n log n)",
            verified_correct=is_sorted and len(sorted_contacts) == count,
        )
    )

    # 2. Linear Search (O(n)) across `lookups` queries
    t0 = time.perf_counter()
    linear_ok = True
    for target in sample_targets:
        idx = linear_search(unsorted_contacts, target.name)
        if idx is None or unsorted_contacts[idx].phone != target.phone:
            linear_ok = False
    t1 = time.perf_counter()
    results.append(
        BenchmarkMetric(
            algorithm="Linear Search",
            operation=f"{len(sample_targets)} exact name lookups (unsorted)",
            dataset_size=count,
            duration_ms=(t1 - t0) * 1000.0,
            complexity="O(n) per search",
            verified_correct=linear_ok,
        )
    )

    # 3. Binary Search (O(log n)) across `lookups` queries on Merge-Sorted data
    t0 = time.perf_counter()
    binary_ok = True
    for target in sample_targets:
        idx = binary_search(sorted_contacts, target.name)
        if idx is None or sorted_contacts[idx].phone != target.phone:
            binary_ok = False
    t1 = time.perf_counter()
    results.append(
        BenchmarkMetric(
            algorithm="Binary Search",
            operation=f"{len(sample_targets)} exact name lookups (sorted)",
            dataset_size=count,
            duration_ms=(t1 - t0) * 1000.0,
            complexity="O(log n) per search",
            verified_correct=binary_ok,
        )
    )

    # 4. Hash Table (O(1) avg) insert + lookups
    ht = HashTable()
    t0 = time.perf_counter()
    for contact in unsorted_contacts:
        ht.insert(contact.phone, contact)
    hash_ok = len(ht) == count
    for target in sample_targets:
        found = ht.search(target.phone)
        if found is None or found.phone != target.phone:
            hash_ok = False
    t1 = time.perf_counter()
    results.append(
        BenchmarkMetric(
            algorithm="Hash Table",
            operation=f"Insert {count} + {len(sample_targets)} phone lookups",
            dataset_size=count,
            duration_ms=(t1 - t0) * 1000.0,
            complexity="O(1) avg per op",
            verified_correct=hash_ok,
        )
    )

    # 5. Binary Search Tree (insert in shuffled order + search + inorder)
    bst = BinarySearchTree()
    t0 = time.perf_counter()
    for contact in unsorted_contacts:
        bst.insert(contact)
    bst_ok = len(bst) == count
    for target in sample_targets:
        matches = bst.search(target.name)
        if not matches or matches[0].phone != target.phone:
            bst_ok = False
    ordered = bst.inorder_traversal()
    if len(ordered) != count:
        bst_ok = False
    t1 = time.perf_counter()
    results.append(
        BenchmarkMetric(
            algorithm="Binary Search Tree",
            operation=f"Insert {count} + {len(sample_targets)} searches + inorder",
            dataset_size=count,
            duration_ms=(t1 - t0) * 1000.0,
            complexity="O(log n) avg, O(n) traversal",
            verified_correct=bst_ok,
        )
    )

    # 6. ContactTrie (O(L) prefix autocomplete)
    trie = ContactTrie()
    t0 = time.perf_counter()
    for contact in unsorted_contacts:
        trie.insert(contact)
    trie_hits = trie.search_prefix("ghul", limit=10)
    t1 = time.perf_counter()
    trie_ok = len(trie) == count and len(trie_hits) > 0 and all(
        c.name.lower().startswith("ghul") for c in trie_hits
    )
    results.append(
        BenchmarkMetric(
            algorithm="Trie (Autocomplete)",
            operation=f"Insert {count} + prefix search ('ghul')",
            dataset_size=count,
            duration_ms=(t1 - t0) * 1000.0,
            complexity="O(L) per op",
            verified_correct=trie_ok,
        )
    )

    return results
