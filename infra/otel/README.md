# Minimal tracing/correlation contract (Task 3)

This directory documents the **minimum** cross-runtime tracing contract for P0 Wave 1.

## Canonical field and header

- Correlation field: `correlation_id`
- HTTP header: `X-Correlation-ID`

## API contract

- API request middleware initializes `correlation_id` from:
  1. `X-Correlation-ID` (preferred)
  2. `traceparent` trace-id (fallback)
  3. generated value (last resort)
- API responses include `X-Correlation-ID`.
- Workflow dispatch payloads include `correlation_id`.

## Worker contract

- Workflow inputs accept optional `correlation_id`.
- Worker binds `correlation_id` to execution context.
- Outbox emit helpers include `correlation_id` in payloads.

## Web contract

- `apps/web/src/lib/telemetry/tracing.ts` provides vendor-neutral helpers to:
  - resolve/generate a correlation id
  - attach `X-Correlation-ID` to outbound headers

## Scope guardrails

- No collector, backend vendor, dashboard, or metrics platform is introduced here.
- This contract is intentionally small so later lanes can attach logs/spans/evidence consistently.
