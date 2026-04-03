from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.dependencies import get_database
from app.schemas.analytics import OverviewStats
from app.schemas.common import AttackFilters, CountItem, DateRange, TimelinePoint
from app.services.attack_service import AttackService

router = APIRouter()


def _parse_filters(
    source_ip: str | None = Query(None),
    country: str | None = Query(None),
    service: str | None = Query(None),
    event_type: str | None = Query(None),
    risk_level: str | None = Query(None),
    attack_category: str | None = Query(None),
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
        event_type=event_type,
        risk_level=risk_level,
        attack_category=attack_category,
        date_range=date_range,
    )


@router.get("/overview", response_model=OverviewStats)
async def overview(
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.overview(filters)


@router.get("/timeline", response_model=list[TimelinePoint])
async def timeline(
    interval: str = Query("hour", pattern=r"^(minute|hour|day)$"),
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.timeline(interval=interval, filters=filters)


@router.get("/top-ips", response_model=list[CountItem])
async def top_ips(
    limit: int = Query(10, ge=1, le=100),
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.top_ips(limit=limit, filters=filters)


@router.get("/top-countries", response_model=list[CountItem])
async def top_countries(
    limit: int = Query(10, ge=1, le=100),
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.top_countries(limit=limit, filters=filters)


@router.get("/top-services", response_model=list[CountItem])
async def top_services(
    limit: int = Query(10, ge=1, le=100),
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.top_services(limit=limit, filters=filters)
