"""
Singly Linked List & Sorted Linked List ADTs.

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lecture 2, pp. 26-76 & Lab 5):
- Each node contains INFO/DATA (value) and LINK/NEXT (address of next node).
- HEAD / START stores the first node address; NULL marks the end of the list.
- Traversal: PTR = START; while PTR != NULL: Process INFO[PTR]; PTR = LINK[PTR].
- Insertion at Beginning: NEW->NEXT = HEAD; HEAD = NEW (order matters!).
- Insertion after PREV: NEW->NEXT = PREV->NEXT; PREV->NEXT = NEW.
- Deletion of Middle/Target: PRE / CUR two-pointer walk; PRE = CUR then CUR = CUR->NEXT.
- IMPORTANT SEPARATION (Lecture Notes p. 2, pp. 20-21 & pp. 28-30):
  1) FINDA (Sorted Insertion) assumes an ASCENDING linked list and finds the
     predecessor location LOC (SAVE, PTR).
  2) SRCHSL (Sorted Search) in Lecture 2 assumes a DESCENDING linked list and stops
     early when ITEM > INFO[PTR] (while continuing when ITEM < INFO[PTR]).
  These two algorithms are kept cleanly separate so their ordering rules are never mixed.
"""

from __future__ import annotations

from typing import Any

from dsa.records import extract_compare_key, extract_query_key


class SLLNode:
    """Single node with DATA (INFO) and NEXT (LINK) plus a synthetic memory address."""

    _addr_counter = 1000

    def __init__(self, data: dict[str, Any]) -> None:
        SLLNode._addr_counter += 4
        self.address: str = f"@{SLLNode._addr_counter}"
        self.data: dict[str, Any] = dict(data)
        self.next: SLLNode | None = None


class SinglyLinkedList:
    """Chronological Booking History implemented as a Singly Linked List."""

    def __init__(self) -> None:
        self.head: SLLNode | None = None
        self.size: int = 0

    def _snapshot_chain(self, limit: int = 12) -> str:
        if self.head is None:
            return "HEAD -> NULL"
        labels: list[str] = []
        ptr = self.head
        count = 0
        while ptr is not None and count < limit:
            code = ptr.data.get("seat_code", str(ptr.data))
            labels.append(f"[{code}@{ptr.address}]")
            ptr = ptr.next
            count += 1
        suffix = " -> ..." if ptr is not None else " -> NULL"
        return "HEAD -> " + " -> ".join(labels) + suffix

    def traverse(self) -> list[dict[str, Any]]:
        """
        Lecture L2 pp. 33-36:
        1. Set PTR = START (HEAD)
        2. Repeat while PTR != NULL
        3.   Process INFO[PTR]
        4.   Set PTR = LINK[PTR]
        """
        items: list[dict[str, Any]] = []
        ptr = self.head
        while ptr is not None:
            items.append(dict(ptr.data))
            ptr = ptr.next
        return items

    def search_unsorted(self, item: Any, field: str = "seat_code") -> dict[str, Any]:
        """
        Lecture L2 p. 37: Search an UNSORTED Singly Linked List.
        Checks nodes one by one from HEAD until ITEM == INFO[PTR] or PTR == NULL.
        LOC is the matching node's address (or NULL if not found).
        """
        target = extract_query_key(item, field)
        ptr = self.head
        pos = 1
        steps: list[dict[str, Any]] = []

        while ptr is not None:
            current_key = extract_compare_key(ptr.data, field)
            matched = current_key == target
            steps.append(
                {
                    "step": pos,
                    "PTR": ptr.address,
                    "INFO[PTR]": ptr.data.get(field),
                    "ITEM": item,
                    "match": matched,
                }
            )
            if matched:
                return {
                    "algorithm": "unsorted_sll_search",
                    "found": True,
                    "LOC": ptr.address,
                    "position": pos,
                    "record": dict(ptr.data),
                    "steps": steps,
                }
            ptr = ptr.next
            pos += 1

        return {
            "algorithm": "unsorted_sll_search",
            "found": False,
            "LOC": "NULL",
            "position": 0,
            "record": None,
            "steps": steps,
        }

    def insert_at_head(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Lecture L2 p. 25 (Diagram 2): Insert at Beginning.
        1. Create NEW and store DATA
        2. Set NEW->NEXT = HEAD   (connect first so old list is never lost!)
        3. Set HEAD = NEW
        """
        before = self._snapshot_chain()
        old_head_label = (
            f"{self.head.data.get('seat_code')}@{self.head.address}"
            if self.head
            else "NULL"
        )
        new_node = SLLNode(data)
        new_node.next = self.head
        self.head = new_node
        self.size += 1
        after = self._snapshot_chain()

        return {
            "structure": "Singly Linked List (HEAD -> NULL)",
            "operation": "insert_at_head",
            "new_node": f"{data.get('seat_code')}@{new_node.address}",
            "before": before,
            "pointer_changes": [
                f"Create NEW node {data.get('seat_code')} at {new_node.address}",
                f"Set NEW->NEXT = old HEAD ({old_head_label})",
                f"Set HEAD = NEW ({new_node.address})",
            ],
            "after": after,
            "size": self.size,
        }

    def insert_after_prev(
        self, prev_key: Any, data: dict[str, Any], field: str = "seat_code"
    ) -> dict[str, Any]:
        """
        Lecture L2 p. 26 (Diagram 3): Insert AFTER Given Node PREV.
        1. Locate PREV; if PREV == NULL -> Not found
        2. Create NEW
        3. Set NEW->NEXT = PREV->NEXT  (MUST happen before step 4!)
        4. Set PREV->NEXT = NEW
        """
        before = self._snapshot_chain()
        target = extract_query_key(prev_key, field)
        prev = self.head
        while prev is not None and extract_compare_key(prev.data, field) != target:
            prev = prev.next

        if prev is None:
            return {
                "structure": "Singly Linked List (HEAD -> NULL)",
                "operation": "insert_after_prev",
                "success": False,
                "reason": f"PREV node with {field}={prev_key} not found (PREV = NULL).",
                "before": before,
                "after": before,
            }

        old_succ = (
            f"{prev.next.data.get('seat_code')}@{prev.next.address}"
            if prev.next
            else "NULL"
        )
        new_node = SLLNode(data)
        new_node.next = prev.next
        prev.next = new_node
        self.size += 1
        after = self._snapshot_chain()

        return {
            "structure": "Singly Linked List (HEAD -> NULL)",
            "operation": "insert_after_prev",
            "success": True,
            "before": before,
            "pointer_changes": [
                f"Locate PREV = {prev.data.get('seat_code')}@{prev.address}",
                f"Set NEW->NEXT = PREV->NEXT ({old_succ})",
                f"Set PREV->NEXT = NEW ({new_node.address})",
            ],
            "after": after,
            "size": self.size,
        }

    def insert_at_tail(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Lecture L2 p. 27 (Diagram 4 / Lab 5 Task 3): Insert at End.
        Check PTR->NEXT != NULL (not PTR != NULL) to stop at the last node.
        """
        before = self._snapshot_chain()
        new_node = SLLNode(data)
        new_node.next = None

        if self.head is None:
            self.head = new_node
            self.size += 1
            return {
                "structure": "Singly Linked List (HEAD -> NULL)",
                "operation": "insert_at_tail",
                "before": before,
                "pointer_changes": [
                    "HEAD == NULL (list empty)",
                    f"Set HEAD = NEW ({new_node.address})",
                ],
                "after": self._snapshot_chain(),
                "size": self.size,
            }

        ptr = self.head
        while ptr.next is not None:
            ptr = ptr.next
        ptr.next = new_node
        self.size += 1
        return {
            "structure": "Singly Linked List (HEAD -> NULL)",
            "operation": "insert_at_tail",
            "before": before,
            "pointer_changes": [
                f"Traverse while PTR->NEXT != NULL -> stop at {ptr.data.get('seat_code')}@{ptr.address}",
                f"Set NEW->NEXT = NULL",
                f"Set PTR->NEXT = NEW ({new_node.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def delete_first(self) -> dict[str, Any]:
        """
        Lecture L2 p. 31 (Diagram 6 / Lab 5 Task 5): Delete FIRST Node.
        1. If HEAD == NULL -> 'List is empty'
        2. TEMP = HEAD
        3. HEAD = HEAD->NEXT
        4. Free TEMP
        """
        before = self._snapshot_chain()
        if self.head is None:
            return {
                "structure": "Singly Linked List (HEAD -> NULL)",
                "operation": "delete_first",
                "success": False,
                "reason": "List is empty (HEAD == NULL). Cannot delete node.",
                "before": before,
                "after": before,
            }

        temp = self.head
        self.head = self.head.next
        self.size -= 1
        new_head_label = (
            f"{self.head.data.get('seat_code')}@{self.head.address}"
            if self.head
            else "NULL"
        )
        return {
            "structure": "Singly Linked List (HEAD -> NULL)",
            "operation": "delete_first",
            "success": True,
            "deleted": dict(temp.data),
            "before": before,
            "pointer_changes": [
                f"Set TEMP = HEAD ({temp.data.get('seat_code')}@{temp.address})",
                f"Set HEAD = HEAD->NEXT ({new_head_label})",
                f"Free TEMP ({temp.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def delete_by_value(self, key: Any, field: str = "booking_id") -> dict[str, Any]:
        """
        Lecture L2 p. 32 (Diagram 7): Delete Middle / Specific Node using PRE and CUR.
        1. Set PRE = NULL, CUR = HEAD
        2. While CUR != NULL and CUR->DATA != ITEM:
             PRE = CUR; CUR = CUR->NEXT   (PRE first, then CUR!)
        3. If CUR == NULL -> Not found
        4. If PRE == NULL -> HEAD = CUR->NEXT
        5. Else -> PRE->NEXT = CUR->NEXT
        """
        before = self._snapshot_chain()
        target = extract_query_key(key, field)
        pre: SLLNode | None = None
        cur: SLLNode | None = self.head

        while cur is not None and extract_compare_key(cur.data, field) != target:
            pre = cur
            cur = cur.next

        if cur is None:
            return {
                "structure": "Singly Linked List (HEAD -> NULL)",
                "operation": "delete_by_value",
                "success": False,
                "reason": f"Node with {field}={key} not found (CUR == NULL).",
                "before": before,
                "after": before,
            }

        if pre is None:
            self.head = cur.next
            changes = [
                f"PRE = NULL, CUR = HEAD ({cur.data.get('seat_code')}@{cur.address})",
                "Target is first node (PRE == NULL) -> set HEAD = CUR->NEXT",
                f"Free CUR ({cur.address})",
            ]
        else:
            pre.next = cur.next
            next_label = (
                f"{cur.next.data.get('seat_code')}@{cur.next.address}"
                if cur.next
                else "NULL"
            )
            changes = [
                f"Two-pointer walk found PRE={pre.data.get('seat_code')}@{pre.address}, CUR={cur.data.get('seat_code')}@{cur.address}",
                f"Set PRE->NEXT = CUR->NEXT ({next_label}) to bypass CUR",
                f"Free CUR ({cur.address})",
            ]

        self.size -= 1
        return {
            "structure": "Singly Linked List (HEAD -> NULL)",
            "operation": "delete_by_value",
            "success": True,
            "deleted": dict(cur.data),
            "before": before,
            "pointer_changes": changes,
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def delete_last(self) -> dict[str, Any]:
        """
        Lecture L2 p. 33 (Diagram 8): Delete LAST Node.
        Handles empty list and single-node special case (HEAD->NEXT == NULL).
        """
        before = self._snapshot_chain()
        if self.head is None:
            return {
                "structure": "Singly Linked List (HEAD -> NULL)",
                "operation": "delete_last",
                "success": False,
                "reason": "Empty list (HEAD == NULL).",
                "before": before,
                "after": before,
            }

        if self.head.next is None:
            temp = self.head
            self.head = None
            self.size -= 1
            return {
                "structure": "Singly Linked List (HEAD -> NULL)",
                "operation": "delete_last",
                "success": True,
                "deleted": dict(temp.data),
                "before": before,
                "pointer_changes": [
                    "Single-node case (HEAD->NEXT == NULL)",
                    f"Free HEAD ({temp.address}); set HEAD = NULL",
                ],
                "after": self._snapshot_chain(),
                "size": self.size,
            }

        pre: SLLNode | None = None
        cur: SLLNode = self.head
        while cur.next is not None:
            pre = cur
            cur = cur.next
        assert pre is not None
        pre.next = None
        self.size -= 1
        return {
            "structure": "Singly Linked List (HEAD -> NULL)",
            "operation": "delete_last",
            "success": True,
            "deleted": dict(cur.data),
            "before": before,
            "pointer_changes": [
                f"Walk PRE/CUR until CUR->NEXT == NULL (PRE={pre.address}, CUR={cur.address})",
                f"Set PRE->NEXT = NULL",
                f"Free CUR ({cur.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def clear(self) -> None:
        self.head = None
        self.size = 0

    def to_visual(self) -> dict[str, Any]:
        nodes: list[dict[str, Any]] = []
        ptr = self.head
        idx = 0
        while ptr is not None:
            nodes.append(
                {
                    "index": idx,
                    "position": idx + 1,
                    "address": ptr.address,
                    "data": dict(ptr.data),
                    "next_address": ptr.next.address if ptr.next else "NULL",
                    "next_label": ptr.next.data.get("seat_code") if ptr.next else "NULL",
                    "is_head": idx == 0,
                    "is_tail": ptr.next is None,
                }
            )
            ptr = ptr.next
            idx += 1
        return {
            "head_address": self.head.address if self.head else "NULL",
            "size": self.size,
            "chain": self._snapshot_chain(),
            "nodes": nodes,
        }


class SortedBookingSLL:
    """
    Demonstrates the Lecture 2 sorted linked-list algorithms WITHOUT mixing them:
    - FINDA + insert_sorted_ascending(): maintains an ASCENDING linked list (e.g. by seat_code).
    - srchsl_descending(): searches a DESCENDING linked list using early exit when ITEM > INFO[PTR].
    """

    def __init__(self, sort_field: str = "seat_code") -> None:
        self.sort_field = sort_field
        self.head: SLLNode | None = None
        self.size: int = 0

    def _snapshot(self) -> str:
        if self.head is None:
            return "HEAD -> NULL"
        parts = []
        ptr = self.head
        while ptr is not None:
            parts.append(f"[{ptr.data.get(self.sort_field)}@{ptr.address}]")
            ptr = ptr.next
        return "HEAD -> " + " -> ".join(parts) + " -> NULL"

    def finda_ascending(self, item: Any) -> dict[str, Any]:
        """
        Lecture L2 pp. 61-68: FINDA (Ascending Sorted Insertion Location Finder).
        Returns LOC = predecessor node address (or None if insert before START/HEAD).
        Steps:
        1. If START = NULL -> LOC = NULL, stop
        2. If ITEM < INFO[START] -> LOC = NULL, stop
        3. SAVE = START; PTR = LINK[START]
        4. While PTR != NULL:
             If ITEM < INFO[PTR] -> LOC = SAVE, stop
             Else SAVE = PTR; PTR = LINK[PTR]
        5. LOC = SAVE (append at end)
        """
        item_key = extract_query_key(item, self.sort_field)
        steps: list[dict[str, Any]] = []

        if self.head is None:
            steps.append({"step": 1, "note": "START == NULL -> LOC = NULL (insert as first node)"})
            return {"loc_node": None, "LOC": "NULL", "steps": steps}

        head_key = extract_compare_key(self.head.data, self.sort_field)
        if item_key < head_key:
            steps.append(
                {
                    "step": 2,
                    "SAVE": "NULL",
                    "PTR": self.head.address,
                    "INFO[START]": self.head.data.get(self.sort_field),
                    "note": f"ITEM ({item}) < INFO[START] ({self.head.data.get(self.sort_field)}) -> LOC = NULL (insert at HEAD)",
                }
            )
            return {"loc_node": None, "LOC": "NULL", "steps": steps}

        save = self.head
        ptr = self.head.next
        step_num = 3
        steps.append(
            {
                "step": step_num,
                "SAVE": f"{save.data.get(self.sort_field)}@{save.address}",
                "PTR": f"{ptr.data.get(self.sort_field)}@{ptr.address}" if ptr else "NULL",
                "note": "Initialize SAVE = START, PTR = LINK[START]",
            }
        )

        while ptr is not None:
            step_num += 1
            ptr_key = extract_compare_key(ptr.data, self.sort_field)
            if item_key < ptr_key:
                steps.append(
                    {
                        "step": step_num,
                        "SAVE": f"{save.data.get(self.sort_field)}@{save.address}",
                        "PTR": f"{ptr.data.get(self.sort_field)}@{ptr.address}",
                        "note": f"ITEM ({item}) < INFO[PTR] ({ptr.data.get(self.sort_field)}) -> LOC = SAVE ({save.address})",
                    }
                )
                return {"loc_node": save, "LOC": save.address, "steps": steps}
            save = ptr
            ptr = ptr.next
            steps.append(
                {
                    "step": step_num,
                    "SAVE": f"{save.data.get(self.sort_field)}@{save.address}",
                    "PTR": f"{ptr.data.get(self.sort_field)}@{ptr.address}" if ptr else "NULL",
                    "note": "ITEM >= INFO[PTR] -> advance SAVE = PTR, PTR = LINK[PTR]",
                }
            )

        steps.append(
            {
                "step": step_num + 1,
                "SAVE": f"{save.data.get(self.sort_field)}@{save.address}",
                "PTR": "NULL",
                "note": f"Reached end (PTR == NULL) -> LOC = SAVE ({save.address})",
            }
        )
        return {"loc_node": save, "LOC": save.address, "steps": steps}

    def insert_sorted_ascending(self, data: dict[str, Any]) -> dict[str, Any]:
        """Insert a booking record in ascending order using FINDA."""
        before = self._snapshot()
        new_node = SLLNode(data)
        item_val = data.get(self.sort_field)
        finda = self.finda_ascending(item_val)
        loc_node: SLLNode | None = finda["loc_node"]

        if loc_node is None:
            new_node.next = self.head
            self.head = new_node
            pointer_changes = [
                f"FINDA returned LOC = NULL",
                f"Set NEW->NEXT = HEAD",
                f"Set HEAD = NEW ({new_node.address})",
            ]
        else:
            new_node.next = loc_node.next
            loc_node.next = new_node
            pointer_changes = [
                f"FINDA returned LOC = {loc_node.data.get(self.sort_field)}@{loc_node.address}",
                f"Set NEW->NEXT = LOC->NEXT",
                f"Set LOC->NEXT = NEW ({new_node.address})",
            ]

        self.size += 1
        return {
            "structure": f"Ascending Sorted Linked List (FINDA by {self.sort_field})",
            "operation": "insert_sorted_ascending",
            "before": before,
            "finda_steps": finda["steps"],
            "pointer_changes": pointer_changes,
            "after": self._snapshot(),
            "size": self.size,
        }

    def delete_by_booking_id(self, booking_id: int) -> bool:
        pre: SLLNode | None = None
        cur: SLLNode | None = self.head
        while cur is not None and cur.data.get("booking_id") != booking_id:
            pre = cur
            cur = cur.next
        if cur is None:
            return False
        if pre is None:
            self.head = cur.next
        else:
            pre.next = cur.next
        self.size -= 1
        return True

    def srchsl_descending_search(self, item: Any) -> dict[str, Any]:
        """
        Lecture L2 p. 38: SRCHSL — Search a SORTED DESCENDING Linked List.
        Builds a descending chain from the active records so that the lecture's
        exact stopping rule is demonstrated without violating FINDA's ascending list:
        - If ITEM < INFO[PTR]: PTR = LINK[PTR] (continue to smaller values)
        - Else if ITEM == INFO[PTR]: LOC = PTR, stop (FOUND)
        - Else (ITEM > INFO[PTR]): LOC = NULL, stop early (cannot appear later!)
        """
        # Collect records and arrange in descending order for SRCHSL
        asc_records: list[dict[str, Any]] = []
        ptr = self.head
        while ptr is not None:
            asc_records.append(dict(ptr.data))
            ptr = ptr.next
        desc_records = list(reversed(asc_records))

        # Construct temporary descending node chain for authentic PTR walk
        desc_head: SLLNode | None = None
        tail: SLLNode | None = None
        for rec in desc_records:
            node = SLLNode(rec)
            if desc_head is None:
                desc_head = tail = node
            else:
                assert tail is not None
                tail.next = node
                tail = node

        target = extract_query_key(item, self.sort_field)
        walk = desc_head
        steps: list[dict[str, Any]] = []
        pos = 1

        while walk is not None:
            cur_val = walk.data.get(self.sort_field)
            cur_key = extract_compare_key(walk.data, self.sort_field)
            if target < cur_key:
                steps.append(
                    {
                        "step": pos,
                        "PTR": walk.address,
                        "INFO[PTR]": cur_val,
                        "comparison": f"ITEM ({item}) < INFO[PTR] ({cur_val})",
                        "action": "Continue: PTR = LINK[PTR]",
                    }
                )
                walk = walk.next
                pos += 1
            elif target == cur_key:
                steps.append(
                    {
                        "step": pos,
                        "PTR": walk.address,
                        "INFO[PTR]": cur_val,
                        "comparison": f"ITEM ({item}) == INFO[PTR] ({cur_val})",
                        "action": f"FOUND: LOC = {walk.address}",
                    }
                )
                return {
                    "algorithm": "SRCHSL (Sorted Descending Linked List Search)",
                    "ordering_rule": "DESCENDING (larger to smaller)",
                    "found": True,
                    "LOC": walk.address,
                    "position": pos,
                    "record": dict(walk.data),
                    "steps": steps,
                }
            else:
                steps.append(
                    {
                        "step": pos,
                        "PTR": walk.address,
                        "INFO[PTR]": cur_val,
                        "comparison": f"ITEM ({item}) > INFO[PTR] ({cur_val})",
                        "action": "Early Stop: LOC = NULL (descending rule — cannot appear later)",
                    }
                )
                return {
                    "algorithm": "SRCHSL (Sorted Descending Linked List Search)",
                    "ordering_rule": "DESCENDING (larger to smaller)",
                    "found": False,
                    "LOC": "NULL",
                    "position": 0,
                    "record": None,
                    "steps": steps,
                }

        return {
            "algorithm": "SRCHSL (Sorted Descending Linked List Search)",
            "ordering_rule": "DESCENDING (larger to smaller)",
            "found": False,
            "LOC": "NULL",
            "position": 0,
            "record": None,
            "steps": steps,
        }

    def clear(self) -> None:
        self.head = None
        self.size = 0

    def to_visual(self) -> dict[str, Any]:
        nodes: list[dict[str, Any]] = []
        ptr = self.head
        idx = 0
        while ptr is not None:
            nodes.append(
                {
                    "index": idx,
                    "position": idx + 1,
                    "address": ptr.address,
                    "data": dict(ptr.data),
                    "next_address": ptr.next.address if ptr.next else "NULL",
                    "next_label": ptr.next.data.get(self.sort_field) if ptr.next else "NULL",
                    "is_head": idx == 0,
                    "is_tail": ptr.next is None,
                }
            )
            ptr = ptr.next
            idx += 1
        return {
            "sort_field": self.sort_field,
            "ordering": "ASCENDING (FINDA)",
            "head_address": self.head.address if self.head else "NULL",
            "size": self.size,
            "chain": self._snapshot(),
            "nodes": nodes,
        }
