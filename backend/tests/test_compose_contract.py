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


def test_postgres_is_local_only_and_uses_environment_credentials() -> None:
    root = Path(__file__).resolve().parents[2]
    compose_path = root / "infra/compose/docker-compose.yml"
    postgres = yaml.safe_load(compose_path.read_text(encoding="utf-8"))["services"]["postgres"]

    assert postgres["ports"] == ["127.0.0.1:5432:5432"]
    assert postgres["environment"]["POSTGRES_PASSWORD"] == "${POSTGRES_PASSWORD}"
