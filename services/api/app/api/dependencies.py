from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated
from fastapi import Depends, Header, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.infrastructure.auth.oidc import (
    OidcAuthenticationError,
    OidcConfigurationError,
    OidcPrincipalResolver,
)
from app.infrastructure.auth.principal import Principal
from app.infrastructure.db.session import get_db_session


@dataclass(slots=True)
class PaginationParams:
    cursor: str | None
    limit: int


@lru_cache(maxsize=1)
def get_oidc_principal_resolver() -> OidcPrincipalResolver:
    return OidcPrincipalResolver(settings=get_settings())


async def get_current_principal(request: Request) -> Principal:
    settings = get_settings()
    if not settings.auth_enabled:
        return Principal(user_id="stub-user")

    try:
        return get_oidc_principal_resolver().resolve_request_principal(request)
    except OidcAuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were invalid or missing.",
        ) from exc
    except OidcConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured correctly.",
        ) from exc


async def get_pagination(
    cursor: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> PaginationParams:
    return PaginationParams(cursor=cursor, limit=limit)


async def get_idempotency_key(
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
) -> str:
    return idempotency_key


PrincipalDep = Annotated[Principal, Depends(get_current_principal)]
PaginationDep = Annotated[PaginationParams, Depends(get_pagination)]
IdempotencyKeyDep = Annotated[str, Depends(get_idempotency_key)]
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
