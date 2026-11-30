"""
Pure Python Data Structures & Algorithms (ADT) package for Smart Seat Selector.
Aligned with Dr. Syeda Nazia Ashraf's CSC-102 Lectures 1-11.
"""

from dsa.bst import BookingBST, BSTNode
from dsa.circular_linked_list import CircularLinkedList, CNode
from dsa.doubly_linked_list import DNode, DoublyLinkedList
from dsa.hashing import BookingHashTable, encode_string_key
from dsa.heap import PriorityMaxHeap
from dsa.queue import QueueNode, WaitingQueue
from dsa.records import (
    extract_compare_key,
    extract_query_key,
    make_booking_record,
    make_seat_code,
    parse_seat_code,
)
from dsa.searching import binary_search, linear_search
from dsa.seat_matrix import SeatMatrix
from dsa.singly_linked_list import SLLNode, SinglyLinkedList, SortedBookingSLL
from dsa.sorting import (
    bubble_sort,
    insertion_sort,
    merge_sort,
    quick_sort,
    selection_sort,
)
from dsa.stack import StackNode, UndoStack

__all__ = [
    "SeatMatrix",
    "SLLNode",
    "SinglyLinkedList",
    "SortedBookingSLL",
    "DNode",
    "DoublyLinkedList",
    "CNode",
    "CircularLinkedList",
    "StackNode",
    "UndoStack",
    "QueueNode",
    "WaitingQueue",
    "BSTNode",
    "BookingBST",
    "PriorityMaxHeap",
    "BookingHashTable",
    "encode_string_key",
    "linear_search",
    "binary_search",
    "selection_sort",
    "insertion_sort",
    "bubble_sort",
    "merge_sort",
    "quick_sort",
    "make_seat_code",
    "parse_seat_code",
    "make_booking_record",
    "extract_compare_key",
    "extract_query_key",
]
