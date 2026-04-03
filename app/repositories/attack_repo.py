from __future__ import annotations

from typing import Any

from app.repositories.base import BaseRepository
from app.schemas.common import AttackFilters


class AttackRepository(BaseRepository):
    collection_name = "attacks"

    def build_filter(self, filters: AttackFilters | None) -> dict[str, Any]:
        """Translate typed filter params into a Mongo query dict."""
        query: dict[str, Any] = {}
        if not filters:
            return query
        if filters.source_ip:
            query["source_ip"] = filters.source_ip
        if filters.country:
            query["country"] = filters.country
        if filters.service:
            query["service"] = filters.service
        if filters.event_type:
            query["event_type"] = filters.event_type
        if filters.risk_level:
            query["ml.risk_level"] = filters.risk_level
        if filters.attack_category:
            query["ml.attack_category"] = filters.attack_category
        if filters.date_range:
            ts: dict[str, Any] = {}
            if filters.date_range.start:
                ts["$gte"] = filters.date_range.start
            if filters.date_range.end:
                ts["$lte"] = filters.date_range.end
            if ts:
                query["timestamp"] = ts
        return query

    async def get_by_event_id(self, event_id: str) -> dict[str, Any] | None:
        return await self.find_one({"event_id": event_id})

    async def get_latest(
        self, filter_: dict[str, Any] | None = None, limit: int = 20
    ) -> list[dict[str, Any]]:
        return await self.find_many(
            filter_=filter_,
            sort=[("timestamp", -1)],
            limit=limit,
        )

    async def top_field(
        self,
        field: str,
        limit: int = 10,
        filter_: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Return top-N values for a given field by count."""
        match_stage = {"$match": filter_} if filter_ else {"$match": {}}
        pipeline = [
            match_stage,
            {"$match": {field: {"$ne": None}}},
            {"$group": {"_id": f"${field}", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": limit},
            {"$project": {"_id": 0, "key": "$_id", "count": 1}},
        ]
        return await self.aggregate(pipeline)

    async def timeline(
        self,
        interval: str = "hour",
        filter_: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Aggregate event counts bucketed by time interval."""
        trunc_map = {
            "minute": {"$dateTrunc": {"date": "$timestamp", "unit": "minute"}},
            "hour": {"$dateTrunc": {"date": "$timestamp", "unit": "hour"}},
            "day": {"$dateTrunc": {"date": "$timestamp", "unit": "day"}},
        }
        trunc_expr = trunc_map.get(interval, trunc_map["hour"])

        match_stage = {"$match": filter_} if filter_ else {"$match": {}}
        pipeline = [
            match_stage,
            {"$group": {"_id": trunc_expr, "count": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
            {"$project": {"_id": 0, "timestamp": "$_id", "count": 1}},
        ]
        return await self.aggregate(pipeline)

    async def overview_stats(
        self, filter_: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        match_stage = {"$match": filter_} if filter_ else {"$match": {}}
        pipeline = [
            match_stage,
            {
                "$group": {
                    "_id": None,
                    "total_attacks": {"$sum": 1},
                    "unique_ips": {"$addToSet": "$source_ip"},
                    "unique_countries": {"$addToSet": "$country"},
                    "unique_sessions": {"$addToSet": "$session_id"},
                    "active_services": {"$addToSet": "$service"},
                    "period_start": {"$min": "$timestamp"},
                    "period_end": {"$max": "$timestamp"},
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "total_attacks": 1,
                    "unique_ips": {"$size": "$unique_ips"},
                    "unique_countries": {"$size": "$unique_countries"},
                    "unique_sessions": {"$size": "$unique_sessions"},
                    "active_services": {"$size": "$active_services"},
                    "period_start": 1,
                    "period_end": 1,
                }
            },
        ]
        results = await self.aggregate(pipeline)
        if results:
            return results[0]
        return {
            "total_attacks": 0,
            "unique_ips": 0,
            "unique_countries": 0,
            "unique_sessions": 0,
            "active_services": 0,
            "period_start": None,
            "period_end": None,
        }

    async def top_credential_combinations(
        self, limit: int = 10, filter_: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        match_stage = {"$match": filter_} if filter_ else {"$match": {}}
        pipeline = [
            match_stage,
            {"$match": {"username": {"$ne": None}, "password": {"$ne": None}}},
            {
                "$group": {
                    "_id": {"username": "$username", "password": "$password"},
                    "count": {"$sum": 1},
                }
            },
            {"$sort": {"count": -1}},
            {"$limit": limit},
            {
                "$project": {
                    "_id": 0,
                    "username": "$_id.username",
                    "password": "$_id.password",
                    "count": 1,
                }
            },
        ]
        return await self.aggregate(pipeline)

    async def risk_distribution(
        self, filter_: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        match_stage = {"$match": filter_} if filter_ else {"$match": {}}
        pipeline = [
            match_stage,
            {"$match": {"ml.risk_level": {"$ne": None}}},
            {"$group": {"_id": "$ml.risk_level", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$project": {"_id": 0, "risk_level": "$_id", "count": 1}},
        ]
        return await self.aggregate(pipeline)

    async def category_distribution(
        self, filter_: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        match_stage = {"$match": filter_} if filter_ else {"$match": {}}
        pipeline = [
            match_stage,
            {"$match": {"ml.attack_category": {"$ne": None}}},
            {"$group": {"_id": "$ml.attack_category", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$project": {"_id": 0, "category": "$_id", "count": 1}},
        ]
        return await self.aggregate(pipeline)

    async def anomalies(
        self,
        threshold: float = 0.8,
        limit: int = 50,
        filter_: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        base_match = filter_ or {}
        pipeline = [
            {"$match": {**base_match, "ml.anomaly_score": {"$gte": threshold}}},
            {"$sort": {"ml.anomaly_score": -1}},
            {"$limit": limit},
            {
                "$project": {
                    "_id": 0,
                    "event_id": 1,
                    "timestamp": 1,
                    "source_ip": 1,
                    "anomaly_score": "$ml.anomaly_score",
                    "event_type": 1,
                    "command": 1,
                }
            },
        ]
        return await self.aggregate(pipeline)

    async def clusters(
        self, filter_: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        match_stage = {"$match": filter_} if filter_ else {"$match": {}}
        pipeline = [
            match_stage,
            {"$match": {"ml.cluster_id": {"$ne": None}}},
            {
                "$group": {
                    "_id": "$ml.cluster_id",
                    "size": {"$sum": 1},
                    "top_ips": {"$addToSet": "$source_ip"},
                    "commands": {"$addToSet": "$command"},
                }
            },
            {"$sort": {"size": -1}},
            {
                "$project": {
                    "_id": 0,
                    "cluster_id": "$_id",
                    "size": 1,
                    "top_ips": {"$slice": ["$top_ips", 10]},
                    "common_commands": {
                        "$slice": [
                            {"$filter": {"input": "$commands", "cond": {"$ne": ["$$this", None]}}},
                            10,
                        ]
                    },
                }
            },
        ]
        return await self.aggregate(pipeline)
