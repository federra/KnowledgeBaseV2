from pathlib import Path

import yaml


def test_compose_defines_the_three_runtime_services() -> None:
    root = Path(__file__).resolve().parents[2]
    compose_path = root / "infra/compose/docker-compose.yml"

    compose = yaml.safe_load(compose_path.read_text(encoding="utf-8"))

    assert set(compose["services"]) == {"postgres", "backend", "frontend"}
    assert compose["services"]["backend"]["depends_on"]["postgres"]["condition"] == (
        "service_healthy"
    )
    assert "knowledge-postgres-data" in compose["volumes"]
