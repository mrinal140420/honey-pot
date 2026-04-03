from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class AttackerProfile(BaseModel):
    source_ip: str
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    total_attacks: int = 0
    total_sessions: int = 0
    countries: list[str] = []
    services_targeted: list[str] = []
    usernames_tried: list[str] = []
    commands_executed: list[str] = []
    risk_level: str | None = None
    blacklisted: bool = False
    notes: str | None = None
    updated_at: datetime | None = None


class BlacklistUpdate(BaseModel):
    blacklisted: bool
    notes: str | None = None
