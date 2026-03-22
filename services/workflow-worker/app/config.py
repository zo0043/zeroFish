from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.task_queue import EVENT_ENGINE_TASK_QUEUE

_ENV_LOADED = False


def _parse_env_file(file_path: Path) -> None:
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        os.environ.setdefault(key, value.strip())


def _load_dotenv_if_present() -> None:
    global _ENV_LOADED
    if _ENV_LOADED:
        return

    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parents[3] / ".env",
        Path(__file__).resolve().parents[2] / ".env",
    ]
    for candidate in candidates:
        if candidate.is_file():
            _parse_env_file(candidate)
            break
    _ENV_LOADED = True


@dataclass(frozen=True, slots=True)
class WorkerSettings:
    temporal_host: str = "127.0.0.1:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = EVENT_ENGINE_TASK_QUEUE
    database_url: str = "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/zerofish"
    redis_url: str = "redis://127.0.0.1:6379/0"


@lru_cache(maxsize=1)
def get_settings() -> WorkerSettings:
    _load_dotenv_if_present()

    return WorkerSettings(
        temporal_host=os.getenv("TEMPORAL_HOST", os.getenv("API_TEMPORAL_HOST", WorkerSettings.temporal_host)),
        temporal_namespace=os.getenv(
            "TEMPORAL_NAMESPACE",
            os.getenv("API_TEMPORAL_NAMESPACE", WorkerSettings.temporal_namespace),
        ),
        temporal_task_queue=os.getenv(
            "TEMPORAL_TASK_QUEUE",
            os.getenv("API_TEMPORAL_TASK_QUEUE", WorkerSettings.temporal_task_queue),
        ),
        database_url=os.getenv("DATABASE_URL", os.getenv("API_DATABASE_URL", WorkerSettings.database_url)),
        redis_url=os.getenv("REDIS_URL", os.getenv("API_REDIS_URL", WorkerSettings.redis_url)),
    )
