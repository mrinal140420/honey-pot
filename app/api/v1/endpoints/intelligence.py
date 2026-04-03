from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.dependencies import get_database
from app.security import READ_ROLES, WRITE_ROLES, require_roles
from app.schemas.common import PaginatedResponse, PaginationParams
from app.schemas.intelligence import AttackerProfile, BlacklistUpdate
from app.services.intelligence_service import IntelligenceService

router = APIRouter()


@router.get("/profiles", response_model=PaginatedResponse[AttackerProfile])
async def list_profiles(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    blacklisted: bool | None = Query(None),
    _: object = Depends(require_roles(*READ_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = IntelligenceService(db)
    return await svc.list_profiles(
        PaginationParams(page=page, page_size=page_size),
        blacklisted=blacklisted,
    )


@router.get("/profiles/{source_ip}", response_model=AttackerProfile)
async def get_profile(
    source_ip: str,
    _: object = Depends(require_roles(*READ_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = IntelligenceService(db)
    profile = await svc.get_profile(source_ip)
    if not profile:
        raise HTTPException(status_code=404, detail="Attacker profile not found")
    return profile


@router.patch("/profiles/{source_ip}/blacklist", response_model=AttackerProfile)
async def update_blacklist(
    source_ip: str,
    body: BlacklistUpdate,
    _: object = Depends(require_roles(*WRITE_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = IntelligenceService(db)
    profile = await svc.update_blacklist(source_ip, body)
    if not profile:
        raise HTTPException(status_code=404, detail="Attacker profile not found")
    return profile
