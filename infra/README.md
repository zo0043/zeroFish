# Infrastructure Overview

Infra assets for local and staging environments live under `infra/`.

- Local dependency stack: `infra/docker/docker-compose.yml`
- Staging dependency stack: `infra/docker/docker-compose.staging.yml`
- Telemetry notes: `infra/otel/README.md`

## Quick Commands

```bash
docker compose -f infra/docker/docker-compose.yml up -d
docker compose -f infra/docker/docker-compose.staging.yml up -d
```

Use `just staging-up` / `just staging-down` for the staging compose lifecycle.
