from __future__ import annotations

from app.observability import bind_correlation_id_from_payload, reset_correlation_id, set_correlation_id


def test_bind_correlation_id_from_payload_prefers_existing_value() -> None:
    correlation_id, token = bind_correlation_id_from_payload({"correlation_id": "Trace-Worker-001"})

    assert correlation_id == "trace-worker-001"
    reset_correlation_id(token)


def test_outbox_payload_coercion_injects_context_correlation_id() -> None:
    from app.activities.outbox import _coerce_outbox_payload

    base_token = set_correlation_id("worker-op-123")
    try:
        resolved = _coerce_outbox_payload(
            workspace_id="00000000-0000-0000-0000-000000000111",
            event_type="operation.progress",
            aggregate_type="operation",
            aggregate_id="00000000-0000-0000-0000-000000000222",
            message_payload={"operation_id": "00000000-0000-0000-0000-000000000222"},
        )
    finally:
        reset_correlation_id(base_token)

    assert resolved.payload["correlation_id"] == "worker-op-123"
