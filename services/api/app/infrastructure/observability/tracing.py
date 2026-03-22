from __future__ import annotations

import re
from contextvars import ContextVar, Token
from uuid import uuid4

from fastapi import Request

CORRELATION_ID_HEADER = "X-Correlation-ID"
_TRACEPARENT_HEADER = "traceparent"
_TRACEPARENT_RE = re.compile(r"^[\da-f]{2}-([\da-f]{32})-[\da-f]{16}-[\da-f]{2}$", re.IGNORECASE)

_correlation_id_ctx: ContextVar[str | None] = ContextVar("correlation_id", default=None)


def _normalize_correlation_id(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    return normalized or None


def _extract_trace_id_from_traceparent(value: str | None) -> str | None:
    if value is None:
        return None
    match = _TRACEPARENT_RE.match(value.strip())
    if match is None:
        return None
    trace_id = match.group(1).lower()
    if trace_id == "0" * 32:
        return None
    return trace_id


def create_correlation_id() -> str:
    return uuid4().hex


def resolve_request_correlation_id(request: Request) -> str:
    header_value = _normalize_correlation_id(request.headers.get(CORRELATION_ID_HEADER))
    if header_value is not None:
        return header_value

    traceparent_value = _extract_trace_id_from_traceparent(request.headers.get(_TRACEPARENT_HEADER))
    if traceparent_value is not None:
        return traceparent_value

    return create_correlation_id()


def get_correlation_id() -> str | None:
    return _correlation_id_ctx.get()


def ensure_correlation_id() -> str:
    current = get_correlation_id()
    if current is not None:
        return current
    created = create_correlation_id()
    _correlation_id_ctx.set(created)
    return created


def set_correlation_id(correlation_id: str | None) -> Token[str | None]:
    return _correlation_id_ctx.set(_normalize_correlation_id(correlation_id))


def reset_correlation_id(token: Token[str | None]) -> None:
    _correlation_id_ctx.reset(token)
