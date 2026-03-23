set shell := ["bash", "-eu", "-o", "pipefail", "-c"]
set dotenv-load := true

bootstrap:
    corepack enable
    corepack pnpm install --frozen-lockfile
    python -m pip install -e 'services/api[dev]'
    python -m pip install -e services/workflow-worker
    python -m alembic -c services/api/alembic.ini upgrade head
    PYTHONPATH=services/api python services/api/scripts/seed_group_templates.py --scope global
    PYTHONPATH=services/api python services/api/scripts/seed_demo_event.py
    corepack pnpm contracts:generate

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

test-db:
    cd services/api && python -m pytest tests/db -q

test-worker:
    cd services/workflow-worker && python -m pytest

test-web:
    corepack pnpm --dir apps/web test

typecheck-web:
    corepack pnpm --dir apps/web typecheck

install-web-browsers:
    corepack pnpm web:e2e:install

test-e2e:
    corepack pnpm web:e2e

staging-up:
    docker compose -f infra/docker/docker-compose.yml up -d

staging-smoke:
    services="$(docker compose -f infra/docker/docker-compose.yml ps --services --filter status=running)" && for service in postgres redis temporal temporal-ui minio; do [[ " ${services} " == *" ${service} "* ]] || { printf 'staging-smoke: expected running service %s\n' "${service}" >&2; exit 1; }; done

ci-p0:
    just test-db
    just test-api
    just test-worker
    just typecheck-web
    just test-web
    corepack pnpm contracts:generate && git diff --exit-code packages/contracts
    just test-e2e
