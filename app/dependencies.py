from __future__ import annotations

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database import connect_db, get_db


async def get_database() -> AsyncIOMotorDatabase:
    """FastAPI dependency that yields the active database handle."""
    try:
        db = get_db()
        await db.client.admin.command("ping")
        return db
    except Exception:
        await connect_db()
        return get_db()
