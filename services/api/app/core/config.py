from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


def _truthy(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    database_echo: bool
    outbox_relay_enabled: bool
    outbox_relay_poll_interval_seconds: float
    outbox_relay_batch_limit: int
    temporal_enabled: bool
    temporal_host: str
    temporal_namespace: str
    temporal_task_queue: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv(
            "API_DATABASE_URL",
            os.getenv(
                "DATABASE_URL",
                "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/event_engine",
            ),
        ),
        database_echo=_truthy(
            os.getenv(
                "API_DATABASE_ECHO",
                os.getenv("DATABASE_ECHO"),
            )
        ),
        outbox_relay_enabled=_truthy(os.getenv("API_OUTBOX_RELAY_ENABLED"), default=False),
        outbox_relay_poll_interval_seconds=float(os.getenv("API_OUTBOX_RELAY_POLL_INTERVAL_SECONDS", "1.0")),
        outbox_relay_batch_limit=int(os.getenv("API_OUTBOX_RELAY_BATCH_LIMIT", "100")),
        temporal_enabled=_truthy(
            os.getenv(
                "API_TEMPORAL_ENABLED",
                os.getenv("TEMPORAL_ENABLED"),
            ),
            default=False,
        ),
        temporal_host=os.getenv(
            "API_TEMPORAL_HOST",
            os.getenv("TEMPORAL_HOST", "127.0.0.1:7233"),
        ),
        temporal_namespace=os.getenv(
            "API_TEMPORAL_NAMESPACE",
            os.getenv("TEMPORAL_NAMESPACE", "default"),
        ),
        temporal_task_queue=os.getenv(
            "API_TEMPORAL_TASK_QUEUE",
            os.getenv("TEMPORAL_TASK_QUEUE", "event-engine"),
        ),
    )
