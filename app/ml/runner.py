"""
Batch orchestrator – runs the full ML pipeline end-to-end.

Can be invoked:
  1. As a standalone CLI:  python -m app.ml.runner
  2. Programmatically:     await run_ml_pipeline(db)

The pipeline:
  1. Loads sessions from MongoDB
  2. Extracts features
  3. Computes risk scores  + attack categories
  4. Runs anomaly detection
  5. Runs behaviour clustering
  6. Persists all results back to MongoDB
  7. Saves aggregate analytics snapshots
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import datetime
from typing import Any

import structlog
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings
from app.ml.classifier import classify_attack
from app.ml.features.session_features import extract_session_features
from app.ml.features.profile_features import extract_profile_features
from app.ml.persistence import (
    persist_batch_ml,
    persist_profile_risk,
    save_analytics_snapshot,
)
from app.ml.pipelines.anomaly import detect_anomalies
from app.ml.pipelines.clustering import cluster_sessions, summarise_clusters
from app.ml.scoring import compute_risk_score

logger = structlog.get_logger(__name__)


async def run_ml_pipeline(db: AsyncIOMotorDatabase) -> dict[str, Any]:
    """
    Execute the full ML analytics pipeline against the current data.

    Returns a summary dict with counts and snapshot IDs.
    """
    summary: dict[str, Any] = {}

    # ── 1. Load sessions ──────────────────────────────────────────────────
    sessions_cursor = db["sessions"].find({})
    sessions_raw: list[dict[str, Any]] = await sessions_cursor.to_list(length=None)
    logger.info("ml_pipeline_sessions_loaded", count=len(sessions_raw))

    if not sessions_raw:
        attacks_raw = await db["attacks"].find({}).to_list(length=None)
        if not attacks_raw:
            logger.warning("ml_pipeline_aborted", reason="no sessions and no attacks found")
            return {"status": "no_data", "sessions": 0}
        sessions_raw = _synthesise_sessions_from_attacks(attacks_raw)
        logger.warning(
            "ml_pipeline_sessions_synthesised",
            count=len(sessions_raw),
            reason="sessions collection empty",
        )

    # ── 2. Extract features ───────────────────────────────────────────────
    feature_records: list[dict[str, Any]] = []
    for sess in sessions_raw:
        feats = extract_session_features(sess)
        feature_records.append(feats)

    # ── 3. Risk scoring + classification ──────────────────────────────────
    for rec in feature_records:
        risk = compute_risk_score(rec)
        rec["risk_score"] = risk["risk_score"]
        rec["risk_level"] = risk["risk_level"]
        rec["risk_reasons"] = risk["reasons"]

        cat = classify_attack(rec)
        rec["attack_category"] = cat["attack_category"]
        rec["category_reason"] = cat["category_reason"]

    # ── 4. Anomaly detection ──────────────────────────────────────────────
    feature_records = detect_anomalies(feature_records)

    # ── 5. Behaviour clustering ───────────────────────────────────────────
    feature_records = cluster_sessions(feature_records)
    cluster_summaries = summarise_clusters(feature_records)

    # ── 6. Persist per-session ML outputs ─────────────────────────────────
    persist_result = await persist_batch_ml(db, feature_records)
    summary["sessions_processed"] = len(feature_records)
    summary["sessions_persisted"] = persist_result["persisted"]

    # ── 7. Update attacker profiles ───────────────────────────────────────
    profiles_cursor = db["attacker_profiles"].find({})
    profiles_raw: list[dict[str, Any]] = await profiles_cursor.to_list(length=None)

    for profile in profiles_raw:
        pf = extract_profile_features(profile)
        risk = compute_risk_score(pf)
        await persist_profile_risk(db, pf["source_ip"], risk["risk_level"])

    summary["profiles_updated"] = len(profiles_raw)

    # ── 8. Save aggregate snapshots ───────────────────────────────────────
    snapshot_ids: list[str] = []

    # Category distribution
    from collections import Counter
    cat_dist = Counter(r["attack_category"] for r in feature_records)
    sid = await save_analytics_snapshot(
        db,
        "category_distribution",
        [{"category": k, "count": v} for k, v in cat_dist.most_common()],
    )
    snapshot_ids.append(sid)

    # Risk distribution
    risk_dist = Counter(r["risk_level"] for r in feature_records)
    sid = await save_analytics_snapshot(
        db,
        "risk_distribution",
        [{"risk_level": k, "count": v} for k, v in risk_dist.most_common()],
    )
    snapshot_ids.append(sid)

    # Anomaly summary
    anomalous = [r for r in feature_records if r.get("is_anomalous")]
    sid = await save_analytics_snapshot(
        db,
        "anomaly_summary",
        {
            "total_sessions": len(feature_records),
            "anomalous_sessions": len(anomalous),
            "anomaly_rate": round(len(anomalous) / len(feature_records), 4)
            if feature_records
            else 0,
        },
    )
    snapshot_ids.append(sid)

    # Cluster summaries
    sid = await save_analytics_snapshot(db, "cluster_summaries", cluster_summaries)
    snapshot_ids.append(sid)

    summary["snapshot_ids"] = snapshot_ids
    summary["status"] = "completed"
    logger.info("ml_pipeline_complete", **summary)
    return summary


def _synthesise_sessions_from_attacks(attacks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for attack in attacks:
        key = attack.get("session_id") or f"ip::{attack.get('source_ip', 'unknown')}"
        buckets[str(key)].append(attack)

    sessions: list[dict[str, Any]] = []
    for sid, events in buckets.items():
        events_sorted = sorted(events, key=lambda e: e.get("timestamp") or datetime.utcnow())
        start = events_sorted[0].get("timestamp")
        end = events_sorted[-1].get("timestamp")

        commands = [e.get("command") for e in events_sorted if e.get("command")]
        creds = [
            {"username": e.get("username") or "", "password": e.get("password") or ""}
            for e in events_sorted
            if e.get("username") is not None or e.get("password") is not None
        ]

        duration = 0.0
        if isinstance(start, datetime) and isinstance(end, datetime):
            duration = max(0.0, (end - start).total_seconds())

        sessions.append(
            {
                "session_id": sid,
                "source_ip": events_sorted[-1].get("source_ip"),
                "commands": commands,
                "credentials_attempted": creds,
                "event_count": len(events_sorted),
                "duration_seconds": duration,
            }
        )

    return sessions


# ── CLI entrypoint ────────────────────────────────────────────────────────────

async def _main() -> None:
    from app.logging_config import setup_logging

    setup_logging(settings.log_level)
    client = AsyncIOMotorClient(settings.mongo_uri)
    db = client[settings.mongo_db_name]
    try:
        await client.admin.command("ping")
        result = await run_ml_pipeline(db)
        logger.info("ml_runner_finished", **result)
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(_main())
