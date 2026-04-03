"""
Persistence helpers – write ML outputs back to MongoDB.

All writes target the existing collections (attacks, sessions,
attacker_profiles, analytics_snapshots) through Motor.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = structlog.get_logger(__name__)


async def persist_session_ml(
    db: AsyncIOMotorDatabase,
    session_id: str,
    ml_output: dict[str, Any],
) -> None:
    """
    Write ML results for a single session back to the ``attacks``
    collection (all events sharing this session_id).
    """
    update_fields: dict[str, Any] = {}
    for key in ("risk_score", "risk_level", "attack_category", "anomaly_score", "cluster_id"):
        if key in ml_output:
            update_fields[f"ml.{key}"] = ml_output[key]

    if not update_fields:
        return

    result = await db["attacks"].update_many(
        {"session_id": session_id},
        {"$set": update_fields},
    )
    logger.debug(
        "ml_persisted_session",
        session_id=session_id,
        matched=result.matched_count,
        modified=result.modified_count,
    )


async def persist_event_ml(
    db: AsyncIOMotorDatabase,
    event_id: str,
    ml_output: dict[str, Any],
) -> None:
    """Write ML results to a single event in the ``attacks`` collection."""
    update_fields: dict[str, Any] = {}
    for key in ("risk_score", "risk_level", "attack_category", "anomaly_score", "cluster_id"):
        if key in ml_output:
            update_fields[f"ml.{key}"] = ml_output[key]

    if not update_fields:
        return

    await db["attacks"].update_one(
        {"event_id": event_id},
        {"$set": update_fields},
    )


async def persist_profile_risk(
    db: AsyncIOMotorDatabase,
    source_ip: str,
    risk_level: str,
) -> None:
    """Update the risk_level on an attacker profile."""
    await db["attacker_profiles"].update_one(
        {"source_ip": source_ip},
        {"$set": {"risk_level": risk_level, "updated_at": datetime.utcnow()}},
    )


async def save_analytics_snapshot(
    db: AsyncIOMotorDatabase,
    snapshot_type: str,
    data: dict[str, Any] | list[dict[str, Any]],
) -> str:
    """
    Insert an analytics snapshot for dashboards / reporting.

    Returns the inserted document _id as string.
    """
    doc = {
        "snapshot_type": snapshot_type,
        "data": data,
        "created_at": datetime.utcnow(),
    }
    result = await db["analytics_snapshots"].insert_one(doc)
    logger.info("analytics_snapshot_saved", snapshot_type=snapshot_type)
    return str(result.inserted_id)


async def persist_batch_ml(
    db: AsyncIOMotorDatabase,
    session_results: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Bulk-write ML results for a list of sessions.

    Each dict in ``session_results`` must contain ``session_id`` and
    any of the standard ML output keys.
    """
    persisted = 0
    for rec in session_results:
        sid = rec.get("session_id")
        if not sid:
            continue
        await persist_session_ml(db, sid, rec)
        persisted += 1

    logger.info("batch_ml_persisted", count=persisted)
    return {"persisted": persisted}
