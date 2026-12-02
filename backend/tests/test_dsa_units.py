"""Unit tests for the pure Python DSA modules (CSC-102)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsa import (
    BookingBST,
    BookingHashTable,
    CircularLinkedList,
    DoublyLinkedList,
    PriorityMaxHeap,
    SeatMatrix,
    SinglyLinkedList,
    SortedBookingSLL,
    UndoStack,
    WaitingQueue,
    binary_search,
    bubble_sort,
    encode_string_key,
    insertion_sort,
    linear_search,
    make_booking_record,
    merge_sort,
    quick_sort,
    selection_sort,
)


def _sample_record(bid: int, cid: str, name: str, row: int, col: int, priority: int = 1):
    return make_booking_record(
        booking_id=bid,
        venue_id=1,
        customer_id=cid,
        customer_name=name,
        row=row,
        col=col,
        priority=priority,
    )


def test_seat_matrix_booking_and_duplicate_guards():
    matrix = SeatMatrix(rows=3, cols=4, venue_id=1)
    assert matrix.total_seats == 12
    assert not matrix.is_full()

    rec1 = _sample_record(1, "CSC-01", "Ali", 0, 0)
    res1 = matrix.book_seat(0, 0, rec1)
    assert res1["success"] is True
    assert res1["seat"]["seat_code"] == "A1"

    # Duplicate seat guard
    rec2 = _sample_record(2, "CSC-02", "Sara", 0, 0)
    res_dup_seat = matrix.book_seat(0, 0, rec2)
    assert res_dup_seat["success"] is False

    # Duplicate active customer guard
    existing = matrix.is_customer_already_booked("csc-01")
    assert existing is not None
    assert existing["seat_code"] == "A1"
    assert matrix.is_customer_already_booked("CSC-99") is None

    # Find busiest row (Lecture MAX, LOC, K)
    matrix.book_seat(1, 0, _sample_record(3, "CSC-03", "Bilal", 1, 0))
    matrix.book_seat(1, 1, _sample_record(4, "CSC-04", "Hina", 1, 1))
    busiest = matrix.find_busiest_row()
    assert busiest["MAX"] == 2
    assert busiest["LOC"] == 2  # 1-based Row 2 (B)
    assert busiest["row_label"] == "B"

    # Cancel seat restores availability
    cancel_res = matrix.cancel_seat(0, 0)
    assert cancel_res["success"] is True
    assert matrix.get_seat(0, 0)["status"] == "available"


def test_singly_linked_list_operations():
    sll = SinglyLinkedList()
    assert sll.delete_first()["success"] is False  # Empty check

    r1 = _sample_record(1, "C1", "Amina", 0, 0)  # A1
    r2 = _sample_record(2, "C2", "Bilal", 0, 1)  # A2
    r3 = _sample_record(3, "C3", "Danyal", 0, 2) # A3

    sll.insert_at_head(r2)
    sll.insert_at_head(r1)
    sll.insert_at_tail(r3)
    assert [n["seat_code"] for n in sll.traverse()] == ["A1", "A2", "A3"]

    r_mid = _sample_record(4, "C4", "Eman", 1, 0)  # B1
    ins_mid = sll.insert_after_prev("A2", r_mid, field="seat_code")
    assert ins_mid["success"] is True
    assert [n["seat_code"] for n in sll.traverse()] == ["A1", "A2", "B1", "A3"]

    search_hit = sll.search_unsorted("B1", field="seat_code")
    assert search_hit["found"] is True
    assert search_hit["position"] == 3

    search_miss = sll.search_unsorted("Z9", field="seat_code")
    assert search_miss["found"] is False
    assert search_miss["LOC"] == "NULL"

    # Delete middle using PRE/CUR
    del_mid = sll.delete_by_value("B1", field="seat_code")
    assert del_mid["success"] is True
    assert [n["seat_code"] for n in sll.traverse()] == ["A1", "A2", "A3"]

    # Delete last and first
    assert sll.delete_last()["deleted"]["seat_code"] == "A3"
    assert sll.delete_first()["deleted"]["seat_code"] == "A1"
    assert sll.delete_last()["deleted"]["seat_code"] == "A2"
    assert sll.size == 0


def test_sorted_sll_finda_ascending_vs_srchsl_descending():
    sorted_list = SortedBookingSLL(sort_field="seat_code")
    # Insert out of order including natural A10 > A2
    sorted_list.insert_sorted_ascending(_sample_record(1, "C1", "Zain", 0, 9))   # A10
    sorted_list.insert_sorted_ascending(_sample_record(2, "C2", "Ali", 0, 1))    # A2
    sorted_list.insert_sorted_ascending(_sample_record(3, "C3", "Sana", 0, 0))   # A1
    sorted_list.insert_sorted_ascending(_sample_record(4, "C4", "Omar", 0, 4))   # A5

    asc_codes = [n["data"]["seat_code"] for n in sorted_list.to_visual()["nodes"]]
    assert asc_codes == ["A1", "A2", "A5", "A10"]

    # SRCHSL descending search (A10 -> A5 -> A2 -> A1)
    hit = sorted_list.srchsl_descending_search("A5")
    assert hit["found"] is True
    assert hit["position"] == 2

    # Missing value A7: A7 < A10 (continue), A7 > A5 (early stop!)
    miss = sorted_list.srchsl_descending_search("A7")
    assert miss["found"] is False
    assert miss["LOC"] == "NULL"
    assert len(miss["steps"]) == 2
    assert "Early Stop" in miss["steps"][-1]["action"]


def test_doubly_linked_list_and_cursor():
    dll = DoublyLinkedList()
    r1 = _sample_record(1, "C1", "One", 0, 0)
    r2 = _sample_record(2, "C2", "Two", 0, 1)
    r3 = _sample_record(3, "C3", "Three", 0, 2)
    r4 = _sample_record(4, "C4", "Four", 0, 3)

    dll.append(r2)
    dll.insert_beginning(r1)
    dll.append(r4)
    dll.insert_after("A2", r3, field="seat_code")

    assert [x["seat_code"] for x in dll.traverse_forward()] == ["A1", "A2", "A3", "A4"]
    assert [x["seat_code"] for x in dll.traverse_backward()] == ["A4", "A3", "A2", "A1"]

    # Cursor navigation (Lab 6 Task 6)
    assert dll.move_cursor("head")["cursor"]["seat_code"] == "A1"
    assert dll.move_cursor("prev")["moved"] is False
    assert dll.move_cursor("next")["cursor"]["seat_code"] == "A2"
    assert dll.move_cursor("tail")["cursor"]["seat_code"] == "A4"
    assert dll.move_cursor("next")["moved"] is False

    # Lab 6 Task 4: 1-based position
    pos_res = dll.search_position("A3", field="seat_code")
    assert pos_res["position"] == 3
    assert dll.search_position("Z9", field="seat_code")["position"] == -1

    # Deletions (Assignment 1 Q4)
    assert dll.delete_by_value("A2", field="seat_code")["success"] is True
    assert dll.delete_first()["deleted"]["seat_code"] == "A1"
    assert dll.delete_last()["deleted"]["seat_code"] == "A4"
    assert [x["seat_code"] for x in dll.traverse_forward()] == ["A3"]


def test_circular_linked_list_and_josephus_lecture_example():
    cll = CircularLinkedList()
    cll.insert_empty({"label": "Row A"})
    cll.insert_last({"label": "Row B"})
    cll.insert_last({"label": "Row C"})
    cll.insert_first({"label": "VIP"})

    assert [x["label"] for x in cll.traverse()] == ["VIP", "Row A", "Row B", "Row C"]
    assert cll.tail.next is cll.head

    # Search with predLoc / location
    search = cll.search_circular("Row B", field="label")
    assert search["found"] is True
    assert search["predLoc"] != "NULL"

    # Rotation wraps around from tail back to head
    cll.reset_cursor()
    for _ in range(3):
        step = cll.rotate()
        assert step["wrapped_around"] is False
    wrap = cll.rotate()
    assert wrap["wrapped_around"] is True
    assert wrap["current"]["label"] == "VIP"

    # Delete first preserves TAIL->NEXT == HEAD
    cll.delete_first()
    assert cll.tail.next is cll.head
    assert [x["label"] for x in cll.traverse()] == ["Row A", "Row B", "Row C"]

    # Lecture 3 Josephus Problem: N=10, M=3 -> [4,8,2,7,3,10,9,1,6], survivor=5
    jos = CircularLinkedList.josephus_simulation(n=10, m=3)
    assert jos["elimination_order"] == [4, 8, 2, 7, 3, 10, 9, 1, 6]
    assert jos["survivor"] == 5


def test_undo_stack_lifo_and_checks():
    stack = UndoStack(max_size=2)
    # Underflow check
    pop_empty = stack.pop()
    assert pop_empty["success"] is False
    assert pop_empty["underflow"] is True

    assert stack.push({"action_type": "book", "seat_code": "A1"})["success"] is True
    assert stack.push({"action_type": "book", "seat_code": "A2"})["success"] is True

    # Overflow check
    ovf = stack.push({"action_type": "book", "seat_code": "A3"})
    assert ovf["success"] is False
    assert ovf["overflow"] is True

    # Peek doesn't remove
    assert stack.peek()["seat_code"] == "A2"
    assert stack.size == 2

    # LIFO pop order + Lecture 3 TOS/MAXSTK visual fields
    vis_stack = stack.to_visual()
    assert vis_stack["tos"] == 2
    assert vis_stack["maxstk"] == 2
    assert stack.pop()["popped"]["seat_code"] == "A2"
    assert stack.pop()["popped"]["seat_code"] == "A1"
    assert stack.is_empty() is True


def test_waiting_queue_fifo_and_checks():
    q = WaitingQueue(max_size=2)
    assert q.dequeue()["underflow"] is True

    assert q.enqueue({"customer_id": "U1", "customer_name": "Ali"})["success"] is True
    assert q.enqueue({"customer_id": "U2", "customer_name": "Sara"})["success"] is True
    assert q.enqueue({"customer_id": "U3", "customer_name": "Zain"})["overflow"] is True

    vis_q = q.to_visual()
    assert vis_q["count"] == 2
    assert vis_q["maxsize"] == 2
    assert q.contains_customer("u2")["position"] == 2
    assert q.dequeue()["customer"]["customer_id"] == "U1"
    assert q.dequeue()["customer"]["customer_id"] == "U2"
    assert q.is_empty() is True


def test_waiting_queue_priority_preemption_and_fifo_ties():
    q = WaitingQueue(max_size=10)
    assert q.enqueue({"customer_id": "STD-1", "customer_name": "Ali", "priority": 1})["position"] == 1
    assert q.enqueue({"customer_id": "SEN-1", "customer_name": "Sara", "priority": 2})["position"] == 1
    assert q.enqueue({"customer_id": "VIP-1", "customer_name": "Dean", "priority": 3})["position"] == 1
    # Equal priority stays behind earlier arrivals of the same priority (FIFO tie-breaker)
    assert q.enqueue({"customer_id": "VIP-2", "customer_name": "Chair", "priority": 3})["position"] == 2
    assert q.enqueue({"customer_id": "STD-2", "customer_name": "Bilal", "priority": 1})["position"] == 5

    order = [item["customer_id"] for item in q.to_visual()["items"]]
    assert order == ["VIP-1", "VIP-2", "SEN-1", "STD-1", "STD-2"]
    assert [q.dequeue()["customer"]["customer_id"] for _ in range(5)] == order
    assert q.is_empty() is True


def test_searching_and_sorting_with_dry_runs():
    records = [
        _sample_record(1, "C3", "Zain", 0, 9),   # A10
        _sample_record(2, "C1", "Ali", 0, 1),    # A2
        _sample_record(3, "C2", "Bilal", 0, 0),  # A1
        _sample_record(4, "C4", "Sara", 1, 2),   # B3
    ]

    # All 5 Lecture 9 sorting algorithms ascending by seat_code
    for sorter in (selection_sort, insertion_sort, bubble_sort, merge_sort, quick_sort):
        res_asc = sorter(records, field="seat_code", ascending=True)
        assert [r["seat_code"] for r in res_asc["sorted"]] == ["A1", "A2", "A10", "B3"]
        res_desc = sorter(records, field="seat_code", ascending=False)
        assert [r["seat_code"] for r in res_desc["sorted"]] == ["B3", "A10", "A2", "A1"]

    sel = selection_sort(records, field="seat_code", ascending=True)
    assert sel["total_passes"] == 3

    # Bubble Sort early exit on already-sorted list
    bub = bubble_sort(sel["sorted"], field="seat_code", ascending=True)
    assert bub["total_passes"] == 1
    assert bub["passes"][0]["early_exit"] is True

    # Linear Search
    lin = linear_search(records, "Bilal", field="customer_name")
    assert lin["found"] is True
    assert lin["LOC"] == 3

    # Binary Search (auto-sorts if unsorted)
    bs = binary_search(records, "A10", field="seat_code")
    assert bs["found"] is True
    assert bs["pre_sorted"] is True
    assert bs["record"]["customer_name"] == "Zain"


def test_bst_traversals_duplicate_and_deletions():
    bst = BookingBST(key_field="customer_id")
    keys = ["C50", "C30", "C70", "C20", "C40", "C35", "C60", "C80"]
    for idx, k in enumerate(keys, start=1):
        res = bst.insert(_sample_record(idx, k, f"User {k}", 0, idx - 1))
        assert res["duplicate"] is False

    # Lecture 5 O(h) duplicate detection
    dup = bst.insert(_sample_record(99, "c30", "Duplicate", 1, 0))
    assert dup["duplicate"] is True
    assert bst.size == 8

    # Lecture 6 Traversals: Inorder is strictly sorted ascending
    vis = bst.to_visual()
    assert vis["inorder"] == sorted(keys)
    assert len(vis["preorder"]) == 8
    assert len(vis["postorder"]) == 8
    assert len(vis["level_order"]) == 8
    assert bst.search("C35")["found"] is True
    assert bst.search("C99")["found"] is False

    # Lecture 6 Deletion cases:
    # 1) Leaf node (C20)
    d_leaf = bst.delete("C20")
    assert d_leaf["deleted"] is True
    assert "Case 1" in d_leaf["case"]

    # 2) One child node (C40 -> left child C35)
    d_one = bst.delete("C40")
    assert d_one["deleted"] is True
    assert "Case 2" in d_one["case"]

    # 3) Two children node (C50 root -> inorder successor C60)
    d_two = bst.delete("C50")
    assert d_two["deleted"] is True
    assert "Case 3" in d_two["case"]
    assert [r["customer_id"] for r in bst.inorder()] == ["C30", "C35", "C60", "C70", "C80"]


def test_priority_max_heap_operations():
    heap = PriorityMaxHeap()
    r1 = _sample_record(1, "U1", "Standard", 0, 0, priority=1)
    r2 = _sample_record(2, "U2", "Senior", 0, 1, priority=2)
    r3 = _sample_record(3, "U3", "VIP", 0, 2, priority=3)

    heap.insert(r1)
    heap.insert(r2)
    heap.insert(r3)
    vis = heap.to_visual()
    assert vis["size"] == 3
    assert vis["root"]["index"] == 1
    assert vis["root"]["customer_id"] == "U3"
    assert [entry["customer_id"] for entry in vis["priority_order"]] == ["U3", "U2", "U1"]
    assert heap.size == 3  # priority_order inspection must not mutate heap state

    # Extract in priority order (3 -> 2 -> 1)
    assert heap.delete_max()["customer_id"] == "U3"
    assert heap.delete_max()["customer_id"] == "U2"
    assert heap.delete_max()["customer_id"] == "U1"
    assert heap.delete_max() is None

    # Bottom-up O(N) BuildHeap
    build_res = heap.build_heap([r1, r2, r3])
    assert build_res["size"] == 3
    assert heap.to_visual()["root"]["priority"] == 3


def test_hashing_encoding_and_all_four_strategies():
    # Lecture 10-11 Slide 22: A=1, B=2, '1'=28 -> ((1*37)+2)*37 + 28 = 1471
    assert encode_string_key("AB1") == 1471

    recs = [
        _sample_record(1, "C01", "Alpha", 0, 0),
        _sample_record(2, "C02", "Beta", 0, 1),
        _sample_record(3, "C03", "Gamma", 0, 2),
        _sample_record(4, "C04", "Delta", 0, 3),
        _sample_record(5, "C05", "Epsilon", 0, 4),
    ]

    for strat in ("separate_chaining", "linear_probing", "quadratic_probing", "double_hashing"):
        ht = BookingHashTable.from_records(recs, table_size=7, strategy=strat)
        vis = ht.to_visual()
        assert vis["strategy"] == strat
        assert vis["count"] == 5
        for rec in recs:
            hit = ht.search(rec["customer_id"])
            assert hit["found"] is True
            assert hit["record"]["seat_code"] == rec["seat_code"]
        assert ht.search("MISSING")["found"] is False

    # Verify Tombstone behavior in open addressing
    ht_lin = BookingHashTable.from_records(recs, table_size=7, strategy="linear_probing")
    del_res = ht_lin.delete("C02")
    assert del_res["deleted"] is True
    assert del_res.get("tombstone") is True
    # Subsequent entries sharing probe paths must remain reachable
    for cid in ("C01", "C03", "C04", "C05"):
        assert ht_lin.search(cid)["found"] is True
