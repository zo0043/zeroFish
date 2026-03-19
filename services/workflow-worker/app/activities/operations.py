from __future__ import annotations

from uuid import UUID

from app.activities.contracts import OperationStatusUpdateInput, OperationStatusUpdateResult
from app.infrastructure.db.models import OperationRecord
from app.infrastructure.db.session import get_session_factory


def _coerce_operation_payload(
    payload: OperationStatusUpdateInput | dict[str, object] | None = None,
    *,
    operation_id: str | None = None,
    status: str | None = None,
    stage: str | None = None,
    progress: int | None = None,
    triggered_by: str | None = None,
    error_code: str | None = None,
    error_message: str | None = None,
) -> OperationStatusUpdateInput:
    if isinstance(payload, OperationStatusUpdateInput):
        return payload
    if isinstance(payload, dict):
        return OperationStatusUpdateInput.model_validate(payload)
    return OperationStatusUpdateInput(
        operation_id=operation_id,
        status=status,
        stage=stage,
        progress=progress,
        triggered_by=triggered_by,
        error_code=error_code,
        error_message=error_message,
    )


async def _update_operation_status(
    payload: OperationStatusUpdateInput | dict[str, object] | None = None,
    *,
    operation_id: str | None = None,
    status: str | None = None,
    stage: str | None = None,
    progress: int | None = None,
    triggered_by: str | None = None,
    error_code: str | None = None,
    error_message: str | None = None,
) -> OperationStatusUpdateResult:
    resolved = _coerce_operation_payload(
        payload,
        operation_id=operation_id,
        status=status,
        stage=stage,
        progress=progress,
        triggered_by=triggered_by,
        error_code=error_code,
        error_message=error_message,
    )
    result = OperationStatusUpdateResult(
        operation_id=resolved.operation_id,
        status=resolved.status,
        stage=resolved.stage,
        progress=resolved.progress,
    )
    await _persist_operation_status(result, resolved)
    return result


async def _persist_operation_status(result: OperationStatusUpdateResult, payload: OperationStatusUpdateInput) -> None:
    session_factory = get_session_factory()
    if session_factory is None:
        return

    async with session_factory() as session:
        operation = await session.get(OperationRecord, UUID(payload.operation_id))
        if operation is None:
            return
        if operation.status == "cancelled" and result.status != "cancelled":
            return
        operation.status = result.status
        operation.stage = result.stage
        operation.progress = result.progress
        if payload.error_code is not None:
            operation.error_code = payload.error_code
        if payload.error_message is not None:
            operation.error_message = payload.error_message
        await session.commit()


async def mark_operation_running(
    payload: OperationStatusUpdateInput | dict[str, object] | None = None,
    *,
    operation_id: str | None = None,
    stage: str | None = None,
    progress: int | None = None,
    triggered_by: str | None = None,
) -> OperationStatusUpdateResult:
    return await _update_operation_status(
        payload,
        operation_id=operation_id,
        status="running",
        stage=stage,
        progress=progress,
        triggered_by=triggered_by,
    )


async def mark_operation_succeeded(
    payload: OperationStatusUpdateInput | dict[str, object] | None = None,
    *,
    operation_id: str | None = None,
    stage: str | None = None,
    progress: int | None = None,
    triggered_by: str | None = None,
) -> OperationStatusUpdateResult:
    return await _update_operation_status(
        payload,
        operation_id=operation_id,
        status="succeeded",
        stage=stage,
        progress=progress,
        triggered_by=triggered_by,
    )


async def mark_operation_failed(
    payload: OperationStatusUpdateInput | dict[str, object] | None = None,
    *,
    operation_id: str | None = None,
    stage: str | None = None,
    progress: int | None = None,
    triggered_by: str | None = None,
    error_code: str | None = None,
    error_message: str | None = None,
) -> OperationStatusUpdateResult:
    return await _update_operation_status(
        payload,
        operation_id=operation_id,
        status="failed",
        stage=stage,
        progress=progress,
        triggered_by=triggered_by,
        error_code=error_code,
        error_message=error_message,
    )


async def mark_operation_cancelled(
    payload: OperationStatusUpdateInput | dict[str, object] | None = None,
    *,
    operation_id: str | None = None,
    stage: str | None = None,
    progress: int | None = None,
    triggered_by: str | None = None,
) -> OperationStatusUpdateResult:
    return await _update_operation_status(
        payload,
        operation_id=operation_id,
        status="cancelled",
        stage=stage,
        progress=progress,
        triggered_by=triggered_by,
    )
