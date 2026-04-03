from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

from app.config import settings

T = TypeVar("T")


# ── Pagination ────────────────────────────────────────────────────────────────

class PaginationParams(BaseModel):
    page: int = Field(1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(
        settings.default_page_size,
        ge=1,
        le=settings.max_page_size,
        description="Items per page",
    )

    @property
    def skip(self) -> int:
        return (self.page - 1) * self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


# ── Filters ───────────────────────────────────────────────────────────────────

class DateRange(BaseModel):
    start: datetime | None = None
    end: datetime | None = None


class AttackFilters(BaseModel):
    source_ip: str | None = None
    country: str | None = None
    service: str | None = None
    event_type: str | None = None
    risk_level: str | None = None
    attack_category: str | None = None
    date_range: DateRange | None = None


# ── Generic wrappers ─────────────────────────────────────────────────────────

class ErrorResponse(BaseModel):
    detail: str


class CountItem(BaseModel):
    key: str
    count: int


class TimelinePoint(BaseModel):
    timestamp: datetime
    count: int
    breakdown: dict[str, Any] | None = None
