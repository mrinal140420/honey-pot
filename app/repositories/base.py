from __future__ import annotations

from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase


class BaseRepository:
    """Thin abstraction over a single MongoDB collection."""

    collection_name: str = ""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._db = db
        self._col = db[self.collection_name]

    # ── helpers ───────────────────────────────────────────────────────────────

    async def count(self, filter_: dict[str, Any] | None = None) -> int:
        return await self._col.count_documents(filter_ or {})

    async def find_many(
        self,
        filter_: dict[str, Any] | None = None,
        sort: list[tuple[str, int]] | None = None,
        skip: int = 0,
        limit: int = 50,
        projection: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        cursor = self._col.find(filter_ or {}, projection)
        if sort:
            cursor = cursor.sort(sort)
        cursor = cursor.skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def find_one(
        self, filter_: dict[str, Any], projection: dict[str, Any] | None = None
    ) -> dict[str, Any] | None:
        return await self._col.find_one(filter_, projection)

    async def aggregate(self, pipeline: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return await self._col.aggregate(pipeline).to_list(length=None)

    async def insert_one(self, document: dict[str, Any]) -> Any:
        result = await self._col.insert_one(document)
        return result.inserted_id

    async def update_one(
        self, filter_: dict[str, Any], update: dict[str, Any], upsert: bool = False
    ) -> int:
        result = await self._col.update_one(filter_, update, upsert=upsert)
        return result.modified_count

    async def distinct(self, field: str, filter_: dict[str, Any] | None = None) -> list:
        return await self._col.distinct(field, filter_ or {})
