from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.dependencies import get_database
from app.schemas.common import AttackFilters, CountItem, DateRange
from app.services.attack_service import AttackService

router = APIRouter()


def _parse_filters(
    source_ip: str | None = Query(None),
    country: str | None = Query(None),
    service: str | None = Query(None),
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
) -> AttackFilters:
    date_range = None
    if start or end:
        date_range = DateRange(start=start, end=end)
    return AttackFilters(
        source_ip=source_ip, country=country, service=service, date_range=date_range
    )


@router.get("", response_model=list[CountItem])
async def list_commands(
    limit: int = Query(10, ge=1, le=100),
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.top_commands(limit=limit, filters=filters)
