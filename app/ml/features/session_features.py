"""
Feature extraction aggregated at the session level.

A session groups multiple Cowrie events under a single session_id.
Features here summarise the behaviour within one session.
"""

from __future__ import annotations

from typing import Any

from app.ml.constants import DANGEROUS_COMMANDS


def extract_session_features(session: dict[str, Any]) -> dict[str, Any]:
    """
    Build a feature vector from a session document.

    Expected keys mirror the SessionDocument schema:
    session_id, source_ip, commands, credentials_attempted,
    event_count, duration_seconds, start_time, end_time, etc.
    """
    commands: list[str] = session.get("commands") or []
    creds: list[dict[str, str]] = session.get("credentials_attempted") or []
    duration = session.get("duration_seconds") or 0.0
    event_count = session.get("event_count") or 0

    dangerous_count = sum(
        1
        for cmd in commands
        if any(pat in cmd.lower() for pat in DANGEROUS_COMMANDS)
    )

    distinct_usernames = len({c.get("username", "") for c in creds})
    distinct_passwords = len({c.get("password", "") for c in creds})

    return {
        "session_id": session.get("session_id", ""),
        "source_ip": session.get("source_ip", ""),
        "command_count": len(commands),
        "dangerous_command_count": dangerous_count,
        "credential_attempts": len(creds),
        "distinct_usernames": distinct_usernames,
        "distinct_passwords": distinct_passwords,
        "event_count": event_count,
        "duration_seconds": float(duration),
        "has_commands": len(commands) > 0,
        "has_credentials": len(creds) > 0,
        "commands_per_second": (
            len(commands) / duration if duration > 0 else 0.0
        ),
        "credential_diversity_ratio": (
            distinct_usernames / len(creds) if len(creds) > 0 else 0.0
        ),
    }
