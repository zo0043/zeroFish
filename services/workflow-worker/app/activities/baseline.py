from __future__ import annotations

from uuid import UUID, uuid4

from app.activities.contracts import BaselineSnapshotInput, BaselineSnapshotResult
from app.infrastructure.db.models import BaselineContextSnapshotRecord
from app.infrastructure.db.session import get_session_factory


def _coerce_baseline_payload(
    payload: BaselineSnapshotInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    event_version_id: str | None = None,
    macro_regime: str = "unknown",
    expectation_gap: float | None = None,
    crowding_score: float | None = None,
    liquidity_score: float | None = None,
    valuation_score: float | None = None,
    pricing_state_hint: str = "unknown",
    notes: str | None = None,
) -> BaselineSnapshotInput:
    if isinstance(payload, BaselineSnapshotInput):
        return payload
    if isinstance(payload, dict):
        return BaselineSnapshotInput.model_validate(payload)
    return BaselineSnapshotInput(
        event_id=event_id,
        event_version_id=event_version_id,
        macro_regime=macro_regime,
        expectation_gap=expectation_gap,
        crowding_score=crowding_score,
        liquidity_score=liquidity_score,
        valuation_score=valuation_score,
        pricing_state_hint=pricing_state_hint,
        notes=notes,
    )


async def persist_baseline_snapshot(
    payload: BaselineSnapshotInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    event_version_id: str | None = None,
    macro_regime: str = "unknown",
    expectation_gap: float | None = None,
    crowding_score: float | None = None,
    liquidity_score: float | None = None,
    valuation_score: float | None = None,
    pricing_state_hint: str = "unknown",
    notes: str | None = None,
) -> BaselineSnapshotResult:
    resolved = _coerce_baseline_payload(
        payload,
        event_id=event_id,
        event_version_id=event_version_id,
        macro_regime=macro_regime,
        expectation_gap=expectation_gap,
        crowding_score=crowding_score,
        liquidity_score=liquidity_score,
        valuation_score=valuation_score,
        pricing_state_hint=pricing_state_hint,
        notes=notes,
    )
    session_factory = get_session_factory()
    if session_factory is not None:
        async with session_factory() as session:
            snapshot = BaselineContextSnapshotRecord(
                id=uuid4(),
                event_id=UUID(resolved.event_id),
                event_version_id=UUID(resolved.event_version_id),
                macro_regime=resolved.macro_regime,
                expectation_gap=resolved.expectation_gap,
                crowding_score=resolved.crowding_score,
                liquidity_score=resolved.liquidity_score,
                valuation_score=resolved.valuation_score,
                pricing_state_hint=resolved.pricing_state_hint,
                notes=resolved.notes,
            )
            session.add(snapshot)
            await session.commit()
    return BaselineSnapshotResult(
        event_id=resolved.event_id,
        event_version_id=resolved.event_version_id,
        macro_regime=resolved.macro_regime,
        pricing_state_hint=resolved.pricing_state_hint,
    )
