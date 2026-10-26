from datetime import datetime, timezone
import json
import os
from typing import Any
import uuid

import httpx

from app.db import get_db_connection
from app.models.sync import SyncOperationPayload

ALL_NODES = ["node1", "node2", "node3"]


def get_peer_urls() -> dict[str, str]:
    """Return dictionary of configured URLs for all nodes."""
    return {
        "node1": os.getenv("NODE1_URL", "http://127.0.0.1:8001"),
        "node2": os.getenv("NODE2_URL", "http://127.0.0.1:8002"),
        "node3": os.getenv("NODE3_URL", "http://127.0.0.1:8003"),
    }


def record_outbox_operation(
    origin_node: str,
    entity_code: str,
    operation_type: str,
    payload: dict[str, Any],
) -> list[str]:
    """Record an operation in the outbox for all peer nodes. Returns generated operation IDs."""
    peers = [node for node in ALL_NODES if node != origin_node]
    now_iso = datetime.now(timezone.utc).isoformat()
    op_ids: list[str] = []

    with get_db_connection() as conn:
        cursor = conn.cursor()
        for peer in peers:
            op_id = str(uuid.uuid4())
            op_ids.append(op_id)
            cursor.execute(
                """
                INSERT INTO sync_outbox (
                    operation_id, origin_node, target_node, entity_type,
                    entity_code, operation_type, payload, status, created_at, attempt_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, 0)
                """,
                (
                    op_id,
                    origin_node,
                    peer,
                    "station",
                    entity_code,
                    operation_type,
                    json.dumps(payload),
                    now_iso,
                ),
            )
        conn.commit()

    return op_ids


def apply_incoming_sync(op: SyncOperationPayload) -> dict[str, Any]:
    """Apply an incoming sync operation idempotently.

    If operation_id was already processed, ignore safely and return already_applied.
    """
    now_iso = datetime.now(timezone.utc).isoformat()

    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Idempotency check: Has this operation_id been applied before?
        cursor.execute(
            "SELECT operation_id FROM applied_operations WHERE operation_id = ?",
            (op.operation_id,),
        )
        if cursor.fetchone():
            return {
                "status": "already_applied",
                "operation_id": op.operation_id,
                "message": "Operation already applied previously (idempotent skip).",
            }

        # Apply domain change to charging_stations
        if op.operation_type == "UPSERT":
            station_code = op.entity_code
            connector_type = op.payload.get("connector_type", "Unknown")
            status_val = op.payload.get("status", "free")
            max_power_kw = int(op.payload.get("max_power_kw", 50))

            cursor.execute(
                "SELECT id FROM charging_stations WHERE station_code = ?",
                (station_code,),
            )
            row = cursor.fetchone()
            if row:
                cursor.execute(
                    """
                    UPDATE charging_stations
                    SET connector_type = ?, status = ?, max_power_kw = ?
                    WHERE station_code = ?
                    """,
                    (connector_type, status_val, max_power_kw, station_code),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO charging_stations (station_code, connector_type, status, max_power_kw)
                    VALUES (?, ?, ?, ?)
                    """,
                    (station_code, connector_type, status_val, max_power_kw),
                )

        elif op.operation_type == "DELETE":
            cursor.execute(
                "DELETE FROM charging_stations WHERE station_code = ?",
                (op.entity_code,),
            )

        # Mark operation as applied in applied_operations table
        cursor.execute(
            """
            INSERT INTO applied_operations (operation_id, origin_node, operation_type, applied_at)
            VALUES (?, ?, ?, ?)
            """,
            (op.operation_id, op.origin_node, op.operation_type, now_iso),
        )
        conn.commit()

    return {
        "status": "applied",
        "operation_id": op.operation_id,
        "message": f"Operation {op.operation_type} applied successfully.",
    }


async def flush_outbox() -> dict[str, int]:
    """Attempt to deliver all pending operations in the sync_outbox to online peers."""
    peer_urls = get_peer_urls()

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT operation_id, origin_node, target_node, entity_type,
                   entity_code, operation_type, payload, attempt_count
            FROM sync_outbox
            WHERE status = 'pending'
            ORDER BY created_at ASC
            """
        )
        pending_rows = cursor.fetchall()

    if not pending_rows:
        return {"delivered": 0, "failed": 0, "total_pending": 0}

    # Optimization: Probe online peers first so offline nodes don't cause repetitive timeouts
    distinct_targets = {row["target_node"] for row in pending_rows}
    online_peers: set[str] = set()

    async with httpx.AsyncClient(timeout=0.25) as probe_client:
        for target in distinct_targets:
            base_url = peer_urls.get(target)
            if not base_url:
                continue
            try:
                res = await probe_client.get(f"{base_url}/health")
                if res.status_code == 200:
                    online_peers.add(target)
            except Exception:
                pass

    delivered_count = 0
    failed_count = 0

    async with httpx.AsyncClient(timeout=0.6) as client:
        for row in pending_rows:
            op_id = row["operation_id"]
            target_node = row["target_node"]
            target_base_url = peer_urls.get(target_node)

            if not target_base_url or target_node not in online_peers:
                # Target is currently offline or unreachable
                failed_count += 1
                with get_db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        """
                        UPDATE sync_outbox
                        SET attempt_count = attempt_count + 1, last_error = 'Target node offline / unreachable'
                        WHERE operation_id = ?
                        """,
                        (op_id,),
                    )
                    conn.commit()
                continue

            payload_data = json.loads(row["payload"])
            sync_body = {
                "operation_id": op_id,
                "origin_node": row["origin_node"],
                "target_node": target_node,
                "entity_type": row["entity_type"],
                "entity_code": row["entity_code"],
                "operation_type": row["operation_type"],
                "payload": payload_data,
            }

            try:
                res = await client.post(f"{target_base_url}/sync/apply", json=sync_body)
                if res.status_code in (200, 201):
                    with get_db_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute(
                            """
                            UPDATE sync_outbox
                            SET status = 'delivered', attempt_count = attempt_count + 1, last_error = NULL
                            WHERE operation_id = ?
                            """,
                            (op_id,),
                        )
                        conn.commit()
                    delivered_count += 1
                else:
                    raise Exception(f"HTTP {res.status_code}: {res.text[:100]}")
            except Exception as e:
                failed_count += 1
                with get_db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        """
                        UPDATE sync_outbox
                        SET attempt_count = attempt_count + 1, last_error = ?
                        WHERE operation_id = ?
                        """,
                        (str(e)[:250], op_id),
                    )
                    conn.commit()

    return {
        "delivered": delivered_count,
        "failed": failed_count,
        "total_pending": len(pending_rows) - delivered_count,
    }


def get_sync_status(current_node: str) -> dict[str, Any]:
    """Return summary statistics of pending, delivered, and applied sync operations."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM sync_outbox WHERE status = 'pending'")
        pending_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM sync_outbox WHERE status = 'delivered'")
        delivered_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM applied_operations")
        applied_count = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT operation_id, target_node, entity_code, operation_type, created_at, attempt_count, last_error
            FROM sync_outbox
            WHERE status = 'pending'
            ORDER BY created_at DESC
            LIMIT 10
            """
        )
        recent_pending = [dict(r) for r in cursor.fetchall()]

    return {
        "current_node": current_node,
        "pending_count": pending_count,
        "delivered_count": delivered_count,
        "applied_count": applied_count,
        "pending_operations": recent_pending,
    }
