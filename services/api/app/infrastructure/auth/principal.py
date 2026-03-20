from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


DEFAULT_WORKSPACE_ID = UUID("00000000-0000-0000-0000-000000000001")
DEFAULT_ROLE = "admin"
FROZEN_ROLES = (
    "researcher",
    "portfolio_manager",
    "risk_manager",
    "admin",
    "auditor",
)


class Principal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    workspace_id: UUID = DEFAULT_WORKSPACE_ID
    roles: list[str] = Field(default_factory=lambda: [DEFAULT_ROLE])
