import asyncio
from copy import deepcopy
from uuid import uuid4

import httpx

from app.db import init_db, station_global_id
from app.models.sync import SyncOperationPayload
from app.services import recovery
from app.services.sync import apply_incoming_sync, get_manifest, manifest_checksum


def test_recovery_requires_two_matching_peers_and_preserves_tombstone(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'repair.db').as_posix()}")
    monkeypatch.setenv("NODE_ID", "node2")
    for node in ("node1", "node2", "node3"):
        monkeypatch.setenv(node.upper() + "_URL", f"http://{node}")
    init_db()
    code = "repair-tombstone"
    meta = {
        "global_id": station_global_id(code), "origin_node": "node2",
        "version": 1, "writer": "node2", "event_id": str(uuid4()),
    }
    apply_incoming_sync(SyncOperationPayload(
        operation_id=str(uuid4()), origin_node="node2", target_node="node2",
        entity_code=code, operation_type="UPSERT",
        payload={"_meta": meta, "connector_type": "CCS", "status": "free", "max_power_kw": 50},
    ))
    old = get_manifest("node2")
    new = deepcopy(old)
    tombstone = next(row for row in new["records"] if row["station_code"] == code)
    tombstone.update(version=2, event_id=str(uuid4()), deleted=True,
                     connector_type=None, status=None, max_power_kw=None)
    new.update(checksum=manifest_checksum(new["records"]),
               record_count=new["record_count"] - 1, tombstone_count=new["tombstone_count"] + 1)
    snapshots = {"node1": new, "node3": old}

    def peer_manifest(request):
        node = request.url.host
        assert request.url.path == "/sync/manifest"
        return httpx.Response(200, json={**snapshots[node], "node_id": node})

    client = httpx.AsyncClient
    transport = httpx.MockTransport(peer_manifest)
    monkeypatch.setattr(recovery.httpx, "AsyncClient", lambda **opts: client(transport=transport, **opts))

    assert asyncio.run(recovery.reconcile_replica()) == 0
    assert get_manifest("node2")["checksum"] == old["checksum"]
    snapshots["node3"] = {**new, "pending_operations": 1}
    assert asyncio.run(recovery.reconcile_replica()) == 0
    snapshots["node3"] = new
    assert asyncio.run(recovery.reconcile_replica()) == 1
    assert get_manifest("node2")["checksum"] == new["checksum"]
    snapshots.update(node1=old, node3=old)
    assert asyncio.run(recovery.reconcile_replica()) == 0
    assert get_manifest("node2")["checksum"] == new["checksum"]
