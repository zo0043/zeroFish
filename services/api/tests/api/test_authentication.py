from __future__ import annotations

import base64
import hashlib
import hmac
import json
from uuid import UUID

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from starlette.requests import Request

import app.core.config as api_config
from app.api.dependencies import Principal as DependencyPrincipal
from app.api.dependencies import get_current_principal
from app.core.config import get_settings
from app.infrastructure.auth.principal import Principal
from app.infrastructure.auth.rbac import P0_ROLES, can_review_advice, can_view_audit
from app.infrastructure.auth.workspace_guard import belongs_to_workspace, ensure_workspace_access


def test_principal_contract_supports_frozen_fields() -> None:
    principal = Principal(
        user_id="reviewer@example.com",
        workspace_id=UUID("00000000-0000-0000-0000-000000000999"),
        roles=["risk_manager"],
        attributes={"desk": "macro", "coverage": "rates"},
    )

    assert principal.user_id == "reviewer@example.com"
    assert principal.workspace_id == UUID("00000000-0000-0000-0000-000000000999")
    assert principal.roles == ["risk_manager"]
    assert principal.attributes == {"desk": "macro", "coverage": "rates"}


def test_principal_contract_rejects_role_outside_frozen_set() -> None:
    with pytest.raises(ValidationError):
        Principal.model_validate({"user_id": "reviewer@example.com", "roles": ["operator"]})


def test_dependencies_principal_alias_uses_shared_contract_model() -> None:
    assert DependencyPrincipal is Principal


@pytest.mark.asyncio
async def test_current_principal_resolves_valid_principal_from_bearer_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configure_auth_env(monkeypatch, allow_stub=False)
    token = _build_hs256_token(
        {
            "sub": "reviewer@example.com",
            "iss": "https://idp.example.com",
            "aud": "zerofish-api",
            "workspace_id": "00000000-0000-0000-0000-000000000001",
            "roles": ["admin", "risk_manager"],
            "attributes": {"desk": "macro"},
        },
        secret="local-test-secret",
    )
    principal = await get_current_principal(_build_request(), f"Bearer {token}")

    assert isinstance(principal, Principal)
    assert principal.user_id == "reviewer@example.com"
    assert principal.workspace_id == UUID("00000000-0000-0000-0000-000000000001")
    assert principal.roles == ["admin", "risk_manager"]
    assert principal.attributes == {"desk": "macro"}


@pytest.mark.asyncio
async def test_current_principal_rejects_invalid_token_signature(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configure_auth_env(monkeypatch, allow_stub=False)
    token = _build_hs256_token(
        {
            "sub": "reviewer@example.com",
            "iss": "https://idp.example.com",
            "aud": "zerofish-api",
        },
        secret="wrong-secret",
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_current_principal(_build_request(), f"Bearer {token}")

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_current_principal_rejects_missing_token_when_oidc_is_required(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configure_auth_env(monkeypatch, allow_stub=False)

    with pytest.raises(HTTPException) as exc_info:
        await get_current_principal(_build_request())

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_current_principal_uses_local_stub_only_when_explicitly_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configure_auth_env(monkeypatch, allow_stub=True)

    principal = await get_current_principal(_build_request())

    assert principal.user_id == "stub-user"
    assert principal.roles == ["admin"]


@pytest.mark.asyncio
async def test_current_principal_resolves_signed_session_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configure_auth_env(monkeypatch, allow_stub=False)
    payload = json.dumps(
        {
            "user_id": "reviewer@example.com",
            "workspace_id": "00000000-0000-0000-0000-000000000001",
            "roles": ["risk_manager"],
            "attributes": {"desk": "macro"},
        },
        separators=(",", ":"),
    )
    signature = hmac.new(b"local-session-secret", payload.encode("utf-8"), hashlib.sha256).hexdigest()

    principal = await get_current_principal(_build_request(), None, payload, signature)

    assert principal.user_id == "reviewer@example.com"
    assert principal.roles == ["risk_manager"]


@pytest.mark.asyncio
async def test_current_principal_rejects_unsigned_session_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configure_auth_env(monkeypatch, allow_stub=False)

    with pytest.raises(HTTPException) as exc_info:
        await get_current_principal(
            _build_request(),
            None,
            json.dumps(
                {
                    "user_id": "reviewer@example.com",
                    "workspace_id": "00000000-0000-0000-0000-000000000001",
                    "roles": ["risk_manager"],
                }
            ),
            None,
        )

    assert exc_info.value.status_code == 401


def test_role_set_is_frozen_for_p0() -> None:
    assert set(P0_ROLES) == {
        "researcher",
        "portfolio_manager",
        "risk_manager",
        "admin",
        "auditor",
    }


def test_rbac_helpers_reference_frozen_roles() -> None:
    assert can_review_advice(["risk_manager"])
    assert can_view_audit(["auditor"])
    assert not can_review_advice(["researcher"])


def test_workspace_guard_contract_enforces_exact_workspace_match() -> None:
    principal = Principal(
        user_id="reviewer@example.com",
        workspace_id=UUID("00000000-0000-0000-0000-000000000555"),
        roles=["admin"],
    )

    matching_workspace = UUID("00000000-0000-0000-0000-000000000555")
    non_matching_workspace = UUID("00000000-0000-0000-0000-000000000556")

    assert belongs_to_workspace(principal=principal, workspace_id=matching_workspace)
    assert not belongs_to_workspace(principal=principal, workspace_id=non_matching_workspace)

    ensure_workspace_access(principal=principal, workspace_id=matching_workspace)
    with pytest.raises(PermissionError):
        ensure_workspace_access(principal=principal, workspace_id=non_matching_workspace)


def _configure_auth_env(monkeypatch: pytest.MonkeyPatch, *, allow_stub: bool) -> None:
    monkeypatch.setenv("OIDC_REQUIRED", "true")
    monkeypatch.setenv("OIDC_ISSUER_URL", "https://idp.example.com")
    monkeypatch.setenv("OIDC_AUDIENCE", "zerofish-api")
    monkeypatch.setenv("OIDC_CLIENT_ID", "local-test-secret")
    monkeypatch.setenv("OIDC_CLIENT_SECRET", "local-test-secret")
    monkeypatch.setenv("AUTH_SESSION_SECRET", "local-session-secret")
    monkeypatch.setenv("AUTH_ALLOW_STUB_PRINCIPAL", "true" if allow_stub else "false")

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


def _build_request() -> Request:
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/",
            "raw_path": b"/",
            "query_string": b"",
            "headers": [],
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
        }
    )
