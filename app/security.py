from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from fastapi import Depends, HTTPException, Request
from jose import JWTError, jwt

from app.config import settings


@dataclass
class Principal:
    subject: str
    roles: list[str]
    permissions: list[str]
    auth_type: str
    must_change_password: bool = False


READ_ROLES = {"viewer", "analyst", "operator", "admin"}
WRITE_ROLES = {"operator", "admin"}
REPORT_ROLES = {"analyst", "operator", "admin"}


def _split_scopes(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [p.strip() for p in raw.replace(",", " ").split() if p.strip()]


def _normalise_claim_list(value: object) -> list[str]:
    if isinstance(value, str):
        return _split_scopes(value)
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return []


def _service_account_principal() -> Principal:
    return Principal(
        subject="service-account",
        roles=["admin"],
        permissions=["*"],
        auth_type="api_key",
        must_change_password=False,
    )


def _decode_bearer_token(token: str) -> Principal:
    options = {"verify_aud": bool(settings.jwt_audience)}
    kwargs = {
        "key": settings.jwt_secret,
        "algorithms": [settings.jwt_algorithm],
        "options": options,
    }
    if settings.jwt_audience:
        kwargs["audience"] = settings.jwt_audience
    if settings.jwt_issuer:
        kwargs["issuer"] = settings.jwt_issuer

    payload = jwt.decode(token, **kwargs)
    subject = str(payload.get("sub") or payload.get("email") or payload.get("client_id") or "anonymous")
    roles = _normalise_claim_list(payload.get("roles") or payload.get("role"))
    permissions = _normalise_claim_list(payload.get("permissions"))
    permissions.extend(_split_scopes(payload.get("scope") if isinstance(payload.get("scope"), str) else None))
    must_change_password = bool(payload.get("must_change_password", False))

    if not roles:
        roles = ["viewer"]

    return Principal(
        subject=subject,
        roles=sorted(set(roles)),
        permissions=sorted(set(permissions)),
        auth_type="bearer",
        must_change_password=must_change_password,
    )


async def get_principal(request: Request) -> Principal:
    api_key_header = request.headers.get("x-api-key", "").strip()
    expected_api_key = settings.api_key.strip()
    if expected_api_key and api_key_header == expected_api_key:
        return _service_account_principal()

    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        token = auth.split(" ", 1)[1].strip()
        if not token:
            raise HTTPException(status_code=401, detail="Unauthorized")
        try:
            return _decode_bearer_token(token)
        except JWTError as exc:
            raise HTTPException(status_code=401, detail="Invalid bearer token") from exc

    raise HTTPException(status_code=401, detail="Unauthorized")


def require_roles(*required_roles: str) -> Callable:
    required = {r.strip() for r in required_roles if r.strip()}

    async def _checker(principal: Principal = Depends(get_principal)) -> Principal:
        if "admin" in principal.roles:
            return principal
        if required and principal.roles and required.intersection(set(principal.roles)):
            return principal
        raise HTTPException(status_code=403, detail="Forbidden")

    return _checker


def require_permissions(*required_permissions: str) -> Callable:
    required = {p.strip() for p in required_permissions if p.strip()}

    async def _checker(principal: Principal = Depends(get_principal)) -> Principal:
        if "admin" in principal.roles or "*" in principal.permissions:
            return principal
        if required and required.intersection(set(principal.permissions)):
            return principal
        raise HTTPException(status_code=403, detail="Forbidden")

    return _checker
