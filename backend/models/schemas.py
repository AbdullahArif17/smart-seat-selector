"""Pydantic v2 validation schemas for API requests."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class VenueCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    venue_type: Literal["cinema", "university", "event_hall", "custom"] = "custom"
    total_rows: int = Field(ge=1, le=26, description="Number of rows (1 to 26)")
    total_cols: int = Field(ge=1, le=30, description="Number of columns (1 to 30)")
    description: str = Field(default="", max_length=300)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return v.strip()


class BookingCreateRequest(BaseModel):
    venue_id: int = Field(gt=0)
    customer_id: str = Field(min_length=2, max_length=50)
    customer_name: str = Field(min_length=2, max_length=120)
    row: Optional[int] = Field(default=None, ge=0, le=25)
    col: Optional[int] = Field(default=None, ge=0, le=29)
    seat_code: Optional[str] = Field(default=None, max_length=10)
    priority: int = Field(default=1, ge=1, le=5, description="1=Standard, 2=Senior, 3=Faculty/VIP")

    @field_validator("customer_id", "customer_name")
    @classmethod
    def clean_str(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned


class WaitlistJoinRequest(BaseModel):
    venue_id: int = Field(gt=0)
    customer_id: str = Field(min_length=2, max_length=50)
    customer_name: str = Field(min_length=2, max_length=120)
    priority: int = Field(default=1, ge=1, le=5)

    @field_validator("customer_id", "customer_name")
    @classmethod
    def clean_str(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned


class UndoRequest(BaseModel):
    venue_id: int = Field(gt=0)


class DLLCursorMoveRequest(BaseModel):
    venue_id: int = Field(gt=0)
    direction: Literal["next", "prev", "head", "tail"]


class CircularRotateRequest(BaseModel):
    venue_id: int = Field(gt=0)
    action: Literal["rotate", "reset"] = "rotate"


class JosephusRequest(BaseModel):
    n: int = Field(default=10, ge=2, le=30)
    m: int = Field(default=3, ge=0, le=15)
