"""
Deterministic, explainable risk scoring.

Computes a 0-100 risk score from session-level features using weighted
rules.  Each contributing factor is recorded so that the score can be
audited after the fact.
"""

from __future__ import annotations

from typing import Any

from app.ml.constants import RISK_BANDS


# ── Weight table ──────────────────────────────────────────────────────────────
# Each rule returns (points, reason) where points are on a raw additive
# scale.  After all rules fire, the total is clamped to 0-100.

def _score_credential_volume(feats: dict[str, Any]) -> tuple[float, str | None]:
    attempts = feats.get("credential_attempts", 0)
    if attempts >= 50:
        return 25.0, f"high credential volume ({attempts} attempts)"
    if attempts >= 10:
        return 12.0, f"moderate credential volume ({attempts} attempts)"
    return 0.0, None


def _score_dangerous_commands(feats: dict[str, Any]) -> tuple[float, str | None]:
    count = feats.get("dangerous_command_count", 0)
    if count >= 5:
        return 30.0, f"many dangerous commands ({count})"
    if count >= 1:
        return 15.0, f"dangerous command(s) detected ({count})"
    return 0.0, None


def _score_command_volume(feats: dict[str, Any]) -> tuple[float, str | None]:
    count = feats.get("command_count", 0)
    if count >= 20:
        return 15.0, f"high command volume ({count})"
    if count >= 5:
        return 7.0, f"moderate command volume ({count})"
    return 0.0, None


def _score_credential_diversity(feats: dict[str, Any]) -> tuple[float, str | None]:
    distinct_u = feats.get("distinct_usernames", 0)
    distinct_p = feats.get("distinct_passwords", 0)
    if distinct_u >= 10 or distinct_p >= 10:
        return 15.0, f"high credential diversity (users={distinct_u}, passwords={distinct_p})"
    if distinct_u >= 3 or distinct_p >= 3:
        return 7.0, f"moderate credential diversity (users={distinct_u}, passwords={distinct_p})"
    return 0.0, None


def _score_session_duration(feats: dict[str, Any]) -> tuple[float, str | None]:
    dur = feats.get("duration_seconds", 0.0)
    if dur >= 300:
        return 10.0, f"long session ({dur:.0f}s)"
    return 0.0, None


def _score_repeat_offender(feats: dict[str, Any]) -> tuple[float, str | None]:
    if feats.get("repeat_offender", False):
        return 10.0, "repeat offender (>3 sessions)"
    return 0.0, None


def _score_has_login_success(feats: dict[str, Any]) -> tuple[float, str | None]:
    if feats.get("is_login_success", False):
        return 15.0, "successful login recorded"
    return 0.0, None


_RULES = [
    _score_credential_volume,
    _score_dangerous_commands,
    _score_command_volume,
    _score_credential_diversity,
    _score_session_duration,
    _score_repeat_offender,
    _score_has_login_success,
]


# ── Public API ────────────────────────────────────────────────────────────────

def risk_level_from_score(score: float) -> str:
    """Map a 0-100 score to a named risk band."""
    for label, lo, hi in RISK_BANDS:
        if lo <= score <= hi:
            return label
    return "critical" if score > 100 else "low"


def compute_risk_score(features: dict[str, Any]) -> dict[str, Any]:
    """
    Compute the risk score for a session or merged feature set.

    Returns
    -------
    dict with keys:
        risk_score  : float  (0-100, clamped)
        risk_level  : str    (low | medium | high | critical)
        reasons     : list[str]  – human-readable explanations
    """
    total = 0.0
    reasons: list[str] = []

    for rule_fn in _RULES:
        pts, reason = rule_fn(features)
        total += pts
        if reason:
            reasons.append(reason)

    score = max(0.0, min(100.0, total))
    level = risk_level_from_score(score)

    return {
        "risk_score": round(score, 2),
        "risk_level": level,
        "reasons": reasons,
    }
