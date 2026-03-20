# zeroFish tracing baseline

This directory documents the **current** observability baseline for zeroFish P0. It is intentionally small: request correlation first, full OpenTelemetry pipeline later.

## What is implemented now

### API

Files:
- `services/api/app/infrastructure/observability/tracing.py`
- `services/api/app/main.py`

Behavior:
- Every FastAPI request gets a `request_id`, `correlation_id`, and `trace_id`.
- The API preserves incoming `X-Request-ID`, `X-Correlation-ID`, and `X-Trace-ID` headers when provided.
- The API returns those values in response headers for downstream debugging.

Headers:
- `X-Request-ID`
- `X-Correlation-ID`
- `X-Trace-ID`

### Workflow worker

Files:
- `services/workflow-worker/app/observability/tracing.py`
- `services/workflow-worker/app/main.py`

Behavior:
- Worker startup initializes a runtime trace context.
- The context currently covers:
  - `trace_id`
  - `correlation_id`
  - `service_name`
  - `task_queue`
- This is a bootstrap seam for later workflow/activity instrumentation.

### Web

Files:
- `apps/web/src/lib/telemetry/tracing.ts`

Behavior:
- The frontend has a minimal utility to create browser trace metadata.
- The helper can merge the trace headers into outgoing fetch requests.
- It is not wired into every DAL or interaction yet; it exists as the canonical entrypoint for later adoption.

## Local verification

### API smoke

```bash
cd services/api
/home/zo0043/github/zeroFish/.venv/bin/python -m pytest tests/test_tracing_smoke.py tests/test_healthz.py -q
```

Expected:
- requests without incoming trace headers still receive all three response headers
- requests with incoming trace headers preserve those values

### Worker smoke

```bash
cd services/workflow-worker
/home/zo0043/github/zeroFish/.venv/bin/python -m pytest tests/test_worker_runtime.py -q
```

Expected:
- worker runtime initializes trace context before client/worker startup

### Web smoke

```bash
cd apps/web
/home/zo0043/github/zeroFish/apps/web/node_modules/.bin/vitest run src/lib/telemetry/tracing.test.ts
```

Expected:
- browser trace helper creates a stable request/correlation/trace tuple
- helper merges headers into outgoing request headers

## Staging guidance

For the current P0 scope, staging should treat these IDs as the primary correlation mechanism across services.

Recommended usage:
- propagate `X-Request-ID` from ingress if present
- preserve `X-Correlation-ID` across API → workflow → outbox → SSE boundaries where possible
- expose `X-Trace-ID` in logs and debugging output

## Not implemented yet

This baseline does **not** yet include:
- OTLP exporter wiring
- metrics pipeline
- structured log shipping
- distributed tracing across Temporal activities
- frontend automatic navigation/click instrumentation

Those are follow-up layers on top of this request/correlation baseline.
