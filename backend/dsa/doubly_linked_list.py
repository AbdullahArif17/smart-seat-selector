"""
Doubly / Two-Way Linked List ADT (Seat Inspection Chain).

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lecture 2 pp. 77-93,
Assignment 1 Q4, & Lab 6):
- Each node has three fields: [PREV | DATA | NEXT].
- First node has PREV = NULL; last node has NEXT = NULL.
- Supports both Forward Traversal (HEAD -> ... -> NULL via CUR->NEXT) and
  Backward Traversal (TAIL -> ... -> NULL via CUR->PREV).
- Insertion & deletion update BOTH PREV and NEXT pointers plus HEAD / TAIL.
- Includes an interactive CUR inspection cursor modeled after Lab 6 Task 6
  (Browser History Navigation Model).
"""

from __future__ import annotations

from typing import Any

from dsa.records import extract_compare_key, extract_query_key


class DNode:
    """Two-way node: left = prev, centre = data, right = next."""

    _addr_counter = 2000

    def __init__(self, data: dict[str, Any]) -> None:
        DNode._addr_counter += 4
        self.address: str = f"@{DNode._addr_counter}"
        self.prev: DNode | None = None
        self.data: dict[str, Any] = dict(data)
        self.next: DNode | None = None


class DoublyLinkedList:
    """Two-way linked list for bidirectional seat inspection."""

    def __init__(self) -> None:
        self.head: DNode | None = None
        self.tail: DNode | None = None
        self.cursor: DNode | None = None
        self.size: int = 0

    def _snapshot_chain(self, limit: int = 12) -> str:
        if self.head is None:
            return "HEAD=NULL, TAIL=NULL"
        labels: list[str] = []
        curr = self.head
        count = 0
        while curr is not None and count < limit:
            code = curr.data.get("seat_code", str(curr.data))
            labels.append(f"[{code}@{curr.address}]")
            curr = curr.next
            count += 1
        suffix = " <-> ..." if curr is not None else " -> NULL"
        return "NULL <- " + " <-> ".join(labels) + suffix

    def insert_beginning(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Lecture L2 p. 37 (Diagram 10): Doubly Insertion at BEGINNING.
        1. Create NEW
        2. NEW->PREV = NULL
        3. NEW->NEXT = HEAD
        4. If HEAD != NULL: HEAD->PREV = NEW (else TAIL = NEW)
        5. HEAD = NEW
        """
        before = self._snapshot_chain()
        new_node = DNode(data)
        new_node.prev = None
        new_node.next = self.head

        if self.head is not None:
            self.head.prev = new_node
        else:
            self.tail = new_node
        self.head = new_node
        if self.cursor is None:
            self.cursor = new_node
        self.size += 1

        return {
            "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
            "operation": "dll_insert_beginning",
            "before": before,
            "pointer_changes": [
                f"Create NEW {data.get('seat_code')}@{new_node.address}",
                "Set NEW->PREV = NULL",
                f"Set NEW->NEXT = old HEAD",
                "If HEAD != NULL -> HEAD->PREV = NEW (else TAIL = NEW)",
                f"Set HEAD = NEW ({new_node.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def insert_after(
        self, cur_key: Any, data: dict[str, Any], field: str = "seat_code"
    ) -> dict[str, Any]:
        """
        Lecture L2 p. 38 (Diagram 11): Doubly Insertion AFTER Given Node CUR.
        Repairs all 4 links: NEW->NEXT, NEW->PREV, CUR->NEXT->PREV (or TAIL), CUR->NEXT.
        """
        before = self._snapshot_chain()
        target = extract_query_key(cur_key, field)
        cur = self.head
        while cur is not None and extract_compare_key(cur.data, field) != target:
            cur = cur.next

        if cur is None:
            return {
                "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
                "operation": "dll_insert_after",
                "success": False,
                "reason": f"Node with {field}={cur_key} not found.",
                "before": before,
                "after": before,
            }

        new_node = DNode(data)
        new_node.next = cur.next
        new_node.prev = cur
        if cur.next is not None:
            cur.next.prev = new_node
        else:
            self.tail = new_node
        cur.next = new_node
        self.size += 1

        return {
            "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
            "operation": "dll_insert_after",
            "success": True,
            "before": before,
            "pointer_changes": [
                f"Locate CUR = {cur.data.get('seat_code')}@{cur.address}",
                "Set NEW->NEXT = CUR->NEXT",
                f"Set NEW->PREV = CUR ({cur.address})",
                "If CUR->NEXT != NULL -> CUR->NEXT->PREV = NEW (else TAIL = NEW)",
                f"Set CUR->NEXT = NEW ({new_node.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def append(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Lecture L2 p. 39 (Diagram 12) & Lab 6 Task 3: Doubly Insertion at END.
        """
        before = self._snapshot_chain()
        new_node = DNode(data)
        new_node.prev = self.tail
        new_node.next = None

        old_tail_label = (
            f"{self.tail.data.get('seat_code')}@{self.tail.address}"
            if self.tail
            else "NULL"
        )

        if self.head is None:
            self.head = new_node
        else:
            assert self.tail is not None
            self.tail.next = new_node
        self.tail = new_node
        self.cursor = new_node  # Point browser-style cursor to latest entry
        self.size += 1

        return {
            "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
            "operation": "dll_append",
            "before": before,
            "pointer_changes": [
                f"Create NEW {data.get('seat_code')}@{new_node.address}",
                f"Set NEW->NEXT = NULL",
                f"Set NEW->PREV = old TAIL ({old_tail_label})",
                "If list empty -> HEAD = NEW; else old TAIL->NEXT = NEW",
                f"Set TAIL = NEW ({new_node.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def delete_first(self) -> dict[str, Any]:
        """
        Assignment 1 Q4(a) & Diagram 13: Deletion at the Start.
        1. If HEAD == NULL -> 'List is empty'
        2. TEMP = HEAD
        3. HEAD = HEAD->NEXT
        4. If HEAD != NULL -> HEAD->PREV = NULL (else TAIL = NULL)
        5. Free TEMP
        """
        before = self._snapshot_chain()
        if self.head is None:
            return {
                "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
                "operation": "dll_delete_first",
                "success": False,
                "reason": "List is empty (HEAD == NULL).",
                "before": before,
                "after": before,
            }

        temp = self.head
        self.head = self.head.next
        if self.head is not None:
            self.head.prev = None
        else:
            self.tail = None
        if self.cursor is temp:
            self.cursor = self.head
        self.size -= 1

        return {
            "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
            "operation": "dll_delete_first",
            "success": True,
            "deleted": dict(temp.data),
            "before": before,
            "pointer_changes": [
                f"Set TEMP = HEAD ({temp.address})",
                "Set HEAD = HEAD->NEXT",
                "If HEAD != NULL -> HEAD->PREV = NULL (else TAIL = NULL)",
                f"Free TEMP ({temp.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def delete_last(self) -> dict[str, Any]:
        """
        Assignment 1 Q4(c) & Diagram 15: Deletion at the End.
        """
        before = self._snapshot_chain()
        if self.tail is None:
            return {
                "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
                "operation": "dll_delete_last",
                "success": False,
                "reason": "List is empty.",
                "before": before,
                "after": before,
            }

        temp = self.tail
        if self.head is self.tail:
            self.head = None
            self.tail = None
            self.cursor = None
            changes = [
                f"Single node case -> set HEAD = NULL, TAIL = NULL",
                f"Free TEMP ({temp.address})",
            ]
        else:
            assert self.tail.prev is not None
            self.tail = self.tail.prev
            self.tail.next = None
            if self.cursor is temp:
                self.cursor = self.tail
            changes = [
                f"Set TEMP = TAIL ({temp.address})",
                f"Set TAIL = TAIL->PREV ({self.tail.address})",
                "Set TAIL->NEXT = NULL",
                f"Free TEMP ({temp.address})",
            ]
        self.size -= 1
        return {
            "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
            "operation": "dll_delete_last",
            "success": True,
            "deleted": dict(temp.data),
            "before": before,
            "pointer_changes": changes,
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def delete_by_value(self, key: Any, field: str = "booking_id") -> dict[str, Any]:
        """
        Assignment 1 Q4(b) & Lecture L2 Diagram 14: Delete first, middle, or last node
        while repairing both PREV and NEXT links.
        """
        before = self._snapshot_chain()
        target = extract_query_key(key, field)
        cur = self.head
        while cur is not None and extract_compare_key(cur.data, field) != target:
            cur = cur.next

        if cur is None:
            return {
                "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
                "operation": "dll_delete_node",
                "success": False,
                "reason": f"Node with {field}={key} not found.",
                "before": before,
                "after": before,
            }

        if cur is self.head:
            return self.delete_first()
        if cur is self.tail:
            return self.delete_last()

        assert cur.prev is not None and cur.next is not None
        prev_node = cur.prev
        next_node = cur.next
        prev_node.next = next_node
        next_node.prev = prev_node
        if self.cursor is cur:
            self.cursor = next_node
        self.size -= 1

        return {
            "structure": "Doubly Linked List ([PREV | DATA | NEXT])",
            "operation": "dll_delete_middle",
            "success": True,
            "deleted": dict(cur.data),
            "before": before,
            "pointer_changes": [
                f"Locate CUR = {cur.data.get('seat_code')}@{cur.address}",
                f"Set CUR->PREV->NEXT = CUR->NEXT ({prev_node.address}->NEXT = {next_node.address})",
                f"Set CUR->NEXT->PREV = CUR->PREV ({next_node.address}->PREV = {prev_node.address})",
                f"Free CUR ({cur.address})",
            ],
            "after": self._snapshot_chain(),
            "size": self.size,
        }

    def traverse_forward(self) -> list[dict[str, Any]]:
        """Forward Traversal: HEAD -> ... -> NULL (Lab 6 Task 1)."""
        result: list[dict[str, Any]] = []
        curr = self.head
        while curr is not None:
            result.append(dict(curr.data))
            curr = curr.next
        return result

    def traverse_backward(self) -> list[dict[str, Any]]:
        """Backward Traversal: TAIL -> ... -> NULL (Lab 6 Task 1)."""
        result: list[dict[str, Any]] = []
        curr = self.tail
        while curr is not None:
            result.append(dict(curr.data))
            curr = curr.prev
        return result

    def search_position(self, key: Any, field: str = "seat_code") -> dict[str, Any]:
        """
        Lab 6 Task 4: Search Value & Report 1-based Position (-1 if not found).
        """
        target = extract_query_key(key, field)
        pos = 1
        curr = self.head
        while curr is not None:
            if extract_compare_key(curr.data, field) == target:
                return {
                    "found": True,
                    "position": pos,
                    "address": curr.address,
                    "record": dict(curr.data),
                    "message": f"Element located at position: {pos} (1-based index)",
                }
            pos += 1
            curr = curr.next
        return {
            "found": False,
            "position": -1,
            "address": "NULL",
            "record": None,
            "message": "Element was not found in the Doubly Linked List.",
        }

    # --- Interactive Browser-History-style Cursor (Lab 6 Task 6) ---
    def move_cursor(self, direction: str) -> dict[str, Any]:
        """Move CUR forward (next), backward (prev), head, or tail."""
        if self.head is None:
            self.cursor = None
            return {"moved": False, "reason": "Doubly Linked List is empty.", "cursor": None}

        if self.cursor is None:
            self.cursor = self.head

        before_addr = self.cursor.address
        before_code = self.cursor.data.get("seat_code")

        if direction == "head":
            self.cursor = self.head
        elif direction == "tail":
            self.cursor = self.tail
        elif direction == "next":
            if self.cursor.next is None:
                return {
                    "moved": False,
                    "reason": "Already at TAIL (CUR->NEXT == NULL).",
                    "cursor": dict(self.cursor.data),
                    "cursor_address": self.cursor.address,
                }
            self.cursor = self.cursor.next
        elif direction == "prev":
            if self.cursor.prev is None:
                return {
                    "moved": False,
                    "reason": "Already at HEAD (CUR->PREV == NULL).",
                    "cursor": dict(self.cursor.data),
                    "cursor_address": self.cursor.address,
                }
            self.cursor = self.cursor.prev
        else:
            return {"moved": False, "reason": f"Unknown direction: {direction}"}

        return {
            "moved": True,
            "direction": direction,
            "before_cursor": f"{before_code}@{before_addr}",
            "after_cursor": f"{self.cursor.data.get('seat_code')}@{self.cursor.address}",
            "cursor": dict(self.cursor.data),
            "cursor_address": self.cursor.address,
        }

    def clear(self) -> None:
        self.head = None
        self.tail = None
        self.cursor = None
        self.size = 0

    def to_visual(self) -> dict[str, Any]:
        nodes: list[dict[str, Any]] = []
        curr = self.head
        idx = 0
        while curr is not None:
            nodes.append(
                {
                    "index": idx,
                    "position": idx + 1,
                    "address": curr.address,
                    "data": dict(curr.data),
                    "prev_address": curr.prev.address if curr.prev else "NULL",
                    "next_address": curr.next.address if curr.next else "NULL",
                    "prev_label": curr.prev.data.get("seat_code") if curr.prev else "NULL",
                    "next_label": curr.next.data.get("seat_code") if curr.next else "NULL",
                    "is_head": curr is self.head,
                    "is_tail": curr is self.tail,
                    "is_cursor": curr is self.cursor,
                }
            )
            curr = curr.next
            idx += 1
        return {
            "head_address": self.head.address if self.head else "NULL",
            "tail_address": self.tail.address if self.tail else "NULL",
            "cursor_address": self.cursor.address if self.cursor else "NULL",
            "size": self.size,
            "chain": self._snapshot_chain(),
            "nodes": nodes,
            "forward": self.traverse_forward(),
            "backward": self.traverse_backward(),
        }
