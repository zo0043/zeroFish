# Demo Checklist (P0)

Use this checklist during staging/demo runs.

## Preconditions

- `docker compose -f infra/docker/docker-compose.staging.yml up -d` is healthy
- API is reachable at `${BASE_URL:-http://127.0.0.1:8000}`
- Workspace header value is known (`WORKSPACE_ID`)
- Optional: one existing event id for workbench walkthrough (`EVENT_ID`)

## Walkthrough

1. Run base smoke:
   - `bash scripts/load/api-smoke.sh`
2. Run full scripted flow:
   - `bash scripts/e2e/demo-flow.sh`
3. If `EVENT_ID` is available, verify workbench projection and stream handshake:
   - `EVENT_ID=<uuid> bash scripts/load/workbench-read.sh`
4. Open Temporal UI (`http://127.0.0.1:8233`) and confirm workers can poll queue.
5. Open web app (`http://127.0.0.1:3000`) and verify:
   - Dashboard renders
   - Event detail renders
   - Workbench renders branch/group/pricing sections
   - Audit tab loads and paginates

## Exit Criteria

- All scripts return exit code 0
- No 5xx responses from API in logs
- No unhandled runtime errors in browser console during walkthrough
