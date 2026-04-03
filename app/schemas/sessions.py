from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class SessionDocument(BaseModel):
    session_id: str
    source_ip: str
    source_port: int | None = None
    destination_port: int | None = None
    protocol: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    duration_seconds: float | None = None
    commands: list[str] = []
    credentials_attempted: list[dict[str, str]] = []
    event_count: int = 0
    country: str | None = None
    city: str | None = None
    raw_events: list[dict[str, Any]] | None = None
    created_at: datetime | None = None


class SessionSummary(BaseModel):
    session_id: str
    source_ip: str
    protocol: str | None = None
    start_time: datetime | None = None
    duration_seconds: float | None = None
    event_count: int = 0
    country: str | None = None
