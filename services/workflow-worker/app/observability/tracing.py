from __future__ import annotations

from contextvars import ContextVar, Token
from dataclasses import dataclass
from uuid import uuid4

from app.config import WorkerSettings

_worker_trace_context: ContextVar[WorkerTraceContext | None] = ContextVar(
    "worker_trace_context",
    default=None,
)


@dataclass(frozen=True, slots=True)
class WorkerTraceContext:
    trace_id: str
    correlation_id: str
    service_name: str
    task_queue: str


def _new_trace_id() -> str:
    return uuid4().hex


def begin_worker_trace(
    settings: WorkerSettings,
    *,
    correlation_id: str | None = None,
    service_name: str = "workflow-worker",
) -> tuple[WorkerTraceContext, Token[WorkerTraceContext | None]]:
    context = WorkerTraceContext(
        trace_id=_new_trace_id(),
        correlation_id=correlation_id or _new_trace_id(),
        service_name=service_name,
        task_queue=settings.temporal_task_queue,
    )
    token = _worker_trace_context.set(context)
    return context, token


def get_worker_trace_context() -> WorkerTraceContext | None:
    return _worker_trace_context.get()


def reset_worker_trace(token: Token[WorkerTraceContext | None]) -> None:
    _worker_trace_context.reset(token)
