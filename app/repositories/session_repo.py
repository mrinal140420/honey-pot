from __future__ import annotations

from typing import Any

from app.repositories.base import BaseRepository


class SessionRepository(BaseRepository):
    collection_name = "sessions"

    async def get_by_session_id(self, session_id: str) -> dict[str, Any] | None:
        return await self.find_one({"session_id": session_id})

    async def list_sessions(
        self,
        source_ip: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        filter_: dict[str, Any] = {}
        if source_ip:
            filter_["source_ip"] = source_ip
        return await self.find_many(
            filter_=filter_,
            sort=[("start_time", -1)],
            skip=skip,
            limit=limit,
        )

    async def count_sessions(self, source_ip: str | None = None) -> int:
        filter_: dict[str, Any] = {}
        if source_ip:
            filter_["source_ip"] = source_ip
        return await self.count(filter_)
