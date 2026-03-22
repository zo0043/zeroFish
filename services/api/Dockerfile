FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY services/api/pyproject.toml services/api/README.md ./
COPY services/api/app ./app
COPY services/api/alembic.ini ./alembic.ini
COPY services/api/alembic ./alembic
COPY services/api/scripts ./scripts

RUN python -m pip install --no-cache-dir .

EXPOSE 8000

CMD ["/bin/sh", "-lc", "python -m alembic -c alembic.ini upgrade head && PYTHONPATH=/app python scripts/seed_group_templates.py --scope global && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
