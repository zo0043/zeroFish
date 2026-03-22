FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY services/workflow-worker/pyproject.toml services/workflow-worker/README.md ./
COPY services/workflow-worker/app ./app

RUN python -m pip install --no-cache-dir .

CMD ["python", "-m", "app.main"]
