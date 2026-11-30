"""
2-D Array / Matrix ADT for Venue Seat Representation.

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lecture 2, pp. 5-10):
- A Two-Dimensional (2-D) Array stores elements in rows and columns and uses
  two indexes M[row][column] to access each cell ('Jahan row aur column milte hain').
- Total entries = rows * cols.
- Uses Linear Search across the matrix to prevent duplicate active customer bookings
  and to locate available seats.
- Uses Lecture Algorithm 'Largest Element in an Array: MAX, LOC, K' (1-based LOC)
  to identify the row with maximum booked occupancy.
"""

from __future__ import annotations

from typing import Any

from dsa.records import make_seat_code


class SeatMatrix:
    """2-D Array (Matrix) representing venue rows and columns."""

    def __init__(self, rows: int, cols: int, venue_id: int = 1) -> None:
        if rows <= 0 or cols <= 0:
            raise ValueError("Venue dimensions (rows and cols) must be positive integers.")
        self.venue_id = venue_id
        self.rows = rows
        self.cols = cols
        self.total_seats = rows * cols
        self.grid: list[list[dict[str, Any]]] = []

        for r in range(rows):
            row_cells: list[dict[str, Any]] = []
            for c in range(cols):
                row_cells.append(
                    {
                        "seat_code": make_seat_code(r, c),
                        "row": r,
                        "col": c,
                        "display_row": r + 1,
                        "display_col": c + 1,
                        "status": "available",
                        "booking_id": None,
                        "customer_id": None,
                        "customer_name": None,
                        "priority": None,
                        "booked_at": None,
                    }
                )
            self.grid.append(row_cells)

    def get_seat(self, row: int, col: int) -> dict[str, Any] | None:
        """Read M[row][col] if within bounds (0 <= row < rows, 0 <= col < cols)."""
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.grid[row][col]
        return None

    def get_seat_by_code(self, seat_code: str) -> dict[str, Any] | None:
        """Linear scan over M[r][c] to locate a seat by its seat_code."""
        target = seat_code.strip().upper()
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c]["seat_code"] == target:
                    return self.grid[r][c]
        return None

    def is_customer_already_booked(self, customer_id: str) -> dict[str, Any] | None:
        """
        Linear search across the 2-D matrix to enforce one active seat per customer.
        Returns the existing seat dict (LOC found) or None (LOC = NULL).
        """
        normalized = customer_id.strip().upper()
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.grid[r][c]
                if (
                    cell["status"] == "booked"
                    and cell["customer_id"]
                    and cell["customer_id"].strip().upper() == normalized
                ):
                    return dict(cell)
        return None

    def book_seat(
        self,
        row: int,
        col: int,
        booking_record: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Assign M[row][col] to a booking record if available.
        Returns step-by-step before/after state trace for the DSA inspector.
        """
        cell = self.get_seat(row, col)
        if cell is None:
            return {
                "success": False,
                "reason": f"Invalid seat coordinates M[{row}][{col}]. Out of bounds for {self.rows}x{self.cols}.",
            }

        before_state = dict(cell)
        if cell["status"] == "booked":
            return {
                "success": False,
                "reason": f"Seat {cell['seat_code']} (M[{row}][{col}]) is already booked by {cell['customer_name']}.",
                "before": before_state,
                "after": before_state,
            }

        cell["status"] = "booked"
        cell["booking_id"] = booking_record["booking_id"]
        cell["customer_id"] = booking_record["customer_id"]
        cell["customer_name"] = booking_record["customer_name"]
        cell["priority"] = booking_record.get("priority", 1)
        cell["booked_at"] = booking_record.get("booked_at")
        after_state = dict(cell)

        return {
            "success": True,
            "seat": after_state,
            "trace": {
                "structure": "2D Array (SeatMatrix)",
                "operation": "matrix_book_seat",
                "before": f"M[{row}][{col}] ({cell['seat_code']}) -> status='available', customer=NULL",
                "pointer_changes": [
                    f"Validate bounds: 0 <= {row} < {self.rows} and 0 <= {col} < {self.cols}",
                    f"Check M[{row}][{col}].status == 'available' (no duplicate seat)",
                    f"Set M[{row}][{col}].status = 'booked'",
                    f"Store customer_id='{booking_record['customer_id']}', customer_name='{booking_record['customer_name']}'",
                ],
                "after": f"M[{row}][{col}] ({cell['seat_code']}) -> status='booked', customer='{booking_record['customer_id']}'",
                "before_cell": before_state,
                "after_cell": after_state,
            },
        }

    def cancel_seat(self, row: int, col: int) -> dict[str, Any]:
        """
        Free M[row][col] back to 'available' and return the previous booking snapshot.
        """
        cell = self.get_seat(row, col)
        if cell is None:
            return {"success": False, "reason": f"Invalid coordinates M[{row}][{col}]."}

        before_state = dict(cell)
        if cell["status"] != "booked":
            return {
                "success": False,
                "reason": f"Seat {cell['seat_code']} is already available.",
                "before": before_state,
                "after": before_state,
            }

        cell["status"] = "available"
        cell["booking_id"] = None
        cell["customer_id"] = None
        cell["customer_name"] = None
        cell["priority"] = None
        cell["booked_at"] = None
        after_state = dict(cell)

        return {
            "success": True,
            "previous_booking": before_state,
            "seat": after_state,
            "trace": {
                "structure": "2D Array (SeatMatrix)",
                "operation": "matrix_cancel_seat",
                "before": f"M[{row}][{col}] ({cell['seat_code']}) -> status='booked', customer='{before_state['customer_id']}'",
                "pointer_changes": [
                    f"Locate M[{row}][{col}] ({cell['seat_code']})",
                    f"Save previous booking_id={before_state['booking_id']} before clearing",
                    f"Reset M[{row}][{col}].status = 'available', customer = NULL",
                ],
                "after": f"M[{row}][{col}] ({cell['seat_code']}) -> status='available', customer=NULL",
                "before_cell": before_state,
                "after_cell": after_state,
            },
        }

    def find_available_seats(self) -> list[dict[str, Any]]:
        """Row-major traversal returning all seats with status == 'available'."""
        available: list[dict[str, Any]] = []
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c]["status"] == "available":
                    available.append(dict(self.grid[r][c]))
        return available

    def find_first_available_seat(self) -> dict[str, Any]:
        """
        Lecture-style Linear Search over flattened row-major matrix for the first
        available seat. Returns LOC (1-based cell number, 0 if full) and dry-run steps.
        """
        k = 0
        steps: list[dict[str, Any]] = []
        for r in range(self.rows):
            for c in range(self.cols):
                k += 1
                cell = self.grid[r][c]
                matched = cell["status"] == "available"
                if len(steps) < 30 or matched:
                    steps.append(
                        {
                            "K": k,
                            "row": r,
                            "col": c,
                            "seat_code": cell["seat_code"],
                            "status": cell["status"],
                            "match": matched,
                        }
                    )
                if matched:
                    return {
                        "found": True,
                        "LOC": k,
                        "seat": dict(cell),
                        "comparisons": k,
                        "steps": steps,
                    }
        return {
            "found": False,
            "LOC": 0,
            "seat": None,
            "comparisons": k,
            "steps": steps,
        }

    def find_busiest_row(self) -> dict[str, Any]:
        """
        Lecture L2 pp. 6-9: Largest Element Algorithm (MAX, LOC, K) with 1-based LOC.
        Finds the row with the highest number of booked seats.
        """
        row_counts = [
            sum(1 for cell in row_cells if cell["status"] == "booked")
            for row_cells in self.grid
        ]
        if not row_counts:
            return {"MAX": 0, "LOC": 0, "row_label": None, "steps": []}

        # Step 1: Set MAX = DATA[1] and LOC = 1 (1-based lecture rule)
        max_val = row_counts[0]
        loc = 1
        steps = [
            {
                "K": 1,
                "row_label": make_seat_code(0, 0)[:-1],
                "DATA[K]": row_counts[0],
                "MAX": max_val,
                "LOC": loc,
                "note": "Initial: Set MAX = DATA[1], LOC = 1",
            }
        ]

        # Step 2-5: K = 2 .. N
        for k in range(2, len(row_counts) + 1):
            val = row_counts[k - 1]
            updated = False
            if val > max_val:
                max_val = val
                loc = k
                updated = True
            steps.append(
                {
                    "K": k,
                    "row_label": make_seat_code(k - 1, 0)[:-1],
                    "DATA[K]": val,
                    "MAX": max_val,
                    "LOC": loc,
                    "note": f"DATA[{k}] > MAX -> update MAX={max_val}, LOC={loc}"
                    if updated
                    else f"DATA[{k}] <= MAX -> keep MAX={max_val}, LOC={loc}",
                }
            )

        return {
            "MAX": max_val,
            "LOC": loc,
            "row_label": make_seat_code(loc - 1, 0)[:-1],
            "row_counts": row_counts,
            "steps": steps,
        }

    def count_booked(self) -> int:
        return sum(
            1
            for row_cells in self.grid
            for cell in row_cells
            if cell["status"] == "booked"
        )

    def is_full(self) -> bool:
        return self.count_booked() >= self.total_seats

    def get_snapshot(self) -> dict[str, Any]:
        booked = self.count_booked()
        return {
            "venue_id": self.venue_id,
            "rows": self.rows,
            "cols": self.cols,
            "total_seats": self.total_seats,
            "booked_seats": booked,
            "available_seats": self.total_seats - booked,
            "is_full": booked >= self.total_seats,
            "grid": [[dict(cell) for cell in row_cells] for row_cells in self.grid],
        }
