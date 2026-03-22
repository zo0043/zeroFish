# event-engine-api

FastAPI API service for zeroFish.

## Wave 0 Runtime Contract

- API 与 Worker 共享同一组核心环境变量：`DATABASE_URL`、`REDIS_URL`、`TEMPORAL_*`
- API 兼容读取 `API_DATABASE_URL` 与 `API_TEMPORAL_*` 作为回退
- `.env` 会在配置读取时自动加载（根目录优先）
- Task 0 固定种子身份：`reviewer@example.com`（workspace slug `ws_demo`，workspace id `00000000-0000-0000-0000-000000000001`）与 `outsider@example.com`（非该 workspace）

## Install

```bash
python -m pip install -e '.[dev]'
```

## Run

```bash
uvicorn app.main:app --reload
```

推荐先在仓库根目录执行：

```bash
just bootstrap
```

## Migrations

```bash
alembic upgrade head
```

## Seed Group Templates

```bash
PYTHONPATH=. python scripts/seed_group_templates.py --scope global
```

等价的根目录命令：

```bash
just bootstrap
```

## Test

```bash
python -m pytest
```

## Lint

```bash
python -m ruff check .
```
