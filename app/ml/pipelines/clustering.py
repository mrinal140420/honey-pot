"""
Behaviour clustering pipeline using Mini-Batch K-Means.

Groups sessions with similar feature profiles into clusters.
Cluster labels are integers; human-readable labels can be assigned
downstream via the cluster summary step.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import StandardScaler

import structlog

logger = structlog.get_logger(__name__)

# Features used for clustering (subset of session features)
CLUSTER_FEATURES: list[str] = [
    "command_count",
    "dangerous_command_count",
    "credential_attempts",
    "distinct_usernames",
    "distinct_passwords",
    "event_count",
    "duration_seconds",
    "commands_per_second",
]


def cluster_sessions(
    records: list[dict[str, Any]],
    n_clusters: int | None = None,
    max_clusters: int = 12,
    min_clusters: int = 2,
) -> list[dict[str, Any]]:
    """
    Assign each session feature dict to a behaviour cluster.

    Parameters
    ----------
    records : list[dict]
        Session feature dicts (must contain CLUSTER_FEATURES keys).
    n_clusters : int | None
        Fixed cluster count.  If None, a heuristic picks a value
        based on dataset size capped to ``max_clusters``.
    max_clusters / min_clusters
        Bounds for the automatic heuristic.

    Returns
    -------
    list[dict] – records augmented with ``cluster_id`` (int).
    """
    if len(records) < min_clusters:
        logger.warning("clustering_skip", reason="too few records", n=len(records))
        for r in records:
            r["cluster_id"] = 0
        return records

    df = pd.DataFrame(records)
    for col in CLUSTER_FEATURES:
        if col not in df.columns:
            df[col] = 0.0

    X = df[CLUSTER_FEATURES].fillna(0).values.astype(np.float64)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    if n_clusters is None:
        # Simple heuristic: sqrt(n/2) clamped
        k = int(max(min_clusters, min(max_clusters, np.sqrt(len(records) / 2))))
    else:
        k = n_clusters

    # Ensure k doesn't exceed sample count
    k = min(k, len(records))

    model = MiniBatchKMeans(
        n_clusters=k,
        random_state=42,
        batch_size=min(1024, len(records)),
        n_init=3,
    )
    labels = model.fit_predict(X_scaled)

    for i, rec in enumerate(records):
        rec["cluster_id"] = int(labels[i])

    logger.info("clustering_complete", total=len(records), n_clusters=k)
    return records


def summarise_clusters(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Produce per-cluster summary statistics.

    Returns a list of dicts with cluster_id, size, top_ips,
    common features, and a heuristic label.
    """
    from collections import Counter, defaultdict

    buckets: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        buckets[r.get("cluster_id", 0)].append(r)

    summaries: list[dict[str, Any]] = []
    for cid, members in sorted(buckets.items()):
        ip_counts = Counter(m.get("source_ip", "") for m in members)
        avg_cmds = np.mean([m.get("command_count", 0) for m in members])
        avg_creds = np.mean([m.get("credential_attempts", 0) for m in members])
        avg_danger = np.mean([m.get("dangerous_command_count", 0) for m in members])

        # Heuristic label
        label = _heuristic_label(avg_cmds, avg_creds, avg_danger)

        summaries.append(
            {
                "cluster_id": cid,
                "size": len(members),
                "label": label,
                "top_ips": [ip for ip, _ in ip_counts.most_common(10)],
                "avg_command_count": round(float(avg_cmds), 2),
                "avg_credential_attempts": round(float(avg_creds), 2),
                "avg_dangerous_commands": round(float(avg_danger), 2),
            }
        )
    return summaries


def _heuristic_label(avg_cmds: float, avg_creds: float, avg_danger: float) -> str:
    """Assign a human-readable label based on cluster centroid features."""
    if avg_danger >= 2:
        return "interactive_intrusion_cluster"
    if avg_creds >= 15:
        return "brute_force_cluster"
    if avg_cmds >= 5 and avg_danger < 1:
        return "recon_cluster"
    if avg_creds >= 3:
        return "credential_cluster"
    return "low_activity_cluster"
