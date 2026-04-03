"""
Rule-based attack category classifier.

Assigns one of the defined attack categories based on deterministic
rules over session-level features derived from Cowrie events.
Categories are mutually exclusive; the first matching rule wins.
"""

from __future__ import annotations

from typing import Any

from app.ml.constants import (
    CATEGORY_BOT_NOISE,
    CATEGORY_BRUTE_FORCE,
    CATEGORY_CREDENTIAL_SPRAY,
    CATEGORY_INTERACTIVE_INTRUSION,
    CATEGORY_RECON_LIKE,
    CATEGORY_UNKNOWN,
)


def classify_attack(features: dict[str, Any]) -> dict[str, Any]:
    """
    Classify a session (or merged event group) into an attack category.

    Parameters
    ----------
    features : dict
        Session-level feature dict produced by
        ``extract_session_features`` or a merged superset.

    Returns
    -------
    dict with keys:
        attack_category : str
        category_reason : str  – human-readable justification
    """
    cmd_count = features.get("command_count", 0)
    dangerous_count = features.get("dangerous_command_count", 0)
    cred_attempts = features.get("credential_attempts", 0)
    distinct_u = features.get("distinct_usernames", 0)
    distinct_p = features.get("distinct_passwords", 0)
    duration = features.get("duration_seconds", 0.0)
    has_commands = features.get("has_commands", False)
    event_count = features.get("event_count", 0)

    # ── Interactive intrusion ─────────────────────────────────────────────
    # Attacker logged in and ran dangerous commands in a sustained session
    if dangerous_count >= 2 and duration > 30:
        return {
            "attack_category": CATEGORY_INTERACTIVE_INTRUSION,
            "category_reason": (
                f"sustained dangerous activity: {dangerous_count} dangerous cmds "
                f"over {duration:.0f}s"
            ),
        }

    # ── Brute force ───────────────────────────────────────────────────────
    # Many credential attempts with low username diversity (hammering one user)
    if cred_attempts >= 10 and distinct_u <= 3:
        return {
            "attack_category": CATEGORY_BRUTE_FORCE,
            "category_reason": (
                f"{cred_attempts} credential attempts against {distinct_u} username(s)"
            ),
        }

    # ── Credential spray ──────────────────────────────────────────────────
    # Many credential attempts with high username diversity
    if cred_attempts >= 5 and distinct_u >= 4:
        return {
            "attack_category": CATEGORY_CREDENTIAL_SPRAY,
            "category_reason": (
                f"{cred_attempts} attempts across {distinct_u} distinct usernames"
            ),
        }

    # ── Recon-like ────────────────────────────────────────────────────────
    # Some commands but mostly enumeration, no dangerous ones
    if has_commands and cmd_count >= 2 and dangerous_count == 0:
        return {
            "attack_category": CATEGORY_RECON_LIKE,
            "category_reason": f"{cmd_count} commands with no dangerous patterns",
        }

    # ── Bot noise ─────────────────────────────────────────────────────────
    # Very short session, minimal interaction
    if event_count <= 3 and duration < 5:
        return {
            "attack_category": CATEGORY_BOT_NOISE,
            "category_reason": (
                f"minimal interaction ({event_count} events, {duration:.0f}s)"
            ),
        }

    # ── Fallback ──────────────────────────────────────────────────────────
    return {
        "attack_category": CATEGORY_UNKNOWN,
        "category_reason": "no deterministic rule matched",
    }
