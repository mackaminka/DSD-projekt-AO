from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_get_stations() -> None:
    response = client.get("/stations")
    assert response.status_code == 200
    stations = response.json()
    assert isinstance(stations, list)
    assert len(stations) >= 2

    codes = [s["station_code"] for s in stations]
    assert "OC Central Ultra" in codes
    assert "Landererova Normal" in codes


def test_get_single_station() -> None:
    # Existing station 1
    response = client.get("/stations/1")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1
    assert data["station_code"] == "OC Central Ultra"

    # Non-existing station
    not_found = client.get("/stations/999999")
    assert not_found.status_code == 404


def test_create_station() -> None:
    import uuid
    code = f"Eurovea Supercharger {uuid.uuid4().hex[:6]}"
    payload = {
        "station_code": code,
        "connector_type": "CCS / 300kW",
        "status": "free",
        "max_power_kw": 300,
    }
    response = client.post("/stations", json=payload)
    assert response.status_code == 201
    created = response.json()
    assert created["id"] > 0
    assert created["station_code"] == code
    assert created["connector_type"] == "CCS / 300kW"
    assert created["status"] == "free"
    assert created["max_power_kw"] == 300
    client.delete(f"/stations/{created['id']}")


def test_update_station_status() -> None:
    # Update station 1 to 'charging'
    update_payload = {"status": "charging"}
    response = client.patch("/stations/1/status", json=update_payload)
    assert response.status_code == 200
    updated = response.json()
    assert updated["id"] == 1
    assert updated["status"] == "charging"

    # Verify via GET
    get_res = client.get("/stations/1")
    assert get_res.json()["status"] == "charging"

    # Non-existing station update
    not_found = client.patch("/stations/999999/status", json=update_payload)
    assert not_found.status_code == 404


def test_delete_station() -> None:
    # Create temporary station to delete
    create_res = client.post(
        "/stations",
        json={
            "station_code": "Temporary Station",
            "connector_type": "Type 2",
            "status": "offline",
            "max_power_kw": 11,
        },
    )
    temp_id = create_res.json()["id"]

    # Delete it
    del_res = client.delete(f"/stations/{temp_id}")
    assert del_res.status_code == 200

    # Ensure it's gone
    get_res = client.get(f"/stations/{temp_id}")
    assert get_res.status_code == 404


def test_dashboard_endpoint() -> None:
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "BranchDesk • Nabíjacie Stanice" in response.text
    assert "Stavový panel" in response.text
    assert "Izolovať uzol" in response.text
    assert "theme-node1" in response.text
    assert "/simulation/isolation" in response.text


def test_nodes_status_endpoint() -> None:
    response = client.get("/nodes/status")
    assert response.status_code == 200
    data = response.json()
    assert "current_node_id" in data
    assert "nodes" in data
    assert len(data["nodes"]) == 3
    node_ids = [n["id"] for n in data["nodes"]]
    assert "node1" in node_ids
    assert "node2" in node_ids
    assert "node3" in node_ids

