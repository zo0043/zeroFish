from __future__ import annotations

from uuid import UUID, uuid4

from app.activities.contracts import OutboxMessageInput, OutboxMessageResult
from app.infrastructure.db.models import OutboxEventRecord
from app.infrastructure.db.session import get_session_factory
from app.observability import with_correlation_payload


def _require_text(value: str | None, *, field_name: str) -> str:
    if value is None:
        raise ValueError(f"{field_name} is required")
    return value


def _coerce_optional_int(value: object | None) -> int | None:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value)
    raise ValueError(f"invalid integer payload value: {value!r}")


def _coerce_outbox_payload(
    payload: OutboxMessageInput | dict[str, object] | None = None,
    *,
    workspace_id: str | None = None,
    event_type: str | None = None,
    aggregate_type: str | None = None,
    aggregate_id: str | None = None,
    message_payload: dict[str, object] | None = None,
) -> OutboxMessageInput:
    if isinstance(payload, OutboxMessageInput):
        return payload.model_copy(update={"payload": with_correlation_payload(payload.payload)})
    if isinstance(payload, dict):
        normalized = dict(payload)
        raw_payload = normalized.get("payload")
        if isinstance(raw_payload, dict):
            normalized["payload"] = with_correlation_payload(raw_payload)
        return OutboxMessageInput.model_validate(normalized)
    return OutboxMessageInput(
        workspace_id=_require_text(workspace_id, field_name="workspace_id"),
        event_type=_require_text(event_type, field_name="event_type"),
        aggregate_type=_require_text(aggregate_type, field_name="aggregate_type"),
        aggregate_id=_require_text(aggregate_id, field_name="aggregate_id"),
        payload=with_correlation_payload(message_payload or {}),
    )


async def _emit_outbox_message(
    payload: OutboxMessageInput | dict[str, object] | None = None,
    *,
    workspace_id: str | None = None,
    event_type: str | None = None,
    aggregate_type: str | None = None,
    aggregate_id: str | None = None,
    message_payload: dict[str, object] | None = None,
) -> OutboxMessageResult:
    resolved = _coerce_outbox_payload(
        payload,
        workspace_id=workspace_id,
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        message_payload=message_payload,
    )
    event_id = uuid4()
    session_factory = get_session_factory()
    if session_factory is not None:
        async with session_factory() as session:
            row = OutboxEventRecord(
                id=event_id,
                workspace_id=UUID(resolved.workspace_id),
                event_type=resolved.event_type,
                aggregate_type=resolved.aggregate_type,
                aggregate_id=resolved.aggregate_id,
                payload=resolved.payload,
                retry_count=0,
            )
            session.add(row)
            await session.commit()
    return OutboxMessageResult(
        outbox_event_id=str(event_id),
        event_type=resolved.event_type,
        aggregate_id=resolved.aggregate_id,
    )


async def emit_event_version_created(
    payload: dict[str, object] | None = None,
    *,
    workspace_id: str | None = None,
    event_id: str | None = None,
    event_version_id: str | None = None,
    version_no: int | None = None,
    triggered_by: str | None = None,
) -> OutboxMessageResult:
    resolved_payload = payload or {}
    return await _emit_outbox_message(
        workspace_id=str(resolved_payload.get("workspace_id", workspace_id)),
        event_type="event.version.created",
        aggregate_type="event",
        aggregate_id=str(resolved_payload.get("event_id", event_id)),
        message_payload={
            "event_id": str(resolved_payload.get("event_id", event_id)),
            "event_version_id": str(resolved_payload.get("event_version_id", event_version_id)),
            "version_no": _coerce_optional_int(resolved_payload.get("version_no", version_no)),
            "triggered_by": str(resolved_payload.get("triggered_by", triggered_by)),
        },
    )


async def emit_event_state_changed(
    payload: dict[str, object] | None = None,
    *,
    workspace_id: str | None = None,
    event_id: str | None = None,
    from_status: str | None = None,
    to_status: str | None = None,
    triggered_by: str | None = None,
    reason_code: str | None = None,
    reason_text: str | None = None,
) -> OutboxMessageResult:
    resolved_payload = payload or {}
    return await _emit_outbox_message(
        workspace_id=str(resolved_payload.get("workspace_id", workspace_id)),
        event_type="event.status.changed",
        aggregate_type="event",
        aggregate_id=str(resolved_payload.get("event_id", event_id)),
        message_payload={
            "event_id": str(resolved_payload.get("event_id", event_id)),
            "from_status": resolved_payload.get("from_status", from_status),
            "to_status": str(resolved_payload.get("to_status", to_status)),
            "reason_code": resolved_payload.get("reason_code", reason_code),
            "reason_text": resolved_payload.get("reason_text", reason_text),
            "triggered_by": str(resolved_payload.get("triggered_by", triggered_by)),
        },
    )


async def emit_branch_updated(
    payload: dict[str, object] | None = None,
    *,
    workspace_id: str | None = None,
    event_id: str | None = None,
    branch_id: str | None = None,
    branch_kind: str | None = None,
    triggered_by: str | None = None,
) -> OutboxMessageResult:
    resolved_payload = payload or {}
    return await _emit_outbox_message(
        workspace_id=str(resolved_payload.get("workspace_id", workspace_id)),
        event_type="branch.updated",
        aggregate_type="branch",
        aggregate_id=str(resolved_payload.get("branch_id", branch_id)),
        message_payload={
            "event_id": str(resolved_payload.get("event_id", event_id)),
            "branch_id": str(resolved_payload.get("branch_id", branch_id)),
            "branch_kind": resolved_payload.get("branch_kind", branch_kind),
            "triggered_by": str(resolved_payload.get("triggered_by", triggered_by)),
        },
    )


async def emit_operation_progress(
    payload: dict[str, object] | None = None,
    *,
    workspace_id: str | None = None,
    event_id: str | None = None,
    operation_id: str | None = None,
    status: str | None = None,
    stage: str | None = None,
    progress: int | None = None,
    triggered_by: str | None = None,
) -> OutboxMessageResult:
    resolved_payload = payload or {}
    return await _emit_outbox_message(
        workspace_id=str(resolved_payload.get("workspace_id", workspace_id)),
        event_type="operation.progress",
        aggregate_type="operation",
        aggregate_id=str(resolved_payload.get("operation_id", operation_id)),
        message_payload={
            "event_id": resolved_payload.get("event_id", event_id),
            "operation_id": str(resolved_payload.get("operation_id", operation_id)),
            "status": str(resolved_payload.get("status", status)),
            "stage": resolved_payload.get("stage", stage),
            "progress": (
                _coerce_optional_int(resolved_payload.get("progress", progress))
                if resolved_payload.get("progress", progress) is not None
                else None
            ),
            "triggered_by": str(resolved_payload.get("triggered_by", triggered_by)),
        },
    )


async def emit_operation_completed(
    payload: dict[str, object] | None = None,
    *,
    workspace_id: str | None = None,
    event_id: str | None = None,
    operation_id: str | None = None,
    status: str | None = None,
    triggered_by: str | None = None,
    error_code: str | None = None,
) -> OutboxMessageResult:
    resolved_payload = payload or {}
    return await _emit_outbox_message(
        workspace_id=str(resolved_payload.get("workspace_id", workspace_id)),
        event_type="operation.completed",
        aggregate_type="operation",
        aggregate_id=str(resolved_payload.get("operation_id", operation_id)),
        message_payload={
            "event_id": resolved_payload.get("event_id", event_id),
            "operation_id": str(resolved_payload.get("operation_id", operation_id)),
            "status": str(resolved_payload.get("status", status)),
            "error_code": resolved_payload.get("error_code", error_code),
            "triggered_by": str(resolved_payload.get("triggered_by", triggered_by)),
        },
    )
