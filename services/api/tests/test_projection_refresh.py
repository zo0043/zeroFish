from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import Principal

SCHEMA_TRANSLATE_MAP = {
    "event_core": None,
    "scenario": None,
    "audit": None,
    "evidence": None,
    "analysis": None,
    "advice": None,
    "read_models": None,
}


@pytest.fixture
async def projection_env() -> AsyncIterator[tuple[async_sessionmaker[AsyncSession], Principal]]:
    from app.infrastructure.db.base import Base
    from app.infrastructure.db import models as _models  # noqa: F401

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(schema_translate_map=SCHEMA_TRANSLATE_MAP)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    principal = Principal(
        user_id="projection-operator",
        workspace_id=UUID("00000000-0000-0000-0000-000000000666"),
        roles=["admin"],
    )

    yield session_factory, principal
    await engine.dispose()


async def _seed_projection_records(
    session_factory: async_sessionmaker[AsyncSession],
    principal: Principal,
) -> tuple[UUID, UUID, UUID]:
    from app.domain.enums import (
        AdviceType,
        AssetClass,
        BranchKind,
        EventKind,
        EventStatus,
        Horizon,
        MacroRegime,
        OutputMode,
        PricingStateHint,
        ReviewStatus,
        Severity,
        UncertaintyLevel,
    )
    from app.infrastructure.db.models import (
        AdviceCard,
        BaselineContextSnapshot,
        Event,
        EventVersion,
        GroupReaction,
        GroupStateSnapshot,
        GroupTemplate,
        MarketImpact,
        PricingStateAssessment,
        ScenarioBranch,
    )

    async with session_factory() as session:
        event = Event(
            workspace_id=principal.workspace_id,
            title="Projection refresh event",
            slug="projection-refresh-event",
            kind=EventKind.GEOPOLITICAL,
            status=EventStatus.ACTIVE,
            severity=Severity.HIGH,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=principal.user_id,
        )
        session.add(event)
        await session.flush()

        version = EventVersion(
            event_id=event.id,
            version_no=2,
            source_type="system",
            summary="Projection refresh version",
            change_summary="Projection refresh requested",
            created_by=principal.user_id,
        )
        branch = ScenarioBranch(
            event_id=event.id,
            branch_kind=BranchKind.BASE,
            name="Base case",
            description="Primary branch",
            branch_depth=0,
            is_primary=True,
            is_active=True,
            trigger_conditions={},
            invalidation_conditions={},
            time_window={},
            current_probability=0.78,
            current_confidence=0.63,
        )
        session.add_all([version, branch])
        await session.flush()

        event.latest_version_id = version.id
        event.current_primary_branch_id = branch.id

        session.add(
            BaselineContextSnapshot(
                event_id=event.id,
                event_version_id=version.id,
                macro_regime=MacroRegime.POLICY_TIGHTENING,
                expectation_gap=0.41,
                crowding_score=0.52,
                liquidity_score=0.37,
                valuation_score=0.22,
                pricing_state_hint=PricingStateHint.PARTIALLY_PRICED,
                notes="Liquidity remains fragile",
            )
        )

        template = GroupTemplate(
            group_code="macro_fast_money",
            name="Macro fast money",
            objective="Trade repricing",
            risk_preference="high",
            information_access="cross-asset tape",
            reaction_lag=Horizon.T1D,
            constraints=["tight stop loss"],
            error_patterns=["overreaction"],
            amplifier_role="first mover",
        )
        session.add(template)
        await session.flush()

        snapshot = GroupStateSnapshot(
            event_id=event.id,
            event_version_id=version.id,
            branch_id=branch.id,
            group_template_id=template.id,
            group_code=template.group_code,
            group_state="aggressive",
            crowding_score=0.71,
            forced_action_probability=0.28,
            constraints=["tight stop loss"],
            reaction_window=Horizon.T1D,
            rationale="Fast money is leaning short duration",
        )
        session.add(snapshot)
        await session.flush()

        session.add_all(
            [
                GroupReaction(
                    event_id=event.id,
                    event_version_id=version.id,
                    branch_id=branch.id,
                    group_template_id=template.id,
                    group_code=template.group_code,
                    group_state_snapshot_id=snapshot.id,
                    group_state="aggressive",
                    stance="sell rallies",
                    reaction_window=Horizon.T1D,
                    confidence=0.82,
                    expected_actions=["add front-end shorts"],
                    impact_summary="Rates reprice lower",
                    evidence_summary="Dealers report concentrated flow",
                ),
                PricingStateAssessment(
                    event_id=event.id,
                    event_version_id=version.id,
                    branch_id=branch.id,
                    state=PricingStateHint.PARTIALLY_PRICED,
                    squeeze_risk_score=0.74,
                    volatility_shock_score=0.69,
                    liquidity_fragility_score=0.61,
                    stop_out_risk_score=0.33,
                    rationale="Not fully priced yet",
                ),
                MarketImpact(
                    event_id=event.id,
                    event_version_id=version.id,
                    branch_id=branch.id,
                    asset_class=AssetClass.RATES,
                    asset_key="US2Y",
                    horizon=Horizon.T1D,
                    price_direction="down",
                    volatility_direction="up",
                    liquidity_direction="down",
                    heat_score=0.81,
                    primary_drivers=["front-end repricing"],
                ),
                AdviceCard(
                    event_id=event.id,
                    event_version_id=version.id,
                    branch_id=branch.id,
                    output_mode=OutputMode.RESEARCH,
                    advice_type=AdviceType.DEFENSE,
                    title="Keep duration light",
                    thesis="Repricing is incomplete",
                    time_window=Horizon.T1D,
                    trigger_conditions={"rates": "front-end reprices"},
                    exit_conditions={"rates": "volatility cools"},
                    invalidation_conditions={"macro": "dovish pivot"},
                    major_risks=["violent squeeze"],
                    confidence=0.76,
                    review_status=ReviewStatus.APPROVED,
                ),
            ]
        )

        await session.commit()
        return event.id, version.id, branch.id


@pytest.mark.asyncio
async def test_consume_pending_outbox_refreshes_dashboard_and_workbench_projections(projection_env) -> None:
    session_factory, principal = projection_env

    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.outbox_contracts import EventVersionCreatedPayload
    from app.infrastructure.db.repositories.outbox import OutboxRepository
    from app.infrastructure.db.repositories.projections import ProjectionRepository
    from app.infrastructure.outbox.consumer import consume_pending_outbox

    event_id, version_id, _ = await _seed_projection_records(session_factory, principal)

    async with session_factory() as session:
        await OutboxRepository(session).enqueue(
            workspace_id=principal.workspace_id,
            event_type=OutboxEventType.EVENT_VERSION_CREATED,
            aggregate_type="event",
            aggregate_id=str(event_id),
            payload=EventVersionCreatedPayload(
                event_id=event_id,
                event_version_id=version_id,
                version_no=2,
                triggered_by=principal.user_id,
            ),
        )
        await session.commit()

    processed = await consume_pending_outbox(session_factory, limit=10)
    assert processed == 1

    async with session_factory() as session:
        repository = ProjectionRepository(session)
        dashboard = await repository.get_dashboard_projection(event_id)
        workbench = await repository.get_workbench_projection(event_id, version_id)

        assert dashboard is not None
        assert dashboard.primary_branch_name == "Base case"
        assert dashboard.latest_change_summary == "Projection refresh requested"
        assert dashboard.baseline_summary["macro_regime"] == "policy_tightening"

        assert workbench is not None
        assert workbench.branch_tree_summary["name"] == "Base case"
        assert workbench.group_reaction_matrix_summary[0]["T1D"] == "sell rallies"
        assert workbench.pricing_state_summary["state"] == "partially_priced"
        assert workbench.heatmap_summary[0]["asset_key"] == "US2Y"
        assert workbench.advice_summary[0]["title"] == "Keep duration light"
