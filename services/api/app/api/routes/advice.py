from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import DbSessionDep, IdempotencyKeyDep, PrincipalDep
from app.application.core_records import (
    approve_advice as approve_advice_record,
    reject_advice as reject_advice_record,
)
from app.contracts import AdviceCard, ApproveAdviceRequest, RejectAdviceRequest
from app.infrastructure.auth.rbac import require_advice_review_access

router = APIRouter(prefix="/api/v1/advice", tags=["Advice"])


@router.post(
    "/{advice_id}/approve",
    response_model=AdviceCard,
    operation_id="approveAdvice",
)
async def approve_advice(
    advice_id: UUID,
    session: DbSessionDep,
    request: ApproveAdviceRequest,
    principal: PrincipalDep,
    idempotency_key: IdempotencyKeyDep,
) -> AdviceCard:
    _ = idempotency_key
    require_advice_review_access(principal)
    return await approve_advice_record(session, principal, advice_id, request)


@router.post(
    "/{advice_id}/reject",
    response_model=AdviceCard,
    operation_id="rejectAdvice",
)
async def reject_advice(
    advice_id: UUID,
    session: DbSessionDep,
    request: RejectAdviceRequest,
    principal: PrincipalDep,
    idempotency_key: IdempotencyKeyDep,
) -> AdviceCard:
    _ = idempotency_key
    require_advice_review_access(principal)
    return await reject_advice_record(session, principal, advice_id, request)
