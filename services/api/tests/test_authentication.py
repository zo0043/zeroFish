from __future__ import annotations

from collections.abc import AsyncIterator
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import HTTPException, Request
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import get_current_principal, get_oidc_principal_resolver
from app.core.config import get_settings
from app.infrastructure.auth.oidc import (
    OidcAuthenticationError,
    OidcConfigurationError,
    OidcPrincipalResolver,
    build_jwks_url,
)
from app.infrastructure.auth.principal import DEFAULT_ROLE, FROZEN_ROLES, Principal
from app.infrastructure.auth.rbac import get_frozen_roles, normalize_roles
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
async def auth_api_env(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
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

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_db_session
    monkeypatch.setenv("API_AUTH_ENABLED", "true")
    monkeypatch.setenv("API_OIDC_ISSUER_URL", "https://issuer.example.com")
    monkeypatch.setenv("API_OIDC_AUDIENCE", "zerofish-api")
    get_settings.cache_clear()
    get_oidc_principal_resolver.cache_clear()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

    app.dependency_overrides.clear()
    get_settings.cache_clear()
    get_oidc_principal_resolver.cache_clear()
    await engine.dispose()


def test_principal_contract_defaults_match_frozen_contract() -> None:
    principal = Principal(user_id="stub-user")

    assert principal.user_id == "stub-user"
    assert str(principal.workspace_id) == "00000000-0000-0000-0000-000000000001"
    assert principal.roles == [DEFAULT_ROLE]


def test_frozen_roles_match_contract_plan() -> None:
    assert get_frozen_roles() == FROZEN_ROLES
    assert FROZEN_ROLES == (
        "researcher",
        "portfolio_manager",
        "risk_manager",
        "admin",
        "auditor",
    )


def test_normalize_roles_discards_unknown_values() -> None:
    assert normalize_roles(["admin", "unknown", "auditor"]) == ("admin", "auditor")
    assert normalize_roles(["unknown"]) == ("admin",)


def test_auth_settings_default_to_local_stub_mode(monkeypatch) -> None:
    for key in [
        "API_AUTH_ENABLED",
        "API_AUTH_SESSION_ENABLED",
        "API_AUTH_SESSION_COOKIE_NAME",
        "API_OIDC_ISSUER_URL",
        "API_OIDC_AUDIENCE",
        "API_OIDC_JWKS_URL",
        "API_OIDC_ALGORITHMS",
        "API_OIDC_USER_ID_CLAIM",
        "API_OIDC_WORKSPACE_CLAIM",
        "API_OIDC_ROLES_CLAIM",
        "API_OIDC_REQUIRED_CLAIMS",
        "API_OIDC_CLOCK_SKEW_SECONDS",
    ]:
        monkeypatch.delenv(key, raising=False)

    get_settings.cache_clear()
    settings = get_settings()

    assert settings.auth_enabled is False
    assert settings.auth_session_enabled is False
    assert settings.auth_session_cookie_name == "session"
    assert settings.oidc_issuer is None
    assert settings.oidc_audience is None
    assert settings.oidc_jwks_url is None
    assert settings.oidc_algorithms == ("RS256",)
    assert settings.oidc_user_id_claim == "sub"
    assert settings.oidc_workspace_claim == "workspace_id"
    assert settings.oidc_roles_claim == "roles"
    assert settings.oidc_required_claims == ("exp", "iat", "iss", "aud", "sub")
    assert settings.oidc_clock_skew_seconds == 30


def test_auth_settings_accept_oidc_overrides(monkeypatch) -> None:
    monkeypatch.setenv("API_AUTH_ENABLED", "true")
    monkeypatch.setenv("API_AUTH_SESSION_ENABLED", "true")
    monkeypatch.setenv("API_AUTH_SESSION_COOKIE_NAME", "zerofish-session")
    monkeypatch.setenv("API_OIDC_ISSUER_URL", "https://issuer.example.com")
    monkeypatch.setenv("API_OIDC_AUDIENCE", "zerofish-api")
    monkeypatch.setenv("API_OIDC_JWKS_URL", "https://issuer.example.com/.well-known/jwks.json")
    monkeypatch.setenv("API_OIDC_ALGORITHMS", "RS256,ES256")
    monkeypatch.setenv("API_OIDC_USER_ID_CLAIM", "preferred_username")
    monkeypatch.setenv("API_OIDC_WORKSPACE_CLAIM", "workspace")
    monkeypatch.setenv("API_OIDC_ROLES_CLAIM", "realm_access.roles")
    monkeypatch.setenv("API_OIDC_REQUIRED_CLAIMS", "exp,iat,iss,aud,sub,azp")
    monkeypatch.setenv("API_OIDC_CLOCK_SKEW_SECONDS", "45")

    get_settings.cache_clear()
    settings = get_settings()

    assert settings.auth_enabled is True
    assert settings.auth_session_enabled is True
    assert settings.auth_session_cookie_name == "zerofish-session"
    assert settings.oidc_issuer == "https://issuer.example.com"
    assert settings.oidc_audience == "zerofish-api"
    assert settings.oidc_jwks_url == "https://issuer.example.com/.well-known/jwks.json"
    assert settings.oidc_algorithms == ("RS256", "ES256")
    assert settings.oidc_user_id_claim == "preferred_username"
    assert settings.oidc_workspace_claim == "workspace"
    assert settings.oidc_roles_claim == "realm_access.roles"
    assert settings.oidc_required_claims == ("exp", "iat", "iss", "aud", "sub", "azp")
    assert settings.oidc_clock_skew_seconds == 45


def test_build_jwks_url_falls_back_to_issuer_metadata(monkeypatch) -> None:
    monkeypatch.setenv("API_AUTH_ENABLED", "true")
    monkeypatch.setenv("API_OIDC_ISSUER_URL", "https://issuer.example.com/")
    monkeypatch.delenv("API_OIDC_JWKS_URL", raising=False)

    get_settings.cache_clear()
    settings = get_settings()

    assert build_jwks_url(settings) == "https://issuer.example.com/.well-known/jwks.json"


def test_oidc_resolver_prefers_bearer_token_over_session_cookie(monkeypatch) -> None:
    monkeypatch.setenv("API_AUTH_ENABLED", "true")
    monkeypatch.setenv("API_AUTH_SESSION_ENABLED", "true")
    monkeypatch.setenv("API_OIDC_ISSUER_URL", "https://issuer.example.com")
    monkeypatch.setenv("API_OIDC_AUDIENCE", "zerofish-api")

    get_settings.cache_clear()
    resolver = OidcPrincipalResolver(settings=get_settings())
    request = Request(
        {
            "type": "http",
            "headers": [(b"authorization", b"Bearer header-token")],
            "cookies": {"session": "cookie-token"},
        }
    )

    assert resolver.extract_token(request) == "header-token"


def test_oidc_resolver_uses_session_cookie_when_enabled(monkeypatch) -> None:
    monkeypatch.setenv("API_AUTH_ENABLED", "true")
    monkeypatch.setenv("API_AUTH_SESSION_ENABLED", "true")
    monkeypatch.setenv("API_OIDC_ISSUER_URL", "https://issuer.example.com")
    monkeypatch.setenv("API_OIDC_AUDIENCE", "zerofish-api")

    get_settings.cache_clear()
    resolver = OidcPrincipalResolver(settings=get_settings())
    request = Request(
        {
            "type": "http",
            "headers": [],
            "headers": [(b"cookie", b"session=cookie-token")],
        }
    )

    assert resolver.extract_token(request) == "cookie-token"


def test_oidc_resolver_maps_claims_into_principal(monkeypatch) -> None:
    monkeypatch.setenv("API_AUTH_ENABLED", "true")
    monkeypatch.setenv("API_OIDC_ISSUER_URL", "https://issuer.example.com")
    monkeypatch.setenv("API_OIDC_AUDIENCE", "zerofish-api")
    monkeypatch.setenv("API_OIDC_ROLES_CLAIM", "realm_access.roles")

    get_settings.cache_clear()
    settings = get_settings()

    class FakeJwksClient:
        def __init__(self, url: str) -> None:
            self.url = url

        def get_signing_key_from_jwt(self, token: str) -> SimpleNamespace:
            assert token == "signed-token"
            return SimpleNamespace(key="public-key")

    decoder_calls: dict[str, object] = {}

    def fake_decode(token: str, key: str, **kwargs):
        decoder_calls["token"] = token
        decoder_calls["key"] = key
        decoder_calls["kwargs"] = kwargs
        return {
            "sub": "user-123",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "realm_access": {"roles": ["auditor", "unknown"]},
            "iss": "https://issuer.example.com",
            "aud": "zerofish-api",
            "exp": 9999999999,
            "iat": 1111111111,
        }

    resolver = OidcPrincipalResolver(
        settings=settings,
        jwt_decoder=fake_decode,
        jwks_client_factory=FakeJwksClient,
    )

    principal = resolver.verify_token("signed-token")

    assert principal.user_id == "user-123"
    assert str(principal.workspace_id) == "00000000-0000-0000-0000-000000000222"
    assert principal.roles == ["auditor"]
    assert decoder_calls["token"] == "signed-token"
    assert decoder_calls["key"] == "public-key"
    assert decoder_calls["kwargs"] == {
        "algorithms": ["RS256"],
        "audience": "zerofish-api",
        "issuer": "https://issuer.example.com",
        "leeway": 30,
        "options": {"require": ["exp", "iat", "iss", "aud", "sub"]},
    }


def test_oidc_resolver_rejects_missing_auth_material(monkeypatch) -> None:
    monkeypatch.setenv("API_AUTH_ENABLED", "true")
    monkeypatch.setenv("API_OIDC_ISSUER_URL", "https://issuer.example.com")
    monkeypatch.setenv("API_OIDC_AUDIENCE", "zerofish-api")

    get_settings.cache_clear()
    resolver = OidcPrincipalResolver(settings=get_settings())
    request = Request(
        {
            "type": "http",
            "headers": [],
            "cookies": {},
        }
    )

    with pytest.raises(OidcAuthenticationError, match="Missing bearer token or session cookie"):
        resolver.extract_token(request)


@pytest.mark.asyncio
async def test_get_current_principal_returns_stub_when_auth_disabled(monkeypatch) -> None:
    monkeypatch.setenv("API_AUTH_ENABLED", "false")

    get_settings.cache_clear()
    get_oidc_principal_resolver.cache_clear()

    principal = await get_current_principal(Request({"type": "http", "headers": []}))

    assert principal.user_id == "stub-user"
    assert principal.roles == ["admin"]


@pytest.mark.asyncio
async def test_get_current_principal_translates_authentication_failure_to_http_401(monkeypatch) -> None:
    monkeypatch.setenv("API_AUTH_ENABLED", "true")
    monkeypatch.setenv("API_OIDC_ISSUER_URL", "https://issuer.example.com")
    monkeypatch.setenv("API_OIDC_AUDIENCE", "zerofish-api")

    get_settings.cache_clear()
    get_oidc_principal_resolver.cache_clear()

    class AuthFailingResolver:
        def resolve_request_principal(self, request: Request) -> Principal:
            raise OidcAuthenticationError("bad token")

    monkeypatch.setattr("app.api.dependencies.get_oidc_principal_resolver", lambda: AuthFailingResolver())

    with pytest.raises(HTTPException) as exc_info:
        await get_current_principal(Request({"type": "http", "headers": []}))

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Authentication credentials were invalid or missing."


@pytest.mark.asyncio
async def test_get_current_principal_translates_configuration_failure_to_http_503(monkeypatch) -> None:
    monkeypatch.setenv("API_AUTH_ENABLED", "true")
    monkeypatch.setenv("API_OIDC_ISSUER_URL", "https://issuer.example.com")
    monkeypatch.setenv("API_OIDC_AUDIENCE", "zerofish-api")

    get_settings.cache_clear()
    get_oidc_principal_resolver.cache_clear()

    class ConfigFailingResolver:
        def resolve_request_principal(self, request: Request) -> Principal:
            raise OidcConfigurationError("misconfigured")

    monkeypatch.setattr("app.api.dependencies.get_oidc_principal_resolver", lambda: ConfigFailingResolver())

    with pytest.raises(HTTPException) as exc_info:
        await get_current_principal(Request({"type": "http", "headers": []}))

    assert exc_info.value.status_code == 503
    assert exc_info.value.detail == "Authentication is not configured correctly."


@pytest.mark.asyncio
async def test_list_events_requires_authentication_when_enabled(auth_api_env) -> None:
    response = await auth_api_env.get("/api/v1/events")

    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication credentials were invalid or missing."}


@pytest.mark.asyncio
async def test_list_events_accepts_authenticated_principal(monkeypatch, auth_api_env) -> None:
    class AuthenticatedResolver:
        def resolve_request_principal(self, request: Request) -> Principal:
            assert request.headers["authorization"] == "Bearer signed-token"
            return Principal(
                user_id="authenticated-user",
                workspace_id=UUID("00000000-0000-0000-0000-000000000444"),
                roles=["admin"],
            )

    monkeypatch.setattr(
        "app.api.dependencies.get_oidc_principal_resolver",
        lambda: AuthenticatedResolver(),
    )

    response = await auth_api_env.get(
        "/api/v1/events",
        headers={"Authorization": "Bearer signed-token"},
    )

    assert response.status_code == 200
    assert response.json() == {"items": [], "meta": {"next_cursor": None, "has_more": False}}
