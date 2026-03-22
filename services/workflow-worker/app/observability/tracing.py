from __future__ import annotations

from collections.abc import Mapping
from contextvars import ContextVar, Token
from uuid import uuid4

CORRELATION_ID_FIELD = "correlation_id"

_correlation_id_ctx: ContextVar[str | None] = ContextVar("worker_correlation_id", default=None)


def _normalize_correlation_id(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    return normalized or None


def _as_correlation_candidate(value: object | None) -> str | None:
    if isinstance(value, str):
        return value
    return None


def create_correlation_id() -> str:
    return uuid4().hex


def get_correlation_id() -> str | None:
    return _correlation_id_ctx.get()


def resolve_correlation_id(candidate: str | None = None) -> str:
    normalized_candidate = _normalize_correlation_id(candidate)
    if normalized_candidate is not None:
        return normalized_candidate

    existing = get_correlation_id()
    if existing is not None:
        return existing

    created = create_correlation_id()
    _correlation_id_ctx.set(created)
    return created


def set_correlation_id(correlation_id: str | None) -> Token[str | None]:
    return _correlation_id_ctx.set(_normalize_correlation_id(correlation_id))


def reset_correlation_id(token: Token[str | None]) -> None:
    _correlation_id_ctx.reset(token)


def bind_correlation_id_from_payload(payload: Mapping[str, object]) -> tuple[str, Token[str | None]]:
    correlation_id = resolve_correlation_id(_as_correlation_candidate(payload.get(CORRELATION_ID_FIELD)))
    return correlation_id, set_correlation_id(correlation_id)


def with_correlation_payload(payload: dict[str, object]) -> dict[str, object]:
    raw_correlation_id = payload.get(CORRELATION_ID_FIELD)
    correlation_id = resolve_correlation_id(_as_correlation_candidate(raw_correlation_id))
    if raw_correlation_id == correlation_id:
        return payload
    return {
        **payload,
        CORRELATION_ID_FIELD: correlation_id,
    }
