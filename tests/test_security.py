import uuid
from fastapi.testclient import TestClient
from app.db import station_global_id
from app.main import app


def test_optional_sync_secret(monkeypatch):
    monkeypatch.setenv("SYNC_TOKEN","test-only-secret")
    code = "Auth-" + uuid.uuid4().hex
    body = {"operation_id":str(uuid.uuid4()),"origin_node":"node2","target_node":"node1",
            "entity_code":code,"operation_type":"UPSERT",
            "payload":{"connector_type":"CCS","status":"free","max_power_kw":50,
                       "_meta":{"global_id":station_global_id(code),"origin_node":"node2","version":1,"writer":"node2","event_id":str(uuid.uuid4())}}}
    client = TestClient(app)
    assert client.post("/sync/apply",json=body).status_code == 401
    assert client.post("/sync/apply",json=body,headers={"X-BranchDesk-Sync":"wrong"}).status_code == 401
    assert client.post("/sync/apply",json=body,headers={"X-BranchDesk-Sync":"test-only-secret"}).status_code == 200
