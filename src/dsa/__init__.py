"""Data Structures and Algorithms package for the Contact Search Management System."""

from src.dsa.hash_table import HashNode, HashTable
from src.dsa.linked_list import LinkedList, ListNode
from src.dsa.queue import Queue
from src.dsa.searching import (
    binary_search,
    binary_search_all_by_name,
    binary_search_prefix,
    linear_search,
    linear_search_by_field,
    linear_search_contacts,
)
from src.dsa.sorting import merge_sort, sort_contacts_by_name
from src.dsa.stack import Stack, UndoAction
from src.dsa.tree import BinarySearchTree, BSTNode
from src.dsa.trie import ContactTrie, TrieNode

__all__ = [
    "BSTNode",
    "BinarySearchTree",
    "ContactTrie",
    "HashNode",
    "HashTable",
    "LinkedList",
    "ListNode",
    "Queue",
    "Stack",
    "TrieNode",
    "UndoAction",
    "binary_search",
    "binary_search_all_by_name",
    "binary_search_prefix",
    "linear_search",
    "linear_search_by_field",
    "linear_search_contacts",
    "merge_sort",
    "sort_contacts_by_name",
]
