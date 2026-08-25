import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_topic_module_exposes_ready_overview(client: TestClient) -> None:
    response = client.get("/api/v1/topics/overview")

    assert response.status_code == 200
    assert response.json() == {"module": "topic-decision", "status": "ready"}


def test_material_module_exposes_ready_overview(client: TestClient) -> None:
    response = client.get("/api/v1/materials/overview")

    assert response.status_code == 200
    assert response.json() == {"module": "material-library", "status": "ready"}
