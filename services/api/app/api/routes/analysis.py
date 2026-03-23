from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.authorization import require_event_access
from app.api.dependencies import DbSessionDep, IdempotencyKeyDep, PrincipalDep
from app.application.core_records import (
    create_experiment as create_experiment_record,
    get_event_experiment_compare as get_event_experiment_compare_record,
    get_event_workbench as get_event_workbench_record,
    get_pricing_state as get_pricing_state_record,
    list_narratives as list_narratives_record,
    list_advice as list_advice_record,
    list_group_reactions as list_group_reactions_record,
    list_market_impacts as list_market_impacts_record,
)
from app.contracts import (
    AcceptedOperationResponse,
    AdviceListResponse,
    CreateExperimentRequest,
    EventExperimentCompareResponse,
    EventWorkbenchResponse,
    GroupReactionListResponse,
    Horizon,
    MarketImpactListResponse,
    NarrativeClusterListResponse,
    OutputMode,
    PricingStateResponse,
    ReviewStatus,
)

router = APIRouter(prefix="/api/v1/events")


@router.get(
    "/{event_id}/compare",
    response_model=EventExperimentCompareResponse,
    tags=["Workbench"],
    operation_id="getEventExperimentCompare",
)
async def get_event_experiment_compare(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    branch_id: UUID = Query(...),
    version_id: UUID | None = Query(default=None),
) -> EventExperimentCompareResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await get_event_experiment_compare_record(session, principal, event_id, version_id, branch_id)


@router.get(
    "/{event_id}/narratives",
    response_model=NarrativeClusterListResponse,
    tags=["Narratives"],
    operation_id="listEventNarratives",
)
async def list_event_narratives(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    version_id: UUID | None = Query(default=None),
) -> NarrativeClusterListResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await list_narratives_record(session, principal, event_id, version_id)


@router.get(
    "/{event_id}/workbench",
    response_model=EventWorkbenchResponse,
    tags=["Workbench"],
    operation_id="getEventWorkbench",
)
async def get_event_workbench(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    version_id: UUID | None = Query(default=None),
    branch_id: UUID | None = Query(default=None),
    horizon: Horizon | None = Query(default=None),
) -> EventWorkbenchResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await get_event_workbench_record(session, principal, event_id, version_id, branch_id, horizon)


@router.get(
    "/{event_id}/group-reactions",
    response_model=GroupReactionListResponse,
    tags=["Workbench"],
    operation_id="listGroupReactions",
)
async def list_group_reactions(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    version_id: UUID | None = Query(default=None),
    branch_id: UUID | None = Query(default=None),
    reaction_window: Horizon | None = Query(default=None),
) -> GroupReactionListResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await list_group_reactions_record(
        session,
        principal,
        event_id,
        version_id,
        branch_id,
        reaction_window,
    )


@router.get(
    "/{event_id}/pricing-state",
    response_model=PricingStateResponse,
    tags=["Workbench"],
    operation_id="getPricingState",
)
async def get_pricing_state(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    version_id: UUID | None = Query(default=None),
    branch_id: UUID | None = Query(default=None),
) -> PricingStateResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await get_pricing_state_record(session, principal, event_id, version_id, branch_id)


@router.get(
    "/{event_id}/market-impacts",
    response_model=MarketImpactListResponse,
    tags=["Workbench"],
    operation_id="listMarketImpacts",
)
async def list_market_impacts(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    version_id: UUID | None = Query(default=None),
    branch_id: UUID | None = Query(default=None),
    horizon: Horizon | None = Query(default=None),
    asset_class: str | None = Query(default=None),
) -> MarketImpactListResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await list_market_impacts_record(
        session,
        principal,
        event_id,
        version_id,
        branch_id,
        horizon,
        asset_class,
    )


@router.get(
    "/{event_id}/advice",
    response_model=AdviceListResponse,
    tags=["Advice"],
    operation_id="listAdvice",
)
async def list_advice(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    version_id: UUID | None = Query(default=None),
    branch_id: UUID | None = Query(default=None),
    output_mode: OutputMode | None = Query(default=None),
    review_status: ReviewStatus | None = Query(default=None),
) -> AdviceListResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await list_advice_record(session, principal, event_id, version_id, branch_id, output_mode, review_status)


@router.post(
    "/{event_id}/experiments",
    response_model=AcceptedOperationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Events"],
    operation_id="createExperiment",
)
async def create_experiment(
    event_id: UUID,
    session: DbSessionDep,
    request: CreateExperimentRequest,
    principal: PrincipalDep,
    idempotency_key: IdempotencyKeyDep,
) -> AcceptedOperationResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="modify_branch")
    return await create_experiment_record(session, principal, event_id, request, idempotency_key)
