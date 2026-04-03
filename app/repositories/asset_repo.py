from __future__ import annotations

from typing import Any

from app.repositories.base import BaseRepository


class AssetRepository(BaseRepository):
    collection_name = "protected_assets"

    async def get_by_asset_id(self, asset_id: str) -> dict[str, Any] | None:
        return await self.find_one({"asset_id": asset_id})

    async def get_by_server_ip(self, server_ip: str) -> dict[str, Any] | None:
        return await self.find_one({"server_ip": server_ip})

    async def list_assets(
        self,
        environment: str | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        filter_: dict[str, Any] = {}
        if environment:
            filter_["environment"] = environment
        if status:
            filter_["status"] = status
        return await self.find_many(
            filter_=filter_,
            sort=[("updated_at", -1)],
            skip=skip,
            limit=limit,
        )

    async def count_assets(
        self,
        environment: str | None = None,
        status: str | None = None,
    ) -> int:
        filter_: dict[str, Any] = {}
        if environment:
            filter_["environment"] = environment
        if status:
            filter_["status"] = status
        return await self.count(filter_)

    async def delete_by_asset_id(self, asset_id: str) -> int:
        result = await self._col.delete_one({"asset_id": asset_id})
        return result.deleted_count
