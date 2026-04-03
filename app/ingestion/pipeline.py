"""
Ingestion pipeline: reads raw Cowrie events and upserts normalised documents.

Designed to be invoked as an async task (e.g. on a schedule or from a CLI).
"""

from __future__ import annotations

from typing import Any

import structlog
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.ingestion.cowrie_parser import parse_cowrie_event

logger = structlog.get_logger(__name__)


async def ingest_raw_events(
    db: AsyncIOMotorDatabase,
    raw_events: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Parse and insert a batch of raw Cowrie events into the attacks collection.

    Returns counts of inserted, skipped, and duplicate documents.
    """
    col = db["attacks"]
    inserted = 0
    skipped = 0
    duplicates = 0

    for raw in raw_events:
        doc = parse_cowrie_event(raw)
        if doc is None:
            skipped += 1
            continue
        try:
            await col.insert_one(doc)
            inserted += 1
        except DuplicateKeyError:
            duplicates += 1

    logger.info(
        "ingestion_batch_complete",
        inserted=inserted,
        skipped=skipped,
        duplicates=duplicates,
    )
    return {"inserted": inserted, "skipped": skipped, "duplicates": duplicates}
