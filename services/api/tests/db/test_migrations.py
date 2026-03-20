from __future__ import annotations

import importlib.util
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

SERVICE_DIR = Path(__file__).resolve().parents[2]
MIGRATION_PATH = SERVICE_DIR / "alembic" / "versions" / "20260318_0002_analysis_evidence_read_models.py"
VERSIONS_DIR = SERVICE_DIR / "alembic" / "versions"
SCHEMA_TRANSLATE_MAP = {
    "event_core": None,
    "scenario": None,
    "audit": None,
    "evidence": None,
    "analysis": None,
    "advice": None,
    "read_models": None,
}


def _script_directory() -> ScriptDirectory:
    config = Config(str(SERVICE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_DIR / "alembic"))
    return ScriptDirectory.from_config(config)


def _load_migration_module(filename: str):
    spec = importlib.util.spec_from_file_location(filename.removesuffix(".py"), VERSIONS_DIR / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_sprint_2_revision_is_current_head() -> None:
    script = _script_directory()
    assert script.get_current_head() == "20260318_0002"


def test_sprint_2_migration_declares_required_tables() -> None:
    content = MIGRATION_PATH.read_text(encoding="utf-8")
    for table_name in (
        "evidence_items",
        "evidence_claims",
        "evidence_claim_relations",
        "baseline_context_snapshots",
        "group_templates",
        "group_state_snapshots",
        "group_reactions",
        "pricing_state_assessments",
        "market_impacts",
        "advice_cards",
        "audit_logs",
        "outbox_events",
        "event_dashboard_projection",
        "event_workbench_projection",
    ):
        assert f'"{table_name}"' in content


def test_migrations_upgrade_and_downgrade_round_trip() -> None:
    migration_0001 = _load_migration_module("20260317_0001_core_event_records.py")
    migration_0002 = _load_migration_module("20260318_0002_analysis_evidence_read_models.py")

    engine = create_engine("sqlite:///:memory:")
    connection = engine.connect().execution_options(schema_translate_map=SCHEMA_TRANSLATE_MAP)
    context = MigrationContext.configure(connection)

    with Operations.context(context):
        migration_0001.upgrade()
        migration_0002.upgrade()

    tables_after_upgrade = set(inspect(connection).get_table_names())
    assert {
        "events",
        "event_versions",
        "scenario_branches",
        "operations",
        "evidence_items",
        "group_templates",
        "advice_cards",
        "outbox_events",
        "event_dashboard_projection",
        "event_workbench_projection",
    }.issubset(tables_after_upgrade)

    with Operations.context(context):
        migration_0002.downgrade()

    tables_after_downgrade = set(inspect(connection).get_table_names())
    assert "evidence_items" not in tables_after_downgrade
    assert "event_dashboard_projection" not in tables_after_downgrade
    assert {"events", "event_versions", "scenario_branches", "operations"} <= tables_after_downgrade

    with Operations.context(context):
        migration_0001.downgrade()

    assert inspect(connection).get_table_names() == []
    connection.close()


def test_migrations_can_upgrade_to_head_after_downgrade_and_repeat_without_errors(tmp_path, monkeypatch) -> None:
    from app.core.config import get_settings

    database_path = tmp_path / "migration-repeat.db"
    database_url = f"sqlite+aiosqlite:///{database_path}"
    monkeypatch.setenv("API_DATABASE_URL", database_url)
    get_settings.cache_clear()

    config = Config(str(SERVICE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_DIR / "alembic"))

    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")

    engine = create_engine(f"sqlite:///{database_path}")
    connection = engine.connect().execution_options(schema_translate_map=SCHEMA_TRANSLATE_MAP)
    tables_after_reupgrade = set(inspect(connection).get_table_names())
    assert {
        "events",
        "event_versions",
        "scenario_branches",
        "operations",
        "outbox_events",
        "event_dashboard_projection",
        "event_workbench_projection",
    }.issubset(tables_after_reupgrade)

    command.upgrade(config, "head")

    tables_after_repeat_upgrade = set(inspect(connection).get_table_names())
    assert tables_after_repeat_upgrade == tables_after_reupgrade

    connection.close()
    get_settings.cache_clear()
