from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from uuid import uuid4

TRACE_REQUEST_ID_HEADER = "X-Request-ID"
TRACE_CORRELATION_ID_HEADER = "X-Correlation-ID"
TRACE_ID_HEADER = "X-Trace-ID"

_request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
_correlation_id_var: ContextVar[str | None] = ContextVar("correlation_id", default=None)
_trace_id_var: ContextVar[str | None] = ContextVar("trace_id", default=None)


@dataclass(frozen=True, slots=True)
class TraceContext:
    request_id: str
    correlation_id: str
    trace_id: str

    def as_headers(self) -> dict[str, str]:
        return {
            TRACE_REQUEST_ID_HEADER: self.request_id,
            TRACE_CORRELATION_ID_HEADER: self.correlation_id,
            TRACE_ID_HEADER: self.trace_id,
        }


def _new_trace_id() -> str:
    return uuid4().hex


def _resolve_trace_context(headers: dict[str, str] | None = None) -> TraceContext:
    incoming_headers = headers or {}
    request_id = incoming_headers.get(TRACE_REQUEST_ID_HEADER) or _new_trace_id()
    correlation_id = incoming_headers.get(TRACE_CORRELATION_ID_HEADER) or request_id
    trace_id = incoming_headers.get(TRACE_ID_HEADER) or _new_trace_id()
    return TraceContext(
        request_id=request_id,
        correlation_id=correlation_id,
        trace_id=trace_id,
    )


def get_trace_context() -> TraceContext | None:
    request_id = _request_id_var.get()
    correlation_id = _correlation_id_var.get()
    trace_id = _trace_id_var.get()
    if request_id is None or correlation_id is None or trace_id is None:
        return None
    return TraceContext(
        request_id=request_id,
        correlation_id=correlation_id,
        trace_id=trace_id,
    )


@contextmanager
def bind_trace_context(headers: dict[str, str] | None = None):
    context = _resolve_trace_context(headers)
    request_token: Token[str | None] = _request_id_var.set(context.request_id)
    correlation_token: Token[str | None] = _correlation_id_var.set(context.correlation_id)
    trace_token: Token[str | None] = _trace_id_var.set(context.trace_id)
    try:
        yield context
    finally:
        _request_id_var.reset(request_token)
        _correlation_id_var.reset(correlation_token)
        _trace_id_var.reset(trace_token)
