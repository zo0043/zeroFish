from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProjectionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EventDashboardProjectionPayload(ProjectionPayload):
    baseline_summary: dict[str, Any] = Field(default_factory=dict)
    top_evidence_summary: list[dict[str, Any]] = Field(default_factory=list)
    latest_change_summary: str | None = None


class EventWorkbenchProjectionPayload(ProjectionPayload):
    branch_tree_summary: dict[str, Any] = Field(default_factory=dict)
    group_reaction_matrix_summary: list[dict[str, Any]] = Field(default_factory=list)
    pricing_state_summary: dict[str, Any] = Field(default_factory=dict)
    heatmap_summary: list[dict[str, Any]] = Field(default_factory=list)
    advice_summary: list[dict[str, Any]] = Field(default_factory=list)
