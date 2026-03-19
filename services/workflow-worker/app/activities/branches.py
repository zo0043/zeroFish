from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import select

from app.activities.contracts import BranchPersistInput, BranchPersistResult
from app.infrastructure.db.models import EventRecord, ScenarioBranchRecord
from app.infrastructure.db.session import get_session_factory


def _coerce_branch_payload(
    payload: BranchPersistInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    branch_kind: str = "base",
    name: str | None = None,
    description: str | None = None,
) -> BranchPersistInput:
    if isinstance(payload, BranchPersistInput):
        return payload
    if isinstance(payload, dict):
        return BranchPersistInput.model_validate(payload)
    return BranchPersistInput(
        event_id=event_id,
        branch_kind=branch_kind,
        name=name,
        description=description,
    )


async def create_primary_scenario_branch(
    payload: BranchPersistInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    branch_kind: str = "base",
    name: str | None = None,
    description: str | None = None,
) -> BranchPersistResult:
    resolved = _coerce_branch_payload(
        payload,
        event_id=event_id,
        branch_kind=branch_kind,
        name=name,
        description=description,
    )
    session_factory = get_session_factory()
    if session_factory is None:
        return BranchPersistResult(
            event_id=resolved.event_id,
            branch_id=str(uuid4()),
            branch_kind=resolved.branch_kind,
        )

    async with session_factory() as session:
        resolved_event_id = UUID(resolved.event_id)
        event_record = await session.get(EventRecord, resolved_event_id)
        primary_branch = (
            await session.execute(
                select(ScenarioBranchRecord)
                .where(
                    ScenarioBranchRecord.event_id == resolved_event_id,
                    ScenarioBranchRecord.is_primary.is_(True),
                )
                .limit(1)
            )
        ).scalar_one_or_none()
        if primary_branch is None:
            primary_branch = ScenarioBranchRecord(
                id=uuid4(),
                event_id=resolved_event_id,
                parent_branch_id=None,
                branch_kind=resolved.branch_kind,
                name=resolved.name,
                description=resolved.description,
                branch_depth=0,
                is_primary=True,
                is_active=True,
                trigger_conditions={},
                invalidation_conditions={},
                time_window={},
                current_probability=1.0,
                current_confidence=0.5,
            )
            session.add(primary_branch)
            await session.flush()
        if event_record is not None and event_record.current_primary_branch_id != primary_branch.id:
            event_record.current_primary_branch_id = primary_branch.id
        await session.commit()
        return BranchPersistResult(
            event_id=resolved.event_id,
            branch_id=str(primary_branch.id),
            branch_kind=primary_branch.branch_kind,
        )
