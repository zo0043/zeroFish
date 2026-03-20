# P0 Acceptance Report

Date: 2026-03-20  
Branch: `sisyphus/p0-closeout-contract-first`

## Scope Covered

- API governance hardening (auth/RBAC/workspace/audit path)
- SSE reliability and event stream invalidation behavior
- Worker replay/activity contract suites
- Web approval/audit/workbench integration flows
- CI and staging-operability artifacts (`justfile`, CI workflow, load/e2e scripts)

## Verification Evidence

- Worker suites:
  - `PYTHONPATH=services/workflow-worker python3 -m pytest services/workflow-worker/tests/test_workflow_replay.py services/workflow-worker/tests/test_activity_contracts.py services/workflow-worker/tests/test_workflow_foundations.py services/workflow-worker/tests/test_activity_foundations.py`
  - Result: `26 passed`
- Web DAL suites:
  - `npm exec --yes pnpm -- --dir apps/web exec vitest run src/server/dal/audit.test.ts src/server/dal/operation.test.ts src/server/dal/workbench.test.ts src/server/dal/dashboard.test.ts`
  - Result: `10 passed`
- Web hook/page regression batch:
  - `npm exec --yes pnpm -- --dir apps/web exec vitest run src/hooks/use-event-stream.test.tsx src/hooks/use-operation-stream.test.tsx src/components/risk/AdviceApprovalPanelClient.test.tsx src/app/events/[eventId]/audit/page.test.tsx src/app/events/[eventId]/workbench/page.test.tsx src/app/providers.test.tsx src/app/layout.test.tsx src/middleware.test.ts src/lib/sse/events.test.ts`
  - Result: `25 passed`

## Artifacts Added

- `scripts/load/api-smoke.sh`
- `scripts/load/workbench-read.sh`
- `scripts/e2e/demo-flow.sh`
- `scripts/e2e/demo-checklist.md`
- `infra/docker/docker-compose.staging.yml`
- `infra/README.md`

## Sign-off Notes

- Local environment uses Python 3.11 in this session; worker package metadata requires 3.12 for editable install. Tests were run via `PYTHONPATH` fallback and passed.
- CI now defines dedicated worker dependency installation and test execution under Python 3.12.
