from __future__ import annotations

import time
from typing import Callable

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings

logger = structlog.get_logger(__name__)


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Catches unhandled exceptions and returns structured error responses."""

    async def dispatch(self, request: Request, call_next: Callable):
        start = time.perf_counter()
        try:
            path = request.url.path
            if path.startswith("/api/v1") and path not in {
                "/api/v1/health",
                "/api/v1/readiness",
                "/api/v1/auth/login",
            }:
                provided_key = request.headers.get("x-api-key", "")
                expected_key = settings.api_key.strip()
                auth_header = request.headers.get("authorization", "")
                has_bearer = auth_header.lower().startswith("bearer ")
                key_valid = expected_key and provided_key == expected_key
                if not key_valid and not has_bearer:
                    return JSONResponse(status_code=401, content={"detail": "Unauthorized"})

            response = await call_next(request)
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
            response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "frame-ancestors 'none'; "
                "base-uri 'self'; "
                "object-src 'none'"
            )
            elapsed = round(time.perf_counter() - start, 4)
            logger.info(
                "request_completed",
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                duration_s=elapsed,
            )
            return response
        except Exception:
            elapsed = round(time.perf_counter() - start, 4)
            logger.exception(
                "unhandled_exception",
                method=request.method,
                path=request.url.path,
                duration_s=elapsed,
            )
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"},
            )


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject oversized request bodies to reduce abuse and memory pressure."""

    async def dispatch(self, request: Request, call_next: Callable):
        content_length = request.headers.get("content-length")
        max_size = max(1024, settings.max_request_size_bytes)
        if content_length:
            try:
                if int(content_length) > max_size:
                    return JSONResponse(status_code=413, content={"detail": "Request entity too large"})
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Invalid content-length header"})
        return await call_next(request)


def register_middleware(app: FastAPI) -> None:
    """Attach all middleware to the application."""
    app.add_middleware(RequestSizeLimitMiddleware)
    app.add_middleware(ErrorHandlingMiddleware)
