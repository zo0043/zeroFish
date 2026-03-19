from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from app.task_queue import EVENT_ENGINE_TASK_QUEUE


@dataclass(frozen=True, slots=True)
class WorkerSettings:
    temporal_host: str = "127.0.0.1:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = EVENT_ENGINE_TASK_QUEUE
    database_url: str = "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/event_engine"
    redis_url: str = "redis://127.0.0.1:6379/0"


@lru_cache(maxsize=1)
def get_settings() -> WorkerSettings:
    return WorkerSettings(
        temporal_host=os.getenv("TEMPORAL_HOST", WorkerSettings.temporal_host),
        temporal_namespace=os.getenv("TEMPORAL_NAMESPACE", WorkerSettings.temporal_namespace),
        temporal_task_queue=os.getenv("TEMPORAL_TASK_QUEUE", WorkerSettings.temporal_task_queue),
        database_url=os.getenv("DATABASE_URL", WorkerSettings.database_url),
        redis_url=os.getenv("REDIS_URL", WorkerSettings.redis_url),
    )
