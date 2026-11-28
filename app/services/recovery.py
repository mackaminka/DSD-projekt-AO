"""Recover versions that both peers still have after a local database rollback."""

import asyncio
import logging
import os
import uuid

import httpx

from app.models.sync import SyncOperationPayload
from app.services.sync import (
    ALL_NODES,
    apply_incoming_sync,
    get_manifest,
    get_peer_urls,
    manifest_checksum,
    version_key,
)
from app.simulation import is_network_isolated

logger = logging.getLogger(__name__)


def ready_manifest(manifest: dict, node: str) -> bool:
    return (
        manifest.get("node_id") == node
        and manifest.get("network_mode") == "connected"
        and manifest.get("integrity_ok") is True
        and manifest.get("pending_operations") == 0
    )


async def read_peer(client: httpx.AsyncClient, node: str, url: str) -> dict:
    try:
        response = await client.get(f"{url}/sync/manifest")
        response.raise_for_status()
        snapshot = response.json()
    except (httpx.HTTPError, ValueError):
        return {}
    return snapshot if isinstance(snapshot, dict) and ready_manifest(snapshot, node) else {}


def repair_operations(local: dict, first: dict, second: dict) -> list[SyncOperationPayload]:
    for snapshot in (first, second):
        rows = snapshot["records"]
        if manifest_checksum(rows) != snapshot["checksum"]:
            raise ValueError(f"Invalid checksum from {snapshot['node_id']}")

    local_rows = {row["station_code"]: row for row in local["records"]}
    second_rows = {row["station_code"]: row for row in second["records"]}
    operations = []
    for row in first["records"]:
        code = row["station_code"]
        current = local_rows.get(code)
        if row != second_rows.get(code) or row["version"] < 1:
            continue
        if current is not None and version_key(row) <= version_key(current):
            continue

        meta = {key: row[key] for key in ("global_id", "origin_node", "version", "writer", "event_id")}
        payload = {"_meta": meta}
        if not row["deleted"]:
            payload.update({key: row[key] for key in ("connector_type", "status", "max_power_kw")})
        operations.append(SyncOperationPayload(
            operation_id=str(uuid.uuid4()),
            origin_node=row["writer"],
            target_node=local["node_id"],
            entity_code=code,
            operation_type="DELETE" if row["deleted"] else "UPSERT",
            payload=payload,
        ))
    return operations


async def reconcile_replica() -> int:
    """Restore only versions corroborated by both connected, drained peers."""
    node = os.getenv("NODE_ID")
    if node not in ALL_NODES or is_network_isolated():
        return 0

    urls = get_peer_urls()
    peers = [peer for peer in ALL_NODES if peer != node]
    async with httpx.AsyncClient(timeout=3.0, trust_env=False) as client:
        first, second = await asyncio.gather(*(read_peer(client, peer, urls[peer]) for peer in peers))
    if not (first and second) or is_network_isolated():
        return 0

    local = await asyncio.to_thread(get_manifest, node)
    if not ready_manifest(local, node) or local["checksum"] in (first["checksum"], second["checksum"]):
        return 0

    repaired = 0
    for operation in repair_operations(local, first, second):
        if is_network_isolated():
            break
        # Reuse the normal version check and transaction against the live database.
        result = await asyncio.to_thread(apply_incoming_sync, operation)
        if result["status"] == "applied":
            repaired += 1
            logger.info("Recovered %s %s on %s from matching peer versions",
                        operation.operation_type, operation.entity_code, node)
    return repaired
