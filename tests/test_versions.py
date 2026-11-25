import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.db import station_global_id

client = TestClient(app)


def operation(code, version, writer, kind="UPSERT", value="free", origin="node2"):
    return {"operation_id":str(uuid.uuid4()), "origin_node":writer, "target_node":"node1",
            "entity_type":"station","entity_code":code,"operation_type":kind,
            "payload":{"connector_type":"CCS","status":value,"max_power_kw":50,
                       "_meta":{"global_id":station_global_id(code),"origin_node":origin,
                                "version":version,"writer":writer,"event_id":str(uuid.uuid4())}}}


def send(op):
    r = client.post("/sync/apply", json=op)
    assert r.status_code == 200, r.text
    return r.json()["status"]


def test_tombstone_blocks_old_upsert():
    code = "Tombstone-" + uuid.uuid4().hex
    older = operation(code,1,"node2")
    delete = operation(code,2,"node3","DELETE")
    assert send(delete) == "applied"
    assert send(older) == "stale_ignored"
    assert send(older) == "already_applied"
    assert code not in [s["station_code"] for s in client.get("/stations").json()]
    manifest = client.get("/sync/manifest").json()
    record = next(r for r in manifest["records"] if r["station_code"] == code)
    assert record["deleted"] and record["version"] == 2


def test_concurrent_updates_resolve_by_writer():
    for reverse in (False, True):
        code = "Conflict-" + uuid.uuid4().hex
        low = operation(code,2,"node2",value="charging")
        high = operation(code,2,"node3",value="offline")
        for op in ([high,low] if reverse else [low,high]):
            send(op)
        station = next(s for s in client.get("/stations").json() if s["station_code"] == code)
        assert station["status"] == "offline"
        assert station["global_id"] == station_global_id(code)
        assert station["origin_node"] == "node2"


def test_local_versioning_and_manifest():
    code = "Local-" + uuid.uuid4().hex
    created = client.post("/stations",json={"station_code":code,"connector_type":"CCS","status":"free","max_power_kw":50}).json()
    assert created["version"] == 1 and created["origin_node"] == "node1"
    assert created["global_id"] == station_global_id(code)
    changed = client.patch("/stations/%s/status" % created["id"],json={"status":"charging"}).json()
    assert changed["version"] == 2 and changed["global_id"] == created["global_id"]
    a = client.get("/sync/manifest").json()
    b = client.get("/sync/manifest").json()
    assert a["checksum"] == b["checksum"]
    assert client.delete("/stations/%s" % created["id"]).status_code == 200
    assert client.get("/sync/manifest").json()["checksum"] != a["checksum"]


def test_wrong_replication_target_is_rejected():
    op = operation("Wrong-target-" + uuid.uuid4().hex,1,"node2")
    op["target_node"] = "node3"
    assert client.post("/sync/apply",json=op).status_code == 409
