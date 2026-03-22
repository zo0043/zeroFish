from __future__ import annotations

from uuid import UUID

import pytest
from pydantic import ValidationError

from app.domain.enums import OutboxEventType
from app.infrastructure.db.outbox_contracts import (
    OUTBOX_EVENT_PAYLOAD_TYPES,
    AdviceReviewChangedPayload,
    OperationCompletedPayload,
    dump_outbox_payload,
)


def test_outbox_contract_registry_covers_governance_and_runtime_events() -> None:
    assert OUTBOX_EVENT_PAYLOAD_TYPES[OutboxEventType.ADVICE_REVIEW_CHANGED] is AdviceReviewChangedPayload
    assert OUTBOX_EVENT_PAYLOAD_TYPES[OutboxEventType.OPERATION_COMPLETED] is OperationCompletedPayload


def test_advice_review_payload_contract_requires_structured_ids() -> None:
    payload = AdviceReviewChangedPayload(
        event_id=UUID("00000000-0000-0000-0000-000000000111"),
        event_version_id=UUID("00000000-0000-0000-0000-000000000222"),
        advice_card_id=UUID("00000000-0000-0000-0000-000000000333"),
        review_status="approved",
        comment="Risk approved",
        triggered_by="risk-manager",
        correlation_id="trace-abc-001",
    )

    dumped = dump_outbox_payload(payload)

    assert dumped["event_id"] == "00000000-0000-0000-0000-000000000111"
    assert dumped["advice_card_id"] == "00000000-0000-0000-0000-000000000333"
    assert dumped["review_status"] == "approved"
    assert dumped["correlation_id"] == "trace-abc-001"


def test_outbox_payload_contract_rejects_unexpected_fields() -> None:
    with pytest.raises(ValidationError):
        AdviceReviewChangedPayload.model_validate(
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000222",
                "advice_card_id": "00000000-0000-0000-0000-000000000333",
                "review_status": "approved",
                "triggered_by": "risk-manager",
                "unexpected": "not-allowed",
            }
        )
