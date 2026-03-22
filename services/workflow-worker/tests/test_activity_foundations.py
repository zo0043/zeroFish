from __future__ import annotations

from uuid import UUID

import pytest
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


def test_activity_contracts_validate_required_fields() -> None:
    from pydantic import ValidationError

    from app.activities.contracts import (
        BaselineSnapshotInput,
        BaselineSnapshotResult,
        BranchPersistInput,
        BranchPersistResult,
        EvidenceSignalInput,
        EvidenceSignalResult,
        EventStateChangeInput,
        EventStateChangeResult,
        OutboxMessageResult,
        OperationStatusUpdateInput,
        ProjectionRefreshResult,
        VersionPersistResult,
    )

    update = OperationStatusUpdateInput(
        operation_id="op-1",
        status="running",
        stage="baseline_snapshot",
        progress=25,
        triggered_by="worker",
    )
    refresh = ProjectionRefreshResult(
        event_id="evt-1",
        event_version_id="ver-1",
        dashboard_refreshed=True,
        workbench_refreshed=True,
    )
    baseline = BaselineSnapshotInput(
        event_id="evt-1",
        event_version_id="ver-1",
        macro_regime="unknown",
        pricing_state_hint="unknown",
    )
    branch = BranchPersistInput(
        event_id="evt-1",
        branch_kind="base",
        name="Base scenario",
    )
    evidence = EvidenceSignalInput(
        event_id="evt-1",
        evidence_ids=["ev-1", "ev-2"],
        triggered_by="worker",
    )
    state_change = EventStateChangeInput(
        event_id="evt-1",
        to_status="frozen",
        reason_code="manual_freeze",
        reason_text="risk controls",
        triggered_by="worker",
        actor_type="workflow",
        actor_id="worker",
    )
    baseline_result = BaselineSnapshotResult(
        event_id="evt-1",
        event_version_id="ver-1",
        macro_regime="unknown",
        pricing_state_hint="unknown",
    )
    branch_result = BranchPersistResult(
        event_id="evt-1",
        branch_id="br-1",
        branch_kind="base",
    )
    evidence_result = EvidenceSignalResult(
        event_id="evt-1",
        evidence_count=2,
        triggered_by="worker",
    )
    state_change_result = EventStateChangeResult(
        event_id="evt-1",
        from_status="active",
        to_status="frozen",
        changed=True,
    )
    version_result = VersionPersistResult(
        event_id="evt-1",
        event_version_id="ver-1",
        version_no=2,
    )
    outbox_result = OutboxMessageResult(
        outbox_event_id="outbox-1",
        event_type="operation.completed",
        aggregate_id="op-1",
    )

    assert update.progress == 25
    assert refresh.dashboard_refreshed is True
    assert baseline.event_version_id == "ver-1"
    assert branch.name == "Base scenario"
    assert evidence.evidence_ids == ["ev-1", "ev-2"]
    assert state_change.reason_code == "manual_freeze"
    assert baseline_result.macro_regime == "unknown"
    assert branch_result.branch_kind == "base"
    assert evidence_result.evidence_count == 2
    assert state_change_result.changed is True
    assert version_result.version_no == 2
    assert outbox_result.event_type == "operation.completed"

    with pytest.raises(ValidationError):
        OperationStatusUpdateInput.model_validate(
            {
                "status": "running",
                "stage": "baseline_snapshot",
                "progress": 25,
                "triggered_by": "worker",
            }
        )


@pytest.mark.asyncio
async def test_activity_helpers_return_structured_results() -> None:
    from app.activities.baseline import persist_baseline_snapshot
    from app.activities.evidence import handle_evidence_signal
    from app.activities.event_states import persist_event_state_change
    from app.activities.operations import mark_operation_running, mark_operation_succeeded
    from app.activities.projections import refresh_dashboard_projection, refresh_workbench_projection

    running = await mark_operation_running(
        operation_id="op-1",
        stage="baseline_snapshot",
        progress=5,
        triggered_by="worker",
    )
    succeeded = await mark_operation_succeeded(
        operation_id="op-1",
        stage="completed",
        progress=100,
        triggered_by="worker",
    )
    baseline = await persist_baseline_snapshot(
        event_id="evt-1",
        event_version_id="ver-1",
        macro_regime="unknown",
        pricing_state_hint="unknown",
    )
    dashboard = await refresh_dashboard_projection(event_id="evt-1", event_version_id="ver-1")
    workbench = await refresh_workbench_projection(event_id="evt-1", event_version_id="ver-1")
    evidence = await handle_evidence_signal(
        event_id="evt-1",
        evidence_ids=["ev-1", "ev-2"],
        triggered_by="worker",
    )
    state_change = await persist_event_state_change(
        event_id="evt-1",
        to_status="frozen",
        reason_code="manual_freeze",
        triggered_by="worker",
    )

    assert running.status == "running"
    assert succeeded.status == "succeeded"
    assert baseline.event_version_id == "ver-1"
    assert dashboard.dashboard_refreshed is True
    assert workbench.workbench_refreshed is True
    assert evidence.evidence_count == 2
    assert state_change.to_status == "frozen"
    assert state_change.changed is True


@pytest.mark.asyncio
async def test_operation_activities_persist_status_updates_to_database() -> None:
    from app.activities.operations import (
        mark_operation_cancelled,
        mark_operation_failed,
        mark_operation_running,
        mark_operation_succeeded,
    )
    from app.infrastructure.db.models import OperationRecord
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(OperationRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            operation = OperationRecord(
                id=UUID("00000000-0000-0000-0000-000000000111"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                kind="event_replay",
                target_type="event",
                target_id="evt-1",
                workflow_id="event-replay:evt-1:op-1",
                status="accepted",
                stage="queued",
                progress=0,
                requested_by="worker",
                idempotency_key=None,
            )
            session.add(operation)
            await session.commit()

        await mark_operation_running(
            operation_id="00000000-0000-0000-0000-000000000111",
            stage="baseline_snapshot",
            progress=15,
            triggered_by="worker",
        )
        await mark_operation_failed(
            operation_id="00000000-0000-0000-0000-000000000111",
            stage="projection_refresh",
            progress=80,
            triggered_by="worker",
            error_code="projection_failed",
            error_message="dashboard projection unavailable",
        )
        await mark_operation_succeeded(
            operation_id="00000000-0000-0000-0000-000000000111",
            stage="completed",
            progress=100,
            triggered_by="worker",
        )
        await mark_operation_cancelled(
            operation_id="00000000-0000-0000-0000-000000000111",
            stage="cancelled",
            progress=100,
            triggered_by="worker",
        )

        async with session_factory() as session:
            operation = (
                await session.execute(
                    select(OperationRecord).where(
                        OperationRecord.id == UUID("00000000-0000-0000-0000-000000000111")
                    )
                )
            ).scalar_one()
            assert operation.status == "cancelled"
            assert operation.stage == "cancelled"
            assert operation.progress == 100
            assert operation.error_code == "projection_failed"
            assert operation.error_message == "dashboard projection unavailable"
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_operation_activities_do_not_overwrite_cancelled_status() -> None:
    from app.activities.operations import mark_operation_cancelled, mark_operation_running, mark_operation_succeeded
    from app.infrastructure.db.models import OperationRecord
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(OperationRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            operation = OperationRecord(
                id=UUID("00000000-0000-0000-0000-000000000121"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                kind="event_replay",
                target_type="event",
                target_id="evt-1",
                workflow_id="event-replay:evt-1:op-1",
                status="accepted",
                stage="queued",
                progress=0,
                requested_by="worker",
                idempotency_key=None,
            )
            session.add(operation)
            await session.commit()

        await mark_operation_cancelled(
            operation_id="00000000-0000-0000-0000-000000000121",
            stage="cancelled",
            progress=100,
            triggered_by="worker",
        )
        await mark_operation_running(
            operation_id="00000000-0000-0000-0000-000000000121",
            stage="replay_started",
            progress=10,
            triggered_by="worker",
        )
        await mark_operation_succeeded(
            operation_id="00000000-0000-0000-0000-000000000121",
            stage="completed",
            progress=100,
            triggered_by="worker",
        )

        async with session_factory() as session:
            operation = await session.get(OperationRecord, UUID("00000000-0000-0000-0000-000000000121"))
            assert operation is not None
            assert operation.status == "cancelled"
            assert operation.stage == "cancelled"
            assert operation.progress == 100
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_event_state_activity_persists_transitions_and_noops() -> None:
    from app.activities.event_states import persist_event_state_change
    from app.infrastructure.db.models import AuditLogRecord, EventRecord, EventStateTransitionRecord
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(EventRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            event_row = EventRecord(
                id=UUID("00000000-0000-0000-0000-000000000111"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                title="Funding strain",
                status="active",
                uncertainty_level="high",
                latest_version_id=None,
                current_primary_branch_id=None,
            )
            session.add(event_row)
            await session.commit()

        frozen = await persist_event_state_change(
            event_id="00000000-0000-0000-0000-000000000111",
            to_status="frozen",
            reason_code="manual_freeze",
            reason_text="risk controls",
            triggered_by="worker",
        )
        noop = await persist_event_state_change(
            event_id="00000000-0000-0000-0000-000000000111",
            to_status="frozen",
            reason_code="manual_freeze",
            reason_text="duplicate freeze",
            triggered_by="worker",
        )

        async with session_factory() as session:
            event_row = (
                await session.execute(
                    select(EventRecord).where(EventRecord.id == UUID("00000000-0000-0000-0000-000000000111"))
                )
            ).scalar_one()
            transitions = list(
                (
                    await session.execute(
                        select(EventStateTransitionRecord).where(
                            EventStateTransitionRecord.event_id == UUID("00000000-0000-0000-0000-000000000111")
                        )
                    )
                ).scalars()
            )
            audit_rows = list(
                (
                    await session.execute(
                        select(AuditLogRecord).where(
                            AuditLogRecord.target_type == "event",
                            AuditLogRecord.target_id == "00000000-0000-0000-0000-000000000111",
                        )
                    )
                ).scalars()
            )
            assert event_row.status == "frozen"
            assert len(transitions) == 1
            assert transitions[0].from_status == "active"
            assert transitions[0].to_status == "frozen"
            assert transitions[0].reason_code == "manual_freeze"
            assert len(audit_rows) == 1
            assert audit_rows[0].action == "event.frozen"
            assert audit_rows[0].actor_type == "user"
            assert audit_rows[0].actor_id == "worker"
            assert audit_rows[0].details["from_status"] == "active"
            assert audit_rows[0].details["to_status"] == "frozen"
            assert audit_rows[0].details["reason_code"] == "manual_freeze"

        assert frozen.changed is True
        assert frozen.from_status == "active"
        assert frozen.to_status == "frozen"
        assert noop.changed is False
        assert noop.from_status == "frozen"
        assert noop.to_status == "frozen"
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_projection_activities_upsert_dashboard_and_workbench_rows() -> None:
    from app.activities.projections import refresh_dashboard_projection, refresh_workbench_projection
    from app.infrastructure.db.models import (
        AdviceCardRecord,
        BaselineContextSnapshotRecord,
        EvidenceClaimRecord,
        EvidenceItemRecord,
        EventDashboardProjectionRecord,
        EventRecord,
        EventVersionRecord,
        EventWorkbenchProjectionRecord,
        GroupReactionRecord,
        MarketImpactRecord,
        OperationRecord,
        PricingStateAssessmentRecord,
        ScenarioBranchRecord,
    )
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(OperationRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            event_record = EventRecord(
                id=UUID("00000000-0000-0000-0000-000000000111"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                title="Projection bridge",
                status="active",
                uncertainty_level="high",
                latest_version_id=UUID("00000000-0000-0000-0000-000000000333"),
                current_primary_branch_id=UUID("00000000-0000-0000-0000-000000000444"),
            )
            version_record = EventVersionRecord(
                id=UUID("00000000-0000-0000-0000-000000000333"),
                event_id=event_record.id,
                version_no=3,
                change_summary="Projection updated from worker activity",
            )
            branch_record = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000444"),
                event_id=event_record.id,
                parent_branch_id=None,
                branch_kind="base",
                name="Base case",
                description="Primary branch",
                branch_depth=0,
                is_primary=True,
                is_active=True,
                trigger_conditions={},
                invalidation_conditions={},
                time_window={},
                current_probability=0.72,
                current_confidence=0.61,
            )
            baseline_record = BaselineContextSnapshotRecord(
                id=UUID("00000000-0000-0000-0000-000000000555"),
                event_id=event_record.id,
                event_version_id=version_record.id,
                macro_regime="policy_tightening",
                expectation_gap=0.41,
                crowding_score=0.52,
                liquidity_score=0.37,
                valuation_score=0.22,
                pricing_state_hint="partially_priced",
                notes="Liquidity remains fragile",
            )
            evidence_item = EvidenceItemRecord(
                id=UUID("00000000-0000-0000-0000-000000000560"),
                workspace_id=event_record.workspace_id,
                source_type="news",
                source_name="wire",
                title="Funding desks brace for tighter liquidity",
                content_hash="hash-560",
                credibility_score=0.88,
            )
            evidence_claim = EvidenceClaimRecord(
                id=UUID("00000000-0000-0000-0000-000000000561"),
                evidence_id=evidence_item.id,
                event_id=event_record.id,
                claim_type="supporting",
                subject_type="event",
                subject_key="funding-strain",
                claim_text="Liquidity conditions are tightening.",
                confidence=0.88,
                extracted_by="system",
            )
            group_reaction = GroupReactionRecord(
                id=UUID("00000000-0000-0000-0000-000000000556"),
                event_id=event_record.id,
                event_version_id=version_record.id,
                branch_id=branch_record.id,
                group_code="macro_fast_money",
                group_state="aggressive",
                stance="buy dips",
                reaction_window="T1D",
                confidence=0.81,
                expected_actions=["add duration shorts"],
                impact_summary="Fast repricing in front-end rates",
                evidence_summary="Concentrated macro flow",
            )
            pricing_assessment = PricingStateAssessmentRecord(
                id=UUID("00000000-0000-0000-0000-000000000557"),
                event_id=event_record.id,
                event_version_id=version_record.id,
                branch_id=branch_record.id,
                state="partially_priced",
                squeeze_risk_score=0.71,
                liquidity_fragility_score=0.66,
            )
            market_impact = MarketImpactRecord(
                id=UUID("00000000-0000-0000-0000-000000000558"),
                event_id=event_record.id,
                event_version_id=version_record.id,
                branch_id=branch_record.id,
                asset_class="rates",
                asset_key="US2Y",
                horizon="T1D",
                price_direction="down",
                heat_score=0.82,
            )
            advice_card = AdviceCardRecord(
                id=UUID("00000000-0000-0000-0000-000000000559"),
                event_id=event_record.id,
                event_version_id=version_record.id,
                branch_id=branch_record.id,
                output_mode="research",
                advice_type="defense",
                title="Stay defensive in front-end duration",
                thesis="Seeded projection thesis",
                time_window="T1D",
                trigger_conditions={},
                exit_conditions={},
                invalidation_conditions={},
                major_risks=[],
                confidence=0.79,
                review_status="draft",
            )
            session.add_all(
                [
                    event_record,
                    version_record,
                    branch_record,
                    baseline_record,
                    evidence_item,
                    evidence_claim,
                    group_reaction,
                    pricing_assessment,
                    market_impact,
                    advice_card,
                ]
            )
            await session.commit()

        dashboard_result = await refresh_dashboard_projection(
            event_id="00000000-0000-0000-0000-000000000111",
            event_version_id="00000000-0000-0000-0000-000000000333",
        )
        workbench_result = await refresh_workbench_projection(
            event_id="00000000-0000-0000-0000-000000000111",
            event_version_id="00000000-0000-0000-0000-000000000333",
        )

        assert dashboard_result.dashboard_refreshed is True
        assert workbench_result.workbench_refreshed is True

        async with session_factory() as session:
            dashboard = (
                await session.execute(
                    select(EventDashboardProjectionRecord).where(
                        EventDashboardProjectionRecord.event_id == UUID("00000000-0000-0000-0000-000000000111")
                    )
                )
            ).scalar_one()
            workbench = (
                await session.execute(
                    select(EventWorkbenchProjectionRecord).where(
                        EventWorkbenchProjectionRecord.event_id == UUID("00000000-0000-0000-0000-000000000111"),
                        EventWorkbenchProjectionRecord.event_version_id
                        == UUID("00000000-0000-0000-0000-000000000333"),
                    )
                )
            ).scalar_one()

            assert dashboard.event_title == "Projection bridge"
            assert dashboard.latest_version_no == 3
            assert dashboard.primary_branch_name == "Base case"
            assert dashboard.baseline_summary["macro_regime"] == "policy_tightening"
            assert dashboard.baseline_summary["pricing_state_hint"] == "partially_priced"
            assert dashboard.baseline_summary["crowding_score"] == 0.52
            assert dashboard.top_evidence_summary == [
                {
                    "id": "00000000-0000-0000-0000-000000000560",
                    "source_type": "news",
                    "title": "Funding desks brace for tighter liquidity",
                    "credibility_score": 0.88,
                }
            ]

            assert workbench.branch_tree_summary["name"] == "Base case"
            assert workbench.pricing_state_summary["state"] == "partially_priced"
            assert workbench.pricing_state_summary["squeeze_risk_score"] == 0.71
            assert workbench.pricing_state_summary["liquidity_fragility_score"] == 0.66
            assert workbench.group_reaction_matrix_summary == [
                {
                    "group_code": "macro_fast_money",
                    "group_state": "aggressive",
                    "T1D": "buy dips",
                    "T3D": None,
                    "T2W": None,
                    "T1M": None,
                }
            ]
            assert workbench.heatmap_summary == [
                {
                    "asset_key": "US2Y",
                    "horizon": "T1D",
                    "heat_score": 0.82,
                    "price_direction": "down",
                }
            ]
            assert workbench.advice_summary == [
                {
                    "id": "00000000-0000-0000-0000-000000000559",
                    "type": "defense",
                    "title": "Stay defensive in front-end duration",
                    "confidence": 0.79,
                    "review_status": "draft",
                }
            ]
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_baseline_activity_persists_snapshot_to_database() -> None:
    from app.activities.baseline import persist_baseline_snapshot
    from app.infrastructure.db.models import BaselineContextSnapshotRecord, EventRecord, EventVersionRecord, OperationRecord
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(OperationRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            event_record = EventRecord(
                id=UUID("00000000-0000-0000-0000-000000000111"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                title="Baseline persistence bridge",
                status="active",
                uncertainty_level="high",
                latest_version_id=None,
                current_primary_branch_id=None,
            )
            version_record = EventVersionRecord(
                id=UUID("00000000-0000-0000-0000-000000000333"),
                event_id=event_record.id,
                version_no=1,
                source_type="system",
                based_on_version_id=None,
                summary="Base version",
                change_summary="Original baseline",
                created_by="seed",
            )
            session.add_all([event_record, version_record])
            await session.commit()

        result = await persist_baseline_snapshot(
            event_id="00000000-0000-0000-0000-000000000111",
            event_version_id="00000000-0000-0000-0000-000000000333",
            macro_regime="policy_tightening",
            expectation_gap=0.41,
            crowding_score=0.52,
            liquidity_score=0.37,
            valuation_score=0.22,
            pricing_state_hint="partially_priced",
            notes="Liquidity remains fragile",
        )

        async with session_factory() as session:
            snapshots = list((await session.execute(select(BaselineContextSnapshotRecord))).scalars())
            assert len(snapshots) == 1
            assert snapshots[0].macro_regime == "policy_tightening"
            assert snapshots[0].pricing_state_hint == "partially_priced"
            assert result.event_version_id == "00000000-0000-0000-0000-000000000333"
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_branch_activity_persists_primary_branch_and_updates_event() -> None:
    from app.activities.branches import create_primary_scenario_branch
    from app.infrastructure.db.models import EventRecord, OperationRecord, ScenarioBranchRecord
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(OperationRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            event_record = EventRecord(
                id=UUID("00000000-0000-0000-0000-000000000111"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                title="Branch persistence bridge",
                status="active",
                uncertainty_level="high",
                latest_version_id=None,
                current_primary_branch_id=None,
            )
            session.add(event_record)
            await session.commit()

        result = await create_primary_scenario_branch(
            event_id="00000000-0000-0000-0000-000000000111",
            branch_kind="base",
            name="Base scenario",
            description="Initial primary scenario",
        )

        async with session_factory() as session:
            branches = list((await session.execute(select(ScenarioBranchRecord))).scalars())
            event_record = await session.get(EventRecord, UUID("00000000-0000-0000-0000-000000000111"))

            assert len(branches) == 1
            assert branches[0].branch_kind == "base"
            assert branches[0].name == "Base scenario"
            assert branches[0].is_primary is True
            assert event_record is not None
            assert str(event_record.current_primary_branch_id) == result.branch_id
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_experiment_branch_activity_persists_branch_updates_operation_and_writes_audit_log() -> None:
    from app.activities.experiments import create_experiment_branch
    from app.infrastructure.db.models import AuditLogRecord, EventRecord, OperationRecord, ScenarioBranchRecord
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(OperationRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            event_record = EventRecord(
                id=UUID("00000000-0000-0000-0000-000000000111"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                title="Experiment persistence bridge",
                status="active",
                uncertainty_level="high",
                latest_version_id=UUID("00000000-0000-0000-0000-000000000444"),
                current_primary_branch_id=UUID("00000000-0000-0000-0000-000000000333"),
            )
            parent_branch = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000333"),
                event_id=event_record.id,
                parent_branch_id=None,
                branch_kind="base",
                name="Base scenario",
                description="Primary branch",
                branch_depth=0,
                is_primary=True,
                is_active=True,
                trigger_conditions={},
                invalidation_conditions={},
                time_window={},
                current_probability=1.0,
                current_confidence=0.8,
            )
            operation = OperationRecord(
                id=UUID("00000000-0000-0000-0000-000000000555"),
                workspace_id=event_record.workspace_id,
                kind="experiment_run",
                target_type="experiment",
                target_id=str(event_record.id),
                workflow_id="experiment-run:evt:op",
                status="accepted",
                stage="queued",
                progress=0,
                requested_by="analyst-1",
                idempotency_key="experiment-run-1",
            )
            session.add_all([event_record, parent_branch, operation])
            await session.commit()

        result = await create_experiment_branch(
            operation_id="00000000-0000-0000-0000-000000000555",
            event_id="00000000-0000-0000-0000-000000000111",
            parent_branch_id="00000000-0000-0000-0000-000000000333",
            base_version_id="00000000-0000-0000-0000-000000000444",
            name="Dollar squeeze what-if",
            branch_probability=0.35,
            experiment_payload={"actor_overrides": [{"actor": "fed", "stance": "dovish"}]},
            triggered_by="analyst-1",
        )

        async with session_factory() as session:
            experiment_branch = await session.get(ScenarioBranchRecord, UUID(result.branch_id))
            operation = await session.get(OperationRecord, UUID("00000000-0000-0000-0000-000000000555"))
            audit_rows = list((await session.execute(select(AuditLogRecord))).scalars())

            assert experiment_branch is not None
            assert experiment_branch.event_id == UUID("00000000-0000-0000-0000-000000000111")
            assert experiment_branch.parent_branch_id == UUID("00000000-0000-0000-0000-000000000333")
            assert experiment_branch.branch_kind == "secondary_shock"
            assert experiment_branch.branch_depth == 1
            assert experiment_branch.current_probability == 0.35
            assert experiment_branch.trigger_conditions == {
                "experiment": {
                    "base_version_id": "00000000-0000-0000-0000-000000000444",
                    "actor_overrides": [{"actor": "fed", "stance": "dovish"}],
                }
            }
            assert operation is not None
            assert operation.target_id == result.branch_id
            assert len(audit_rows) == 1
            assert audit_rows[0].action == "experiment.created"
            assert audit_rows[0].actor_type == "user"
            assert audit_rows[0].actor_id == "analyst-1"
            assert audit_rows[0].target_type == "event"
            assert audit_rows[0].target_id == "00000000-0000-0000-0000-000000000111"
            assert audit_rows[0].details["branch_id"] == result.branch_id
            assert audit_rows[0].details["operation_id"] == "00000000-0000-0000-0000-000000000555"
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_version_and_outbox_activities_persist_rows_to_database() -> None:
    from app.activities.outbox import (
        emit_branch_updated,
        emit_event_version_created,
        emit_operation_completed,
        emit_operation_progress,
    )
    from app.activities.versions import create_initial_event_version, create_replay_event_version
    from app.infrastructure.db.models import (
        AuditLogRecord,
        EventRecord,
        EventVersionRecord,
        OutboxEventRecord,
        OperationRecord,
        ScenarioBranchRecord,
    )
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(OperationRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            event_record = EventRecord(
                id=UUID("00000000-0000-0000-0000-000000000111"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                title="Replay persistence bridge",
                status="active",
                uncertainty_level="high",
                latest_version_id=UUID("00000000-0000-0000-0000-000000000333"),
                current_primary_branch_id=None,
            )
            base_version = EventVersionRecord(
                id=UUID("00000000-0000-0000-0000-000000000333"),
                event_id=event_record.id,
                version_no=1,
                source_type="system",
                based_on_version_id=None,
                summary="Base version",
                change_summary="Original baseline",
                created_by="seed",
            )
            operation = OperationRecord(
                id=UUID("00000000-0000-0000-0000-000000000444"),
                workspace_id=event_record.workspace_id,
                kind="event_replay",
                target_type="event",
                target_id=str(event_record.id),
                workflow_id="event-replay:evt:op",
                status="accepted",
                stage="queued",
                progress=0,
                requested_by="worker",
                idempotency_key=None,
            )
            branch_record = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000555"),
                event_id=event_record.id,
                parent_branch_id=None,
                branch_kind="base",
                name="Base scenario",
                description="Initial primary scenario",
                branch_depth=0,
                is_primary=True,
                is_active=True,
                trigger_conditions={},
                invalidation_conditions={},
                time_window={},
                current_probability=1.0,
                current_confidence=0.5,
            )
            session.add_all([event_record, base_version, operation, branch_record])
            await session.commit()

        initial_event_record = EventRecord(
            id=UUID("00000000-0000-0000-0000-000000000777"),
            workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
            title="Initial version persistence bridge",
            status="active",
            uncertainty_level="high",
            latest_version_id=None,
            current_primary_branch_id=None,
        )
        async with session_factory() as session:
            session.add(initial_event_record)
            await session.commit()

        initial_version_result = await create_initial_event_version(
            event_id="00000000-0000-0000-0000-000000000777",
            summary="Initial intake version",
            change_summary="Event created and initial version generated",
            triggered_by="worker",
        )
        version_result = await create_replay_event_version(
            event_id="00000000-0000-0000-0000-000000000111",
            based_on_version_id="00000000-0000-0000-0000-000000000333",
            summary="Replay version",
            change_summary="Replay requested due to new evidence",
            triggered_by="worker",
        )
        outbox_version = await emit_event_version_created(
            workspace_id="00000000-0000-0000-0000-000000000222",
            event_id="00000000-0000-0000-0000-000000000111",
            event_version_id=version_result.event_version_id,
            version_no=version_result.version_no,
            triggered_by="worker",
        )
        outbox_branch = await emit_branch_updated(
            workspace_id="00000000-0000-0000-0000-000000000222",
            event_id="00000000-0000-0000-0000-000000000111",
            branch_id="00000000-0000-0000-0000-000000000555",
            branch_kind="base",
            triggered_by="worker",
        )
        outbox_progress = await emit_operation_progress(
            workspace_id="00000000-0000-0000-0000-000000000222",
            event_id="00000000-0000-0000-0000-000000000111",
            operation_id="00000000-0000-0000-0000-000000000444",
            status="running",
            stage="replay_started",
            progress=40,
            triggered_by="worker",
        )
        outbox_completed = await emit_operation_completed(
            workspace_id="00000000-0000-0000-0000-000000000222",
            event_id="00000000-0000-0000-0000-000000000111",
            operation_id="00000000-0000-0000-0000-000000000444",
            status="succeeded",
            triggered_by="worker",
        )

        async with session_factory() as session:
            created_versions = list(
                (
                    await session.execute(
                        select(EventVersionRecord)
                        .where(
                            EventVersionRecord.event_id.in_(
                                (
                                    UUID("00000000-0000-0000-0000-000000000111"),
                                    UUID("00000000-0000-0000-0000-000000000777"),
                                )
                            )
                        )
                        .order_by(EventVersionRecord.version_no.asc())
            )
                ).scalars()
            )
            audit_rows = list((await session.execute(select(AuditLogRecord))).scalars())
            outbox_rows = list((await session.execute(select(OutboxEventRecord))).scalars())
            replay_event = await session.get(EventRecord, UUID("00000000-0000-0000-0000-000000000111"))
            initial_event = await session.get(EventRecord, UUID("00000000-0000-0000-0000-000000000777"))

            assert len(created_versions) == 3
            assert initial_version_result.version_no == 1
            assert initial_event is not None
            assert str(initial_event.latest_version_id) == initial_version_result.event_version_id
            assert created_versions[-1].version_no == 2
            assert created_versions[-1].change_summary == "Replay requested due to new evidence"
            assert replay_event is not None
            assert str(replay_event.latest_version_id) == version_result.event_version_id
            assert len(audit_rows) == 1
            assert audit_rows[0].action == "event.replayed"
            assert audit_rows[0].actor_type == "user"
            assert audit_rows[0].actor_id == "worker"
            assert audit_rows[0].target_type == "event"
            assert audit_rows[0].target_id == "00000000-0000-0000-0000-000000000111"
            assert audit_rows[0].details["event_version_id"] == version_result.event_version_id
            assert audit_rows[0].details["based_on_version_id"] == "00000000-0000-0000-0000-000000000333"
            assert outbox_rows[0].event_type == "event.version.created"
            assert outbox_rows[1].event_type == "branch.updated"
            assert outbox_rows[1].payload["branch_kind"] == "base"
            assert outbox_rows[2].event_type == "operation.progress"
            assert outbox_rows[2].payload["event_id"] == "00000000-0000-0000-0000-000000000111"
            assert outbox_rows[2].payload["status"] == "running"
            assert outbox_rows[3].event_type == "operation.completed"
            assert outbox_rows[3].payload["event_id"] == "00000000-0000-0000-0000-000000000111"
            assert outbox_rows[3].payload["status"] == "succeeded"
            correlation_ids = [row.payload.get("correlation_id") for row in outbox_rows]
            assert all(isinstance(correlation_id, str) and correlation_id != "" for correlation_id in correlation_ids)
            assert len(set(correlation_ids)) == 1
            assert outbox_version.event_type == "event.version.created"
            assert outbox_branch.event_type == "branch.updated"
            assert outbox_progress.event_type == "operation.progress"
            assert outbox_completed.aggregate_id == "00000000-0000-0000-0000-000000000444"
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_materialize_experiment_compare_pack_persists_branch_scoped_outputs_idempotently() -> None:
    from app.activities.experiments import materialize_experiment_compare_pack
    from app.infrastructure.db.models import (
        AdviceCardRecord,
        EventRecord,
        EventVersionRecord,
        GroupReactionRecord,
        MarketImpactRecord,
        PricingStateAssessmentRecord,
        ScenarioBranchRecord,
    )
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(EventRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            event_record = EventRecord(
                id=UUID("00000000-0000-0000-0000-000000000111"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                title="Experiment compare pack",
                status="active",
                uncertainty_level="high",
                latest_version_id=UUID("00000000-0000-0000-0000-000000000444"),
                current_primary_branch_id=UUID("00000000-0000-0000-0000-000000000333"),
            )
            version = EventVersionRecord(
                id=UUID("00000000-0000-0000-0000-000000000444"),
                event_id=event_record.id,
                version_no=1,
                source_type="system",
                based_on_version_id=None,
                summary="Base version",
                change_summary="Initial version",
                created_by="seed",
            )
            baseline_branch = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000333"),
                event_id=event_record.id,
                parent_branch_id=None,
                branch_kind="base",
                name="Base scenario",
                description="Primary branch",
                branch_depth=0,
                is_primary=True,
                is_active=True,
                trigger_conditions={},
                invalidation_conditions={},
                time_window={},
                current_probability=1.0,
                current_confidence=0.8,
            )
            experiment_branch = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000666"),
                event_id=event_record.id,
                parent_branch_id=baseline_branch.id,
                branch_kind="secondary_shock",
                name="Dollar squeeze what-if",
                description="Experiment branch",
                branch_depth=1,
                is_primary=False,
                is_active=True,
                trigger_conditions={"experiment": {"base_version_id": str(version.id)}},
                invalidation_conditions={},
                time_window={},
                current_probability=0.35,
                current_confidence=0.5,
            )
            session.add_all([event_record, version, baseline_branch, experiment_branch])
            await session.commit()

        await materialize_experiment_compare_pack(
            event_id="00000000-0000-0000-0000-000000000111",
            branch_id="00000000-0000-0000-0000-000000000666",
            base_version_id="00000000-0000-0000-0000-000000000444",
            experiment_payload={"name": "Dollar squeeze what-if"},
            triggered_by="analyst-1",
        )
        await materialize_experiment_compare_pack(
            event_id="00000000-0000-0000-0000-000000000111",
            branch_id="00000000-0000-0000-0000-000000000666",
            base_version_id="00000000-0000-0000-0000-000000000444",
            experiment_payload={"name": "Dollar squeeze what-if"},
            triggered_by="analyst-1",
        )

        async with session_factory() as session:
            reactions = list((await session.execute(select(GroupReactionRecord))).scalars())
            pricing_rows = list((await session.execute(select(PricingStateAssessmentRecord))).scalars())
            market_impacts = list((await session.execute(select(MarketImpactRecord))).scalars())
            advice_cards = list((await session.execute(select(AdviceCardRecord))).scalars())

            assert len(reactions) == 1
            assert reactions[0].branch_id == UUID("00000000-0000-0000-0000-000000000666")
            assert reactions[0].stance == "forced covering"

            assert len(pricing_rows) == 1
            assert pricing_rows[0].branch_id == UUID("00000000-0000-0000-0000-000000000666")
            assert pricing_rows[0].state == "unpriced"

            assert len(market_impacts) == 1
            assert market_impacts[0].branch_id == UUID("00000000-0000-0000-0000-000000000666")
            assert market_impacts[0].asset_key == "US2Y"

            assert len(advice_cards) == 1
            assert advice_cards[0].branch_id == UUID("00000000-0000-0000-0000-000000000666")
            assert advice_cards[0].output_mode == "research"
            assert advice_cards[0].title == "Review experiment branch: Dollar squeeze what-if"
            assert advice_cards[0].review_status == "draft"
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_materialize_experiment_compare_pack_applies_group_state_and_actor_overrides() -> None:
    from app.activities.experiments import materialize_experiment_compare_pack
    from app.infrastructure.db.models import EventRecord, EventVersionRecord, GroupReactionRecord, ScenarioBranchRecord
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(EventRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            event_record = EventRecord(
                id=UUID("00000000-0000-0000-0000-000000000811"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                title="Override compare pack",
                status="active",
                uncertainty_level="high",
                latest_version_id=UUID("00000000-0000-0000-0000-000000000844"),
                current_primary_branch_id=UUID("00000000-0000-0000-0000-000000000833"),
            )
            version = EventVersionRecord(
                id=UUID("00000000-0000-0000-0000-000000000844"),
                event_id=event_record.id,
                version_no=1,
                source_type="system",
                based_on_version_id=None,
                summary="Base version",
                change_summary="Initial version",
                created_by="seed",
            )
            baseline_branch = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000833"),
                event_id=event_record.id,
                parent_branch_id=None,
                branch_kind="base",
                name="Base scenario",
                description="Primary branch",
                branch_depth=0,
                is_primary=True,
                is_active=True,
                trigger_conditions={},
                invalidation_conditions={},
                time_window={},
                current_probability=1.0,
                current_confidence=0.8,
            )
            experiment_branch = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000866"),
                event_id=event_record.id,
                parent_branch_id=baseline_branch.id,
                branch_kind="secondary_shock",
                name="Fed override what-if",
                description="Experiment branch",
                branch_depth=1,
                is_primary=False,
                is_active=True,
                trigger_conditions={"experiment": {"base_version_id": str(version.id)}},
                invalidation_conditions={},
                time_window={},
                current_probability=0.55,
                current_confidence=0.5,
            )
            session.add_all([event_record, version, baseline_branch, experiment_branch])
            await session.commit()

        await materialize_experiment_compare_pack(
            event_id=str(event_record.id),
            branch_id=str(experiment_branch.id),
            base_version_id=str(version.id),
            experiment_payload={
                "name": "Fed override what-if",
                "actor_overrides": [{"actor": "fed", "stance": "hawkish"}],
                "group_state_overrides": [
                    {
                        "group_code": "macro_fast_money",
                        "group_state": "defensive",
                        "stance": "raise cash",
                    }
                ],
            },
            triggered_by="analyst-1",
        )

        async with session_factory() as session:
            reactions = list((await session.execute(select(GroupReactionRecord))).scalars())
            assert len(reactions) == 1
            assert reactions[0].group_state == "defensive"
            assert reactions[0].stance == "raise cash"
            assert "fed hawkish" in (reactions[0].evidence_summary or "")
    finally:
        reset_session_factory()
        await engine.dispose()


@pytest.mark.asyncio
async def test_materialize_experiment_compare_pack_uses_probability_to_scale_pricing_and_heat() -> None:
    from app.activities.experiments import materialize_experiment_compare_pack
    from app.infrastructure.db.models import EventRecord, EventVersionRecord, MarketImpactRecord, PricingStateAssessmentRecord, ScenarioBranchRecord
    from app.infrastructure.db.session import configure_session_factory, reset_session_factory

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )
    async with engine.begin() as connection:
        await connection.run_sync(EventRecord.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    configure_session_factory(session_factory)

    try:
        async with session_factory() as session:
            event_record = EventRecord(
                id=UUID("00000000-0000-0000-0000-000000000911"),
                workspace_id=UUID("00000000-0000-0000-0000-000000000222"),
                title="Probability compare pack",
                status="active",
                uncertainty_level="high",
                latest_version_id=UUID("00000000-0000-0000-0000-000000000944"),
                current_primary_branch_id=UUID("00000000-0000-0000-0000-000000000933"),
            )
            version = EventVersionRecord(
                id=UUID("00000000-0000-0000-0000-000000000944"),
                event_id=event_record.id,
                version_no=1,
                source_type="system",
                based_on_version_id=None,
                summary="Base version",
                change_summary="Initial version",
                created_by="seed",
            )
            baseline_branch = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000933"),
                event_id=event_record.id,
                parent_branch_id=None,
                branch_kind="base",
                name="Base scenario",
                description="Primary branch",
                branch_depth=0,
                is_primary=True,
                is_active=True,
                trigger_conditions={},
                invalidation_conditions={},
                time_window={},
                current_probability=1.0,
                current_confidence=0.8,
            )
            low_branch = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000966"),
                event_id=event_record.id,
                parent_branch_id=baseline_branch.id,
                branch_kind="secondary_shock",
                name="Low probability",
                description="Experiment branch",
                branch_depth=1,
                is_primary=False,
                is_active=True,
                trigger_conditions={"experiment": {"base_version_id": str(version.id)}},
                invalidation_conditions={},
                time_window={},
                current_probability=0.2,
                current_confidence=0.5,
            )
            high_branch = ScenarioBranchRecord(
                id=UUID("00000000-0000-0000-0000-000000000977"),
                event_id=event_record.id,
                parent_branch_id=baseline_branch.id,
                branch_kind="secondary_shock",
                name="High probability",
                description="Experiment branch",
                branch_depth=1,
                is_primary=False,
                is_active=True,
                trigger_conditions={"experiment": {"base_version_id": str(version.id)}},
                invalidation_conditions={},
                time_window={},
                current_probability=0.8,
                current_confidence=0.5,
            )
            session.add_all([event_record, version, baseline_branch, low_branch, high_branch])
            await session.commit()

        await materialize_experiment_compare_pack(
            event_id=str(event_record.id),
            branch_id=str(low_branch.id),
            base_version_id=str(version.id),
            experiment_payload={"name": "Low probability", "branch_probability_overrides": [{"branch_id": str(low_branch.id), "probability": 0.2}]},
            triggered_by="analyst-1",
        )
        await materialize_experiment_compare_pack(
            event_id=str(event_record.id),
            branch_id=str(high_branch.id),
            base_version_id=str(version.id),
            experiment_payload={"name": "High probability", "branch_probability_overrides": [{"branch_id": str(high_branch.id), "probability": 0.8}]},
            triggered_by="analyst-1",
        )

        async with session_factory() as session:
            pricing_rows = {
                row.branch_id: row
                for row in list((await session.execute(select(PricingStateAssessmentRecord))).scalars())
            }
            impact_rows = {
                row.branch_id: row
                for row in list((await session.execute(select(MarketImpactRecord))).scalars())
            }

            assert pricing_rows[low_branch.id].squeeze_risk_score is not None
            assert pricing_rows[high_branch.id].squeeze_risk_score is not None
            assert pricing_rows[low_branch.id].squeeze_risk_score < pricing_rows[high_branch.id].squeeze_risk_score
            assert impact_rows[low_branch.id].heat_score is not None
            assert impact_rows[high_branch.id].heat_score is not None
            assert impact_rows[low_branch.id].heat_score < impact_rows[high_branch.id].heat_score
    finally:
        reset_session_factory()
        await engine.dispose()
