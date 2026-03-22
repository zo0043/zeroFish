from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import select

from app.activities.contracts import (
    ExperimentBranchInput,
    ExperimentBranchResult,
    ExperimentComparePackInput,
    ExperimentComparePackResult,
)
from app.infrastructure.db.models import (
    AdviceCardRecord,
    AuditLogRecord,
    GroupReactionRecord,
    MarketImpactRecord,
    OperationRecord,
    PricingStateAssessmentRecord,
    ScenarioBranchRecord,
)
from app.infrastructure.db.session import get_session_factory


def _as_override_list(payload: dict[str, object], key: str) -> list[dict[str, object]]:
    value = payload.get(key)
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _resolve_probability_intensity(branch: ScenarioBranchRecord, payload: dict[str, object]) -> float:
    overrides = _as_override_list(payload, "branch_probability_overrides")
    for override in overrides:
        probability = override.get("probability")
        if isinstance(probability, (int, float)):
            return max(0.0, min(1.0, float(probability)))
    if branch.current_probability is None:
        return 0.35
    return max(0.0, min(1.0, float(branch.current_probability)))


def _resolve_group_override(payload: dict[str, object]) -> tuple[str, str, str]:
    overrides = _as_override_list(payload, "group_state_overrides")
    if overrides:
        override = overrides[0]
        group_code = str(override.get("group_code") or "macro_fast_money")
        group_state = str(override.get("group_state") or "squeezed")
        stance = str(override.get("stance") or "forced covering")
        return group_code, group_state, stance
    return "macro_fast_money", "squeezed", "forced covering"


def _resolve_actor_modifier(payload: dict[str, object]) -> str | None:
    overrides = _as_override_list(payload, "actor_overrides")
    if not overrides:
        return None
    override = overrides[0]
    actor = override.get("actor")
    stance = override.get("stance")
    if actor and stance:
        return f"{actor} {stance}"
    if actor:
        return str(actor)
    if stance:
        return str(stance)
    return None


def _resolve_pricing_state(probability: float) -> str:
    if probability >= 0.3:
        return "unpriced"
    return "partially_priced"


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
    if (
        operation_id is None
        or event_id is None
        or parent_branch_id is None
        or base_version_id is None
        or name is None
        or branch_probability is None
        or triggered_by is None
    ):
        raise ValueError("experiment branch payload is missing required fields")
    resolved_operation_id = operation_id
    resolved_event_id = event_id
    resolved_parent_branch_id = parent_branch_id
    resolved_base_version_id = base_version_id
    resolved_name = name
    resolved_branch_probability = branch_probability
    resolved_triggered_by = triggered_by
    return ExperimentBranchInput(
        operation_id=resolved_operation_id,
        event_id=resolved_event_id,
        parent_branch_id=resolved_parent_branch_id,
        base_version_id=resolved_base_version_id,
        name=resolved_name,
        branch_probability=resolved_branch_probability,
        experiment_payload=experiment_payload or {},
        triggered_by=resolved_triggered_by,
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
            trigger_conditions={
                "experiment": {
                    "base_version_id": resolved.base_version_id,
                    **resolved.experiment_payload,
                }
            },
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


def _coerce_experiment_compare_pack_payload(
    payload: ExperimentComparePackInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    branch_id: str | None = None,
    base_version_id: str | None = None,
    experiment_payload: dict[str, object] | None = None,
    triggered_by: str | None = None,
) -> ExperimentComparePackInput:
    if isinstance(payload, ExperimentComparePackInput):
        return payload
    if isinstance(payload, dict):
        return ExperimentComparePackInput.model_validate(payload)
    if event_id is None or branch_id is None or base_version_id is None or triggered_by is None:
        raise ValueError("experiment compare pack payload is missing required fields")
    return ExperimentComparePackInput(
        event_id=event_id,
        branch_id=branch_id,
        base_version_id=base_version_id,
        experiment_payload=experiment_payload or {},
        triggered_by=triggered_by,
    )


async def materialize_experiment_compare_pack(
    payload: ExperimentComparePackInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    branch_id: str | None = None,
    base_version_id: str | None = None,
    experiment_payload: dict[str, object] | None = None,
    triggered_by: str | None = None,
) -> ExperimentComparePackResult:
    resolved = _coerce_experiment_compare_pack_payload(
        payload,
        event_id=event_id,
        branch_id=branch_id,
        base_version_id=base_version_id,
        experiment_payload=experiment_payload,
        triggered_by=triggered_by,
    )
    session_factory = get_session_factory()
    if session_factory is None:
        return ExperimentComparePackResult(
            event_id=resolved.event_id,
            branch_id=resolved.branch_id,
            base_version_id=resolved.base_version_id,
            group_reaction_count=1,
            market_impact_count=1,
            pricing_state_written=True,
        )

    resolved_event_id = UUID(resolved.event_id)
    resolved_branch_id = UUID(resolved.branch_id)
    resolved_version_id = UUID(resolved.base_version_id)

    async with session_factory() as session:
        branch = await session.get(ScenarioBranchRecord, resolved_branch_id)
        if branch is None or branch.event_id != resolved_event_id:
            raise ValueError(f"branch {resolved.branch_id} not found")

        reaction_rows = list(
            (
                await session.execute(
                    select(GroupReactionRecord).where(
                        GroupReactionRecord.event_id == resolved_event_id,
                        GroupReactionRecord.event_version_id == resolved_version_id,
                        GroupReactionRecord.branch_id == resolved_branch_id,
                    )
                )
            ).scalars()
        )
        for row in reaction_rows:
            await session.delete(row)

        pricing_rows = list(
            (
                await session.execute(
                    select(PricingStateAssessmentRecord).where(
                        PricingStateAssessmentRecord.event_id == resolved_event_id,
                        PricingStateAssessmentRecord.event_version_id == resolved_version_id,
                        PricingStateAssessmentRecord.branch_id == resolved_branch_id,
                    )
                )
            ).scalars()
        )
        for row in pricing_rows:
            await session.delete(row)

        impact_rows = list(
            (
                await session.execute(
                    select(MarketImpactRecord).where(
                        MarketImpactRecord.event_id == resolved_event_id,
                        MarketImpactRecord.event_version_id == resolved_version_id,
                        MarketImpactRecord.branch_id == resolved_branch_id,
                    )
                )
            ).scalars()
        )
        for row in impact_rows:
            await session.delete(row)

        advice_rows = list(
            (
                await session.execute(
                    select(AdviceCardRecord).where(
                        AdviceCardRecord.event_id == resolved_event_id,
                        AdviceCardRecord.event_version_id == resolved_version_id,
                        AdviceCardRecord.branch_id == resolved_branch_id,
                    )
                )
            ).scalars()
        )
        for row in advice_rows:
            await session.delete(row)

        probability_intensity = _resolve_probability_intensity(branch, resolved.experiment_payload)
        group_code, group_state, stance = _resolve_group_override(resolved.experiment_payload)
        actor_modifier = _resolve_actor_modifier(resolved.experiment_payload)
        squeeze_risk_score = round(0.45 + (probability_intensity * 0.6), 2)
        volatility_shock_score = round(0.4 + (probability_intensity * 0.5), 2)
        liquidity_fragility_score = round(0.3 + (probability_intensity * 0.55), 2)
        stop_out_risk_score = round(0.25 + (probability_intensity * 0.45), 2)
        heat_score = round(0.4 + (probability_intensity * 0.68), 2)
        modifier_text = f" after {actor_modifier} override" if actor_modifier else ""

        reaction = GroupReactionRecord(
            event_id=resolved_event_id,
            event_version_id=resolved_version_id,
            branch_id=resolved_branch_id,
            group_code=group_code,
            group_state=group_state,
            stance=stance,
            reaction_window="T1D",
            confidence=0.84,
            expected_actions=["cover shorts"],
            impact_summary=f"Experiment repricing{modifier_text}",
            evidence_summary=f"Experiment compare pack{modifier_text}",
        )
        pricing = PricingStateAssessmentRecord(
            event_id=resolved_event_id,
            event_version_id=resolved_version_id,
            branch_id=resolved_branch_id,
            state=_resolve_pricing_state(probability_intensity),
            squeeze_risk_score=squeeze_risk_score,
            volatility_shock_score=volatility_shock_score,
            liquidity_fragility_score=liquidity_fragility_score,
            stop_out_risk_score=stop_out_risk_score,
            rationale=f"Experiment compare pack{modifier_text}",
        )
        impact = MarketImpactRecord(
            event_id=resolved_event_id,
            event_version_id=resolved_version_id,
            branch_id=resolved_branch_id,
            asset_class="rates",
            asset_key="US2Y",
            horizon="T1D",
            price_direction="down",
            volatility_direction="up",
            liquidity_direction="down",
            correlation_shift=None,
            heat_score=heat_score,
            primary_drivers=[f"experiment compare pack{modifier_text}".strip()],
        )
        advice = AdviceCardRecord(
            event_id=resolved_event_id,
            event_version_id=resolved_version_id,
            branch_id=resolved_branch_id,
            output_mode="research",
            advice_type="watch",
            title=f"Review experiment branch: {resolved.experiment_payload.get('name', 'Experiment')}".strip(),
            thesis=f"{group_code} is now {group_state} with stance {stance}{modifier_text}.",
            time_window="T1D",
            trigger_conditions={"experiment": resolved.experiment_payload},
            exit_conditions={},
            invalidation_conditions={},
            major_risks=["Experiment-specific output requires reviewer confirmation."],
            confidence=round(0.55 + (probability_intensity * 0.3), 2),
            review_status="draft",
        )
        session.add_all([reaction, pricing, impact, advice])
        await session.commit()

    return ExperimentComparePackResult(
        event_id=resolved.event_id,
        branch_id=resolved.branch_id,
        base_version_id=resolved.base_version_id,
        group_reaction_count=1,
        market_impact_count=1,
        pricing_state_written=True,
    )
