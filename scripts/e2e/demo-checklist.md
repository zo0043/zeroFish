# P0 demo checklist

Use this during the live demo or rehearsal. Every item maps to the current P0 route and API surface that is already tracked in the repo.

## Runtime and auth

- [ ] `.env` exists and matches `.env.example`.
- [ ] Dependency stack is running via `just staging-up` or `docker compose -f infra/docker/docker-compose.yml up -d`.
- [ ] API is reachable at `/healthz`.
- [ ] Reviewer session is seeded as `reviewer@example.com` with workspace id `00000000-0000-0000-0000-000000000001`, workspace slug `ws_demo`, and role `risk_manager`.

## Operator path

- [ ] Create event request returns `202 Accepted` with `event_id`, `operation_id`, and `workflow_id`.
- [ ] Operation polling shows the intake request was accepted, or the environment-specific blocker is recorded.
- [ ] `/events/{eventId}` renders the dashboard.
- [ ] `/events/{eventId}/workbench` renders the workbench.
- [ ] Workbench shows `Reaction grid`.
- [ ] Workbench shows `Pricing state`.
- [ ] Workbench shows `Market impact priorities`.
- [ ] Workbench shows `Current recommendations`.
- [ ] Reviewer can see `Approve` and `Reject` controls.
- [ ] Evidence attach request returns `202 Accepted`.
- [ ] Replay request yields a reviewable operation id.
- [ ] `/operations/{operationId}` shows `Workflow linkage` and `Continue the workflow`.
- [ ] Advice approval changes visible review state to `approved`.
- [ ] `/events/{eventId}/audit` shows `Version references`.
- [ ] `/events/{eventId}/audit` shows `Action log`.

## Negative path

- [ ] Outsider session does not see approval controls on the workbench.
- [ ] Outsider session cannot read `/events/{eventId}/audit`.

## Evidence to retain

- [ ] Event creation request and response payloads
- [ ] Replay request and response payloads
- [ ] Operation status snapshot
- [ ] Audit page screenshot or captured HTML
- [ ] Any blocked step, with the exact command or route and error text
