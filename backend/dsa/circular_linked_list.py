"""
Circular Linked List ADT (Circular Section Rotation & Josephus Elimination Demo).

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lecture 3, pp. 2-21):
- In a Circular Linked List, the last node's NEXT points back to the first node
  instead of NULL: invariant TAIL->NEXT == HEAD when non-empty.
- Empty list: HEAD = NULL, TAIL = NULL.
- Single node (singleton): HEAD = TAIL = NEW, NEW->NEXT = NEW.
- Traversal NEVER uses 'while PTR != NULL' alone; it starts at HEAD and stops
  when PTR returns to HEAD after one complete circle.
- Search tracks predLoc (predecessor) and location (current node).
- Deletion distinguishes: Only Node, First Node (updates TAIL->NEXT = new HEAD),
  Middle Node, and Last Node (updates PREV->NEXT = HEAD, TAIL = PREV).
- Josephus Problem (Lecture 3 pp. 11-21): N items in circle, skip M surviving items
  and remove the (M+1)-th; for N=10, M=3 -> elimination [4,8,2,7,3,10,9,1,6],
  survivor = 5.
"""

from __future__ import annotations

from typing import Any


class CNode:
    """Circular linked list node with DATA and NEXT (never NULL when in circle)."""

    _addr_counter = 3000

    def __init__(self, data: dict[str, Any]) -> None:
        CNode._addr_counter += 4
        self.address: str = f"@{CNode._addr_counter}"
        self.data: dict[str, Any] = dict(data)
        self.next: CNode | None = None


class CircularLinkedList:
    """
    Circular Linked List maintaining HEAD, TAIL (TAIL->NEXT == HEAD),
    and an active rotation pointer (current) for round-robin seat/row inspection.
    """

    def __init__(self) -> None:
        self.head: CNode | None = None
        self.tail: CNode | None = None
        self.current: CNode | None = None
        self.size: int = 0

    def _label(self, node: CNode | None) -> str:
        if node is None:
            return "NULL"
        return str(node.data.get("label") or node.data.get("seat_code") or node.data.get("id"))

    def _snapshot_chain(self) -> str:
        if self.head is None:
            return "HEAD=NULL, TAIL=NULL (Empty Circular List)"
        items: list[str] = []
        ptr = self.head
        while True:
            items.append(f"[{self._label(ptr)}@{ptr.address}]")
            assert ptr.next is not None
            ptr = ptr.next
            if ptr is self.head:
                break
        return "HEAD -> " + " -> ".join(items) + f" -> (back to HEAD {self._label(self.head)})"

    def insert_empty(self, data: dict[str, Any]) -> dict[str, Any]:
        """Lecture L3 Topic 36: Insert into EMPTY circular list (self-loop)."""
        new_node = CNode(data)
        new_node.next = new_node
        self.head = new_node
        self.tail = new_node
        self.current = new_node
        self.size = 1
        return {
            "structure": "Circular Linked List (TAIL->NEXT == HEAD)",
            "operation": "circular_insert_empty",
            "before": "HEAD = NULL, TAIL = NULL",
            "pointer_changes": [
                f"Create NEW {self._label(new_node)}@{new_node.address}",
                f"Set HEAD = TAIL = NEW ({new_node.address})",
                f"Set NEW->NEXT = NEW (self-loop; NOT NULL)",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def insert_first(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Lecture L3 Topic 37 (Diagram 21): Circular Insert at FIRST / Front.
        Must update TAIL->NEXT = NEW as well as HEAD = NEW!
        """
        if self.head is None:
            return self.insert_empty(data)
        before = self._snapshot_chain()
        assert self.tail is not None
        new_node = CNode(data)
        new_node.next = self.head
        self.tail.next = new_node
        self.head = new_node
        self.size += 1
        return {
            "structure": "Circular Linked List (TAIL->NEXT == HEAD)",
            "operation": "circular_insert_first",
            "before": before,
            "pointer_changes": [
                f"Set NEW->NEXT = old HEAD ({self.head.next.address})",
                f"Set TAIL->NEXT = NEW ({new_node.address}) so circle wraps to new HEAD",
                f"Set HEAD = NEW ({new_node.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def insert_last(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Lecture L3 Topic 39 (Diagram 23): Circular Insert at LAST / End.
        NEW->NEXT = HEAD; TAIL->NEXT = NEW; TAIL = NEW.
        """
        if self.head is None:
            return self.insert_empty(data)
        before = self._snapshot_chain()
        assert self.tail is not None
        new_node = CNode(data)
        new_node.next = self.head
        self.tail.next = new_node
        self.tail = new_node
        self.size += 1
        return {
            "structure": "Circular Linked List (TAIL->NEXT == HEAD)",
            "operation": "circular_insert_last",
            "before": before,
            "pointer_changes": [
                f"Set NEW->NEXT = HEAD ({self.head.address})",
                f"Set old TAIL->NEXT = NEW ({new_node.address})",
                f"Set TAIL = NEW ({new_node.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def insert_after(self, prev_key: Any, data: dict[str, Any], field: str = "label") -> dict[str, Any]:
        """Lecture L3 Topic 38 (Diagram 22): Insert after PREV; update TAIL if PREV == TAIL."""
        if self.head is None:
            return {"success": False, "reason": "Circular list is empty."}
        before = self._snapshot_chain()
        loc_info = self.search_circular(prev_key, field=field)
        if not loc_info["found"]:
            return {"success": False, "reason": f"PREV with {field}={prev_key} not found."}
        prev_node: CNode = loc_info["_node"]
        new_node = CNode(data)
        new_node.next = prev_node.next
        prev_node.next = new_node
        was_tail = prev_node is self.tail
        if was_tail:
            self.tail = new_node
        self.size += 1
        return {
            "structure": "Circular Linked List (TAIL->NEXT == HEAD)",
            "operation": "circular_insert_after",
            "success": True,
            "before": before,
            "pointer_changes": [
                f"Set NEW->NEXT = PREV->NEXT",
                f"Set PREV->NEXT = NEW ({new_node.address})",
            ]
            + (["PREV was TAIL -> update TAIL = NEW"] if was_tail else []),
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def traverse(self) -> list[dict[str, Any]]:
        """
        Lecture L3 Topic 34: Circular Traversal.
        Stops when PTR returns to HEAD (never checks PTR != NULL alone!).
        """
        if self.head is None:
            return []
        items: list[dict[str, Any]] = []
        ptr = self.head
        while True:
            items.append(dict(ptr.data))
            assert ptr.next is not None
            ptr = ptr.next
            if ptr is self.head:
                break
        return items

    def search_circular(self, item: Any, field: str = "label") -> dict[str, Any]:
        """
        Lecture L3 Topic 35 (Diagram 19): Circular Search returning predLoc and location.
        Stops after one complete circle back to HEAD.
        """
        if self.head is None:
            return {"found": False, "location": "NULL", "predLoc": "NULL", "steps": []}

        assert self.tail is not None
        pred_loc = self.tail
        location = self.head
        steps: list[dict[str, Any]] = []
        step_num = 1

        while True:
            val = location.data.get(field)
            matched = str(val).strip().lower() == str(item).strip().lower()
            steps.append(
                {
                    "step": step_num,
                    "predLoc": f"{self._label(pred_loc)}@{pred_loc.address}",
                    "location": f"{self._label(location)}@{location.address}",
                    "value": val,
                    "match": matched,
                }
            )
            if matched:
                return {
                    "found": True,
                    "location": location.address,
                    "predLoc": pred_loc.address,
                    "record": dict(location.data),
                    "steps": steps,
                    "_node": location,
                    "_pred": pred_loc,
                }
            pred_loc = location
            assert location.next is not None
            location = location.next
            step_num += 1
            if location is self.head:
                break

        return {"found": False, "location": "NULL", "predLoc": "NULL", "steps": steps}

    def delete_only(self) -> dict[str, Any]:
        """Lecture L3 Topic 40 (Diagram 24): Delete ONLY node in singleton circular list."""
        before = self._snapshot_chain()
        if self.head is None:
            return {"success": False, "reason": "Empty list."}
        temp = self.head
        self.head = None
        self.tail = None
        self.current = None
        self.size = 0
        return {
            "structure": "Circular Linked List (TAIL->NEXT == HEAD)",
            "operation": "circular_delete_only",
            "success": True,
            "deleted": dict(temp.data),
            "before": before,
            "pointer_changes": [
                f"HEAD == TAIL (singleton {temp.address})",
                "Set HEAD = NULL, TAIL = NULL",
                f"Free TEMP ({temp.address})",
            ],
            "after": self._snapshot_chain(),
            "size": 0,
        }

    def delete_first(self) -> dict[str, Any]:
        """
        Lecture L3 Topic 41 (Diagram 25): Delete FIRST node.
        Updates TAIL->NEXT = new HEAD!
        """
        if self.head is None:
            return {"success": False, "reason": "Empty list."}
        if self.head is self.tail:
            return self.delete_only()

        before = self._snapshot_chain()
        assert self.tail is not None and self.head.next is not None
        temp = self.head
        self.head = self.head.next
        self.tail.next = self.head
        if self.current is temp:
            self.current = self.head
        self.size -= 1
        return {
            "structure": "Circular Linked List (TAIL->NEXT == HEAD)",
            "operation": "circular_delete_first",
            "success": True,
            "deleted": dict(temp.data),
            "before": before,
            "pointer_changes": [
                f"Set TEMP = HEAD ({temp.address})",
                f"Set HEAD = HEAD->NEXT ({self.head.address})",
                f"Set TAIL->NEXT = new HEAD ({self.head.address})",
                f"Free TEMP ({temp.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def delete_last(self) -> dict[str, Any]:
        """
        Lecture L3 Topic 43 (Diagram 27): Delete LAST node.
        Finds PREV before TAIL, sets PREV->NEXT = HEAD (NOT NULL!), TAIL = PREV.
        """
        if self.head is None:
            return {"success": False, "reason": "Empty list."}
        if self.head is self.tail:
            return self.delete_only()

        before = self._snapshot_chain()
        assert self.tail is not None
        prev = self.head
        while prev.next is not self.tail:
            assert prev.next is not None
            prev = prev.next

        old_tail = self.tail
        prev.next = self.head
        self.tail = prev
        if self.current is old_tail:
            self.current = self.head
        self.size -= 1
        return {
            "structure": "Circular Linked List (TAIL->NEXT == HEAD)",
            "operation": "circular_delete_last",
            "success": True,
            "deleted": dict(old_tail.data),
            "before": before,
            "pointer_changes": [
                f"Locate PREV before TAIL ({prev.address})",
                f"Set PREV->NEXT = HEAD ({self.head.address}) — NOT NULL!",
                f"Free old TAIL ({old_tail.address})",
                f"Set TAIL = PREV ({prev.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def delete_by_key(self, key: Any, field: str = "label") -> dict[str, Any]:
        """Dispatch to Only, First, Last, or Middle circular deletion."""
        if self.head is None:
            return {"success": False, "reason": "Empty circular list."}
        res = self.search_circular(key, field=field)
        if not res["found"]:
            return {"success": False, "reason": f"Item {key} not found in circular list."}

        cur: CNode = res["_node"]
        prev: CNode = res["_pred"]
        if self.head is self.tail:
            return self.delete_only()
        if cur is self.head:
            return self.delete_first()
        if cur is self.tail:
            return self.delete_last()

        before = self._snapshot_chain()
        prev.next = cur.next
        if self.current is cur:
            self.current = cur.next
        self.size -= 1
        return {
            "structure": "Circular Linked List (TAIL->NEXT == HEAD)",
            "operation": "circular_delete_middle",
            "success": True,
            "deleted": dict(cur.data),
            "before": before,
            "pointer_changes": [
                f"Locate PREV={self._label(prev)}@{prev.address}, CUR={self._label(cur)}@{cur.address}",
                f"Set PREV->NEXT = CUR->NEXT",
                f"Free CUR ({cur.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def reset_cursor(self) -> dict[str, Any] | None:
        """Reset rotation pointer to HEAD."""
        self.current = self.head
        return dict(self.current.data) if self.current else None

    def rotate(self) -> dict[str, Any]:
        """
        Advance the active rotation pointer one step around the circular list.
        When at TAIL, CUR->NEXT seamlessly wraps back to HEAD.
        """
        if self.head is None:
            return {"rotated": False, "reason": "Circular list is empty.", "current": None}
        if self.current is None:
            self.current = self.head

        before = self.current
        assert before.next is not None
        self.current = before.next
        wrapped = before is self.tail and self.current is self.head

        return {
            "rotated": True,
            "wrapped_around": wrapped,
            "before": f"{self._label(before)}@{before.address}",
            "after": f"{self._label(self.current)}@{self.current.address}",
            "pointer_changes": [
                f"Current PTR = {self._label(before)}@{before.address}",
                "Set PTR = PTR->NEXT"
                + (" (WRAP-AROUND: TAIL->NEXT == HEAD!)" if wrapped else ""),
            ],
            "current": dict(self.current.data),
            "current_address": self.current.address,
        }

    @staticmethod
    def josephus_simulation(n: int = 10, m: int = 3) -> dict[str, Any]:
        """
        Lecture L3 pp. 11-21 (Notes Topic 44): Josephus Problem.
        N items arranged in a circle (1..N). Start at 1, skip M surviving items,
        and remove the (M+1)-th item. Resume from the next surviving item.
        Default (N=10, M=3) matches the lecture dry run:
        Elimination = [4, 8, 2, 7, 3, 10, 9, 1, 6], Survivor = 5.
        """
        if n <= 0:
            raise ValueError("N must be a positive integer.")
        if m < 0:
            raise ValueError("M (skip count) cannot be negative.")

        circle = CircularLinkedList()
        for i in range(1, n + 1):
            circle.insert_last({"id": i, "label": f"Seat-{i}"})

        rounds: list[dict[str, Any]] = []
        eliminated: list[int] = []
        assert circle.head is not None and circle.tail is not None
        cur = circle.head
        prev = circle.tail

        round_num = 1
        while circle.size > 1:
            skipped: list[int] = []
            for _ in range(m):
                skipped.append(int(cur.data["id"]))
                prev = cur
                assert cur.next is not None
                cur = cur.next

            removed_id = int(cur.data["id"])
            eliminated.append(removed_id)
            assert cur.next is not None
            next_start = cur.next
            prev.next = next_start
            if cur is circle.head:
                circle.head = next_start
            if cur is circle.tail:
                circle.tail = prev
            circle.size -= 1

            remaining = [int(item["id"]) for item in circle.traverse()]
            rounds.append(
                {
                    "round": round_num,
                    "skipped": skipped,
                    "eliminated": removed_id,
                    "remaining": remaining,
                    "next_start": int(next_start.data["id"]),
                }
            )
            cur = next_start
            round_num += 1

        survivor = int(circle.head.data["id"])
        return {
            "N": n,
            "M": m,
            "rule": f"Skip {m} surviving entries, eliminate entry #{m + 1}",
            "elimination_order": eliminated,
            "survivor": survivor,
            "rounds": rounds,
        }

    def clear(self) -> None:
        self.head = None
        self.tail = None
        self.current = None
        self.size = 0

    def to_visual(self) -> dict[str, Any]:
        nodes: list[dict[str, Any]] = []
        if self.head is not None:
            ptr = self.head
            idx = 0
            while True:
                assert ptr.next is not None
                nodes.append(
                    {
                        "index": idx,
                        "position": idx + 1,
                        "address": ptr.address,
                        "data": dict(ptr.data),
                        "next_address": ptr.next.address,
                        "next_label": self._label(ptr.next),
                        "is_head": ptr is self.head,
                        "is_tail": ptr is self.tail,
                        "is_current": ptr is self.current,
                        "wraps_to_head": ptr is self.tail,
                    }
                )
                ptr = ptr.next
                idx += 1
                if ptr is self.head:
                    break

        return {
            "head_address": self.head.address if self.head else "NULL",
            "tail_address": self.tail.address if self.tail else "NULL",
            "current_address": self.current.address if self.current else "NULL",
            "tail_next_equals_head": (
                self.tail.next is self.head if self.tail and self.head else True
            ),
            "size": self.size,
            "chain": self._snapshot_chain(),
            "nodes": nodes,
        }
