"""
Cowrie log parser and normaliser.

Converts raw Cowrie JSON events into the normalised attack document
schema used by HoneyShield's MongoDB 'attacks' collection.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog

from app.ingestion.cowrie_events import map_event_type

logger = structlog.get_logger(__name__)


def parse_cowrie_event(raw: dict[str, Any]) -> dict[str, Any] | None:
    """
    Parse a single raw Cowrie JSON event into a normalised attack document.

    Returns None if the event is missing critical fields (eventid, src_ip).
    """
    event_id_cowrie = raw.get("eventid")
    src_ip = raw.get("src_ip")

    if not event_id_cowrie or not src_ip:
        logger.warning("cowrie_event_skipped", reason="missing eventid or src_ip")
        return None

    # Cowrie timestamps are ISO-8601 strings
    ts_raw = raw.get("timestamp")
    try:
        timestamp = datetime.fromisoformat(ts_raw) if ts_raw else datetime.utcnow()
    except (ValueError, TypeError):
        timestamp = datetime.utcnow()

    normalised: dict[str, Any] = {
        "event_id": raw.get("log_id", uuid.uuid4().hex),
        "timestamp": timestamp,
        "source_ip": src_ip,
        "source_port": raw.get("src_port"),
        "service": _detect_service(raw),
        "honeypot": raw.get("sensor", "cowrie"),
        "event_type": map_event_type(event_id_cowrie),
        "session_id": raw.get("session"),
        "username": raw.get("username"),
        "password": raw.get("password"),
        "command": raw.get("input"),
        "protocol_metadata": _extract_protocol_metadata(raw),
        "raw_event": raw,
        "created_at": datetime.utcnow(),
    }

    # Geo fields are not native Cowrie – they come from enrichment.
    # Include only if already present (pipeline may pre-enrich).
    if "country" in raw:
        normalised["country"] = raw["country"]
    if "city" in raw:
        normalised["city"] = raw["city"]

    return normalised


def _detect_service(raw: dict[str, Any]) -> str:
    """Infer the service from the Cowrie event payload."""
    dst_port = raw.get("dst_port")
    if dst_port == 22:
        return "ssh"
    if dst_port == 23:
        return "telnet"
    # Cowrie also tags protocol in some fields
    protocol = raw.get("protocol")
    if protocol:
        return str(protocol).lower()
    return "ssh"  # Cowrie default


def _extract_protocol_metadata(raw: dict[str, Any]) -> dict[str, Any]:
    """Pull out protocol-level metadata present in Cowrie events."""
    meta: dict[str, Any] = {}
    for key in (
        "version",
        "kexAlgs",
        "keyAlgs",
        "encCS",
        "macCS",
        "compCS",
        "hassh",
        "hasshAlgorithms",
        "dst_ip",
        "dst_port",
        "ttylog",
        "size",
        "shasum",
        "url",
        "outfile",
        "duplicate",
        "duration",
    ):
        if key in raw:
            meta[key] = raw[key]
    return meta
