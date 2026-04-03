from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class MLFields(BaseModel):
    risk_score: float | None = None
    risk_level: str | None = None
    attack_category: str | None = None
    anomaly_score: float | None = None
    cluster_id: int | None = None


class AttackDocument(BaseModel):
    """Represents a normalised Cowrie attack event stored in MongoDB."""

    event_id: str
    timestamp: datetime
    source_ip: str
    source_port: int | None = None
    country: str | None = None
    city: str | None = None
    service: str | None = None
    honeypot: str | None = None
    event_type: str | None = None
    username: str | None = None
    password: str | None = None
    command: str | None = None
    session_id: str | None = None
    protocol_metadata: dict[str, Any] | None = None
    raw_event: dict[str, Any] | None = None
    enrichment: dict[str, Any] | None = None
    ml: MLFields | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AttackSummary(BaseModel):
    """Lightweight projection for list views."""

    event_id: str
    timestamp: datetime
    source_ip: str
    country: str | None = None
    service: str | None = None
    event_type: str | None = None
    username: str | None = None
    command: str | None = None
    ml: MLFields | None = None
