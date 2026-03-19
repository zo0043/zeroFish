from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import func, select

from app.activities.contracts import VersionPersistInput, VersionPersistResult
from app.infrastructure.db.models import AuditLogRecord, EventRecord, EventVersionRecord
from app.infrastructure.db.session import get_session_factory


def _coerce_version_payload(
    payload: VersionPersistInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    based_on_version_id: str | None = None,
    source_type: str = "system",
    summary: str | None = None,
    change_summary: str | None = None,
    triggered_by: str | None = None,
) -> VersionPersistInput:
    if isinstance(payload, VersionPersistInput):
        return payload
    if isinstance(payload, dict):
        return VersionPersistInput.model_validate(payload)
    return VersionPersistInput(
        event_id=event_id,
        based_on_version_id=based_on_version_id,
        source_type=source_type,
        summary=summary,
        change_summary=change_summary,
        triggered_by=triggered_by,
    )


async def create_replay_event_version(
    payload: VersionPersistInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    based_on_version_id: str | None = None,
    source_type: str = "system",
    summary: str | None = None,
    change_summary: str | None = None,
    triggered_by: str | None = None,
) -> VersionPersistResult:
    return await _persist_event_version(
        payload,
        event_id=event_id,
        based_on_version_id=based_on_version_id,
        source_type=source_type,
        summary=summary,
        change_summary=change_summary,
        triggered_by=triggered_by,
        fallback_to_latest_version=True,
    )


async def create_initial_event_version(
    payload: VersionPersistInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    based_on_version_id: str | None = None,
    source_type: str = "system",
    summary: str | None = None,
    change_summary: str | None = None,
    triggered_by: str | None = None,
) -> VersionPersistResult:
    return await _persist_event_version(
        payload,
        event_id=event_id,
        based_on_version_id=based_on_version_id,
        source_type=source_type,
        summary=summary,
        change_summary=change_summary,
        triggered_by=triggered_by,
        fallback_to_latest_version=False,
    )


async def _persist_event_version(
    payload: VersionPersistInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    based_on_version_id: str | None = None,
    source_type: str = "system",
    summary: str | None = None,
    change_summary: str | None = None,
    triggered_by: str | None = None,
    fallback_to_latest_version: bool,
) -> VersionPersistResult:
    resolved = _coerce_version_payload(
        payload,
        event_id=event_id,
        based_on_version_id=based_on_version_id,
        source_type=source_type,
        summary=summary,
        change_summary=change_summary,
        triggered_by=triggered_by,
    )
    session_factory = get_session_factory()
    if session_factory is None:
        return VersionPersistResult(
            event_id=resolved.event_id,
            event_version_id=str(uuid4()),
            version_no=1,
        )

    async with session_factory() as session:
        resolved_event_id = UUID(resolved.event_id)
        event_record = await session.get(EventRecord, resolved_event_id)
        latest_version_record = (
            await session.execute(
                select(EventVersionRecord)
                .where(EventVersionRecord.event_id == resolved_event_id)
                .order_by(EventVersionRecord.version_no.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if latest_version_record is not None and not fallback_to_latest_version:
            if event_record is not None and event_record.latest_version_id != latest_version_record.id:
                event_record.latest_version_id = latest_version_record.id
                await session.commit()
            return VersionPersistResult(
                event_id=resolved.event_id,
                event_version_id=str(latest_version_record.id),
                version_no=latest_version_record.version_no,
            )

        next_version_no = (
            await session.scalar(
                select(func.coalesce(func.max(EventVersionRecord.version_no), 0) + 1).where(
                    EventVersionRecord.event_id == resolved_event_id
                )
            )
        ) or 1
        resolved_based_on_version_id = resolved.based_on_version_id
        if resolved_based_on_version_id is None and fallback_to_latest_version and event_record is not None:
            resolved_based_on_version_id = (
                str(event_record.latest_version_id) if event_record.latest_version_id is not None else None
            )
        record = EventVersionRecord(
            id=uuid4(),
            event_id=resolved_event_id,
            version_no=int(next_version_no),
            source_type=resolved.source_type,
            based_on_version_id=(
                UUID(resolved_based_on_version_id) if resolved_based_on_version_id is not None else None
            ),
            summary=resolved.summary,
            change_summary=resolved.change_summary,
            created_by=resolved.triggered_by,
        )
        session.add(record)
        await session.flush()
        if event_record is not None:
            event_record.latest_version_id = record.id
            if fallback_to_latest_version:
                session.add(
                    AuditLogRecord(
                        workspace_id=event_record.workspace_id,
                        action="event.replayed",
                        actor_type="user" if resolved.triggered_by else "system",
                        actor_id=resolved.triggered_by,
                        target_type="event",
                        target_id=resolved.event_id,
                        details={
                            "event_version_id": str(record.id),
                            "version_no": record.version_no,
                            "based_on_version_id": (
                                str(record.based_on_version_id) if record.based_on_version_id is not None else None
                            ),
                            "summary": resolved.summary,
                            "change_summary": resolved.change_summary,
                        },
                    )
                )
        await session.commit()
        return VersionPersistResult(
            event_id=resolved.event_id,
            event_version_id=str(record.id),
            version_no=record.version_no,
        )
