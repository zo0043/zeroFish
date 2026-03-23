from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import HTTPException
from starlette.requests import Request

import app.core.config as api_config
from app.api.dependencies import get_current_principal
from app.core.config import get_settings


@pytest.mark.asyncio
async def test_wave0_runtime_contract_smoke_enforces_bootstrap_assumptions(monkeypatch: pytest.MonkeyPatch) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    env_example = repo_root / ".env.example"
    justfile = repo_root / "justfile"

    assert env_example.is_file(), "Wave 0 runtime smoke requires root .env.example"
    assert justfile.is_file(), "Wave 0 runtime smoke requires root justfile"

    env_template = env_example.read_text(encoding="utf-8")
    for required_key in (
        "DATABASE_URL=",
        "REDIS_URL=",
        "TEMPORAL_HOST=",
        "TEMPORAL_NAMESPACE=",
        "TEMPORAL_TASK_QUEUE=",
        "AUTH_ALLOW_STUB_PRINCIPAL=false",
        "AUTH_SESSION_SECRET=",
        "DEMO_WORKSPACE_SLUG=ws_demo",
        "DEMO_REVIEWER_EMAIL=reviewer@example.com",
        "DEMO_OUTSIDER_EMAIL=outsider@example.com",
    ):
        assert required_key in env_template, f"Missing required runtime contract key: {required_key}"

    assert "AUTH_SESSION_SECRET=local-session-secret" not in env_template

    just_commands = justfile.read_text(encoding="utf-8")
    for command in ("bootstrap:", "test-api:", "test-worker:", "test-web:", "staging-up:", "staging-smoke:"):
        assert command in just_commands, f"Missing canonical command in justfile: {command}"
    assert "services/api/scripts/seed_demo_event.py" in just_commands

    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/zerofish")
    monkeypatch.setenv("TEMPORAL_HOST", "127.0.0.1:7233")
    monkeypatch.setenv("TEMPORAL_NAMESPACE", "default")
    monkeypatch.setenv("TEMPORAL_TASK_QUEUE", "event-engine")
    monkeypatch.setenv("DEMO_REVIEWER_EMAIL", "reviewer@example.com")
    monkeypatch.setenv("DEMO_WORKSPACE_SLUG", "ws_demo")
    monkeypatch.setenv("DEMO_WORKSPACE_ID", "00000000-0000-0000-0000-000000000001")
    monkeypatch.setenv("DEMO_OUTSIDER_EMAIL", "outsider@example.com")
    monkeypatch.setenv("AUTH_ALLOW_STUB_PRINCIPAL", "false")

    api_config._ENV_LOADED = False
    get_settings.cache_clear()
    settings = get_settings()

    assert settings.database_url.endswith("/zerofish")
    assert settings.temporal_host == "127.0.0.1:7233"

    request = Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/",
            "raw_path": b"/",
            "query_string": b"",
            "headers": [],
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
        }
    )

    with pytest.raises(HTTPException) as excinfo:
        await get_current_principal(request)

    assert settings.auth_allow_stub_principal is False
    assert excinfo.value.status_code == 401
    assert excinfo.value.detail == "authentication required"
