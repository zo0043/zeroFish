from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

import jwt
from fastapi import Request
from jwt import PyJWKClient
from jwt.exceptions import InvalidTokenError, PyJWKClientError

from app.core.config import Settings
from app.infrastructure.auth.principal import Principal
from app.infrastructure.auth.rbac import normalize_roles


class OidcConfigurationError(RuntimeError):
    pass


class OidcAuthenticationError(RuntimeError):
    pass


def _normalize_issuer(issuer: str | None) -> str | None:
    if issuer is None:
        return None
    return issuer.rstrip("/")


def build_jwks_url(settings: Settings) -> str:
    if settings.oidc_jwks_url:
        return settings.oidc_jwks_url
    issuer = _normalize_issuer(settings.oidc_issuer)
    if issuer is None:
        raise OidcConfigurationError("OIDC issuer is required when JWKS URL is not configured.")
    return f"{issuer}/.well-known/jwks.json"


def _get_nested_claim(claims: Mapping[str, Any], path: str) -> Any:
    current: Any = claims
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return None
        current = current[part]
    return current


def _normalize_role_values(value: Any) -> tuple[str, ...]:
    if value is None:
        return normalize_roles(())
    if isinstance(value, str):
        return normalize_roles(role.strip() for role in value.split(",") if role.strip())
    if isinstance(value, Sequence) and not isinstance(value, (bytes, bytearray, str)):
        return normalize_roles(str(role) for role in value)
    return normalize_roles((str(value),))


def _map_claims_to_principal(claims: Mapping[str, Any], settings: Settings) -> Principal:
    user_id = _get_nested_claim(claims, settings.oidc_user_id_claim)
    workspace_id = _get_nested_claim(claims, settings.oidc_workspace_claim)
    roles = _normalize_role_values(_get_nested_claim(claims, settings.oidc_roles_claim))

    if user_id is None:
        raise OidcAuthenticationError(
            f"Missing required user-id claim '{settings.oidc_user_id_claim}'."
        )
    if workspace_id is None:
        raise OidcAuthenticationError(
            f"Missing required workspace claim '{settings.oidc_workspace_claim}'."
        )

    try:
        parsed_workspace_id = UUID(str(workspace_id))
    except ValueError as exc:
        raise OidcAuthenticationError("OIDC workspace claim must be a UUID.") from exc

    return Principal(
        user_id=str(user_id),
        workspace_id=parsed_workspace_id,
        roles=list(roles),
    )


JwtDecoder = Callable[..., Mapping[str, Any]]


@dataclass(slots=True)
class OidcPrincipalResolver:
    settings: Settings
    jwt_decoder: JwtDecoder = jwt.decode
    jwks_client_factory: Callable[[str], PyJWKClient] = PyJWKClient
    _jwks_client: PyJWKClient | None = field(default=None, init=False, repr=False)

    def _ensure_auth_enabled(self) -> None:
        if not self.settings.auth_enabled:
            raise OidcConfigurationError("OIDC authentication is disabled.")
        if self.settings.oidc_issuer is None:
            raise OidcConfigurationError("OIDC issuer must be configured.")
        if self.settings.oidc_audience is None:
            raise OidcConfigurationError("OIDC audience must be configured.")

    def _get_jwks_client(self) -> PyJWKClient:
        if self._jwks_client is None:
            self._jwks_client = self.jwks_client_factory(build_jwks_url(self.settings))
        return self._jwks_client

    def extract_token(self, request: Request) -> str:
        authorization = request.headers.get("Authorization")
        if authorization:
            scheme, _, token = authorization.partition(" ")
            if scheme.lower() == "bearer" and token.strip():
                return token.strip()

        if self.settings.auth_session_enabled:
            session_token = request.cookies.get(self.settings.auth_session_cookie_name)
            if session_token:
                return session_token

        raise OidcAuthenticationError("Missing bearer token or session cookie.")

    def verify_token(self, token: str) -> Principal:
        self._ensure_auth_enabled()

        try:
            signing_key = self._get_jwks_client().get_signing_key_from_jwt(token)
            claims = self.jwt_decoder(
                token,
                signing_key.key,
                algorithms=list(self.settings.oidc_algorithms),
                audience=self.settings.oidc_audience,
                issuer=_normalize_issuer(self.settings.oidc_issuer),
                leeway=self.settings.oidc_clock_skew_seconds,
                options={"require": list(self.settings.oidc_required_claims)},
            )
        except (InvalidTokenError, PyJWKClientError, ValueError) as exc:
            raise OidcAuthenticationError("Unable to validate OIDC token.") from exc

        return _map_claims_to_principal(claims, self.settings)

    def resolve_request_principal(self, request: Request) -> Principal:
        return self.verify_token(self.extract_token(request))
