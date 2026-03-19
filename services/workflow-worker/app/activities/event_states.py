from __future__ import annotations

from uuid import UUID, uuid4

from app.activities.contracts import EventStateChangeInput, EventStateChangeResult
from app.infrastructure.db.models import AuditLogRecord, EventRecord, EventStateTransitionRecord
from app.infrastructure.db.session import get_session_factory


def _coerce_event_state_payload(
    payload: EventStateChangeInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    to_status: str | None = None,
    reason_code: str | None = None,
    reason_text: str | None = None,
    triggered_by: str | None = None,
    actor_type: str = "workflow",
    actor_id: str | None = None,
) -> EventStateChangeInput:
    if isinstance(payload, EventStateChangeInput):
        return payload
    if isinstance(payload, dict):
        return EventStateChangeInput.model_validate(payload)
    return EventStateChangeInput(
        event_id=event_id,
        to_status=to_status,
        reason_code=reason_code,
        reason_text=reason_text,
        triggered_by=triggered_by,
        actor_type=actor_type,
        actor_id=actor_id,
    )


def _state_change_audit_action(*, from_status: str | None, to_status: str) -> str:
    if to_status == "frozen":
        return "event.frozen"
    if from_status == "frozen" and to_status == "active":
        return "event.resumed"
    return "event.status.changed"


async def persist_event_state_change(
    payload: EventStateChangeInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    to_status: str | None = None,
    reason_code: str | None = None,
    reason_text: str | None = None,
    triggered_by: str | None = None,
    actor_type: str = "workflow",
    actor_id: str | None = None,
) -> EventStateChangeResult:
    resolved = _coerce_event_state_payload(
        payload,
        event_id=event_id,
        to_status=to_status,
        reason_code=reason_code,
        reason_text=reason_text,
        triggered_by=triggered_by,
        actor_type=actor_type,
        actor_id=actor_id,
    )
    session_factory = get_session_factory()
    if session_factory is None:
        return EventStateChangeResult(
            event_id=resolved.event_id,
            from_status=None,
            to_status=resolved.to_status,
            changed=True,
        )

    async with session_factory() as session:
        event_row = await session.get(EventRecord, UUID(resolved.event_id))
        if event_row is None:
            raise ValueError(f"event {resolved.event_id} not found")

        current_status = event_row.status
        if current_status == resolved.to_status:
            return EventStateChangeResult(
                event_id=resolved.event_id,
                from_status=current_status,
                to_status=resolved.to_status,
                changed=False,
            )

        transition = EventStateTransitionRecord(
            id=uuid4(),
            event_id=UUID(resolved.event_id),
            from_status=current_status,
            to_status=resolved.to_status,
            reason_code=resolved.reason_code,
            reason_text=resolved.reason_text,
            actor_type=resolved.actor_type,
            actor_id=resolved.actor_id or resolved.triggered_by,
        )
        event_row.status = resolved.to_status
        session.add(transition)
        session.add(
            AuditLogRecord(
                workspace_id=event_row.workspace_id,
                action=_state_change_audit_action(from_status=current_status, to_status=resolved.to_status),
                actor_type="user" if resolved.triggered_by else "system",
                actor_id=resolved.triggered_by,
                target_type="event",
                target_id=resolved.event_id,
                details={
                    "from_status": current_status,
                    "to_status": resolved.to_status,
                    "reason_code": resolved.reason_code,
                    "reason_text": resolved.reason_text,
                },
            )
        )
        await session.commit()
        return EventStateChangeResult(
            event_id=resolved.event_id,
            from_status=current_status,
            to_status=resolved.to_status,
            changed=True,
        )
