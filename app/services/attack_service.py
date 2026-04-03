from __future__ import annotations

import math

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.attack_repo import AttackRepository
from app.schemas.attacks import AttackDocument, AttackSummary
from app.schemas.common import (
    AttackFilters,
    CountItem,
    PaginatedResponse,
    PaginationParams,
    TimelinePoint,
)
from app.schemas.analytics import (
    AnomalyRecord,
    CategoryCount,
    ClusterInfo,
    CredentialPair,
    OverviewStats,
    RiskDistribution,
)

SUMMARY_PROJECTION = {
    "_id": 0,
    "event_id": 1,
    "timestamp": 1,
    "source_ip": 1,
    "country": 1,
    "service": 1,
    "event_type": 1,
    "username": 1,
    "command": 1,
    "ml": 1,
}


class AttackService:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._repo = AttackRepository(db)

    # ── listing / detail ──────────────────────────────────────────────────────

    async def list_attacks(
        self,
        pagination: PaginationParams,
        filters: AttackFilters | None = None,
    ) -> PaginatedResponse[AttackSummary]:
        query = self._repo.build_filter(filters)
        total = await self._repo.count(query)
        rows = await self._repo.find_many(
            filter_=query,
            sort=[("timestamp", -1)],
            skip=pagination.skip,
            limit=pagination.page_size,
            projection=SUMMARY_PROJECTION,
        )
        items = [AttackSummary(**r) for r in rows]
        return PaginatedResponse(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            pages=math.ceil(total / pagination.page_size) if pagination.page_size else 0,
        )

    async def get_attack(self, event_id: str) -> AttackDocument | None:
        doc = await self._repo.get_by_event_id(event_id)
        if doc:
            doc.pop("_id", None)
            return AttackDocument(**doc)
        return None

    async def live_attacks(
        self,
        limit: int = 20,
        filters: AttackFilters | None = None,
    ) -> list[AttackSummary]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.get_latest(filter_=query, limit=limit)
        return [AttackSummary(**{k: r.get(k) for k in SUMMARY_PROJECTION if k != "_id"}) for r in rows]

    # ── stats ─────────────────────────────────────────────────────────────────

    async def overview(self, filters: AttackFilters | None = None) -> OverviewStats:
        query = self._repo.build_filter(filters)
        data = await self._repo.overview_stats(query)
        return OverviewStats(**data)

    async def timeline(
        self, interval: str = "hour", filters: AttackFilters | None = None
    ) -> list[TimelinePoint]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.timeline(interval=interval, filter_=query)
        return [TimelinePoint(**r) for r in rows]

    async def top_ips(
        self, limit: int = 10, filters: AttackFilters | None = None
    ) -> list[CountItem]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.top_field("source_ip", limit=limit, filter_=query)
        return [CountItem(**r) for r in rows]

    async def top_countries(
        self, limit: int = 10, filters: AttackFilters | None = None
    ) -> list[CountItem]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.top_field("country", limit=limit, filter_=query)
        return [CountItem(**r) for r in rows]

    async def top_services(
        self, limit: int = 10, filters: AttackFilters | None = None
    ) -> list[CountItem]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.top_field("service", limit=limit, filter_=query)
        return [CountItem(**r) for r in rows]

    # ── credentials ───────────────────────────────────────────────────────────

    async def top_usernames(
        self, limit: int = 10, filters: AttackFilters | None = None
    ) -> list[CountItem]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.top_field("username", limit=limit, filter_=query)
        return [CountItem(**r) for r in rows]

    async def top_passwords(
        self, limit: int = 10, filters: AttackFilters | None = None
    ) -> list[CountItem]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.top_field("password", limit=limit, filter_=query)
        return [CountItem(**r) for r in rows]

    async def top_combinations(
        self, limit: int = 10, filters: AttackFilters | None = None
    ) -> list[CredentialPair]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.top_credential_combinations(limit=limit, filter_=query)
        return [CredentialPair(**r) for r in rows]

    # ── commands ──────────────────────────────────────────────────────────────

    async def top_commands(
        self, limit: int = 10, filters: AttackFilters | None = None
    ) -> list[CountItem]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.top_field("command", limit=limit, filter_=query)
        return [CountItem(**r) for r in rows]

    # ── analytics / ML ────────────────────────────────────────────────────────

    async def categories(
        self, filters: AttackFilters | None = None
    ) -> list[CategoryCount]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.category_distribution(query)
        return [CategoryCount(**r) for r in rows]

    async def risk_distribution(
        self, filters: AttackFilters | None = None
    ) -> list[RiskDistribution]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.risk_distribution(query)
        return [RiskDistribution(**r) for r in rows]

    async def anomalies(
        self,
        threshold: float = 0.8,
        limit: int = 50,
        filters: AttackFilters | None = None,
    ) -> list[AnomalyRecord]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.anomalies(threshold=threshold, limit=limit, filter_=query)
        return [AnomalyRecord(**r) for r in rows]

    async def clusters(
        self, filters: AttackFilters | None = None
    ) -> list[ClusterInfo]:
        query = self._repo.build_filter(filters)
        rows = await self._repo.clusters(query)
        return [ClusterInfo(**r) for r in rows]
