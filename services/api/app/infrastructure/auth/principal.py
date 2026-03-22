from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

P0Role = Literal["researcher", "portfolio_manager", "risk_manager", "admin", "auditor"]

DEFAULT_WORKSPACE_ID = UUID("00000000-0000-0000-0000-000000000001")


class Principal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    workspace_id: UUID
    roles: list[P0Role]
    attributes: dict[str, str] = Field(default_factory=dict)


def create_stub_principal() -> Principal:
    return Principal(user_id="stub-user", workspace_id=DEFAULT_WORKSPACE_ID, roles=["admin"])
