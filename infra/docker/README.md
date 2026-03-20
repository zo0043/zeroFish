# Local Infrastructure

This directory contains the local development dependency stack for zeroFish.

## Services

- `postgres`: primary system-of-record database
- `redis`: cache and future queue/event coordination
- `temporal`: workflow orchestration runtime
- `temporal-ui`: workflow inspection UI
- `minio`: S3-compatible object storage

## Start

```bash
docker compose -f infra/docker/docker-compose.yml up -d
```

## Stop

```bash
docker compose -f infra/docker/docker-compose.yml down
```

## Staging dependency stack

For rehearsal/demo environments, use:

```bash
docker compose -f infra/docker/docker-compose.staging.yml up -d
docker compose -f infra/docker/docker-compose.staging.yml down
```
