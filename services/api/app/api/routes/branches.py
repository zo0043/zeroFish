from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import DbSessionDep, PrincipalDep
from app.application.core_records import (
    create_branch as create_branch_record,
    list_branches as list_branches_record,
    update_branch as update_branch_record,
)
from app.contracts import (
    AcceptedOperationResponse,
    BranchListResponse,
    CreateBranchRequest,
    ScenarioBranch,
    UpdateBranchRequest,
)
from app.infrastructure.auth.rbac import require_branch_modification_access

router = APIRouter(prefix="/api/v1/events", tags=["Branches"])


@router.get(
    "/{event_id}/branches",
    response_model=BranchListResponse,
    operation_id="listBranches",
)
async def list_branches(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    version_id: UUID | None = Query(default=None),
) -> BranchListResponse:
    _ = version_id
    return await list_branches_record(session, principal, event_id)


@router.post(
    "/{event_id}/branches",
    response_model=AcceptedOperationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="createBranch",
)
async def create_branch(
    event_id: UUID,
    session: DbSessionDep,
    request: CreateBranchRequest,
    principal: PrincipalDep,
) -> AcceptedOperationResponse:
    require_branch_modification_access(principal)
    return await create_branch_record(session, principal, event_id, request)


@router.patch(
    "/{event_id}/branches/{branch_id}",
    response_model=ScenarioBranch,
    operation_id="updateBranch",
)
async def update_branch(
    event_id: UUID,
    branch_id: UUID,
    session: DbSessionDep,
    request: UpdateBranchRequest,
    principal: PrincipalDep,
) -> ScenarioBranch:
    require_branch_modification_access(principal)
    return await update_branch_record(session, principal, event_id, branch_id, request)
