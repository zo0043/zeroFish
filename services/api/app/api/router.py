from fastapi import APIRouter

from app.api.routes import advice, analysis, branches, events, operations, portfolio, streams

api_router = APIRouter()
api_router.include_router(events.router)
api_router.include_router(branches.router)
api_router.include_router(analysis.router)
api_router.include_router(advice.router)
api_router.include_router(operations.router)
api_router.include_router(portfolio.router)
api_router.include_router(streams.router)
