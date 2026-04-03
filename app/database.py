from __future__ import annotations

import secrets
from datetime import UTC, datetime

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
import structlog

from app.auth import hash_password
from app.config import settings

logger = structlog.get_logger(__name__)

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_db() -> None:
    """Create the Motor client and verify connectivity."""
    global _client, _db
    _client = AsyncIOMotorClient(settings.mongo_uri)
    _db = _client[settings.mongo_db_name]
    # Verify connection
    await _client.admin.command("ping")
    logger.info("mongodb_connected", db=settings.mongo_db_name)
    await _ensure_indexes()
    await _seed_default_admin_user()
    await _seed_demo_role_users()


async def close_db() -> None:
    """Close the Motor client."""
    global _client, _db
    if _client:
        _client.close()
        _client = None
        _db = None
        logger.info("mongodb_disconnected")


def get_db() -> AsyncIOMotorDatabase:
    """Return the current database handle; raises if not connected."""
    if _db is None:
        raise RuntimeError("Database not initialised – call connect_db() first")
    return _db


async def _ensure_indexes() -> None:
    """Create indexes required for common query patterns."""
    db = get_db()

    # attacks collection
    attacks = db["attacks"]
    await attacks.create_index("event_id", unique=True)
    await attacks.create_index("timestamp")
    await attacks.create_index("source_ip")
    await attacks.create_index("country")
    await attacks.create_index("service")
    await attacks.create_index("event_type")
    await attacks.create_index("session_id")
    await attacks.create_index("ml.risk_level")
    await attacks.create_index("ml.attack_category")
    await attacks.create_index([("source_ip", 1), ("timestamp", -1)])
    await attacks.create_index([("timestamp", -1), ("source_ip", 1)])

    # sessions collection
    sessions = db["sessions"]
    await sessions.create_index("session_id", unique=True)
    await sessions.create_index("source_ip")
    await sessions.create_index("start_time")

    # attacker_profiles collection
    profiles = db["attacker_profiles"]
    await profiles.create_index("source_ip", unique=True)
    await profiles.create_index("blacklisted")
    await profiles.create_index("last_seen")

    # analytics_snapshots collection
    snapshots = db["analytics_snapshots"]
    await snapshots.create_index("snapshot_type")
    await snapshots.create_index("created_at")

    # reports collection
    reports = db["reports"]
    await reports.create_index("report_id", unique=True)
    await reports.create_index("created_at")

    # protected_assets collection
    assets = db["protected_assets"]
    await assets.create_index("asset_id", unique=True)
    await assets.create_index("server_ip", unique=True)
    await assets.create_index("environment")
    await assets.create_index("status")
    await assets.create_index("updated_at")

    # users collection
    users = db["users"]
    await users.create_index("username", unique=True)
    await users.create_index("is_active")
    await users.create_index("updated_at")

    # auth_audit collection
    auth_audit = db["auth_audit"]
    await auth_audit.create_index("created_at")
    await auth_audit.create_index("username")
    await auth_audit.create_index("outcome")

    logger.info("mongodb_indexes_ensured")


async def _seed_default_admin_user() -> None:
    db = get_db()
    users = db["users"]
    username = settings.auth_admin_username.strip()
    if not username:
        return

    existing = await users.find_one({"username": username}, {"_id": 1})
    if existing:
        return

    now = datetime.now(UTC)
    configured_hash = (settings.auth_admin_password_hash or "").strip()
    salt = settings.auth_admin_password_salt.strip()

    if configured_hash and salt:
        password_hash = configured_hash
        password_salt = salt
    else:
        # Dev bootstrap fallback to preserve local setup while enabling DB-backed auth.
        password_salt = secrets.token_hex(16)
        password_hash = hash_password(settings.auth_admin_password, password_salt)

    await users.insert_one(
        {
            "username": username,
            "password_hash": password_hash,
            "password_salt": password_salt,
            "roles": ["admin"],
            "permissions": ["*"],
            "is_active": True,
            "must_change_password": False,
            "is_seeded": True,
            "created_by": "system",
            "created_via": "startup_seed",
            "password_changed_at": None,
            "created_at": now,
            "updated_at": now,
            "last_login_at": None,
            "failed_login_count": 0,
            "successful_login_count": 0,
        }
    )
    logger.info("default_admin_user_seeded", username=username)


async def _seed_demo_role_users() -> None:
    if not settings.auth_seed_demo_users:
        return

    db = get_db()
    users = db["users"]
    now = datetime.now(UTC)

    candidates = [
        (settings.auth_viewer_username, settings.auth_viewer_password, ["viewer"], []),
        (settings.auth_analyst_username, settings.auth_analyst_password, ["analyst"], []),
        (settings.auth_operator_username, settings.auth_operator_password, ["operator"], []),
    ]

    for username_raw, password, roles, permissions in candidates:
        username = username_raw.strip()
        if not username:
            continue
        existing = await users.find_one({"username": username}, {"_id": 1})
        if existing:
            continue

        salt = secrets.token_hex(16)
        password_hash = hash_password(password, salt)
        await users.insert_one(
            {
                "username": username,
                "password_hash": password_hash,
                "password_salt": salt,
                "roles": roles,
                "permissions": permissions,
                "is_active": True,
                "must_change_password": False,
                "is_seeded": True,
                "created_by": "system",
                "created_via": "startup_seed",
                "password_changed_at": None,
                "created_at": now,
                "updated_at": now,
                "last_login_at": None,
                "failed_login_count": 0,
                "successful_login_count": 0,
            }
        )
        logger.info("demo_user_seeded", username=username, roles=roles)
