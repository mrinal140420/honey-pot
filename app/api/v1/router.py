from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import (
    assets,
    analytics,
    attacks,
    auth,
    commands,
    credentials,
    health,
    intelligence,
    reports,
    sessions,
    stats,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(assets.router, prefix="/assets", tags=["assets"])
api_router.include_router(attacks.router, prefix="/attacks", tags=["attacks"])
api_router.include_router(stats.router, prefix="/stats", tags=["stats"])
api_router.include_router(credentials.router, prefix="/credentials", tags=["credentials"])
api_router.include_router(commands.router, prefix="/commands", tags=["commands"])
api_router.include_router(sessions.router, prefix="/sessions", tags=["sessions"])
api_router.include_router(intelligence.router, prefix="/intelligence", tags=["intelligence"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
