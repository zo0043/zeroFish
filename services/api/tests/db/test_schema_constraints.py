from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError


def test_models_register_all_sprint_2_tables() -> None:
    from app.infrastructure.db.base import Base
    from app.infrastructure.db import models as _models  # noqa: F401

    expected = {
        "evidence.evidence_items",
        "evidence.evidence_claims",
        "evidence.evidence_claim_relations",
        "analysis.baseline_context_snapshots",
        "analysis.group_templates",
        "analysis.group_state_snapshots",
        "analysis.group_reactions",
        "analysis.pricing_state_assessments",
        "analysis.market_impacts",
        "advice.advice_cards",
        "audit.audit_logs",
        "audit.outbox_events",
        "read_models.event_dashboard_projection",
        "read_models.event_workbench_projection",
    }
    assert expected.issubset(set(Base.metadata.tables))


def test_outbox_contracts_cover_p0_event_types() -> None:
    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.outbox_contracts import OUTBOX_EVENT_PAYLOAD_TYPES

    assert set(OUTBOX_EVENT_PAYLOAD_TYPES) == {event_type for event_type in OutboxEventType}


@pytest.mark.asyncio
async def test_group_reaction_unique_dimension_is_enforced(db_session, core_graph_factory) -> None:
    from app.domain.enums import Horizon
    from app.infrastructure.db.models import GroupReaction, GroupStateSnapshot, GroupTemplate

    event, version, branch = await core_graph_factory(db_session)
    template = GroupTemplate(
        group_code="policy_regulators",
        name="Policy / regulators",
        objective="Stabilize expectations",
        risk_preference="low",
        information_access="direct",
        reaction_lag=Horizon.T1D,
        constraints=["institutional process"],
        error_patterns=["policy signaling lag"],
        amplifier_role="anchor",
    )
    db_session.add(template)
    await db_session.flush()

    snapshot = GroupStateSnapshot(
        event_id=event.id,
        event_version_id=version.id,
        branch_id=branch.id,
        group_template_id=template.id,
        group_code=template.group_code,
        group_state="watchful",
        crowding_score=0.25,
        forced_action_probability=0.1,
        constraints=["approval flow"],
        reaction_window=Horizon.T1D,
        rationale="Initial posture",
    )
    db_session.add(snapshot)
    await db_session.flush()

    payload = dict(
        event_id=event.id,
        event_version_id=version.id,
        branch_id=branch.id,
        group_template_id=template.id,
        group_code=template.group_code,
        group_state_snapshot_id=snapshot.id,
        group_state="watchful",
        stance="steady",
        reaction_window=Horizon.T1D,
        confidence=0.76,
        forced_action_probability=0.12,
        trigger_conditions=["unexpected rate cut"],
        constraints=["approval flow"],
        expected_actions=["guide expectations"],
        impact_summary="Rates volatility capped",
        evidence_summary="Official guidance remains cautious",
    )
    db_session.add(GroupReaction(**payload))
    await db_session.commit()

    db_session.add(GroupReaction(**payload))
    with pytest.raises(IntegrityError):
        await db_session.commit()


@pytest.mark.asyncio
async def test_group_template_group_code_is_unique(db_session) -> None:
    from app.domain.enums import Horizon
    from app.infrastructure.db.models import GroupTemplate

    db_session.add(
        GroupTemplate(
            group_code="policy_regulators",
            name="Policy / regulators",
            objective="Stabilize expectations",
            risk_preference="low",
            information_access="direct",
            reaction_lag=Horizon.T1D,
            constraints=["institutional process"],
            error_patterns=["policy signaling lag"],
            amplifier_role="anchor",
        )
    )
    await db_session.commit()

    db_session.add(
        GroupTemplate(
            group_code="policy_regulators",
            name="Duplicate",
            objective="Conflicting template",
            risk_preference="low",
            information_access="direct",
            reaction_lag=Horizon.T3D,
            constraints=["institutional process"],
            error_patterns=["policy signaling lag"],
            amplifier_role="anchor",
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.commit()


@pytest.mark.asyncio
async def test_dashboard_projection_event_id_is_unique(db_session, core_graph_factory) -> None:
    from app.domain.enums import EventStatus, UncertaintyLevel
    from app.infrastructure.db.models import EventDashboardProjection

    event, version, branch = await core_graph_factory(db_session)

    first = EventDashboardProjection(
        workspace_id=event.workspace_id,
        event_id=event.id,
        event_title=event.title,
        event_status=EventStatus.ACTIVE,
        latest_version_id=version.id,
        latest_version_no=version.version_no,
        primary_branch_id=branch.id,
        primary_branch_name=branch.name,
        primary_branch_probability=branch.current_probability,
        uncertainty_level=UncertaintyLevel.HIGH,
        baseline_summary={"macro_regime": "unknown"},
        top_evidence_summary=[],
        latest_change_summary="Initialized",
    )
    db_session.add(first)
    await db_session.commit()

    duplicate = EventDashboardProjection(
        workspace_id=event.workspace_id,
        event_id=event.id,
        event_title="Duplicate",
        event_status=EventStatus.ACTIVE,
        baseline_summary={},
        top_evidence_summary=[],
    )
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        await db_session.commit()


@pytest.mark.asyncio
async def test_outbox_repository_enqueues_and_lists_pending_messages(db_session) -> None:
    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.outbox_contracts import EventCreatedPayload
    from app.infrastructure.db.repositories.outbox import OutboxRepository

    repository = OutboxRepository(db_session)
    message = await repository.enqueue(
        workspace_id=uuid4(),
        event_type=OutboxEventType.EVENT_CREATED,
        aggregate_type="event",
        aggregate_id="evt_123",
        payload=EventCreatedPayload(
            event_id=uuid4(),
            event_slug="policy-shock",
            triggered_by="tester",
        ),
    )
    await db_session.commit()

    pending = await repository.list_pending(limit=10)

    assert len(pending) == 1
    assert pending[0].id == message.id
    assert pending[0].aggregate_id == "evt_123"
