import uuid
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_sync_status_endpoint() -> None:
    response = client.get("/sync/status")
    assert response.status_code == 200
    data = response.json()
    assert "current_node" in data
    assert "pending_count" in data
    assert "delivered_count" in data
    assert "applied_count" in data
    assert isinstance(data["pending_operations"], list)


def test_outbox_records_operations_on_station_creation() -> None:
    initial_status = client.get("/sync/status").json()
    initial_pending = initial_status["pending_count"]

    # Create a unique station
    station_code = f"Sync-Test-Station-{uuid.uuid4().hex[:6]}"
    res = client.post(
        "/stations",
        json={
            "station_code": station_code,
            "connector_type": "CCS / Ultra-Fast",
            "status": "free",
            "max_power_kw": 150,
        },
    )
    assert res.status_code == 201

    # Outbox should have recorded 2 operations (one for node2 and one for node3)
    new_status = client.get("/sync/status").json()
    assert new_status["pending_count"] >= initial_pending + 2


def test_idempotent_sync_apply() -> None:
    op_id = str(uuid.uuid4())
    station_code = f"Replicated-Station-{uuid.uuid4().hex[:6]}"

    sync_payload = {
        "operation_id": op_id,
        "origin_node": "node2",
        "target_node": "node1",
        "entity_type": "station",
        "entity_code": station_code,
        "operation_type": "UPSERT",
        "payload": {
            "connector_type": "Type 2 / AC",
            "status": "charging",
            "max_power_kw": 22,
        },
    }

    # 1. First delivery - should be applied
    res1 = client.post("/sync/apply", json=sync_payload)
    assert res1.status_code == 200
    assert res1.json()["status"] == "applied"
    assert res1.json()["operation_id"] == op_id

    # Verify that the station is in database
    get_res = client.get("/stations")
    codes = [s["station_code"] for s in get_res.json()]
    assert station_code in codes

    # 2. Duplicate delivery (same operation_id) - MUST BE IDEMPOTENT (no error, already_applied)
    res2 = client.post("/sync/apply", json=sync_payload)
    assert res2.status_code == 200
    assert res2.json()["status"] == "already_applied"
    assert res2.json()["operation_id"] == op_id


def test_sync_apply_delete() -> None:
    # First create a station via apply
    op_id_create = str(uuid.uuid4())
    station_code = f"To-Be-Deleted-{uuid.uuid4().hex[:6]}"
    client.post(
        "/sync/apply",
        json={
            "operation_id": op_id_create,
            "origin_node": "node3",
            "target_node": "node1",
            "entity_type": "station",
            "entity_code": station_code,
            "operation_type": "UPSERT",
            "payload": {
                "connector_type": "CCS",
                "status": "offline",
                "max_power_kw": 50,
            },
        },
    )

    # Now delete via sync apply
    op_id_delete = str(uuid.uuid4())
    del_res = client.post(
        "/sync/apply",
        json={
            "operation_id": op_id_delete,
            "origin_node": "node3",
            "target_node": "node1",
            "entity_type": "station",
            "entity_code": station_code,
            "operation_type": "DELETE",
            "payload": {},
        },
    )
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "applied"

    # Verify station is deleted
    get_res = client.get("/stations")
    codes = [s["station_code"] for s in get_res.json()]
    assert station_code not in codes


def test_sync_flush_endpoint() -> None:
    res = client.post("/sync/flush")
    assert res.status_code == 200
    data = res.json()
    assert "delivered" in data
    assert "failed" in data
    assert "total_pending" in data
