from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_reports_service_status() -> None:
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"service": "knowledge-base-api", "status": "ok"}
