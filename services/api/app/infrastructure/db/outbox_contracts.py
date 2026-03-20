from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.domain.enums import OutboxEventType


class OutboxPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    triggered_by: str


class EventCreatedPayload(OutboxPayload):
    event_id: UUID
    event_slug: str


class EventVersionCreatedPayload(OutboxPayload):
    event_id: UUID
    event_version_id: UUID
    version_no: int


class EventStateChangedPayload(OutboxPayload):
    event_id: UUID
    from_status: str | None = None
    to_status: str


class BranchUpdatedPayload(OutboxPayload):
    event_id: UUID
    branch_id: UUID
    branch_kind: str | None = None


class EventAuditLoggedPayload(OutboxPayload):
    event_id: UUID
    audit_log_id: UUID
    action: str
    target_type: str
    target_id: str


class GroupReactionCreatedPayload(OutboxPayload):
    event_id: UUID
    event_version_id: UUID
    branch_id: UUID
    group_code: str


class PricingAssessmentCreatedPayload(OutboxPayload):
    event_id: UUID
    event_version_id: UUID
    branch_id: UUID
    state: str


class AdviceReviewChangedPayload(OutboxPayload):
    event_id: UUID
    event_version_id: UUID
    advice_card_id: UUID
    review_status: str


class OperationProgressPayload(OutboxPayload):
    operation_id: UUID
    event_id: UUID | None = None
    status: str
    stage: str | None = None
    progress: int | None = None


class OperationCompletedPayload(OutboxPayload):
    operation_id: UUID
    status: str
    error_code: str | None = None
    event_id: UUID | None = None


OUTBOX_EVENT_PAYLOAD_TYPES: dict[OutboxEventType, type[OutboxPayload]] = {
    OutboxEventType.EVENT_CREATED: EventCreatedPayload,
    OutboxEventType.EVENT_VERSION_CREATED: EventVersionCreatedPayload,
    OutboxEventType.EVENT_STATE_CHANGED: EventStateChangedPayload,
    OutboxEventType.BRANCH_UPDATED: BranchUpdatedPayload,
    OutboxEventType.EVENT_AUDIT_LOGGED: EventAuditLoggedPayload,
    OutboxEventType.GROUP_REACTION_CREATED: GroupReactionCreatedPayload,
    OutboxEventType.PRICING_ASSESSMENT_CREATED: PricingAssessmentCreatedPayload,
    OutboxEventType.ADVICE_REVIEW_CHANGED: AdviceReviewChangedPayload,
    OutboxEventType.OPERATION_PROGRESS: OperationProgressPayload,
    OutboxEventType.OPERATION_COMPLETED: OperationCompletedPayload,
}


def dump_outbox_payload(payload: OutboxPayload | dict[str, Any]) -> dict[str, Any]:
    if isinstance(payload, BaseModel):
        return payload.model_dump(mode="json")
    return dict(payload)
