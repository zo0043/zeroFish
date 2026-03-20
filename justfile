set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

bootstrap:
    @echo "Run 'corepack enable && corepack pnpm install --frozen-lockfile', then install Python dependencies for the API and worker."

docker-up:
    docker compose -f infra/docker/docker-compose.yml up -d

docker-down:
    docker compose -f infra/docker/docker-compose.yml down

dev-api:
    cd services/api && uvicorn app.main:app --reload

dev-web:
    corepack pnpm --dir apps/web dev

dev-worker:
    cd services/workflow-worker && python -m app.main

gen-contracts:
    corepack pnpm --dir packages/contracts generate

lint-api:
    cd services/api && python -m ruff check .

test-api:
    cd services/api && python -m pytest

test-worker:
    PYTHONPATH=services/workflow-worker python3 -m pytest services/workflow-worker/tests

test-web:
    npm exec --yes pnpm -- --dir apps/web test

build-web:
    npm exec --yes pnpm -- --dir apps/web build

typecheck-web:
    npm exec --yes pnpm -- --dir apps/web typecheck

test-all:
    just test-api
    just test-worker
    just test-web

staging-up:
    docker compose -f infra/docker/docker-compose.staging.yml up -d

staging-down:
    docker compose -f infra/docker/docker-compose.staging.yml down

staging-api-smoke:
    bash scripts/load/api-smoke.sh

staging-workbench-read:
    bash scripts/load/workbench-read.sh
