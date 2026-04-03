"""
Feature extraction at the attacker-profile level.

An attacker profile aggregates all activity from a single source_ip
across all sessions and events.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.ml.constants import DANGEROUS_COMMANDS


def extract_profile_features(profile: dict[str, Any]) -> dict[str, Any]:
    """
    Build a feature vector from an attacker_profiles document.

    Expected keys mirror the AttackerProfile schema.
    """
    usernames: list[str] = profile.get("usernames_tried") or []
    commands: list[str] = profile.get("commands_executed") or []
    services: list[str] = profile.get("services_targeted") or []
    countries: list[str] = profile.get("countries") or []

    total_attacks = profile.get("total_attacks") or 0
    total_sessions = profile.get("total_sessions") or 0

    first_seen = profile.get("first_seen")
    last_seen = profile.get("last_seen")

    active_span_hours = 0.0
    if isinstance(first_seen, datetime) and isinstance(last_seen, datetime):
        delta = (last_seen - first_seen).total_seconds()
        active_span_hours = max(delta / 3600.0, 0.0)

    dangerous_command_count = sum(
        1
        for cmd in commands
        if any(pat in cmd.lower() for pat in DANGEROUS_COMMANDS)
    )

    return {
        "source_ip": profile.get("source_ip", ""),
        "total_attacks": total_attacks,
        "total_sessions": total_sessions,
        "distinct_usernames": len(set(usernames)),
        "distinct_commands": len(set(commands)),
        "dangerous_command_count": dangerous_command_count,
        "service_count": len(set(services)),
        "country_count": len(set(countries)),
        "active_span_hours": active_span_hours,
        "attacks_per_session": (
            total_attacks / total_sessions if total_sessions > 0 else 0.0
        ),
        "repeat_offender": total_sessions > 3,
        "is_blacklisted": profile.get("blacklisted", False),
    }
