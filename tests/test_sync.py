import uuid
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

from app.db import station_global_id

def post_sync(path, json):
    payload = json.copy()
    # Existing tests model sequential create/delete, not duplicate version allocation.
    payload["payload"] = {**payload["payload"], "_meta": {
        "global_id": station_global_id(payload["entity_code"]),
        "origin_node": payload["origin_node"],
        "version": 2 if payload["operation_type"] == "DELETE" else 1,
        "writer": payload["origin_node"],
        "event_id": payload["operation_id"],
    }}
    return client.post(path, json=payload)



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
    initial_total = (
        initial_status["pending_count"] + initial_status["delivered_count"]
    )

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

    # Outbox should have recorded 2 operations (one for node2 and one for node3).
    # We assert total durable outbox rows rather than only "pending" because
    # delivery state is a separate concern from recording the outbox event.
    new_status = client.get("/sync/status").json()
    new_total = new_status["pending_count"] + new_status["delivered_count"]
    assert new_total >= initial_total + 2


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
    res1 = post_sync("/sync/apply", json=sync_payload)
    assert res1.status_code == 200
    assert res1.json()["status"] == "applied"
    assert res1.json()["operation_id"] == op_id

    # Verify that the station is in database
    get_res = client.get("/stations")
    codes = [s["station_code"] for s in get_res.json()]
    assert station_code in codes

    # 2. Duplicate delivery (same operation_id) - MUST BE IDEMPOTENT (no error, already_applied)
    res2 = post_sync("/sync/apply", json=sync_payload)
    assert res2.status_code == 200
    assert res2.json()["status"] == "already_applied"
    assert res2.json()["operation_id"] == op_id


def test_sync_apply_delete() -> None:
    # First create a station via apply
    op_id_create = str(uuid.uuid4())
    station_code = f"To-Be-Deleted-{uuid.uuid4().hex[:6]}"
    post_sync(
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
    del_res = post_sync(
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



def test_simulated_network_isolation_keeps_local_working_and_blocks_sync() -> None:
    # Enter simulated network partition.
    isolate = client.post("/simulation/isolation", json={"enabled": True})
    assert isolate.status_code == 200
    assert isolate.json()["network_isolated"] is True

    health = client.get("/health").json()
    assert health["network_mode"] == "isolated"
    assert health["database"] == "ok"

    nodes = client.get("/nodes/status").json()
    self_node = next(node for node in nodes["nodes"] if node["is_self"])
    assert self_node["status"] == "isolated"

    # Local CRUD must continue while the node is isolated.
    station_code = f"Offline-Local-{uuid.uuid4().hex[:6]}"
    create = client.post(
        "/stations",
        json={
            "station_code": station_code,
            "connector_type": "CCS",
            "status": "free",
            "max_power_kw": 100,
        },
    )
    assert create.status_code == 201

    station_id = create.json()["id"]
    assert client.get(f"/stations/{station_id}").status_code == 200

    # Inbound replication is unavailable while network-isolated.
    blocked = post_sync(
        "/sync/apply",
        json={
            "operation_id": str(uuid.uuid4()),
            "origin_node": "node2",
            "target_node": "node1",
            "entity_type": "station",
            "entity_code": f"Blocked-{uuid.uuid4().hex[:6]}",
            "operation_type": "UPSERT",
            "payload": {
                "connector_type": "Type 2",
                "status": "free",
                "max_power_kw": 22,
            },
        },
    )
    assert blocked.status_code == 503

    # Reconnect. The endpoint immediately attempts to flush pending outbox rows.
    reconnect = client.post("/simulation/isolation", json={"enabled": False})
    assert reconnect.status_code == 200
    assert reconnect.json()["network_isolated"] is False
    assert client.get("/health").json()["network_mode"] == "connected"

    client.delete(f"/stations/{station_id}")
