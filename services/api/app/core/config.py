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
    auth_enabled: bool
    auth_session_enabled: bool
    auth_session_cookie_name: str
    oidc_issuer: str | None
    oidc_audience: str | None
    oidc_jwks_url: str | None
    oidc_algorithms: tuple[str, ...]
    oidc_user_id_claim: str
    oidc_workspace_claim: str
    oidc_roles_claim: str
    oidc_required_claims: tuple[str, ...]
    oidc_clock_skew_seconds: int
    outbox_relay_enabled: bool
    outbox_relay_poll_interval_seconds: float
    outbox_relay_batch_limit: int
    temporal_enabled: bool
    temporal_host: str
    temporal_namespace: str
    temporal_task_queue: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    raw_oidc_algorithms = os.getenv("API_OIDC_ALGORITHMS", "RS256")
    raw_oidc_required_claims = os.getenv("API_OIDC_REQUIRED_CLAIMS", "exp,iat,iss,aud,sub")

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
        auth_enabled=_truthy(os.getenv("API_AUTH_ENABLED"), default=False),
        auth_session_enabled=_truthy(os.getenv("API_AUTH_SESSION_ENABLED"), default=False),
        auth_session_cookie_name=os.getenv("API_AUTH_SESSION_COOKIE_NAME", "session"),
        oidc_issuer=os.getenv("API_OIDC_ISSUER_URL"),
        oidc_audience=os.getenv("API_OIDC_AUDIENCE"),
        oidc_jwks_url=os.getenv("API_OIDC_JWKS_URL"),
        oidc_algorithms=tuple(
            value.strip() for value in raw_oidc_algorithms.split(",") if value.strip()
        )
        or ("RS256",),
        oidc_user_id_claim=os.getenv("API_OIDC_USER_ID_CLAIM", "sub"),
        oidc_workspace_claim=os.getenv("API_OIDC_WORKSPACE_CLAIM", "workspace_id"),
        oidc_roles_claim=os.getenv("API_OIDC_ROLES_CLAIM", "roles"),
        oidc_required_claims=tuple(
            value.strip() for value in raw_oidc_required_claims.split(",") if value.strip()
        )
        or ("exp", "iat", "iss", "aud", "sub"),
        oidc_clock_skew_seconds=int(os.getenv("API_OIDC_CLOCK_SKEW_SECONDS", "30")),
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
