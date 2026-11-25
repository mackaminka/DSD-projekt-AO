from fastapi.testclient import TestClient
from app.main import app


def test_delete_dialog_does_not_interpolate_station_name():
    html = TestClient(app).get("/dashboard").text
    assert 'id="delete-dialog"' in html
    assert 'data-delete-id=' in html
    assert 'deleteDialog.showModal()' in html
    assert 'onclick="deleteStation' not in html
    assert 'confirm(`Naozaj' not in html


def test_delete_station_with_apostrophe():
    client = TestClient(app)
    created = client.post("/stations", json={"station_code": "They're testing deletion", "connector_type": "CCS", "status": "free", "max_power_kw": 50})
    assert created.status_code == 201
    station_id = created.json()["id"]
    assert client.delete(f"/stations/{station_id}").status_code == 200
    assert client.get(f"/stations/{station_id}").status_code == 404
