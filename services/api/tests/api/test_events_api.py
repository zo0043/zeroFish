from __future__ import annotations

import base64
from contextlib import asynccontextmanager
import hashlib
import hmac
import json
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

import app.core.config as api_config
from app.api.dependencies import PrincipalDep
from app.core.config import get_settings


@asynccontextmanager
async def auth_app_client() -> AsyncIterator[AsyncClient]:
    app = FastAPI()

    @app.get("/protected")
    async def protected_route(principal: PrincipalDep) -> dict[str, object]:
        return {
            "user_id": principal.user_id,
            "workspace_id": str(principal.workspace_id),
            "roles": principal.roles,
        }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client


@pytest.mark.asyncio
async def test_auth_missing_token_returns_401(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure_auth_env(monkeypatch)

    async with auth_app_client() as client:
        response = await client.get("/protected")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_workspace_claim_from_valid_bearer_token_is_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configure_auth_env(monkeypatch)
    token = _build_hs256_token(
        {
            "sub": "reviewer@example.com",
            "iss": "https://idp.example.com",
            "aud": "zerofish-api",
            "workspace_id": "00000000-0000-0000-0000-000000000123",
            "roles": ["risk_manager"],
        },
        secret="local-test-secret",
    )

    async with auth_app_client() as client:
        response = await client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "user_id": "reviewer@example.com",
        "workspace_id": "00000000-0000-0000-0000-000000000123",
        "roles": ["risk_manager"],
    }


def _configure_auth_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OIDC_REQUIRED", "true")
    monkeypatch.setenv("OIDC_ISSUER_URL", "https://idp.example.com")
    monkeypatch.setenv("OIDC_AUDIENCE", "zerofish-api")
    monkeypatch.setenv("OIDC_CLIENT_ID", "local-test-secret")
    monkeypatch.setenv("OIDC_CLIENT_SECRET", "local-test-secret")
    monkeypatch.setenv("AUTH_ALLOW_STUB_PRINCIPAL", "false")

    api_config._ENV_LOADED = False
    get_settings.cache_clear()


def _build_hs256_token(claims: dict[str, object], *, secret: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    encoded_header = _b64url(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    encoded_payload = _b64url(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{encoded_header}.{encoded_payload}".encode("utf-8")
    signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    encoded_signature = _b64url(signature)
    return f"{encoded_header}.{encoded_payload}.{encoded_signature}"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")
