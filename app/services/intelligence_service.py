from __future__ import annotations

import math

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.profile_repo import ProfileRepository
from app.schemas.common import PaginatedResponse, PaginationParams
from app.schemas.intelligence import AttackerProfile, BlacklistUpdate


class IntelligenceService:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._repo = ProfileRepository(db)

    async def list_profiles(
        self,
        pagination: PaginationParams,
        blacklisted: bool | None = None,
    ) -> PaginatedResponse[AttackerProfile]:
        total = await self._repo.count_profiles(blacklisted=blacklisted)
        rows = await self._repo.list_profiles(
            blacklisted=blacklisted,
            skip=pagination.skip,
            limit=pagination.page_size,
        )
        items = []
        for r in rows:
            r.pop("_id", None)
            items.append(AttackerProfile(**r))
        return PaginatedResponse(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            pages=math.ceil(total / pagination.page_size) if pagination.page_size else 0,
        )

    async def get_profile(self, source_ip: str) -> AttackerProfile | None:
        doc = await self._repo.get_by_ip(source_ip)
        if doc:
            doc.pop("_id", None)
            return AttackerProfile(**doc)
        return None

    async def update_blacklist(
        self, source_ip: str, body: BlacklistUpdate
    ) -> AttackerProfile | None:
        modified = await self._repo.set_blacklist(
            source_ip, body.blacklisted, body.notes
        )
        if modified == 0:
            return None
        return await self.get_profile(source_ip)
