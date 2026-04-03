from __future__ import annotations

import math
import uuid
from datetime import datetime

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.asset_repo import AssetRepository
from app.schemas.assets import ProtectedAsset, ProtectedAssetCreate, ProtectedAssetUpdate
from app.schemas.common import PaginatedResponse, PaginationParams


class AssetService:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._repo = AssetRepository(db)

    async def list_assets(
        self,
        pagination: PaginationParams,
        environment: str | None = None,
        status: str | None = None,
    ) -> PaginatedResponse[ProtectedAsset]:
        total = await self._repo.count_assets(environment=environment, status=status)
        rows = await self._repo.list_assets(
            environment=environment,
            status=status,
            skip=pagination.skip,
            limit=pagination.page_size,
        )
        items = []
        for r in rows:
            r.pop("_id", None)
            items.append(ProtectedAsset(**r))
        return PaginatedResponse(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            pages=math.ceil(total / pagination.page_size) if pagination.page_size else 0,
        )

    async def get_asset(self, asset_id: str) -> ProtectedAsset | None:
        doc = await self._repo.get_by_asset_id(asset_id)
        if doc:
            doc.pop("_id", None)
            return ProtectedAsset(**doc)
        return None

    async def create_asset(self, body: ProtectedAssetCreate) -> ProtectedAsset:
        existing = await self._repo.get_by_server_ip(body.server_ip)
        if existing:
            raise ValueError(f"Asset already exists for server_ip {body.server_ip}")

        now = datetime.utcnow()
        asset = ProtectedAsset(
            asset_id=uuid.uuid4().hex,
            name=body.name,
            server_ip=body.server_ip,
            honeypot_ip=body.honeypot_ip,
            protected_ports=body.protected_ports,
            environment=body.environment,
            status=body.status,
            notes=body.notes,
            created_at=now,
            updated_at=now,
        )
        await self._repo.insert_one(asset.model_dump())
        return asset

    async def update_asset(
        self,
        asset_id: str,
        body: ProtectedAssetUpdate,
    ) -> ProtectedAsset | None:
        updates = body.model_dump(exclude_unset=True)
        if not updates:
            return await self.get_asset(asset_id)

        updates["updated_at"] = datetime.utcnow()
        modified = await self._repo.update_one({"asset_id": asset_id}, {"$set": updates})
        if modified == 0:
            return await self.get_asset(asset_id)
        return await self.get_asset(asset_id)

    async def delete_asset(self, asset_id: str) -> bool:
        deleted = await self._repo.delete_by_asset_id(asset_id)
        return deleted > 0
