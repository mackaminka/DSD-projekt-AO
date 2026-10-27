from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["service"] == "BranchDesk"


def test_health_endpoint() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "branchdesk"
    assert payload["node_id"]
    assert payload["database"] == "ok"
    assert payload["database_backend"] == "sqlite"
    assert payload["network_mode"] == "connected"
