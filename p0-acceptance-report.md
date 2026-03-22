# P0 acceptance report

## Scope of this report

This report closes out Task 12 by recording the current P0 state from repo evidence, tracked test files, canonical commands, and local verification runs. It distinguishes between checks that were executed verbatim and checks that were rerun through equivalent fallback commands because this harness lacks `just` and `corepack`.

## Completed P0 capabilities

- Wave 0 runtime contract exists in `.env.example`, `README.md`, service configs, and `justfile`.
- API auth now resolves a real principal from bearer or session input instead of relying on a hardcoded stub path in normal review environments.
- Backend authorization covers event, branch, advice, operation, and audit surfaces, with denial-path audit behavior added.
- Audit reads, workbench reads, and SSE contracts are implemented with explicit routes and tests.
- Web routes are aligned to the frozen contract, including `/operations/[operationId]` and `/events/[eventId]/audit`.
- Advice approval, audit review, and operation review pages exist in the web app.
- Frontend hook and e2e spec files for workbench, advice approval, and audit plus operation review are present under `apps/web/e2e`.
- Canonical repo orchestration exists through `just bootstrap`, `just staging-up`, `just staging-smoke`, `just test-db`, `just test-api`, `just test-worker`, `just test-web`, and `just test-e2e`.

## Remaining gaps and non-green areas

- Local execution in this harness is still blocked by missing `just` and missing `corepack`, so the full canonical command matrix was not rerun end to end here.
- Local Python is `3.11.6`, while both Python service packages declare `requires-python = ">=3.12"`, so a full fresh-clone bootstrap is not trustworthy in this harness.
- Local web build remains blocked by host Node `18.20.8` while the tracked Next.js version requires Node 20 or newer.
- `apps/web/package.json` now declares `@playwright/test`, but browser execution is still environment-dependent in this harness because dependencies and browsers were not installed locally.
- TypeScript LSP diagnostics remain unavailable in this harness because the TypeScript language server is not installed.

## Demo path status

The tracked demo path is now documented in `scripts/e2e/demo-flow.md` and `scripts/e2e/demo-checklist.md`.

Current path, based on shipped routes and tests:

1. Create event through `POST /api/v1/events`
2. Wait for intake and inspect the accepted operation
3. Open dashboard at `/events/{eventId}`
4. Open workbench at `/events/{eventId}/workbench`
5. Attach evidence and trigger replay through the API
6. Review operation progress at `/operations/{operationId}`
7. Approve advice from the workbench as the reviewer session
8. Review audit output at `/events/{eventId}/audit`

This sequence matches the current route helpers, page implementations, and Playwright specs.

## Verification run for Task 12 artifacts and closeout state

The following checks were executed during closeout:

- shell syntax validation for `scripts/load/api-smoke.sh`
- shell syntax validation for `scripts/load/workbench-read.sh`
- compose parse for `infra/docker/docker-compose.staging.yml`
- focused API auth/runtime regressions: `25 passed`
- focused web auth/workbench/proof regressions: `15 passed`
- backend closeout regression matrix: API DB/API `48 passed`, worker `30 passed`
- expanded frontend regression batch: `31 passed`
- repository grep to confirm Task 12 docs do not contain unfinished marker text

## Evidence-based conclusion

P0 is repo-complete for release artifacts and closeout documentation, but still environment-constrained in this harness.

Reason:

- the command surface, release scripts, demo docs, staging reference compose, and closeout documents now exist in the repo
- the remaining blockers are environment and packaging gaps that remain outside the repo contents themselves in this harness

## Risk conclusion

The repo is ready for final review of P0 artifacts, but any claim of fully green local acceptance must wait for a host with `just`, `corepack`, Node 20+, and a working Playwright installation in `apps/web`.

The same review host should also provide Python 3.12+ so API and worker bootstrap match the declared package contract.
