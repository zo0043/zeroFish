from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import Principal, get_current_principal
from app.domain.enums import AdviceType, EventKind, EventStatus, Horizon, OutputMode, ReviewStatus, Severity, UncertaintyLevel
from app.infrastructure.db.models import AdviceCard, Event, EventVersion, EventWorkbenchProjection
from app.infrastructure.db.session import get_db_session
from app.main import app

SCHEMA_TRANSLATE_MAP = {
    "event_core": None,
    "scenario": None,
    "audit": None,
    "evidence": None,
    "analysis": None,
    "advice": None,
    "read_models": None,
}


@pytest.fixture
async def analysis_regression_env() -> AsyncIterator[
    tuple[AsyncClient, async_sessionmaker[AsyncSession], dict[str, Principal], UUID, UUID]
]:
    from app.infrastructure.db.base import Base
    from app.infrastructure.db import models as _models  # noqa: F401

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(schema_translate_map=SCHEMA_TRANSLATE_MAP)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    principal_state = {
        "principal": Principal(
            user_id="analysis-admin",
            workspace_id=UUID("00000000-0000-0000-0000-00000000a101"),
            roles=["admin"],
        )
    }

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_principal() -> Principal:
        return principal_state["principal"]

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_current_principal] = override_principal

    local_event_id, local_version_id = await _seed_analysis_projection_and_advice(
        session_factory,
        principal_state["principal"],
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, session_factory, principal_state, local_event_id, local_version_id

    app.dependency_overrides.clear()
    await engine.dispose()


async def _seed_analysis_projection_and_advice(
    session_factory: async_sessionmaker[AsyncSession],
    principal: Principal,
) -> tuple[UUID, UUID]:
    advice_id = UUID("00000000-0000-0000-0000-00000000aa01")
    branch_id = UUID("00000000-0000-0000-0000-00000000bb01")

    async with session_factory() as session:
        event_row = Event(
            workspace_id=principal.workspace_id,
            title="Analysis regression event",
            slug="analysis-regression-event",
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.MEDIUM,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=principal.user_id,
        )
        session.add(event_row)
        await session.flush()

        version_row = EventVersion(
            event_id=event_row.id,
            version_no=1,
            source_type="system",
            summary="seed",
            change_summary="seed analysis regression",
            created_by=principal.user_id,
        )
        session.add(version_row)
        await session.flush()

        event_row.latest_version_id = version_row.id

        session.add(
            EventWorkbenchProjection(
                workspace_id=principal.workspace_id,
                event_id=event_row.id,
                event_version_id=version_row.id,
                branch_tree_summary={
                    "id": str(branch_id),
                    "name": "Base case",
                    "branch_kind": "base",
                    "branch_depth": 0,
                    "is_primary": True,
                    "is_active": True,
                    "probability": 1.0,
                    "confidence": 0.7,
                    "children": [],
                },
                group_reaction_matrix_summary=[],
                pricing_state_summary={},
                heatmap_summary=[],
                advice_summary=[
                    {
                        "id": str(advice_id),
                        "type": "watch",
                        "title": "Hold cash buffer",
                        "confidence": 0.61,
                        "review_status": "draft",
                    }
                ],
            )
        )
        session.add(
            AdviceCard(
                id=advice_id,
                event_id=event_row.id,
                event_version_id=version_row.id,
                branch_id=None,
                output_mode=OutputMode.RESEARCH,
                advice_type=AdviceType.WATCH,
                title="Hold cash buffer",
                thesis="Funding spreads are widening",
                time_window=Horizon.T1D,
                trigger_conditions={},
                exit_conditions={},
                invalidation_conditions={},
                major_risks=[],
                confidence=0.61,
                review_status=ReviewStatus.DRAFT,
            )
        )
        await session.commit()
        return event_row.id, version_row.id


@pytest.mark.asyncio
async def test_workbench_returns_null_pricing_state_and_structured_advice(analysis_regression_env) -> None:
    client, _, _, event_id, version_id = analysis_regression_env

    response = await client.get(
        f"/api/v1/events/{event_id}/workbench",
        params={"version_id": str(version_id)},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["pricing_state"] is None
    assert payload["advice_summary"] == [
        {
            "id": "00000000-0000-0000-0000-00000000aa01",
            "type": "watch",
            "title": "Hold cash buffer",
            "confidence": 0.61,
            "review_status": "draft",
        }
    ]


@pytest.mark.asyncio
async def test_pricing_state_returns_404_when_assessment_missing(analysis_regression_env) -> None:
    client, _, _, event_id, _ = analysis_regression_env

    response = await client.get(f"/api/v1/events/{event_id}/pricing-state")

    assert response.status_code == 404
    assert response.json()["detail"] == f"pricing assessment {event_id} not found"


@pytest.mark.asyncio
async def test_list_advice_returns_persisted_review_structure(analysis_regression_env) -> None:
    client, _, _, event_id, _ = analysis_regression_env

    response = await client.get(f"/api/v1/events/{event_id}/advice")

    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == "00000000-0000-0000-0000-00000000aa01"
    assert items[0]["event_id"] == str(event_id)
    assert items[0]["output_mode"] == "research"
    assert items[0]["advice_type"] == "watch"
    assert items[0]["title"] == "Hold cash buffer"
    assert items[0]["review_status"] == "draft"
    assert items[0]["reviewed_by"] is None


@pytest.mark.asyncio
async def test_analysis_routes_require_workspace_access(analysis_regression_env) -> None:
    client, _, principal_state, event_id, version_id = analysis_regression_env
    principal_state["principal"] = Principal(
        user_id="analysis-outsider",
        workspace_id=UUID("00000000-0000-0000-0000-00000000b101"),
        roles=["admin"],
    )

    response = await client.get(
        f"/api/v1/events/{event_id}/workbench",
        params={"version_id": str(version_id)},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_experiment_requires_modify_branch_permission(analysis_regression_env) -> None:
    client, _, principal_state, event_id, version_id = analysis_regression_env
    principal_state["principal"] = Principal(
        user_id="analysis-researcher",
        workspace_id=UUID("00000000-0000-0000-0000-00000000a101"),
        roles=["researcher"],
    )

    response = await client.post(
        f"/api/v1/events/{event_id}/experiments",
        headers={"Idempotency-Key": "analysis-regression-experiment-denied"},
        json={
            "base_version_id": str(version_id),
            "name": "Denied experiment",
        },
    )

    assert response.status_code == 403
