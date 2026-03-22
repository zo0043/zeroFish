# event-engine-workflow-worker

Temporal worker runtime for zeroFish.

This service owns workflow orchestration. Durable control flow belongs in workflows, and all
database, network, cache, and model side effects belong in activities.

Current runtime registers:

- `event-intake`
- `event-replay`
- `event-lifecycle`
- `experiment-run`

The current slice includes real workflow/activity wiring for intake, replay, lifecycle, experiment dispatch, outbox emission, and projection refresh support.

## Run

```bash
python -m app.main
```

推荐先在仓库根目录执行：

```bash
just bootstrap
```

## Environment

- `TEMPORAL_HOST`
- `TEMPORAL_NAMESPACE`
- `TEMPORAL_TASK_QUEUE`
- `DATABASE_URL`
- `REDIS_URL`

Worker 在 Wave 0 下会自动加载 `.env`（根目录优先），并兼容 `API_DATABASE_URL`、`API_REDIS_URL` 与 `API_TEMPORAL_*` 回退变量，以保持与 API 的运行时合同一致。
