from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import get_settings
from app.infrastructure.auth.oidc import AuthResolutionError, resolve_principal
from app.infrastructure.auth.principal import Principal, create_stub_principal
from app.infrastructure.db.session import SessionLocal, get_db_session


@dataclass(slots=True)
class PaginationParams:
    cursor: str | None
    limit: int


async def get_current_principal(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    session_header: Annotated[str | None, Header(alias="X-ZeroFish-Session")] = None,
    session_signature: Annotated[str | None, Header(alias="X-ZeroFish-Session-Signature")] = None,
) -> Principal:
    settings = get_settings()

    session_payload = session_header
    if session_payload is None:
        session_payload = request.cookies.get(settings.auth_session_cookie_name)
        if session_signature is None:
            session_signature = request.cookies.get(f"{settings.auth_session_cookie_name}_sig")

    try:
        principal = resolve_principal(
            settings=settings,
            authorization=authorization,
            session_payload=session_payload,
            session_signature=session_signature,
        )
    except AuthResolutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid authentication credentials",
        ) from exc

    if principal is not None:
        return principal

    if settings.auth_allow_stub_principal:
        return create_stub_principal()

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="authentication required",
    )


async def get_pagination(
    cursor: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> PaginationParams:
    return PaginationParams(cursor=cursor, limit=limit)


async def get_idempotency_key(
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
) -> str:
    return idempotency_key


async def get_db_session_factory() -> async_sessionmaker[AsyncSession]:
    return SessionLocal


PrincipalDep = Annotated[Principal, Depends(get_current_principal)]
PaginationDep = Annotated[PaginationParams, Depends(get_pagination)]
IdempotencyKeyDep = Annotated[str, Depends(get_idempotency_key)]
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]
DbSessionFactoryDep = Annotated[async_sessionmaker[AsyncSession], Depends(get_db_session_factory)]
