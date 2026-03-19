from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import WorkerSettings, get_settings

_session_factory: async_sessionmaker[AsyncSession] | None = None


def create_session_factory(
    settings: WorkerSettings | None = None,
) -> async_sessionmaker[AsyncSession]:
    resolved_settings = settings or get_settings()
    engine = create_async_engine(resolved_settings.database_url)
    return async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


def configure_session_factory(session_factory: async_sessionmaker[AsyncSession]) -> None:
    global _session_factory
    _session_factory = session_factory


def get_session_factory() -> async_sessionmaker[AsyncSession] | None:
    return _session_factory


def reset_session_factory() -> None:
    global _session_factory
    _session_factory = None
