from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import Principal, get_current_principal
from app.infrastructure.db.session import get_db_session
from app.main import app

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
async def analysis_api_env() -> AsyncIterator[tuple[AsyncClient, async_sessionmaker[AsyncSession], Principal]]:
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
        user_id="researcher-01",
        workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
        roles=["admin"],
    )

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_principal() -> Principal:
        return principal

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_current_principal] = override_principal

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, session_factory, principal

    app.dependency_overrides.clear()
    await engine.dispose()


async def _seed_analysis_records(
    session_factory: async_sessionmaker[AsyncSession],
    principal: Principal,
    *,
    slug: str = "cross-border-liquidity-shock",
) -> tuple[UUID, UUID, UUID]:
    from app.domain.enums import (
        AdviceType,
        AssetClass,
        BranchKind,
        EventKind,
        EventStatus,
        Horizon,
        OutputMode,
        PricingStateHint,
        ReviewStatus,
        Severity,
        UncertaintyLevel,
    )
    from app.infrastructure.db.models import (
        AdviceCard,
        Event,
        EventVersion,
        GroupReaction,
        GroupStateSnapshot,
        GroupTemplate,
        MarketImpact,
        NarrativeCluster,
        PricingStateAssessment,
        ScenarioBranch,
    )

    async with session_factory() as session:
        event = Event(
            workspace_id=principal.workspace_id,
            title=slug.replace("-", " ").title(),
            slug=slug,
            kind=EventKind.GEOPOLITICAL,
            status=EventStatus.ACTIVE,
            severity=Severity.CRITICAL,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=principal.user_id,
        )
        session.add(event)
        await session.flush()

        version = EventVersion(
            event_id=event.id,
            version_no=1,
            source_type="system",
            summary="Initial analysis version",
            change_summary="Seeded for analysis query tests",
            created_by=principal.user_id,
        )
        branch = ScenarioBranch(
            event_id=event.id,
            branch_kind=BranchKind.BASE,
            name="Base case",
            description="Primary scenario",
            branch_depth=0,
            is_primary=True,
            is_active=True,
            trigger_conditions={},
            invalidation_conditions={},
            time_window={},
            current_probability=0.82,
            current_confidence=0.68,
        )
        session.add_all([version, branch])
        await session.flush()

        event.latest_version_id = version.id
        event.current_primary_branch_id = branch.id

        template = await session.scalar(select(GroupTemplate).where(GroupTemplate.group_code == "macro_fast_money"))
        if template is None:
            template = GroupTemplate(
                group_code="macro_fast_money",
                name="Macro fast money",
                objective="Capture repricing",
                risk_preference="high",
                information_access="cross-asset tape",
                reaction_lag=Horizon.T1D,
                constraints=["tight stop loss"],
                error_patterns=["overreaction"],
                amplifier_role="first-move amplifier",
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
            crowding_score=0.74,
            forced_action_probability=0.33,
            constraints=["tight stop loss"],
            reaction_window=Horizon.T1D,
            rationale="Momentum and short-covering dominate",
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
                    stance="buy dips",
                    reaction_window=Horizon.T1D,
                    confidence=0.81,
                    expected_actions=["add duration shorts"],
                    impact_summary="Fast repricing in front-end rates",
                    evidence_summary="Dealer desks seeing concentrated macro flow",
                ),
                GroupReaction(
                    event_id=event.id,
                    event_version_id=version.id,
                    branch_id=branch.id,
                    group_template_id=template.id,
                    group_code=template.group_code,
                    group_state_snapshot_id=snapshot.id,
                    group_state="aggressive",
                    stance="fade later",
                    reaction_window=Horizon.T1M,
                    confidence=0.48,
                    expected_actions=["trim tactical shorts"],
                    impact_summary="Positioning normalizes over time",
                    evidence_summary="Crowding limits persistence",
                ),
                PricingStateAssessment(
                    event_id=event.id,
                    event_version_id=version.id,
                    branch_id=branch.id,
                    state=PricingStateHint.PARTIALLY_PRICED,
                    squeeze_risk_score=0.71,
                    volatility_shock_score=0.77,
                    liquidity_fragility_score=0.66,
                    stop_out_risk_score=0.44,
                    rationale="Repricing has started but cross-asset spillover remains incomplete",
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
                    heat_score=0.82,
                    primary_drivers=["front-end policy repricing"],
                ),
                MarketImpact(
                    event_id=event.id,
                    event_version_id=version.id,
                    branch_id=branch.id,
                    asset_class=AssetClass.FX,
                    asset_key="DXY",
                    horizon=Horizon.T1M,
                    price_direction="up",
                    volatility_direction="flat",
                    liquidity_direction="flat",
                    heat_score=0.51,
                    primary_drivers=["relative growth divergence"],
                ),
                AdviceCard(
                    event_id=event.id,
                    event_version_id=version.id,
                    branch_id=branch.id,
                    output_mode=OutputMode.RESEARCH,
                    advice_type=AdviceType.DEFENSE,
                    title="Stay defensive in front-end duration",
                    thesis="Fast money positioning still has room to extend",
                    time_window=Horizon.T1D,
                    trigger_conditions={"rates": "front-end sells off"},
                    exit_conditions={"rates": "policy repricing stabilizes"},
                    invalidation_conditions={"macro": "dovish surprise"},
                    major_risks=["short squeeze"],
                    confidence=0.79,
                    review_status=ReviewStatus.DRAFT,
                ),
                AdviceCard(
                    event_id=event.id,
                    event_version_id=version.id,
                    branch_id=branch.id,
                    output_mode=OutputMode.RISK_CONTROL,
                    advice_type=AdviceType.WATCH,
                    title="Watch FX spillover",
                    thesis="Dollar strength may broaden if funding stress persists",
                    time_window=Horizon.T1M,
                    trigger_conditions={"fx": "broad dollar bid"},
                    exit_conditions={"fx": "funding stress eases"},
                    invalidation_conditions={"fx": "coordinated liquidity support"},
                    major_risks=["policy intervention"],
                    confidence=0.58,
                    review_status=ReviewStatus.APPROVED,
                    reviewed_by="risk-chair",
                ),
                NarrativeCluster(
                    event_id=event.id,
                    event_version_id=version.id,
                    label="Growth scare narrative",
                    cluster_kind="narrative",
                    prominence_score=0.88,
                    velocity_score=0.73,
                    source_diversity_score=0.54,
                    risk_flag="normal",
                ),
                NarrativeCluster(
                    event_id=event.id,
                    event_version_id=version.id,
                    label="Policy calming counter-narrative",
                    cluster_kind="counter_narrative",
                    prominence_score=0.41,
                    velocity_score=0.29,
                    source_diversity_score=0.62,
                    risk_flag="high_noise",
                ),
            ]
        )

        await session.commit()
        return event.id, version.id, branch.id


async def _seed_experiment_branch_records(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    event_id: UUID,
    version_id: UUID,
    parent_branch_id: UUID,
    include_results: bool = True,
) -> UUID:
    from app.contracts import AdviceType, OutputMode, ReviewStatus
    from app.domain.enums import AssetClass, BranchKind, Horizon, PricingStateHint
    from app.infrastructure.db.models import AdviceCard, GroupReaction, GroupStateSnapshot, GroupTemplate, MarketImpact, PricingStateAssessment, ScenarioBranch

    async with session_factory() as session:
        template = await session.scalar(select(GroupTemplate).where(GroupTemplate.group_code == "macro_fast_money"))
        assert template is not None

        branch = ScenarioBranch(
            event_id=event_id,
            parent_branch_id=parent_branch_id,
            branch_kind=BranchKind.SECONDARY_SHOCK,
            name="Dollar squeeze what-if",
            description="Experiment branch",
            branch_depth=1,
            is_primary=False,
            is_active=True,
            trigger_conditions={
                "experiment": {
                    "name": "Dollar squeeze what-if",
                    "base_version_id": str(version_id),
                }
            },
            invalidation_conditions={},
            time_window={},
            current_probability=0.35,
            current_confidence=0.57,
        )
        session.add(branch)
        await session.flush()

        if include_results:
            snapshot = GroupStateSnapshot(
                event_id=event_id,
                event_version_id=version_id,
                branch_id=branch.id,
                group_template_id=template.id,
                group_code=template.group_code,
                group_state="squeezed",
                crowding_score=0.88,
                forced_action_probability=0.51,
                constraints=["short-covering"],
                reaction_window=Horizon.T1D,
                rationale="Counterfactual branch increases squeeze intensity",
            )
            session.add(snapshot)
            await session.flush()

            session.add_all(
                [
                    GroupReaction(
                        event_id=event_id,
                        event_version_id=version_id,
                        branch_id=branch.id,
                        group_template_id=template.id,
                        group_code=template.group_code,
                        group_state_snapshot_id=snapshot.id,
                        group_state="squeezed",
                        stance="forced covering",
                        reaction_window=Horizon.T1D,
                        confidence=0.84,
                        expected_actions=["cover shorts"],
                        impact_summary="More violent front-end repricing",
                        evidence_summary="Experiment assumes policy surprise persists",
                    ),
                    PricingStateAssessment(
                        event_id=event_id,
                        event_version_id=version_id,
                        branch_id=branch.id,
                        state=PricingStateHint.UNPRICED,
                        squeeze_risk_score=0.92,
                        volatility_shock_score=0.83,
                        liquidity_fragility_score=0.74,
                        stop_out_risk_score=0.61,
                        rationale="Experiment branch concentrates front-end stress",
                    ),
                    MarketImpact(
                        event_id=event_id,
                        event_version_id=version_id,
                        branch_id=branch.id,
                        asset_class=AssetClass.RATES,
                        asset_key="US2Y",
                        horizon=Horizon.T1D,
                        price_direction="down",
                        volatility_direction="up",
                        liquidity_direction="down",
                        heat_score=0.94,
                        primary_drivers=["counterfactual front-end squeeze"],
                    ),
                    AdviceCard(
                        event_id=event_id,
                        event_version_id=version_id,
                        branch_id=branch.id,
                        output_mode=OutputMode.RESEARCH,
                        advice_type=AdviceType.WATCH,
                        title="Review experiment branch: Dollar squeeze what-if",
                        thesis="Experiment branch may warrant a defensive posture before approval.",
                        time_window=Horizon.T1D,
                        trigger_conditions={"experiment": {"name": "Dollar squeeze what-if"}},
                        exit_conditions={},
                        invalidation_conditions={},
                        major_risks=["Scenario may overstate front-end stress"],
                        confidence=0.75,
                        review_status=ReviewStatus.DRAFT,
                    ),
                ]
            )

        await session.commit()
        return branch.id


async def _get_advice_id_by_title(
    session_factory: async_sessionmaker[AsyncSession],
    title: str,
) -> UUID:
    from app.infrastructure.db.models import AdviceCard

    async with session_factory() as session:
        advice_id = await session.scalar(select(AdviceCard.id).where(AdviceCard.title == title))
        assert advice_id is not None
        return advice_id


async def _refresh_dashboard_and_workbench_projections(
    session_factory: async_sessionmaker[AsyncSession],
    event_id: UUID,
    version_id: UUID,
) -> None:
    from app.read_models import refresh_dashboard_projection, refresh_workbench_projection

    async with session_factory() as session:
        await refresh_dashboard_projection(session, event_id)
        await refresh_workbench_projection(session, event_id, version_id)
        await session.commit()


async def _delete_pricing_assessments(
    session_factory: async_sessionmaker[AsyncSession],
    event_id: UUID,
) -> None:
    from app.infrastructure.db.models import PricingStateAssessment

    async with session_factory() as session:
        rows = list(
            (
                await session.execute(
                    select(PricingStateAssessment).where(PricingStateAssessment.event_id == event_id)
                )
            ).scalars()
        )
        for row in rows:
            await session.delete(row)
        await session.commit()


@pytest.mark.asyncio
async def test_analysis_query_endpoints_return_persisted_records(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, _, _ = await _seed_analysis_records(session_factory, principal)

    group_response = await client.get(f"/api/v1/events/{event_id}/group-reactions")
    pricing_response = await client.get(f"/api/v1/events/{event_id}/pricing-state")
    impact_response = await client.get(f"/api/v1/events/{event_id}/market-impacts")
    advice_response = await client.get(f"/api/v1/events/{event_id}/advice")

    assert group_response.status_code == 200
    assert pricing_response.status_code == 200
    assert impact_response.status_code == 200
    assert advice_response.status_code == 200

    assert len(group_response.json()["items"]) == 2
    assert pricing_response.json()["state"] == "partially_priced"
    assert impact_response.json()["items"][0]["asset_key"] == "US2Y"
    assert advice_response.json()["items"][0]["title"] == "Stay defensive in front-end duration"


@pytest.mark.asyncio
async def test_analysis_query_endpoints_honor_basic_filters(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, _, _ = await _seed_analysis_records(session_factory, principal)

    group_response = await client.get(
        f"/api/v1/events/{event_id}/group-reactions",
        params={"reaction_window": "T1D"},
    )
    impact_response = await client.get(
        f"/api/v1/events/{event_id}/market-impacts",
        params={"horizon": "T1D", "asset_class": "rates"},
    )
    advice_response = await client.get(
        f"/api/v1/events/{event_id}/advice",
        params={"output_mode": "research", "review_status": "draft"},
    )

    assert group_response.status_code == 200
    assert impact_response.status_code == 200
    assert advice_response.status_code == 200

    assert [item["reaction_window"] for item in group_response.json()["items"]] == ["T1D"]
    assert [item["asset_key"] for item in impact_response.json()["items"]] == ["US2Y"]
    assert [item["title"] for item in advice_response.json()["items"]] == [
        "Stay defensive in front-end duration"
    ]


@pytest.mark.asyncio
async def test_portfolio_event_impacts_endpoint_aggregates_market_and_advice_records(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, _, _ = await _seed_analysis_records(session_factory, principal)
    portfolio_id = uuid4()

    response = await client.get(
        f"/api/v1/portfolios/{portfolio_id}/event-impacts",
        params={"event_id": str(event_id)},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["portfolio_id"] == str(portfolio_id)
    assert payload["event_id"] == str(event_id)
    assert payload["items"] == [
        {
            "risk_factor": "rates:US2Y:T1D",
            "exposure_direction": "down",
            "exposure_score": 0.82,
            "hedge_gap_score": 0.71,
            "recommended_action": "Stay defensive in front-end duration",
        },
        {
            "risk_factor": "fx:DXY:T1M",
            "exposure_direction": "up",
            "exposure_score": 0.51,
            "hedge_gap_score": 0.77,
            "recommended_action": "Watch FX spillover",
        },
    ]


@pytest.mark.asyncio
async def test_dashboard_reads_projection_snapshot(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, branch_id = await _seed_analysis_records(session_factory, principal)
    await _refresh_dashboard_and_workbench_projections(session_factory, event_id, version_id)

    from app.infrastructure.db.models import EventVersion, ScenarioBranch

    async with session_factory() as session:
        branch = await session.get(ScenarioBranch, branch_id)
        version = await session.get(EventVersion, version_id)
        assert branch is not None
        assert version is not None
        branch.name = "Live branch rename"
        version.change_summary = "Live change summary"
        await session.commit()

    response = await client.get(f"/api/v1/events/{event_id}/dashboard")

    assert response.status_code == 200
    payload = response.json()
    assert payload["primary_branch"]["name"] == "Base case"
    assert payload["last_change_summary"] == "Seeded for analysis query tests"


@pytest.mark.asyncio
async def test_workbench_returns_503_when_projection_is_missing(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, _ = await _seed_analysis_records(session_factory, principal)

    response = await client.get(
        f"/api/v1/events/{event_id}/workbench",
        params={"version_id": str(version_id)},
    )

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_workbench_reads_projection_snapshot(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, _ = await _seed_analysis_records(session_factory, principal)
    await _refresh_dashboard_and_workbench_projections(session_factory, event_id, version_id)

    from app.infrastructure.db.models import AdviceCard, GroupReaction

    async with session_factory() as session:
        reaction = await session.scalar(
            select(GroupReaction).where(GroupReaction.event_id == event_id, GroupReaction.stance == "buy dips")
        )
        advice = await session.scalar(
            select(AdviceCard).where(
                AdviceCard.event_id == event_id,
                AdviceCard.title == "Stay defensive in front-end duration",
            )
        )
        assert reaction is not None
        assert advice is not None
        reaction.stance = "panic sell"
        advice.title = "Live mutated advice"
        await session.commit()

    response = await client.get(
        f"/api/v1/events/{event_id}/workbench",
        params={"version_id": str(version_id)},
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["event_id"] == str(event_id)
    assert payload["version_id"] == str(version_id)
    assert payload["branch_tree"]["name"] == "Base case"
    assert payload["group_matrix"] == [
        {
            "group_code": "macro_fast_money",
            "group_state": "aggressive",
            "T1D": "buy dips",
            "T3D": None,
            "T2W": None,
            "T1M": "fade later",
        }
    ]
    assert payload["pricing_state"]["state"] == "partially_priced"
    assert payload["heatmap"][0]["asset_key"] == "US2Y"
    assert payload["advice_summary"][0]["title"] == "Stay defensive in front-end duration"
    assert payload["narratives"][0]["label"] == "Growth scare narrative"


@pytest.mark.asyncio
async def test_narratives_route_returns_version_scoped_clusters(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, _ = await _seed_analysis_records(session_factory, principal)

    response = await client.get(
        f"/api/v1/events/{event_id}/narratives",
        params={"version_id": str(version_id)},
    )

    assert response.status_code == 200
    payload = response.json()
    assert [item["label"] for item in payload["items"]] == [
        "Growth scare narrative",
        "Policy calming counter-narrative",
    ]


@pytest.mark.asyncio
async def test_workbench_branch_tree_exposes_compare_context_for_experiment_branches(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, baseline_branch_id = await _seed_analysis_records(session_factory, principal)
    experiment_branch_id = await _seed_experiment_branch_records(
        session_factory,
        event_id=event_id,
        version_id=version_id,
        parent_branch_id=baseline_branch_id,
    )
    await _refresh_dashboard_and_workbench_projections(session_factory, event_id, version_id)

    response = await client.get(
        f"/api/v1/events/{event_id}/workbench",
        params={"version_id": str(version_id)},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["branch_tree"]["compare_context"] is None
    assert payload["branch_tree"]["children"][0]["id"] == str(experiment_branch_id)
    assert payload["branch_tree"]["children"][0]["compare_context"] == {
        "branch_id": str(experiment_branch_id),
        "version_id": str(version_id),
    }


@pytest.mark.asyncio
async def test_compare_returns_baseline_and_experiment_branch_data(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, baseline_branch_id = await _seed_analysis_records(session_factory, principal)
    experiment_branch_id = await _seed_experiment_branch_records(
        session_factory,
        event_id=event_id,
        version_id=version_id,
        parent_branch_id=baseline_branch_id,
    )

    response = await client.get(
        f"/api/v1/events/{event_id}/compare",
        params={"version_id": str(version_id), "branch_id": str(experiment_branch_id)},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["event_id"] == str(event_id)
    assert payload["version_id"] == str(version_id)
    assert payload["baseline_branch"]["id"] == str(baseline_branch_id)
    assert payload["experiment_branch"]["id"] == str(experiment_branch_id)
    assert payload["baseline"]["pricing_state"]["state"] == "partially_priced"
    assert payload["experiment"]["pricing_state"]["state"] == "unpriced"
    assert payload["baseline"]["group_matrix"][0]["T1D"] == "buy dips"
    assert payload["experiment"]["group_matrix"][0]["T1D"] == "forced covering"
    assert payload["experiment"]["advice"][0]["branch_id"] == str(experiment_branch_id)
    assert payload["experiment"]["advice"][0]["title"] == "Review experiment branch: Dollar squeeze what-if"
    assert payload["status"] == {
        "compare_ready": True,
        "missing_sections": [],
        "message": None,
    }


@pytest.mark.asyncio
async def test_compare_rejects_branch_from_another_event(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, baseline_branch_id = await _seed_analysis_records(
        session_factory,
        principal,
        slug="cross-border-liquidity-shock",
    )
    other_event_id, other_version_id, other_baseline_branch_id = await _seed_analysis_records(
        session_factory,
        principal,
        slug="commodity-shock-second",
    )
    foreign_branch_id = await _seed_experiment_branch_records(
        session_factory,
        event_id=other_event_id,
        version_id=other_version_id,
        parent_branch_id=other_baseline_branch_id,
    )

    response = await client.get(
        f"/api/v1/events/{event_id}/compare",
        params={"version_id": str(version_id), "branch_id": str(foreign_branch_id)},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_compare_returns_not_ready_when_experiment_results_are_missing(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, baseline_branch_id = await _seed_analysis_records(session_factory, principal)
    experiment_branch_id = await _seed_experiment_branch_records(
        session_factory,
        event_id=event_id,
        version_id=version_id,
        parent_branch_id=baseline_branch_id,
        include_results=False,
    )

    response = await client.get(
        f"/api/v1/events/{event_id}/compare",
        params={"version_id": str(version_id), "branch_id": str(experiment_branch_id)},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["baseline"]["pricing_state"]["state"] == "partially_priced"
    assert payload["experiment"]["group_matrix"] == []
    assert payload["experiment"]["pricing_state"] is None
    assert payload["experiment"]["market_impacts"] == []
    assert payload["status"]["compare_ready"] is False
    assert set(payload["status"]["missing_sections"]) == {"group_matrix", "pricing_state", "market_impacts"}


@pytest.mark.asyncio
async def test_workbench_returns_null_pricing_state_when_assessment_missing(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, _ = await _seed_analysis_records(session_factory, principal)
    await _delete_pricing_assessments(session_factory, event_id)
    await _refresh_dashboard_and_workbench_projections(session_factory, event_id, version_id)

    response = await client.get(
        f"/api/v1/events/{event_id}/workbench",
        params={"version_id": str(version_id)},
    )

    assert response.status_code == 200
    assert response.json()["pricing_state"] is None


@pytest.mark.asyncio
async def test_pricing_state_returns_404_when_assessment_missing(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, _, _ = await _seed_analysis_records(session_factory, principal)
    await _delete_pricing_assessments(session_factory, event_id)

    response = await client.get(f"/api/v1/events/{event_id}/pricing-state")

    assert response.status_code == 404
    assert response.json()["detail"] == f"pricing assessment {event_id} not found"


@pytest.mark.asyncio
async def test_workbench_respects_horizon_filter_for_matrix_and_heatmap(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    event_id, version_id, _ = await _seed_analysis_records(session_factory, principal)
    await _refresh_dashboard_and_workbench_projections(session_factory, event_id, version_id)

    response = await client.get(
        f"/api/v1/events/{event_id}/workbench",
        params={"version_id": str(version_id), "horizon": "T1D"},
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["group_matrix"] == [
        {
            "group_code": "macro_fast_money",
            "group_state": "aggressive",
            "T1D": "buy dips",
            "T3D": None,
            "T2W": None,
            "T1M": None,
        }
    ]
    assert [item["asset_key"] for item in payload["heatmap"]] == ["US2Y"]


@pytest.mark.asyncio
async def test_approve_advice_updates_review_status_and_writes_outbox(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    await _seed_analysis_records(session_factory, principal)
    advice_id = await _get_advice_id_by_title(session_factory, "Stay defensive in front-end duration")

    response = await client.post(
        f"/api/v1/advice/{advice_id}/approve",
        headers={"Idempotency-Key": "approve-advice-1"},
        json={"output_mode": "research", "comment": "Ready for distribution."},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == str(advice_id)
    assert payload["review_status"] == "approved"
    assert payload["reviewed_by"] == principal.user_id

    from app.domain.enums import OutboxEventType, ReviewStatus
    from app.infrastructure.db.models import AdviceCard, OutboxEvent

    async with session_factory() as session:
        advice = await session.get(AdviceCard, advice_id)
        assert advice is not None
        assert advice.review_status == ReviewStatus.APPROVED
        assert advice.reviewed_by == principal.user_id

        outbox = (await session.execute(select(OutboxEvent).order_by(OutboxEvent.created_at.desc()))).scalar_one()
        assert outbox.event_type == OutboxEventType.ADVICE_REVIEW_CHANGED


@pytest.mark.asyncio
async def test_reject_advice_updates_review_status_and_reason(analysis_api_env) -> None:
    client, session_factory, principal = analysis_api_env
    await _seed_analysis_records(session_factory, principal)
    advice_id = await _get_advice_id_by_title(session_factory, "Watch FX spillover")

    response = await client.post(
        f"/api/v1/advice/{advice_id}/reject",
        headers={"Idempotency-Key": "reject-advice-1"},
        json={"reason": "Need stronger evidence", "comment": "Hold for now."},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == str(advice_id)
    assert payload["review_status"] == "rejected"
    assert payload["reviewed_by"] == principal.user_id

    from app.domain.enums import ReviewStatus
    from app.infrastructure.db.models import AdviceCard

    async with session_factory() as session:
        advice = await session.get(AdviceCard, advice_id)
        assert advice is not None
        assert advice.review_status == ReviewStatus.REJECTED
        assert advice.reviewed_by == principal.user_id
