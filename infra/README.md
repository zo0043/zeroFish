# Infrastructure runbook

This directory now contains two compose baselines:

- `infra/docker/docker-compose.yml` for the dependency-only local baseline that powers `just staging-up`
- `infra/docker/docker-compose.staging.yml` for a fuller staging reference that includes API, worker, and web service entries plus the same core dependencies

## What is currently canonical

The repo command surface remains the source of truth:

- `just staging-up`
- `just staging-smoke`
- `just bootstrap`
- `just test-api`
- `just test-worker`
- `just test-web`

Task 12 does not replace those commands. It adds release artifacts and a staging reference file that matches the current stack and route assumptions.

## Local dependency baseline

Use this when you want the same dependency stack that CI expects today:

```bash
docker compose -f infra/docker/docker-compose.yml up -d
docker compose -f infra/docker/docker-compose.yml ps
```

Expected services:

- `postgres`
- `redis`
- `temporal`
- `temporal-ui`
- `minio`

## Staging reference baseline

Use this when you want one compose file that shows how the repo can be wired together for a staging-style local rehearsal:

```bash
docker compose -f infra/docker/docker-compose.staging.yml config
docker compose -f infra/docker/docker-compose.staging.yml --profile full-stack up -d
```

The staging file intentionally stays close to the current repo state:

- it mounts the checked-out repo into generic Python and Node images because the repo does not yet ship service Dockerfiles
- it installs runtime dependencies at container start
- it keeps the same seeded identities and workspace contract from `.env.example`
- it should be treated as a reference baseline, not as a production deployment recipe

## Verification flow

1. Copy `.env.example` to `.env`.
2. Bring up the dependency stack or the full-stack profile.
3. Run `bash scripts/load/api-smoke.sh`.
4. Run `bash scripts/load/workbench-read.sh`.
5. Follow `scripts/e2e/demo-flow.md` and check off `scripts/e2e/demo-checklist.md`.

## Known local blockers to keep in mind

- Some harnesses still lack `just`.
- Some harnesses still lack `corepack`.
- Local host Node 18 is not sufficient for the current Next.js build requirement.
- The tracked Playwright specs exist, but browser execution still depends on a local `@playwright/test` setup in `apps/web`.

Those blockers belong in closeout and issue docs. They should not be hidden when reporting staging status.
