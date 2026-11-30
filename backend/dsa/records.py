"""
Shared record helpers and natural key comparison utilities for CSC-102 DSA modules.

Maintains structured Booking Records containing:
- customer_id, customer_name
- row, col (0-based matrix indexes) & display_row, display_col (1-based)
- seat_code (e.g., 'A1', 'B12')
- status ('active' | 'cancelled')
- priority (integer, higher or lower depending on usage; default 1)
- booked_at (ISO timestamp string)
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any


def make_seat_code(row: int, col: int) -> str:
    """Convert 0-based (row, col) to human seat code like A1, B12."""
    row_label = _row_to_letters(row)
    return f"{row_label}{col + 1}"


def _row_to_letters(row: int) -> str:
    """Convert 0-based row index to Excel-style letters (0->A, 25->Z, 26->AA)."""
    if row < 0:
        raise ValueError("Row index cannot be negative")
    letters = []
    n = row
    while True:
        letters.append(chr(65 + (n % 26)))
        n = n // 26 - 1
        if n < 0:
            break
    return "".join(reversed(letters))


def parse_seat_code(seat_code: str) -> tuple[int, int]:
    """
    Parse a seat code such as 'A1' or 'B12' into a sortable (row_idx, col_num) tuple.
    Falls back cleanly if a non-standard code is provided.
    """
    cleaned = (seat_code or "").strip().upper()
    match = re.fullmatch(r"([A-Z]+)(\d+)", cleaned)
    if not match:
        return (10**6, 0)
    letters, num_str = match.groups()
    row_idx = 0
    for ch in letters:
        row_idx = row_idx * 26 + (ord(ch) - 64)
    return (row_idx - 1, int(num_str))


def make_booking_record(
    *,
    booking_id: int,
    venue_id: int,
    customer_id: str,
    customer_name: str,
    row: int,
    col: int,
    seat_code: str | None = None,
    status: str = "active",
    priority: int = 1,
    booked_at: str | None = None,
    cancelled_at: str | None = None,
) -> dict[str, Any]:
    """Construct a structured booking record dictionary matching the course ADT fields."""
    code = seat_code or make_seat_code(row, col)
    return {
        "booking_id": booking_id,
        "venue_id": venue_id,
        "customer_id": customer_id,
        "customer_name": customer_name,
        "row": row,
        "col": col,
        "display_row": row + 1,
        "display_col": col + 1,
        "seat_code": code,
        "status": status,
        "priority": priority,
        "booked_at": booked_at or datetime.now(timezone.utc).isoformat(),
        "cancelled_at": cancelled_at,
    }


def extract_compare_key(record: dict[str, Any], field: str) -> Any:
    """
    Extract a normalized comparison key from a booking record so Searching,
    Sorting, FINDA (ascending insertion), and SRCHSL (descending search)
    compare records consistently.
    """
    if field in ("seat_code", "row_col"):
        if "seat_code" in record and record["seat_code"]:
            return parse_seat_code(str(record["seat_code"]))
        return (int(record.get("row", 0)), int(record.get("col", 0)) + 1)
    if field == "customer_name":
        return str(record.get("customer_name", "")).strip().lower()
    if field == "customer_id":
        return str(record.get("customer_id", "")).strip().upper()
    if field == "priority":
        return int(record.get("priority", 0))
    if field == "booked_at":
        return str(record.get("booked_at", ""))
    if field == "booking_id":
        return int(record.get("booking_id", 0))
    val = record.get(field, "")
    return str(val).lower() if isinstance(val, str) else val


def extract_query_key(query: Any, field: str) -> Any:
    """Normalize a standalone search ITEM / SKEY to match extract_compare_key."""
    if field in ("seat_code", "row_col"):
        if isinstance(query, tuple):
            return query
        return parse_seat_code(str(query))
    if field == "customer_name":
        return str(query).strip().lower()
    if field == "customer_id":
        return str(query).strip().upper()
    if field in ("priority", "booking_id"):
        return int(query)
    return str(query).lower() if isinstance(query, str) else query
