set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

bootstrap:
    @echo "Install pnpm and uv if they are not available, then run the project-specific setup commands."

docker-up:
    docker compose -f infra/docker/docker-compose.yml up -d

docker-down:
    docker compose -f infra/docker/docker-compose.yml down

dev-api:
    cd services/api && uvicorn app.main:app --reload

dev-web:
    pnpm --dir apps/web dev

dev-worker:
    cd services/workflow-worker && python -m app.main

gen-contracts:
    pnpm --dir packages/contracts generate

lint-api:
    cd services/api && python -m ruff check .

test-api:
    cd services/api && python -m pytest

