from __future__ import annotations

import ipaddress
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


def _normalize_ip(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return str(ipaddress.ip_address(text))
    except ValueError as exc:
        raise ValueError(f"Invalid IP address: {value}") from exc


def _normalize_ports(value: list[int] | None) -> list[int]:
    if not value:
        return [22]
    ports = []
    for port in value:
        if not isinstance(port, int):
            raise ValueError("Protected ports must be integers")
        if port < 1 or port > 65535:
            raise ValueError("Protected ports must be between 1 and 65535")
        ports.append(port)
    return ports or [22]


class ProtectedAssetBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    server_ip: str = Field(..., min_length=3, max_length=64)
    honeypot_ip: str | None = Field(None, max_length=64)
    protected_ports: list[int] = Field(default_factory=lambda: [22])
    environment: str = Field("production", min_length=2, max_length=32)
    status: str = Field("active", pattern=r"^(active|paused|decommissioned)$")
    notes: str | None = Field(None, max_length=1000)

    @field_validator("server_ip", mode="before")
    @classmethod
    def validate_server_ip(cls, value: str | None) -> str | None:
        normalized = _normalize_ip(value)
        if normalized is None:
            raise ValueError("server_ip is required")
        return normalized

    @field_validator("honeypot_ip", mode="before")
    @classmethod
    def validate_honeypot_ip(cls, value: str | None) -> str | None:
        return _normalize_ip(value)

    @field_validator("protected_ports", mode="before")
    @classmethod
    def validate_protected_ports(cls, value: list[int] | None) -> list[int]:
        return _normalize_ports(value)


class ProtectedAssetCreate(ProtectedAssetBase):
    pass


class ProtectedAssetUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=120)
    server_ip: str | None = Field(None, min_length=3, max_length=64)
    honeypot_ip: str | None = Field(None, max_length=64)
    protected_ports: list[int] | None = None
    environment: str | None = Field(None, min_length=2, max_length=32)
    status: str | None = Field(None, pattern=r"^(active|paused|decommissioned)$")
    notes: str | None = Field(None, max_length=1000)

    @field_validator("server_ip", mode="before")
    @classmethod
    def validate_server_ip(cls, value: str | None) -> str | None:
        return _normalize_ip(value)

    @field_validator("honeypot_ip", mode="before")
    @classmethod
    def validate_honeypot_ip(cls, value: str | None) -> str | None:
        return _normalize_ip(value)

    @field_validator("protected_ports", mode="before")
    @classmethod
    def validate_protected_ports(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return None
        return _normalize_ports(value)


class ProtectedAsset(ProtectedAssetBase):
    asset_id: str
    created_at: datetime
    updated_at: datetime
