from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.dependencies import get_database
from app.schemas.attacks import AttackDocument, AttackSummary
from app.schemas.common import AttackFilters, DateRange, PaginatedResponse, PaginationParams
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


@router.get("", response_model=PaginatedResponse[AttackSummary])
async def list_attacks(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    filters: AttackFilters = Depends(_parse_filters),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    return await svc.list_attacks(PaginationParams(page=page, page_size=page_size), filters)


@router.get("/live", response_model=list[AttackSummary])
async def live_attacks(
    limit: int = Query(20, ge=1, le=100),
    source_ip: str | None = Query(None),
    service: str | None = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    filters = AttackFilters(source_ip=source_ip, service=service)
    return await svc.live_attacks(limit=limit, filters=filters)


@router.get("/{event_id}", response_model=AttackDocument)
async def get_attack(
    event_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AttackService(db)
    attack = await svc.get_attack(event_id)
    if not attack:
        raise HTTPException(status_code=404, detail="Attack event not found")
    return attack
