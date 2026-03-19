from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi


def _contract_path() -> Path:
    return Path(__file__).resolve().parents[3] / "openapi-v1-initial.yaml"


def load_contract_openapi(app: FastAPI) -> dict[str, Any]:
    if app.openapi_schema is not None:
        return app.openapi_schema

    contract_path = _contract_path()
    if contract_path.exists():
        with contract_path.open("r", encoding="utf-8") as handle:
            app.openapi_schema = yaml.safe_load(handle)
            return app.openapi_schema

    app.openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    return app.openapi_schema
