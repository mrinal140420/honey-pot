"""
Anomaly detection pipeline using Isolation Forest.

Operates on numeric session-level features.  The model is fitted
in-process on each batch run so the pipeline remains self-contained
and reproducible without a pre-trained artefact.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

import structlog

logger = structlog.get_logger(__name__)

# Numeric features consumed by the anomaly model
ANOMALY_FEATURES: list[str] = [
    "command_count",
    "dangerous_command_count",
    "credential_attempts",
    "distinct_usernames",
    "distinct_passwords",
    "event_count",
    "duration_seconds",
    "commands_per_second",
    "credential_diversity_ratio",
]


def detect_anomalies(
    records: list[dict[str, Any]],
    contamination: float = 0.05,
) -> list[dict[str, Any]]:
    """
    Run Isolation Forest anomaly detection over session feature dicts.

    Parameters
    ----------
    records : list[dict]
        Each dict must contain the keys listed in ``ANOMALY_FEATURES``
        plus ``session_id`` and ``source_ip``.
    contamination : float
        Expected proportion of anomalies in the data.

    Returns
    -------
    list[dict] – original records augmented with:
        anomaly_score : float (0-1, higher = more anomalous)
        is_anomalous  : bool
    """
    if len(records) < 10:
        logger.warning("anomaly_skip", reason="too few records", n=len(records))
        for r in records:
            r["anomaly_score"] = 0.0
            r["is_anomalous"] = False
        return records

    df = pd.DataFrame(records)

    # Fill missing numeric cols with 0
    for col in ANOMALY_FEATURES:
        if col not in df.columns:
            df[col] = 0.0

    X = df[ANOMALY_FEATURES].fillna(0).values.astype(np.float64)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = IsolationForest(
        contamination=contamination,
        n_estimators=200,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_scaled)

    # decision_function: higher = more normal; we invert to anomaly score
    raw_scores = model.decision_function(X_scaled)
    # Normalise to 0-1 where 1 = most anomalous
    min_s, max_s = raw_scores.min(), raw_scores.max()
    if max_s - min_s > 0:
        norm_scores = 1.0 - (raw_scores - min_s) / (max_s - min_s)
    else:
        norm_scores = np.zeros_like(raw_scores)

    predictions = model.predict(X_scaled)  # 1 = normal, -1 = anomaly

    for i, rec in enumerate(records):
        rec["anomaly_score"] = round(float(norm_scores[i]), 4)
        rec["is_anomalous"] = bool(predictions[i] == -1)

    anomalous_count = int((predictions == -1).sum())
    logger.info(
        "anomaly_detection_complete",
        total=len(records),
        anomalies=anomalous_count,
    )
    return records
