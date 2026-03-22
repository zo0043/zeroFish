from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
from typing import Any
from datetime import datetime, timezone

from app.core.config import Settings
from app.infrastructure.auth.principal import Principal


class AuthResolutionError(ValueError):
    pass


def resolve_principal(
    *,
    settings: Settings,
    authorization: str | None,
    session_payload: str | None,
    session_signature: str | None = None,
) -> Principal | None:
    if authorization:
        token = _extract_bearer_token(authorization)
        claims = _parse_jwt_claims(token)
        _validate_hs256_signature(token=token, secret=settings.oidc_client_secret)
        _validate_oidc_claims(claims=claims, settings=settings)
        return _principal_from_claims(claims)

    if session_payload:
        claims = _parse_session_claims(
            session_payload,
            session_signature=session_signature,
            secret=settings.auth_session_secret,
        )
        return _principal_from_claims(claims)

    return None


def _extract_bearer_token(authorization: str) -> str:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthResolutionError("authorization header must use bearer scheme")
    return token.strip()


def _parse_jwt_claims(token: str) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) != 3:
        raise AuthResolutionError("token must be a compact JWT")

    payload = _decode_b64url_json(parts[1])
    if not isinstance(payload, dict):
        raise AuthResolutionError("token payload must be a JSON object")
    return payload


def _validate_hs256_signature(*, token: str, secret: str | None) -> None:
    if not secret:
        raise AuthResolutionError("oidc client secret is required for bearer token validation")

    encoded_header, encoded_payload, encoded_signature = token.split(".")
    header = _decode_b64url_json(encoded_header)
    if not isinstance(header, dict) or header.get("alg") != "HS256":
        raise AuthResolutionError("only HS256 bearer tokens are supported")

    signing_input = f"{encoded_header}.{encoded_payload}".encode("utf-8")
    expected_signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    expected_encoded = base64.urlsafe_b64encode(expected_signature).decode("utf-8").rstrip("=")
    if not hmac.compare_digest(expected_encoded, encoded_signature):
        raise AuthResolutionError("token signature validation failed")


def _validate_oidc_claims(*, claims: dict[str, Any], settings: Settings) -> None:
    if settings.oidc_issuer_url:
        token_issuer = claims.get("iss")
        if token_issuer != settings.oidc_issuer_url:
            raise AuthResolutionError("token issuer does not match configured OIDC issuer")

    if settings.oidc_audience:
        token_audience = claims.get("aud")
        if isinstance(token_audience, list):
            if settings.oidc_audience not in token_audience:
                raise AuthResolutionError("token audience does not include configured OIDC audience")
        elif token_audience != settings.oidc_audience:
            raise AuthResolutionError("token audience does not match configured OIDC audience")

    now = int(datetime.now(timezone.utc).timestamp())
    exp = claims.get("exp")
    if exp is not None:
        if not isinstance(exp, (int, float)) or int(exp) <= now:
            raise AuthResolutionError("token has expired")

    nbf = claims.get("nbf")
    if nbf is not None:
        if not isinstance(nbf, (int, float)) or int(nbf) > now:
            raise AuthResolutionError("token is not yet valid")


def _parse_session_claims(
    session_payload: str,
    *,
    session_signature: str | None,
    secret: str | None,
) -> dict[str, Any]:
    _validate_session_signature(session_payload, session_signature=session_signature, secret=secret)
    try:
        raw = json.loads(session_payload)
    except json.JSONDecodeError as exc:
        raise AuthResolutionError("session payload must be valid JSON") from exc
    if not isinstance(raw, dict):
        raise AuthResolutionError("session payload must decode to an object")
    return raw


def _validate_session_signature(payload: str, *, session_signature: str | None, secret: str | None) -> None:
    if not secret:
        raise AuthResolutionError("session secret is required for session payload validation")
    if not session_signature:
        raise AuthResolutionError("session signature is required")
    expected_signature = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_signature, session_signature):
        raise AuthResolutionError("session signature validation failed")


def _principal_from_claims(claims: dict[str, Any]) -> Principal:
    user_id = claims.get("sub") or claims.get("user_id")
    if not isinstance(user_id, str) or not user_id:
        raise AuthResolutionError("principal claim set is missing a valid user identifier")

    workspace_id = claims.get("workspace_id")
    if not isinstance(workspace_id, str) or not workspace_id:
        raise AuthResolutionError("principal claim set is missing a valid workspace identifier")

    roles = claims.get("roles")
    if not isinstance(roles, list) or not roles:
        raise AuthResolutionError("principal claim set is missing at least one role")

    payload: dict[str, Any] = {
        "user_id": user_id,
        "workspace_id": workspace_id,
        "roles": roles,
    }
    if "attributes" in claims:
        attributes = claims["attributes"]
        if not isinstance(attributes, dict):
            raise AuthResolutionError("principal attributes must be a JSON object")
        payload["attributes"] = {str(key): str(value) for key, value in attributes.items()}

    try:
        return Principal.model_validate(payload)
    except Exception as exc:
        raise AuthResolutionError("principal claims failed contract validation") from exc


def _decode_b64url_json(value: str) -> Any:
    decoded = _decode_b64url_bytes(value)
    try:
        return json.loads(decoded.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AuthResolutionError("token segment is not valid JSON") from exc


def _decode_b64url_bytes(value: str) -> bytes:
    padded = value + "=" * (-len(value) % 4)
    try:
        return base64.urlsafe_b64decode(padded)
    except (binascii.Error, ValueError) as exc:
        raise AuthResolutionError("token segment is not valid base64url") from exc
