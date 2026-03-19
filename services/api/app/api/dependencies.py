from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.session import get_db_session


class Principal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    workspace_id: UUID = UUID("00000000-0000-0000-0000-000000000001")
    roles: list[str] = Field(default_factory=lambda: ["admin"])


@dataclass(slots=True)
class PaginationParams:
    cursor: str | None
    limit: int


async def get_current_principal() -> Principal:
    # TODO: replace with OIDC-backed session resolution.
    return Principal(user_id="stub-user")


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
