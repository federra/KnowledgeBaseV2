import json
from pathlib import Path

from scripts.export_openapi import render_openapi

from app.main import app


def test_openapi_export_is_deterministic_application_json() -> None:
    assert json.loads(render_openapi()) == app.openapi()


def test_openapi_snapshot_matches_the_running_application() -> None:
    root = Path(__file__).resolve().parents[2]
    snapshot_path = root / "contracts/openapi/openapi.json"

    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))

    assert snapshot == app.openapi()
