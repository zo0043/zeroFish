# event-engine-api

FastAPI API service for zeroFish.

## Install

```bash
python -m pip install -e '.[dev]'
```

## Run

```bash
uvicorn app.main:app --reload
```

## Migrations

```bash
alembic upgrade head
```

## Seed Group Templates

```bash
PYTHONPATH=. python scripts/seed_group_templates.py --scope global
```

## Test

```bash
python -m pytest
```

## Lint

```bash
python -m ruff check .
```
