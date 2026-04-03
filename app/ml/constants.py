"""
Constants shared across all ML modules.

Dangerous commands: a curated set of shell commands frequently used
by attackers in Cowrie SSH/Telnet honeypot sessions. Only real commands
observed in Cowrie interaction logs are included.
"""

from __future__ import annotations

# ── Dangerous command patterns (substrings matched case-insensitively) ────────
DANGEROUS_COMMANDS: frozenset[str] = frozenset(
    [
        "wget",
        "curl",
        "tftp",
        "chmod",
        "rm -rf",
        "/etc/passwd",
        "/etc/shadow",
        "dd if=",
        "mkfs",
        "iptables",
        "nohup",
        "bash -i",
        "sh -i",
        "nc ",
        "ncat",
        "python -c",
        "perl -e",
        "base64",
        "cat /proc",
        "uname -a",
        "id",
        "whoami",
        "busybox",
        "/dev/null",
        "crontab",
        ".ssh/authorized_keys",
    ]
)

# ── Risk score band boundaries (0-100 scale) ─────────────────────────────────
RISK_BANDS: list[tuple[str, int, int]] = [
    ("low", 0, 29),
    ("medium", 30, 59),
    ("high", 60, 84),
    ("critical", 85, 100),
]

# ── Attack category labels ───────────────────────────────────────────────────
CATEGORY_BRUTE_FORCE = "brute_force"
CATEGORY_CREDENTIAL_SPRAY = "credential_spray"
CATEGORY_BOT_NOISE = "bot_noise"
CATEGORY_INTERACTIVE_INTRUSION = "interactive_intrusion"
CATEGORY_RECON_LIKE = "recon_like"
CATEGORY_UNKNOWN = "unknown"

ALL_CATEGORIES: list[str] = [
    CATEGORY_BRUTE_FORCE,
    CATEGORY_CREDENTIAL_SPRAY,
    CATEGORY_BOT_NOISE,
    CATEGORY_INTERACTIVE_INTRUSION,
    CATEGORY_RECON_LIKE,
    CATEGORY_UNKNOWN,
]
