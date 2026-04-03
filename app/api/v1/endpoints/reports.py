from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.dependencies import get_database
from app.security import READ_ROLES, REPORT_ROLES, require_roles
from app.schemas.analytics import ReportMeta, ReportRequest
from app.schemas.common import PaginatedResponse, PaginationParams
from app.services.report_service import ReportService

router = APIRouter()


@router.post("/generate", response_model=ReportMeta, status_code=201)
async def generate_report(
    body: ReportRequest,
    _: object = Depends(require_roles(*REPORT_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = ReportService(db)
    return await svc.create_pending(body)


@router.get("", response_model=PaginatedResponse[ReportMeta])
async def list_reports(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    _: object = Depends(require_roles(*READ_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = ReportService(db)
    return await svc.list_reports(PaginationParams(page=page, page_size=page_size))


@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    _: object = Depends(require_roles(*READ_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = ReportService(db)
    try:
        payload, filename, media_type = await svc.get_or_generate_artifact(report_id, "html")
    except LookupError:
        raise HTTPException(status_code=404, detail="Report not found")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {exc}") from exc

    return Response(
        content=payload,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{report_id}/download/pdf")
async def download_report_pdf(
    report_id: str,
    _: object = Depends(require_roles(*READ_ROLES)),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    svc = ReportService(db)
    try:
        payload, filename, media_type = await svc.get_or_generate_artifact(report_id, "pdf")
    except LookupError:
        raise HTTPException(status_code=404, detail="Report not found")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {exc}") from exc

    return Response(
        content=payload,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
