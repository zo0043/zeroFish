from __future__ import annotations

from app.activities.contracts import EvidenceSignalInput, EvidenceSignalResult


def _coerce_evidence_payload(
    payload: EvidenceSignalInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    evidence_ids: list[str] | None = None,
    triggered_by: str | None = None,
) -> EvidenceSignalInput:
    if isinstance(payload, EvidenceSignalInput):
        return payload
    if isinstance(payload, dict):
        return EvidenceSignalInput.model_validate(payload)
    return EvidenceSignalInput(
        event_id=event_id,
        evidence_ids=evidence_ids or [],
        triggered_by=triggered_by,
    )


async def handle_evidence_signal(
    payload: EvidenceSignalInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    evidence_ids: list[str] | None = None,
    triggered_by: str | None = None,
) -> EvidenceSignalResult:
    resolved = _coerce_evidence_payload(
        payload,
        event_id=event_id,
        evidence_ids=evidence_ids,
        triggered_by=triggered_by,
    )
    return EvidenceSignalResult(
        event_id=resolved.event_id,
        evidence_count=len(resolved.evidence_ids),
        triggered_by=resolved.triggered_by,
    )
