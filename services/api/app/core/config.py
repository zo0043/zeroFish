from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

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
        Path(__file__).resolve().parents[4] / ".env",
        Path(__file__).resolve().parents[2] / ".env",
    ]
    for candidate in candidates:
        if candidate.is_file():
            _parse_env_file(candidate)
            break
    _ENV_LOADED = True


def _truthy(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    app_env: str
    database_url: str
    database_echo: bool
    outbox_relay_enabled: bool
    outbox_relay_poll_interval_seconds: float
    outbox_relay_batch_limit: int
    temporal_enabled: bool
    temporal_host: str
    temporal_namespace: str
    temporal_task_queue: str
    oidc_issuer_url: str | None
    oidc_audience: str | None
    oidc_client_id: str | None
    oidc_client_secret: str | None
    oidc_jwks_url: str | None
    oidc_required: bool
    auth_allow_stub_principal: bool
    auth_session_cookie_name: str
    auth_session_secret: str | None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_dotenv_if_present()
    app_env = os.getenv("APP_ENV", os.getenv("ENV", "local")).strip().lower()

    return Settings(
        app_env=app_env,
        database_url=os.getenv(
            "DATABASE_URL",
            os.getenv(
                "API_DATABASE_URL",
                "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/zerofish",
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
                "TEMPORAL_ENABLED",
                os.getenv("API_TEMPORAL_ENABLED"),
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
        oidc_issuer_url=os.getenv("OIDC_ISSUER_URL"),
        oidc_audience=os.getenv("OIDC_AUDIENCE"),
        oidc_client_id=os.getenv("OIDC_CLIENT_ID"),
        oidc_client_secret=os.getenv("OIDC_CLIENT_SECRET"),
        oidc_jwks_url=os.getenv("OIDC_JWKS_URL"),
        oidc_required=_truthy(os.getenv("OIDC_REQUIRED"), default=False),
        auth_allow_stub_principal=_truthy(os.getenv("AUTH_ALLOW_STUB_PRINCIPAL"), default=False),
        auth_session_cookie_name=os.getenv("AUTH_SESSION_COOKIE_NAME", "zf_session"),
        auth_session_secret=os.getenv("AUTH_SESSION_SECRET"),
    )
