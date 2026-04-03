from __future__ import annotations

from datetime import datetime
from typing import Any

from app.repositories.base import BaseRepository


class ProfileRepository(BaseRepository):
    collection_name = "attacker_profiles"

    async def get_by_ip(self, source_ip: str) -> dict[str, Any] | None:
        return await self.find_one({"source_ip": source_ip})

    async def list_profiles(
        self,
        blacklisted: bool | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        filter_: dict[str, Any] = {}
        if blacklisted is not None:
            filter_["blacklisted"] = blacklisted
        return await self.find_many(
            filter_=filter_,
            sort=[("last_seen", -1)],
            skip=skip,
            limit=limit,
        )

    async def count_profiles(self, blacklisted: bool | None = None) -> int:
        filter_: dict[str, Any] = {}
        if blacklisted is not None:
            filter_["blacklisted"] = blacklisted
        return await self.count(filter_)

    async def set_blacklist(
        self, source_ip: str, blacklisted: bool, notes: str | None = None
    ) -> int:
        update: dict[str, Any] = {
            "$set": {
                "blacklisted": blacklisted,
                "updated_at": datetime.utcnow(),
            }
        }
        if notes is not None:
            update["$set"]["notes"] = notes
        return await self.update_one({"source_ip": source_ip}, update)
