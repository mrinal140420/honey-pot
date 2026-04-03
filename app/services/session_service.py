from __future__ import annotations

import math

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.session_repo import SessionRepository
from app.schemas.common import PaginatedResponse, PaginationParams
from app.schemas.sessions import SessionDocument, SessionSummary

SESSION_SUMMARY_PROJECTION = {
    "_id": 0,
    "session_id": 1,
    "source_ip": 1,
    "protocol": 1,
    "start_time": 1,
    "duration_seconds": 1,
    "event_count": 1,
    "country": 1,
}


class SessionService:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._repo = SessionRepository(db)

    async def list_sessions(
        self,
        pagination: PaginationParams,
        source_ip: str | None = None,
    ) -> PaginatedResponse[SessionSummary]:
        total = await self._repo.count_sessions(source_ip=source_ip)
        rows = await self._repo.list_sessions(
            source_ip=source_ip,
            skip=pagination.skip,
            limit=pagination.page_size,
        )
        items = [
            SessionSummary(**{k: r.get(k) for k in SESSION_SUMMARY_PROJECTION if k != "_id"})
            for r in rows
        ]
        return PaginatedResponse(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            pages=math.ceil(total / pagination.page_size) if pagination.page_size else 0,
        )

    async def get_session(self, session_id: str) -> SessionDocument | None:
        doc = await self._repo.get_by_session_id(session_id)
        if doc:
            doc.pop("_id", None)
            return SessionDocument(**doc)
        return None
