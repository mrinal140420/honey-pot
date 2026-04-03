from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class OverviewStats(BaseModel):
    total_attacks: int = 0
    unique_ips: int = 0
    unique_countries: int = 0
    unique_sessions: int = 0
    active_services: int = 0
    period_start: datetime | None = None
    period_end: datetime | None = None


class CategoryCount(BaseModel):
    category: str
    count: int


class RiskDistribution(BaseModel):
    risk_level: str
    count: int


class AnomalyRecord(BaseModel):
    event_id: str
    timestamp: datetime
    source_ip: str
    anomaly_score: float
    event_type: str | None = None
    command: str | None = None


class ClusterInfo(BaseModel):
    cluster_id: int
    size: int
    label: str | None = None
    top_ips: list[str] = []
    common_commands: list[str] = []


class CredentialPair(BaseModel):
    username: str
    password: str
    count: int


class ReportRequest(BaseModel):
    title: str
    report_type: str = Field(
        ..., pattern=r"^(daily|weekly|monthly|custom)$"
    )
    start: datetime | None = None
    end: datetime | None = None
    sections: list[str] | None = None


class ReportMeta(BaseModel):
    report_id: str
    title: str
    report_type: str
    status: str = "pending"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    file_path: str | None = None
    summary: dict[str, Any] | None = None
