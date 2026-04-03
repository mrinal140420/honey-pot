from __future__ import annotations

import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import ClassVar

from fastapi import APIRouter, Depends, HTTPException, Request
from jose import jwt
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field, field_validator

from app.auth import hash_password, verify_password
from app.config import settings
from app.dependencies import get_database
from app.security import Principal, get_principal, require_roles

router = APIRouter()
ROLE_CHOICES = {"viewer", "analyst", "operator", "admin"}


class _LoginRateLimiter:
    _attempts: ClassVar[dict[str, list[float]]] = {}
    _blocked_until: ClassVar[dict[str, float]] = {}

    @classmethod
    def check_allowed(cls, source: str) -> None:
        now = datetime.now(UTC).timestamp()
        blocked_until = cls._blocked_until.get(source, 0.0)
        if blocked_until > now:
            retry_after = int(max(1, blocked_until - now))
            raise HTTPException(
                status_code=429,
                detail=f"Too many login attempts. Retry after {retry_after}s",
            )

        window = max(10, settings.login_rate_limit_window_seconds)
        attempts = [ts for ts in cls._attempts.get(source, []) if now - ts <= window]
        cls._attempts[source] = attempts

    @classmethod
    def register_failure(cls, source: str) -> None:
        now = datetime.now(UTC).timestamp()
        window = max(10, settings.login_rate_limit_window_seconds)
        attempts = [ts for ts in cls._attempts.get(source, []) if now - ts <= window]
        attempts.append(now)
        cls._attempts[source] = attempts

        max_attempts = max(1, settings.login_rate_limit_max_attempts)
        if len(attempts) >= max_attempts:
            cls._blocked_until[source] = now + max(30, settings.login_rate_limit_block_seconds)

    @classmethod
    def register_success(cls, source: str) -> None:
        cls._attempts.pop(source, None)
        cls._blocked_until.pop(source, None)


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=128)
    password: str = Field(min_length=8, max_length=256)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: str
    subject: str
    roles: list[str]
    must_change_password: bool = False


class UserSummary(BaseModel):
    username: str
    roles: list[str] = Field(default_factory=lambda: ["viewer"])
    permissions: list[str] = Field(default_factory=list)
    is_active: bool = True
    must_change_password: bool = False
    created_by: str | None = None
    created_via: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    last_login_at: datetime | None = None


class AdminCreateUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=128)
    password: str = Field(min_length=8, max_length=256)
    roles: list[str] = Field(default_factory=lambda: ["viewer"], min_length=1)
    permissions: list[str] = Field(default_factory=list)
    is_active: bool = True

    @field_validator("roles")
    @classmethod
    def validate_roles(cls, value: list[str]) -> list[str]:
        roles = [r.strip().lower() for r in value if r and r.strip()]
        if not roles:
            raise ValueError("At least one role is required")
        invalid = [r for r in roles if r not in ROLE_CHOICES]
        if invalid:
            raise ValueError(f"Invalid roles: {', '.join(invalid)}")
        return sorted(set(roles))

    @field_validator("permissions")
    @classmethod
    def validate_permissions(cls, value: list[str]) -> list[str]:
        return sorted({p.strip() for p in value if p and p.strip()})


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=8, max_length=256)
    new_password: str = Field(min_length=8, max_length=256)


class AdminResetPasswordRequest(BaseModel):
    password: str = Field(min_length=8, max_length=256)


async def _record_auth_event(
    db: AsyncIOMotorDatabase,
    *,
    username: str,
    source_ip: str,
    outcome: str,
    reason: str | None = None,
) -> None:
    await db["auth_audit"].insert_one(
        {
            "username": username,
            "source_ip": source_ip,
            "outcome": outcome,
            "reason": reason,
            "created_at": datetime.now(UTC),
        }
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    source = request.client.host if request.client else "unknown"
    _LoginRateLimiter.check_allowed(source)

    user = await db["users"].find_one({"username": body.username, "is_active": True})
    if not user:
        _LoginRateLimiter.register_failure(source)
        await _record_auth_event(
            db,
            username=body.username,
            source_ip=source,
            outcome="failure",
            reason="user_not_found_or_inactive",
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

    password_hash = str(user.get("password_hash") or "")
    password_salt = str(user.get("password_salt") or "")
    if not password_hash or not password_salt:
        _LoginRateLimiter.register_failure(source)
        await _record_auth_event(
            db,
            username=body.username,
            source_ip=source,
            outcome="failure",
            reason="user_password_not_configured",
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

    username_valid = hmac.compare_digest(body.username, str(user.get("username") or ""))
    password_valid = verify_password(body.password, password_salt, password_hash)
    if not username_valid or not password_valid:
        await db["users"].update_one(
            {"username": body.username},
            {"$inc": {"failed_login_count": 1}, "$set": {"updated_at": datetime.now(UTC)}},
        )
        _LoginRateLimiter.register_failure(source)
        await _record_auth_event(
            db,
            username=body.username,
            source_ip=source,
            outcome="failure",
            reason="invalid_password",
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

    _LoginRateLimiter.register_success(source)
    await db["users"].update_one(
        {"username": body.username},
        {
            "$set": {
                "last_login_at": datetime.now(UTC),
                "updated_at": datetime.now(UTC),
                "failed_login_count": 0,
            },
            "$inc": {"successful_login_count": 1},
        },
    )
    await _record_auth_event(
        db,
        username=body.username,
        source_ip=source,
        outcome="success",
    )

    roles = [str(r) for r in user.get("roles") or ["viewer"]]
    permissions = [str(p) for p in user.get("permissions") or []]
    must_change_password = bool(user.get("must_change_password", False))

    expires_at = datetime.now(UTC) + timedelta(minutes=max(5, settings.jwt_exp_minutes))
    claims = {
        "sub": body.username,
        "roles": roles,
        "permissions": permissions,
        "must_change_password": must_change_password,
        "iat": int(datetime.now(UTC).timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    if settings.jwt_issuer:
        claims["iss"] = settings.jwt_issuer
    if settings.jwt_audience:
        claims["aud"] = settings.jwt_audience

    token = jwt.encode(claims, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return LoginResponse(
        access_token=token,
        expires_at=expires_at.isoformat(),
        subject=body.username,
        roles=roles,
        must_change_password=must_change_password,
    )


@router.get("/me")
async def who_am_i(
    principal: Principal = Depends(get_principal),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    must_change_password = bool(principal.must_change_password)
    if principal.auth_type == "bearer":
        user = await db["users"].find_one({"username": principal.subject}, {"must_change_password": 1, "_id": 0})
        if user is not None:
            must_change_password = bool(user.get("must_change_password", False))

    return {
        "subject": principal.subject,
        "roles": principal.roles,
        "permissions": principal.permissions,
        "auth_type": principal.auth_type,
        "must_change_password": must_change_password,
    }


@router.get("/users", response_model=list[UserSummary])
async def list_users(
    _: Principal = Depends(require_roles("admin")),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    cursor = db["users"].find(
        {},
        {
            "_id": 0,
            "password_hash": 0,
            "password_salt": 0,
        },
    ).sort("username", 1)
    rows = await cursor.to_list(length=500)
    return [UserSummary(**row) for row in rows]


@router.post("/users", response_model=UserSummary, status_code=201)
async def create_user(
    body: AdminCreateUserRequest,
    principal: Principal = Depends(require_roles("admin")),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    username = body.username.strip()
    if not username:
        raise HTTPException(status_code=422, detail="Username is required")

    existing = await db["users"].find_one({"username": username}, {"_id": 1})
    if existing:
        raise HTTPException(status_code=409, detail="User already exists")

    salt = secrets.token_hex(16)
    password_hash = hash_password(body.password, salt)
    now = datetime.now(UTC)
    permissions = body.permissions or (["*"] if "admin" in body.roles else [])

    doc = {
        "username": username,
        "password_hash": password_hash,
        "password_salt": salt,
        "roles": body.roles,
        "permissions": permissions,
        "is_active": body.is_active,
        "must_change_password": True,
        "is_seeded": False,
        "created_by": principal.subject,
        "created_via": "admin_console",
        "password_changed_at": None,
        "created_at": now,
        "updated_at": now,
        "last_login_at": None,
        "failed_login_count": 0,
        "successful_login_count": 0,
    }
    await db["users"].insert_one(doc)

    return UserSummary(
        username=username,
        roles=body.roles,
        permissions=permissions,
        is_active=body.is_active,
        must_change_password=True,
        created_by=principal.subject,
        created_via="admin_console",
        created_at=now,
        updated_at=now,
        last_login_at=None,
    )


@router.post("/change-password")
async def change_password(
    body: ChangePasswordRequest,
    principal: Principal = Depends(get_principal),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    if principal.auth_type != "bearer":
        raise HTTPException(status_code=403, detail="Password change requires a user session")

    user = await db["users"].find_one({"username": principal.subject, "is_active": True})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    current_hash = str(user.get("password_hash") or "")
    current_salt = str(user.get("password_salt") or "")
    if not current_hash or not current_salt:
        raise HTTPException(status_code=400, detail="Password is not configured")

    if not verify_password(body.current_password, current_salt, current_hash):
        raise HTTPException(status_code=401, detail="Current password is incorrect")

    if hmac.compare_digest(body.current_password, body.new_password):
        raise HTTPException(status_code=400, detail="New password must be different from current password")

    new_salt = secrets.token_hex(16)
    new_hash = hash_password(body.new_password, new_salt)
    now = datetime.now(UTC)
    await db["users"].update_one(
        {"username": principal.subject},
        {
            "$set": {
                "password_hash": new_hash,
                "password_salt": new_salt,
                "must_change_password": False,
                "password_changed_at": now,
                "updated_at": now,
            }
        },
    )

    await _record_auth_event(
        db,
        username=principal.subject,
        source_ip="self-service",
        outcome="success",
        reason="password_changed",
    )
    return {"status": "ok", "must_change_password": False}


@router.post("/users/{username}/reset-password")
async def reset_user_password(
    username: str,
    body: AdminResetPasswordRequest,
    _: Principal = Depends(require_roles("admin")),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    username = username.strip()
    if not username:
        raise HTTPException(status_code=422, detail="Username is required")

    user = await db["users"].find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    new_salt = secrets.token_hex(16)
    new_hash = hash_password(body.password, new_salt)
    now = datetime.now(UTC)
    await db["users"].update_one(
        {"username": username},
        {
            "$set": {
                "password_hash": new_hash,
                "password_salt": new_salt,
                "must_change_password": True,
                "password_changed_at": None,
                "updated_at": now,
            }
        },
    )

    return {"status": "ok", "username": username, "must_change_password": True}
