from __future__ import annotations

from uuid import UUID, uuid4

from app.activities.contracts import ExperimentBranchInput, ExperimentBranchResult
from app.infrastructure.db.models import AuditLogRecord, OperationRecord, ScenarioBranchRecord
from app.infrastructure.db.session import get_session_factory


def _coerce_experiment_branch_payload(
    payload: ExperimentBranchInput | dict[str, object] | None = None,
    *,
    operation_id: str | None = None,
    event_id: str | None = None,
    parent_branch_id: str | None = None,
    base_version_id: str | None = None,
    name: str | None = None,
    branch_probability: float | None = None,
    experiment_payload: dict[str, object] | None = None,
    triggered_by: str | None = None,
) -> ExperimentBranchInput:
    if isinstance(payload, ExperimentBranchInput):
        return payload
    if isinstance(payload, dict):
        return ExperimentBranchInput.model_validate(payload)
    return ExperimentBranchInput(
        operation_id=operation_id,
        event_id=event_id,
        parent_branch_id=parent_branch_id,
        base_version_id=base_version_id,
        name=name,
        branch_probability=branch_probability,
        experiment_payload=experiment_payload or {},
        triggered_by=triggered_by,
    )


async def create_experiment_branch(
    payload: ExperimentBranchInput | dict[str, object] | None = None,
    *,
    operation_id: str | None = None,
    event_id: str | None = None,
    parent_branch_id: str | None = None,
    base_version_id: str | None = None,
    name: str | None = None,
    branch_probability: float | None = None,
    experiment_payload: dict[str, object] | None = None,
    triggered_by: str | None = None,
) -> ExperimentBranchResult:
    resolved = _coerce_experiment_branch_payload(
        payload,
        operation_id=operation_id,
        event_id=event_id,
        parent_branch_id=parent_branch_id,
        base_version_id=base_version_id,
        name=name,
        branch_probability=branch_probability,
        experiment_payload=experiment_payload,
        triggered_by=triggered_by,
    )
    session_factory = get_session_factory()
    if session_factory is None:
        return ExperimentBranchResult(
            event_id=resolved.event_id,
            branch_id=str(uuid4()),
            branch_kind="secondary_shock",
        )

    async with session_factory() as session:
        operation = await session.get(OperationRecord, UUID(resolved.operation_id))
        if operation is not None and operation.target_id != resolved.event_id:
            try:
                existing_branch = await session.get(ScenarioBranchRecord, UUID(operation.target_id))
            except ValueError:
                existing_branch = None
            if existing_branch is not None:
                return ExperimentBranchResult(
                    event_id=resolved.event_id,
                    branch_id=str(existing_branch.id),
                    branch_kind=existing_branch.branch_kind,
                )

        parent_branch = await session.get(ScenarioBranchRecord, UUID(resolved.parent_branch_id))
        if parent_branch is None:
            raise ValueError(f"parent branch {resolved.parent_branch_id} not found")

        branch = ScenarioBranchRecord(
            id=uuid4(),
            event_id=UUID(resolved.event_id),
            parent_branch_id=UUID(resolved.parent_branch_id),
            branch_kind="secondary_shock",
            name=resolved.name,
            description="Experiment branch",
            branch_depth=parent_branch.branch_depth + 1,
            is_primary=False,
            is_active=True,
            trigger_conditions={"experiment": resolved.experiment_payload},
            invalidation_conditions={},
            time_window={},
            current_probability=resolved.branch_probability,
            current_confidence=0.5,
        )
        session.add(branch)
        await session.flush()
        if operation is not None:
            operation.target_id = str(branch.id)
            audit_entry = AuditLogRecord(
                workspace_id=operation.workspace_id,
                action="experiment.created",
                actor_type="user" if resolved.triggered_by else "system",
                actor_id=resolved.triggered_by,
                target_type="event",
                target_id=resolved.event_id,
                details={
                    "operation_id": resolved.operation_id,
                    "branch_id": str(branch.id),
                    "branch_kind": branch.branch_kind,
                    "parent_branch_id": resolved.parent_branch_id,
                    "base_version_id": resolved.base_version_id,
                    "branch_probability": resolved.branch_probability,
                    "name": resolved.name,
                    "experiment_payload": resolved.experiment_payload,
                },
            )
            session.add(audit_entry)
        await session.commit()
        return ExperimentBranchResult(
            event_id=resolved.event_id,
            branch_id=str(branch.id),
            branch_kind=branch.branch_kind,
        )
