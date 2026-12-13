from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.config import settings
from app.database import close_db, connect_db
from app.logging_config import setup_logging
from app.middleware import register_middleware


def _validate_security_configuration() -> None:
    env = settings.app_env.lower()
    weak_values = {
        "dev-change-me",
        "dev-jwt-secret-change-me",
        "admin123",
    }
    if env == "production":
        if settings.api_key in weak_values:
            raise RuntimeError("Weak API_KEY is not allowed in production")
        if settings.jwt_secret in weak_values or len(settings.jwt_secret) < 32:
            raise RuntimeError("Weak JWT_SECRET is not allowed in production")
        if not settings.auth_admin_password_hash:
            raise RuntimeError("AUTH_ADMIN_PASSWORD_HASH is required in production")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle hook."""
    setup_logging(settings.log_level)
    _validate_security_configuration()
    await connect_db()
    yield
    await close_db()


def create_app() -> FastAPI:
    """Application factory used by Gunicorn and tests."""
    app = FastAPI(
        title="HoneyShield API",
        description="Honeypot monitoring and analytics backend for HoneyShield",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS
    raw_origins = [o.strip() for o in settings.allowed_origins.split(",") if o.strip()]
    origins = raw_origins if raw_origins else ["*"]
    wildcard = len(origins) == 1 and origins[0] == "*"
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=not wildcard,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_middleware(app)
    app.include_router(api_router)

    return app


app = create_app()
