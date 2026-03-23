from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import os
import sys
from pathlib import Path
from typing import NamedTuple
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class DemoSeedResult(NamedTuple):
    event_id: UUID
    created: bool


def _env_uuid(name: str, default: str) -> UUID:
    return UUID(os.getenv(name, default))


async def seed_demo_event() -> DemoSeedResult:
    from app.contracts import AdviceType, OutputMode, ReviewStatus
    from app.domain.enums import (
        AssetClass,
        BranchKind,
        EventKind,
        EventStatus,
        Horizon,
        MacroRegime,
        PricingStateHint,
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
    from app.infrastructure.db.session import SessionLocal
    from app.read_models import refresh_dashboard_projection, refresh_workbench_projection
    from sqlalchemy import select

    workspace_id = _env_uuid("DEMO_WORKSPACE_ID", "00000000-0000-0000-0000-000000000001")
    reviewer_email = os.getenv("DEMO_REVIEWER_EMAIL", "reviewer@example.com")
    slug = "p0-demo-event"
    title = "P0 Demo Event"

    async with SessionLocal() as session:
        existing = await session.scalar(select(Event).where(Event.workspace_id == workspace_id, Event.slug == slug))
        if existing is not None:
            return DemoSeedResult(event_id=existing.id, created=False)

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

        event_row = Event(
            workspace_id=workspace_id,
            title=title,
            slug=slug,
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.MEDIUM,
            uncertainty_level=UncertaintyLevel.HIGH,
            started_at=datetime.now(timezone.utc),
            created_by=reviewer_email,
        )
        session.add(event_row)
        await session.flush()

        version = EventVersion(
            event_id=event_row.id,
            version_no=1,
            source_type="system",
            summary="Seeded demo version",
            change_summary="Bootstrap demo event",
            created_by=reviewer_email,
        )
        base_branch = ScenarioBranch(
            event_id=event_row.id,
            branch_kind=BranchKind.BASE,
            name="Base case",
            description="Seeded demo branch",
            branch_depth=0,
            is_primary=True,
            is_active=True,
            trigger_conditions={},
            invalidation_conditions={},
            time_window={},
            current_probability=1.0,
            current_confidence=0.65,
        )
        session.add_all([version, base_branch])
        await session.flush()

        event_row.latest_version_id = version.id
        event_row.current_primary_branch_id = base_branch.id

        baseline = BaselineContextSnapshot(
            event_id=event_row.id,
            event_version_id=version.id,
            macro_regime=MacroRegime.UNKNOWN,
            expectation_gap=0.3,
            crowding_score=0.45,
            liquidity_score=0.52,
            valuation_score=0.4,
            pricing_state_hint=PricingStateHint.PARTIALLY_PRICED,
            notes="Bootstrap demo baseline",
        )
        session.add(baseline)
        await session.flush()

        snapshot = GroupStateSnapshot(
            event_id=event_row.id,
            event_version_id=version.id,
            branch_id=base_branch.id,
            group_template_id=template.id,
            group_code=template.group_code,
            group_state="aggressive",
            crowding_score=0.61,
            forced_action_probability=0.35,
            constraints=["tight stop loss"],
            reaction_window=Horizon.T1D,
            rationale="Seeded demo reaction state",
        )
        session.add(snapshot)
        await session.flush()

        session.add_all(
            [
                GroupReaction(
                    event_id=event_row.id,
                    event_version_id=version.id,
                    branch_id=base_branch.id,
                    group_template_id=template.id,
                    group_code=template.group_code,
                    group_state_snapshot_id=snapshot.id,
                    group_state="aggressive",
                    stance="buy dips",
                    reaction_window=Horizon.T1D,
                    confidence=0.81,
                    expected_actions=["add duration shorts"],
                    impact_summary="Seeded front-end repricing",
                    evidence_summary="Bootstrap scenario",
                ),
                PricingStateAssessment(
                    event_id=event_row.id,
                    event_version_id=version.id,
                    branch_id=base_branch.id,
                    state=PricingStateHint.PARTIALLY_PRICED,
                    squeeze_risk_score=0.71,
                    liquidity_fragility_score=0.66,
                    volatility_shock_score=0.77,
                    stop_out_risk_score=0.44,
                    rationale="Bootstrap seeded pricing state",
                ),
                MarketImpact(
                    event_id=event_row.id,
                    event_version_id=version.id,
                    branch_id=base_branch.id,
                    asset_class=AssetClass.RATES,
                    asset_key="US2Y",
                    horizon=Horizon.T1D,
                    price_direction="down",
                    volatility_direction="up",
                    liquidity_direction="down",
                    heat_score=0.82,
                    primary_drivers=["bootstrap scenario"],
                ),
                AdviceCard(
                    event_id=event_row.id,
                    event_version_id=version.id,
                    branch_id=base_branch.id,
                    output_mode=OutputMode.RESEARCH,
                    advice_type=AdviceType.DEFENSE,
                    title="Stay defensive in front-end duration",
                    thesis="Bootstrap seeded event still implies defensive front-end positioning.",
                    time_window=Horizon.T1D,
                    trigger_conditions={"bootstrap": True},
                    exit_conditions={},
                    invalidation_conditions={},
                    major_risks=["Demo seed may not reflect live conditions"],
                    confidence=0.79,
                    review_status=ReviewStatus.DRAFT,
                ),
            ]
        )

        await refresh_dashboard_projection(session, event_row.id)
        await refresh_workbench_projection(session, event_row.id, version.id)
        await session.commit()
        return DemoSeedResult(event_id=event_row.id, created=True)


async def main() -> None:
    result = await seed_demo_event()
    print(f"demo event seed applied event_id={result.event_id} created={str(result.created).lower()}")


if __name__ == "__main__":
    asyncio.run(main())
