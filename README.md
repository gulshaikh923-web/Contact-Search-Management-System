# Contact Search Management System

A university-level Data Structures & Algorithms (DSA) desktop application built with **Python**, **Tkinter**, and **SQLite** to demonstrate practical applications of fundamental data structures and algorithms in a real-world contact management and search system.

## Group Members

| # | Name | Roll Number |
|---|------|-------------|
| 1 | Ghulam Qadir | 075 |
| 2 | Gul Mohammad | 097 |

## Technology Stack

- **Language:** Python (Standard Library)
- **GUI Framework:** Tkinter (`tkinter`, `tkinter.ttk`)
- **Persistent Storage:** SQLite (`sqlite3`)
- **Testing:** `unittest`

## DSA Architecture Overview

Each core data structure and algorithm serves a dedicated role in the application:

| Module | Data Structure / Algorithm | Planned Role in System | Target Complexity |
|--------|---------------------------|------------------------|-------------------|
| `src/dsa/linked_list.py` | Linked List | Dynamic sequential contact storage & traversal | Insert: O(1), Search/Delete: O(n) |
| `src/dsa/hash_table.py` | Hash Table (Separate Chaining) | Fast exact lookup by phone number / key | Average: O(1), Worst: O(n) |
| `src/dsa/merge_sort.py` | Merge Sort | Stable sorting of contacts by name, phone, or category | Time: O(n log n), Space: O(n) |
| `src/dsa/binary_search.py` | Binary Search | Fast exact/range search on Merge-Sorted contacts | Time: O(log n) |
| `src/dsa/stack.py` | Stack (LIFO) | Undo history for add, update, and delete actions | Push/Pop/Peek: O(1) |
| `src/dsa/queue.py` | Queue (FIFO) | Task/operation buffering & recent activity queue | Enqueue/Dequeue: O(1) |
| `src/dsa/tree.py` | Tree (BST & Trie) | Ordered indexing (BST) & autocomplete prefix search (Trie) | BST: O(log n) avg, Trie: O(L) |

## Project Structure

```text
Contact_Search_Management_System/
├── .gitignore
├── main.py
├── README.md
├── requirements.txt
├── data/
│   └── .gitkeep
├── src/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── contact.py
│   ├── dsa/
│   │   ├── __init__.py
│   │   ├── linked_list.py
│   │   ├── hash_table.py
│   │   ├── binary_search.py
│   │   ├── merge_sort.py
│   │   ├── stack.py
│   │   ├── queue.py
│   │   └── tree.py
│   ├── database/
│   │   ├── __init__.py
│   │   └── db_manager.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── contact_service.py
│   └── gui/
│       ├── __init__.py
│       └── app.py
└── tests/
    ├── __init__.py
    ├── test_linked_list.py
    ├── test_hash_table.py
    ├── test_binary_search.py
    ├── test_merge_sort.py
    ├── test_stack.py
    ├── test_queue.py
    ├── test_tree.py
    └── test_database.py
```

## Project Status

**Phase 1 — Project Initialization (Current):**
- Folder structure, architectural skeletons, documentation, and test placeholders are set up.
- Core DSA algorithms, SQLite persistence, service coordination, and Tkinter GUI will be implemented in subsequent phases.

## Running Tests (Once Implemented)

```bash
python -m unittest discover -s tests -v
```
