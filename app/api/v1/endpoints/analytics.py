from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.dependencies import get_database
from app.schemas.analytics import (
    AnomalyRecord,
    CategoryCount,
    ClusterInfo,
    RiskDistribution,
)
from app.schemas.common import AttackFilters, DateRange
from app.services.attack_service import AttackService

router = APIRouter()


def _parse_filters(
    source_ip: str | None = Query(None),
    country: str | None = Query(None),
    service: str | None = Query(None),
    risk_level: str | None = Query(None),
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
) -> AttackFilters:
    date_range = None
    if start or end:
        date_range = DateRange(start=start, end=end)
    return AttackFilters(
        source_ip=source_ip,
        country=country,
        service=service,
        risk_level=risk_level,
        date_range=date_range,
    )


@router.get("/categories", response_model=list[CategoryCount])
async def categories(
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.categories(filters)


@router.get("/risk-distribution", response_model=list[RiskDistribution])
async def risk_distribution(
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.risk_distribution(filters)


@router.get("/anomalies", response_model=list[AnomalyRecord])
async def anomalies(
    threshold: float = Query(0.8, ge=0.0, le=1.0),
    limit: int = Query(50, ge=1, le=500),
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.anomalies(threshold=threshold, limit=limit, filters=filters)


@router.get("/clusters", response_model=list[ClusterInfo])
async def clusters(
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.clusters(filters)
