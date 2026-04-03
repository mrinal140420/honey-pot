from __future__ import annotations

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.dependencies import get_database

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@router.get("/readiness")
async def readiness(db: AsyncIOMotorDatabase = Depends(get_database)) -> dict:
    """Verify the database connection is alive."""
    await db.command("ping")
    return {"status": "ready", "database": "connected"}
