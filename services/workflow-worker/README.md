# event-engine-workflow-worker

Temporal worker runtime for zeroFish.

This service owns workflow orchestration. Durable control flow belongs in workflows, and all
database, network, cache, and model side effects belong in activities.

Current runtime registers:

- `event-intake`
- `event-replay`
- `event-lifecycle`

The current slice only provides workflow skeletons and startup wiring. Activities will be added
in the next workflow implementation passes.

## Run

```bash
python -m app.main
```

## Environment

- `TEMPORAL_HOST`
- `TEMPORAL_NAMESPACE`
- `TEMPORAL_TASK_QUEUE`
- `DATABASE_URL`
- `REDIS_URL`
