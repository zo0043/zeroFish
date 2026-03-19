from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import DbSessionDep, PrincipalDep
from app.application.core_records import get_portfolio_event_impacts as get_portfolio_event_impacts_record
from app.contracts import PortfolioEventImpactResponse

router = APIRouter(prefix="/api/v1/portfolios", tags=["Portfolio"])


@router.get(
    "/{portfolio_id}/event-impacts",
    response_model=PortfolioEventImpactResponse,
    operation_id="getPortfolioEventImpacts",
)
async def get_portfolio_event_impacts(
    portfolio_id: UUID,
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
) -> PortfolioEventImpactResponse:
    return await get_portfolio_event_impacts_record(session, principal, portfolio_id, event_id)
