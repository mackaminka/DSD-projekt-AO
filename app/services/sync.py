from datetime import datetime, timezone
import json
import os
from typing import Any
import uuid

import httpx
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.db import get_db_connection
from app.models.sync import SyncOperationPayload
from app.simulation import is_network_isolated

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
    connection: Connection | None = None,
) -> list[str]:
    """Store outbox operations for peer nodes.

    When a connection is supplied, the outbox rows participate in the caller's
    transaction together with the business change.
    """
    peers = [node for node in ALL_NODES if node != origin_node]
    now_iso = datetime.now(timezone.utc).isoformat()
    op_ids: list[str] = []

    owns_connection = connection is None
    conn = connection or get_db_connection()

    try:
        for peer in peers:
            op_id = str(uuid.uuid4())
            op_ids.append(op_id)

            conn.execute(
                text(
                    """
                    INSERT INTO sync_outbox (
                        operation_id, origin_node, target_node, entity_type,
                        entity_code, operation_type, payload, status,
                        created_at, attempt_count
                    )
                    VALUES (
                        :operation_id, :origin_node, :target_node, :entity_type,
                        :entity_code, :operation_type, :payload, 'pending',
                        :created_at, 0
                    )
                    """
                ),
                {
                    "operation_id": op_id,
                    "origin_node": origin_node,
                    "target_node": peer,
                    "entity_type": "station",
                    "entity_code": entity_code,
                    "operation_type": operation_type,
                    "payload": json.dumps(payload),
                    "created_at": now_iso,
                },
            )

        if owns_connection:
            conn.commit()
    finally:
        if owns_connection:
            conn.close()

    return op_ids


def apply_incoming_sync(op: SyncOperationPayload) -> dict[str, Any]:
    """Apply an incoming sync operation idempotently."""
    now_iso = datetime.now(timezone.utc).isoformat()

    with get_db_connection() as conn:
        existing = conn.execute(
            text(
                """
                SELECT operation_id
                FROM applied_operations
                WHERE operation_id = :operation_id
                """
            ),
            {"operation_id": op.operation_id},
        ).scalar_one_or_none()

        if existing:
            return {
                "status": "already_applied",
                "operation_id": op.operation_id,
                "message": "Operation already applied previously (idempotent skip).",
            }

        if op.operation_type == "UPSERT":
            station_code = op.entity_code
            connector_type = op.payload.get("connector_type", "Unknown")
            status_val = op.payload.get("status", "free")
            max_power_kw = int(op.payload.get("max_power_kw", 50))

            station_id = conn.execute(
                text(
                    """
                    SELECT id
                    FROM charging_stations
                    WHERE station_code = :station_code
                    """
                ),
                {"station_code": station_code},
            ).scalar_one_or_none()

            if station_id is not None:
                conn.execute(
                    text(
                        """
                        UPDATE charging_stations
                        SET connector_type = :connector_type,
                            status = :status,
                            max_power_kw = :max_power_kw
                        WHERE station_code = :station_code
                        """
                    ),
                    {
                        "connector_type": connector_type,
                        "status": status_val,
                        "max_power_kw": max_power_kw,
                        "station_code": station_code,
                    },
                )
            else:
                conn.execute(
                    text(
                        """
                        INSERT INTO charging_stations (
                            station_code, connector_type, status, max_power_kw
                        )
                        VALUES (
                            :station_code, :connector_type, :status, :max_power_kw
                        )
                        """
                    ),
                    {
                        "station_code": station_code,
                        "connector_type": connector_type,
                        "status": status_val,
                        "max_power_kw": max_power_kw,
                    },
                )

        elif op.operation_type == "DELETE":
            conn.execute(
                text(
                    """
                    DELETE FROM charging_stations
                    WHERE station_code = :station_code
                    """
                ),
                {"station_code": op.entity_code},
            )

        conn.execute(
            text(
                """
                INSERT INTO applied_operations (
                    operation_id, origin_node, operation_type, applied_at
                )
                VALUES (
                    :operation_id, :origin_node, :operation_type, :applied_at
                )
                """
            ),
            {
                "operation_id": op.operation_id,
                "origin_node": op.origin_node,
                "operation_type": op.operation_type,
                "applied_at": now_iso,
            },
        )
        conn.commit()

    return {
        "status": "applied",
        "operation_id": op.operation_id,
        "message": f"Operation {op.operation_type} applied successfully.",
    }


async def flush_outbox() -> dict[str, int]:
    """Attempt to deliver all pending operations to online peer nodes."""
    peer_urls = get_peer_urls()

    with get_db_connection() as conn:
        pending_rows = conn.execute(
            text(
                """
                SELECT operation_id, origin_node, target_node, entity_type,
                       entity_code, operation_type, payload, attempt_count
                FROM sync_outbox
                WHERE status = 'pending'
                ORDER BY created_at ASC
                """
            )
        ).mappings().all()

    if not pending_rows:
        return {"delivered": 0, "failed": 0, "total_pending": 0}

    if is_network_isolated():
        return {
            "delivered": 0,
            "failed": len(pending_rows),
            "total_pending": len(pending_rows),
        }

    distinct_targets = {row["target_node"] for row in pending_rows}
    online_peers: set[str] = set()

    async with httpx.AsyncClient(timeout=0.25) as probe_client:
        for target in distinct_targets:
            base_url = peer_urls.get(target)
            if not base_url:
                continue

            try:
                response = await probe_client.get(f"{base_url}/health")
                if response.status_code == 200:
                    health_data = response.json()
                    if health_data.get("network_mode") != "isolated":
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
                failed_count += 1
                with get_db_connection() as conn:
                    conn.execute(
                        text(
                            """
                            UPDATE sync_outbox
                            SET attempt_count = attempt_count + 1,
                                last_error = :last_error
                            WHERE operation_id = :operation_id
                            """
                        ),
                        {
                            "last_error": "Target node offline / unreachable",
                            "operation_id": op_id,
                        },
                    )
                    conn.commit()
                continue

            sync_body = {
                "operation_id": op_id,
                "origin_node": row["origin_node"],
                "target_node": target_node,
                "entity_type": row["entity_type"],
                "entity_code": row["entity_code"],
                "operation_type": row["operation_type"],
                "payload": json.loads(row["payload"]),
            }

            try:
                response = await client.post(
                    f"{target_base_url}/sync/apply",
                    json=sync_body,
                )
                if response.status_code not in (200, 201):
                    raise RuntimeError(
                        f"HTTP {response.status_code}: {response.text[:100]}"
                    )

                with get_db_connection() as conn:
                    conn.execute(
                        text(
                            """
                            UPDATE sync_outbox
                            SET status = 'delivered',
                                attempt_count = attempt_count + 1,
                                last_error = NULL
                            WHERE operation_id = :operation_id
                            """
                        ),
                        {"operation_id": op_id},
                    )
                    conn.commit()
                delivered_count += 1
            except Exception as exc:
                failed_count += 1
                with get_db_connection() as conn:
                    conn.execute(
                        text(
                            """
                            UPDATE sync_outbox
                            SET attempt_count = attempt_count + 1,
                                last_error = :last_error
                            WHERE operation_id = :operation_id
                            """
                        ),
                        {
                            "last_error": str(exc)[:250],
                            "operation_id": op_id,
                        },
                    )
                    conn.commit()

    return {
        "delivered": delivered_count,
        "failed": failed_count,
        "total_pending": len(pending_rows) - delivered_count,
    }


def get_sync_status(current_node: str) -> dict[str, Any]:
    """Return pending, delivered, and applied synchronization statistics."""
    with get_db_connection() as conn:
        pending_count = conn.execute(
            text("SELECT COUNT(*) FROM sync_outbox WHERE status = 'pending'")
        ).scalar_one()
        delivered_count = conn.execute(
            text("SELECT COUNT(*) FROM sync_outbox WHERE status = 'delivered'")
        ).scalar_one()
        applied_count = conn.execute(
            text("SELECT COUNT(*) FROM applied_operations")
        ).scalar_one()

        recent_pending = [
            dict(row)
            for row in conn.execute(
                text(
                    """
                    SELECT operation_id, target_node, entity_code,
                           operation_type, created_at, attempt_count, last_error
                    FROM sync_outbox
                    WHERE status = 'pending'
                    ORDER BY created_at DESC
                    LIMIT 10
                    """
                )
            ).mappings().all()
        ]

    return {
        "current_node": current_node,
        "pending_count": pending_count,
        "delivered_count": delivered_count,
        "applied_count": applied_count,
        "pending_operations": recent_pending,
    }
