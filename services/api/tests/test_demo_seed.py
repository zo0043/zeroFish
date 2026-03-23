from __future__ import annotations

import importlib.util
from pathlib import Path
from uuid import UUID

import pytest
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


@pytest.mark.asyncio
async def test_seed_demo_event_creates_once_and_reuses_on_repeat(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.infrastructure.db.models import Event
    import app.infrastructure.db.session as session_module

    script_path = Path(__file__).resolve().parents[1] / "scripts" / "seed_demo_event.py"
    spec = importlib.util.spec_from_file_location("seed_demo_event", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    seed_demo_event = module.seed_demo_event

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(
        schema_translate_map={
            "audit": None,
            "event_core": None,
            "scenario": None,
            "evidence": None,
            "analysis": None,
            "advice": None,
            "read_models": None,
        }
    )

    from app.infrastructure.db.base import Base
    from app.infrastructure.db import models as _models  # noqa: F401

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    monkeypatch.setattr(session_module, "SessionLocal", session_factory)

    monkeypatch.setenv("DEMO_WORKSPACE_ID", "00000000-0000-0000-0000-000000000001")
    monkeypatch.setenv("DEMO_REVIEWER_EMAIL", "reviewer@example.com")

    try:
        first = await seed_demo_event()
        second = await seed_demo_event()

        async with session_factory() as session:
            events = list((await session.execute(select(Event))).scalars())
            assert len(events) == 1

        assert first.event_id == second.event_id
        assert first.created is True
        assert second.created is False
    finally:
        await engine.dispose()
