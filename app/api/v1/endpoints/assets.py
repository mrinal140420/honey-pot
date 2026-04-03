from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.dependencies import get_database
from app.security import READ_ROLES, WRITE_ROLES, require_roles
from app.schemas.assets import ProtectedAsset, ProtectedAssetCreate, ProtectedAssetUpdate
from app.schemas.common import PaginatedResponse, PaginationParams
from app.services.asset_service import AssetService

router = APIRouter()


@router.get("", response_model=PaginatedResponse[ProtectedAsset])
async def list_assets(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    environment: str | None = Query(None),
    status_filter: str | None = Query(None, alias="status", pattern=r"^(active|paused|decommissioned)$"),
    _: object = Depends(require_roles(*READ_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AssetService(db)
    return await svc.list_assets(
        PaginationParams(page=page, page_size=page_size),
        environment=environment,
        status=status_filter,
    )


@router.get("/{asset_id}", response_model=ProtectedAsset)
async def get_asset(
    asset_id: str,
    _: object = Depends(require_roles(*READ_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AssetService(db)
    asset = await svc.get_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Protected asset not found")
    return asset


@router.post("", response_model=ProtectedAsset, status_code=201)
async def create_asset(
    body: ProtectedAssetCreate,
    _: object = Depends(require_roles(*WRITE_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AssetService(db)
    try:
        return await svc.create_asset(body)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.patch("/{asset_id}", response_model=ProtectedAsset)
async def update_asset(
    asset_id: str,
    body: ProtectedAssetUpdate,
    _: object = Depends(require_roles(*WRITE_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AssetService(db)
    asset = await svc.update_asset(asset_id, body)
    if not asset:
        raise HTTPException(status_code=404, detail="Protected asset not found")
    return asset


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_asset(
    asset_id: str,
    _: object = Depends(require_roles(*WRITE_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = AssetService(db)
    deleted = await svc.delete_asset(asset_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Protected asset not found")
