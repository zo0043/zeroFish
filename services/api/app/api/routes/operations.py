from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status

from app.api.authorization import require_operation_access
from app.api.dependencies import DbSessionDep, PrincipalDep
from app.application.core_records import cancel_operation as cancel_operation_record
from app.application.core_records import get_operation_response
from app.contracts import AcceptedOperationResponse, OperationResponse

router = APIRouter(prefix="/api/v1/operations", tags=["Operations"])


@router.get(
    "/{operation_id}",
    response_model=OperationResponse,
    operation_id="getOperation",
)
async def get_operation(
    operation_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
) -> OperationResponse:
    await require_operation_access(session, principal=principal, operation_id=operation_id, permission="view_event")
    return await get_operation_response(session, principal, operation_id)


@router.post(
    "/{operation_id}/cancel",
    response_model=AcceptedOperationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="cancelOperation",
)
async def cancel_operation(
    operation_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
) -> AcceptedOperationResponse:
    await require_operation_access(session, principal=principal, operation_id=operation_id, permission="modify_event")
    return await cancel_operation_record(session, principal, operation_id)
