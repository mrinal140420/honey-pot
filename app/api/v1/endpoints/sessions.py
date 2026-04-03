from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.dependencies import get_database
from app.schemas.common import PaginatedResponse, PaginationParams
from app.schemas.sessions import SessionDocument, SessionSummary
from app.services.session_service import SessionService

router = APIRouter()


@router.get("", response_model=PaginatedResponse[SessionSummary])
async def list_sessions(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    source_ip: str | None = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = SessionService(db)
    return await svc.list_sessions(
        PaginationParams(page=page, page_size=page_size),
        source_ip=source_ip,
    )


@router.get("/{session_id}", response_model=SessionDocument)
async def get_session(
    session_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = SessionService(db)
    session = await svc.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session
