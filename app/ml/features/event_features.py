"""
Feature extraction from individual attack events.

Each function takes a raw MongoDB document dict and returns a flat
feature dict suitable for downstream scoring / ML pipelines.
"""

from __future__ import annotations

from typing import Any

from app.ml.constants import DANGEROUS_COMMANDS


def is_dangerous_command(cmd: str) -> bool:
    """Check if a command string contains any known dangerous pattern."""
    lower = cmd.lower()
    return any(pat in lower for pat in DANGEROUS_COMMANDS)


def extract_event_features(doc: dict[str, Any]) -> dict[str, Any]:
    """
    Extract ML-ready features from a single normalised attack document.

    These features are computed per-event and can be used directly by
    the risk scorer and category classifier.
    """
    event_type = doc.get("event_type", "")
    command = doc.get("command") or ""
    username = doc.get("username") or ""
    password = doc.get("password") or ""

    has_command = len(command) > 0
    has_credentials = len(username) > 0 or len(password) > 0
    is_login_attempt = event_type in ("login_failed", "login_success")
    is_login_success = event_type == "login_success"
    is_command_event = event_type in ("command_input", "command_failed")

    return {
        "event_type": event_type,
        "has_command": has_command,
        "has_credentials": has_credentials,
        "is_login_attempt": is_login_attempt,
        "is_login_success": is_login_success,
        "is_command_event": is_command_event,
        "is_dangerous_command": is_dangerous_command(command) if has_command else False,
        "command_length": len(command),
        "username_length": len(username),
        "password_length": len(password),
        "uses_root_username": username.lower() in ("root", "admin", "administrator"),
        "service": doc.get("service", "ssh"),
        "source_ip": doc.get("source_ip", ""),
        "session_id": doc.get("session_id"),
    }
