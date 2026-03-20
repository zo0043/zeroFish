# Known Issues

## Environment Constraints

1. **Python version mismatch in some local shells**
   - Symptom: `pip install -e services/workflow-worker` fails on Python 3.11 due to `requires-python >=3.12`.
   - Impact: local editable worker install may fail depending on host.
   - Mitigation: use Python 3.12, or run tests with `PYTHONPATH=services/workflow-worker` fallback.

2. **Corepack/pnpm availability is host-dependent**
   - Symptom: `corepack` and `pnpm` can be absent from PATH.
   - Impact: local web test/build scripts fail until package runner is available.
   - Mitigation: install via Corepack or run through `npm exec --yes pnpm -- ...`.

## Product/Technical Follow-up

1. **Staging compose currently provisions dependencies only**
   - API/web/worker runtime containers are not yet defined due to missing service Dockerfiles.
   - Follow-up: add Dockerfiles and service definitions for full in-compose app runtime.

2. **E2E script is smoke-oriented**
   - `scripts/e2e/demo-flow.sh` validates key reads and connectivity, not full browser automation.
   - Follow-up: add Playwright suites for end-to-end approval/audit/operation paths.
