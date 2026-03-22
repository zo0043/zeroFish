from __future__ import annotations

from pathlib import Path

import yaml

from app.main import app


def test_custom_openapi_matches_declared_contract_title():
    root_dir = Path(__file__).resolve().parents[3]
    contract_path = root_dir / "openapi-v1-initial.yaml"
    expected = yaml.safe_load(contract_path.read_text())
    actual = app.openapi()

    assert actual["info"]["title"] == expected["info"]["title"]
    assert actual["info"]["version"] == expected["info"]["version"]


def test_attach_evidence_contract_includes_manual_entries():
    schema = app.openapi()["components"]["schemas"]["AttachEvidenceRequest"]

    assert "manual_entries" in schema["properties"]
    assert "required" not in schema or "evidence_ids" not in schema.get("required", [])


def test_create_event_contract_allows_omitting_initial_evidence_ids():
    schema = app.openapi()["components"]["schemas"]["CreateEventRequest"]

    assert schema["required"] == ["title", "kind"]
    assert "initial_evidence_ids" in schema["properties"]
    assert "minItems" not in schema["properties"]["initial_evidence_ids"]
