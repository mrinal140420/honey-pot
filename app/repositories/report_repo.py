from __future__ import annotations

from typing import Any

from app.repositories.base import BaseRepository


class ReportRepository(BaseRepository):
    collection_name = "reports"

    async def get_by_report_id(self, report_id: str) -> dict[str, Any] | None:
        return await self.find_one({"report_id": report_id})

    async def list_reports(self, skip: int = 0, limit: int = 50) -> list[dict[str, Any]]:
        return await self.find_many(sort=[("created_at", -1)], skip=skip, limit=limit)

    async def count_reports(self) -> int:
        return await self.count()

    async def update_report(self, report_id: str, fields: dict[str, Any]) -> int:
        return await self.update_one({"report_id": report_id}, {"$set": fields})
