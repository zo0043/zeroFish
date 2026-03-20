# P1 Backlog

## Reliability & Operations

1. Add Dockerfiles for API, web, and worker; extend `docker-compose.staging.yml` to run full stack in containers.
2. Add health/readiness probes for API and worker orchestration loops.
3. Add alert-ready observability dashboards for SSE failure rates and operation retry churn.

## Testing & Quality

1. Add Playwright e2e suites for:
   - advice approve/reject path
   - audit timeline navigation
   - operation lifecycle (start/progress/completion)
2. Add contract drift CI gate that diffs generated contracts against committed outputs.
3. Add nightly long-run replay/activity stress job.

## Product Hardening

1. Replace placeholder demo assumptions in scripts with fixture seeding pipeline.
2. Add richer policy-driven permission matrix tests across workspace boundaries.
3. Expand audit filters and pagination UX to support high-volume events.
