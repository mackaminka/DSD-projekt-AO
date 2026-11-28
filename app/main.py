import asyncio
import logging
from contextlib import asynccontextmanager
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import httpx
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.api.health import router as health_router
from app.db import get_db_connection, init_db, lock_station_writes
from app.models.simulation import IsolationRequest, IsolationStatus
from app.models.station import StationCreate, StationResponse, StationStatusUpdate
from app.models.sync import SyncApplyResponse, SyncOperationPayload, SyncStatusResponse
from app.services.recovery import reconcile_replica
from app.services.sync import (
    apply_incoming_sync,
    flush_outbox,
    get_sync_status,
    get_manifest,
    get_peer_urls,
    record_outbox_operation,
)
from app.simulation import is_network_isolated, set_network_isolated
from app.security import accepts_sync_token

DASHBOARD_HTML_PATH = PROJECT_ROOT / "app" / "templates" / "dashboard.html"


async def sync_background_worker() -> None:
    """Periodically flush pending outbox operations to online peers."""
    while True:
        try:
            await flush_outbox()
        except Exception:
            logging.getLogger(__name__).exception("Background replication failed")
        await asyncio.sleep(5)


async def recovery_background_worker() -> None:
    """Periodically compare replica versions even when the outbox is empty."""
    while True:
        await asyncio.sleep(15)
        try:
            await reconcile_replica()
        except Exception:
            logging.getLogger(__name__).exception("Replica reconciliation failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Compose waits for a healthy DB, while this retry also protects Swarm
    # deployments where service startup ordering is not guaranteed.
    init_db(max_attempts=30, retry_delay_seconds=1.0)
    workers = (
        asyncio.create_task(sync_background_worker()),
        asyncio.create_task(recovery_background_worker()),
    )
    try:
        yield
    finally:
        for worker in workers:
            worker.cancel()
        await asyncio.gather(*workers, return_exceptions=True)


app = FastAPI(
    title="BranchDesk",
    version="0.6.3",
    description="Distributed system for the DSD semester project.",
    lifespan=lifespan,
)

app.include_router(health_router)


@app.get("/", tags=["system"])
def root(request: Request):
    """Redirect browsers to dashboard; API clients receive JSON metadata."""
    accept = request.headers.get("accept", "")
    if "text/html" in accept and "application/json" not in accept:
        return RedirectResponse(url="/dashboard")

    return {
        "service": "BranchDesk",
        "message": "BranchDesk API is running.",
        "docs": "/docs",
        "dashboard": "/dashboard",
    }


@app.get("/dashboard", response_class=HTMLResponse, tags=["ui"])
def dashboard() -> HTMLResponse:
    """Serve the charging-station and cluster-health dashboard."""
    if DASHBOARD_HTML_PATH.exists():
        return HTMLResponse(
            content=DASHBOARD_HTML_PATH.read_text(encoding="utf-8")
        )
    return HTMLResponse(
        content="<h1>Dashboard file not found.</h1>",
        status_code=500,
    )


@app.get("/nodes/status", tags=["system"])
async def get_nodes_status() -> dict:
    """Return runtime and database status for all three nodes."""
    current_node = os.getenv("NODE_ID", "node1")
    local_isolated = is_network_isolated()
    default_nodes = [
        {
            "id": "node1",
            "name": "Uzol 1 (Node 1)",
            "url": os.getenv("NODE1_URL", "http://127.0.0.1:8001"),
        },
        {
            "id": "node2",
            "name": "Uzol 2 (Node 2)",
            "url": os.getenv("NODE2_URL", "http://127.0.0.1:8002"),
        },
        {
            "id": "node3",
            "name": "Uzol 3 (Node 3)",
            "url": os.getenv("NODE3_URL", "http://127.0.0.1:8003"),
        },
    ]

    db_ok = False
    station_count = 0
    try:
        init_db()
        with get_db_connection() as conn:
            station_count = conn.execute(
                text("SELECT COUNT(*) FROM charging_stations")
            ).scalar_one()
            db_ok = True
    except Exception:
        db_ok = False

    results = []
    async with httpx.AsyncClient(timeout=2.0) as client:
        for node in default_nodes:
            is_self = node["id"] == current_node

            if is_self:
                results.append(
                    {
                        "id": node["id"],
                        "name": node["name"],
                        "url": node["url"],
                        "status": "isolated" if local_isolated else "online",
                        "db_status": "online" if db_ok else "error",
                        "station_count": station_count,
                        "is_self": True,
                        "network_isolated": local_isolated,
                        "message": (
                            f"Sieťovo izolovaný, lokálna DB funguje ({station_count} staníc)"
                            if local_isolated and db_ok
                            else (
                                f"Aktívny uzol (DB pripojená, {station_count} staníc)"
                                if db_ok
                                else "Chyba databázy"
                            )
                        ),
                    }
                )
                continue

            try:
                response = await client.get(f"{node['url']}/health")
                if response.status_code == 200:
                    data = response.json()
                    if data.get("node_id") != node["id"]:
                        raise ValueError("Unexpected peer identity")
                    peer_isolated = data.get("network_mode") == "isolated"
                    results.append(
                        {
                            "id": node["id"],
                            "name": node["name"],
                            "url": node["url"],
                            "status": "isolated" if peer_isolated else "online",
                            "db_status": (
                                "online"
                                if data.get("database") == "ok"
                                else data.get("database", "unknown")
                            ),
                            "station_count": None,
                            "is_self": False,
                            "network_isolated": peer_isolated,
                            "message": (
                                "Sieťovo izolovaný (simulácia)"
                                if peer_isolated
                                else f"Dostupný ({data.get('node_id', 'ok')})"
                            ),
                        }
                    )
                else:
                    results.append(
                        {
                            "id": node["id"],
                            "name": node["name"],
                            "url": node["url"],
                            "status": "error",
                            "db_status": "unknown",
                            "station_count": None,
                            "is_self": False,
                            "message": f"HTTP {response.status_code}",
                        }
                    )
            except Exception:
                results.append(
                    {
                        "id": node["id"],
                        "name": node["name"],
                        "url": node["url"],
                        "status": "offline",
                        "db_status": "offline",
                        "station_count": None,
                        "is_self": False,
                        "message": "Offline (nebeží)",
                    }
                )

    return {"current_node_id": current_node, "nodes": results}


@app.get("/stations", response_model=list[StationResponse], tags=["stations"])
def get_stations() -> list[dict]:
    """Return all charging stations from the local node database."""
    init_db()
    with get_db_connection() as conn:
        rows = conn.execute(
            text(
                """
                SELECT s.id, s.station_code, s.connector_type, s.status, s.max_power_kw,
                       v.global_id,v.origin_node,v.version
                FROM charging_stations s JOIN station_versions v ON s.station_code=v.station_code
                ORDER BY id
                """
            )
        ).mappings().all()

    return [dict(row) for row in rows]


@app.get(
    "/stations/{station_id}",
    response_model=StationResponse,
    tags=["stations"],
)
def get_station(station_id: int) -> dict:
    """Return a single charging station by ID."""
    init_db()
    with get_db_connection() as conn:
        row = conn.execute(
            text(
                """
                SELECT s.id, s.station_code, s.connector_type, s.status, s.max_power_kw,
                       v.global_id,v.origin_node,v.version
                FROM charging_stations s JOIN station_versions v ON s.station_code=v.station_code
                WHERE id = :station_id
                """
            ),
            {"station_id": station_id},
        ).mappings().first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Station with ID {station_id} not found",
        )

    return dict(row)


@app.post(
    "/stations",
    response_model=StationResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["stations"],
)
def create_station(
    station: StationCreate,
    background_tasks: BackgroundTasks,
) -> dict:
    """Create a station and its outbox entries in one DB transaction."""
    init_db()

    try:
        with get_db_connection() as conn:
            lock_station_writes(conn)
            new_id = conn.execute(
                text(
                    """
                    INSERT INTO charging_stations (
                        station_code, connector_type, status, max_power_kw
                    )
                    VALUES (
                        :station_code, :connector_type, :status, :max_power_kw
                    )
                    RETURNING id
                    """
                ),
                station.model_dump(),
            ).scalar_one()

            record_outbox_operation(
                origin_node=os.getenv("NODE_ID", "node1"),
                entity_code=station.station_code,
                operation_type="UPSERT",
                payload={
                    "connector_type": station.connector_type,
                    "status": station.status,
                    "max_power_kw": station.max_power_kw,
                },
                connection=conn,
            )

            row = conn.execute(
                text(
                    """
                    SELECT s.id, s.station_code, s.connector_type, s.status, s.max_power_kw,
                           v.global_id,v.origin_node,v.version
                    FROM charging_stations s JOIN station_versions v ON s.station_code=v.station_code
                    WHERE id = :station_id
                    """
                ),
                {"station_id": new_id},
            ).mappings().first()
            conn.commit()
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Station with code '{station.station_code}' already exists.",
        )

    background_tasks.add_task(flush_outbox)
    return dict(row)


@app.patch(
    "/stations/{station_id}/status",
    response_model=StationResponse,
    tags=["stations"],
)
def update_station_status(
    station_id: int,
    update: StationStatusUpdate,
    background_tasks: BackgroundTasks,
) -> dict:
    """Update station status and persist the outbox atomically."""
    init_db()

    with get_db_connection() as conn:
        lock_station_writes(conn)
        row = conn.execute(
            text(
                """
                SELECT s.id, s.station_code, s.connector_type, s.status, s.max_power_kw,
                       v.global_id,v.origin_node,v.version
                FROM charging_stations s JOIN station_versions v ON s.station_code=v.station_code
                WHERE id = :station_id
                """
            ),
            {"station_id": station_id},
        ).mappings().first()

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Station with ID {station_id} not found",
            )

        conn.execute(
            text(
                """
                UPDATE charging_stations
                SET status = :status
                WHERE id = :station_id
                """
            ),
            {"status": update.status, "station_id": station_id},
        )

        updated = dict(row)
        updated["status"] = update.status

        record_outbox_operation(
            origin_node=os.getenv("NODE_ID", "node1"),
            entity_code=updated["station_code"],
            operation_type="UPSERT",
            payload={
                "connector_type": updated["connector_type"],
                "status": updated["status"],
                "max_power_kw": updated["max_power_kw"],
            },
            connection=conn,
        )

        updated["version"] = row["version"] + 1
        conn.commit()

    background_tasks.add_task(flush_outbox)
    return updated


@app.delete("/stations/{station_id}", tags=["stations"])
def delete_station(
    station_id: int,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    """Delete a station and persist the replication event atomically."""
    init_db()

    with get_db_connection() as conn:
        lock_station_writes(conn)
        station_code = conn.execute(
            text(
                """
                SELECT station_code
                FROM charging_stations
                WHERE id = :station_id
                """
            ),
            {"station_id": station_id},
        ).scalar_one_or_none()

        if station_code is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Station with ID {station_id} not found",
            )

        conn.execute(
            text(
                """
                DELETE FROM charging_stations
                WHERE id = :station_id
                """
            ),
            {"station_id": station_id},
        )

        record_outbox_operation(
            origin_node=os.getenv("NODE_ID", "node1"),
            entity_code=station_code,
            operation_type="DELETE",
            payload={},
            connection=conn,
        )

        conn.commit()

    background_tasks.add_task(flush_outbox)
    return {
        "message": f"Station with ID {station_id} was successfully deleted."
    }


@app.post(
    "/sync/apply",
    response_model=SyncApplyResponse,
    tags=["sync"],
)
def sync_apply(op: SyncOperationPayload, x_branchdesk_sync: str | None = Header(default=None)) -> dict:
    """Idempotently apply a replication operation from another node."""
    if not accepts_sync_token(x_branchdesk_sync):
        raise HTTPException(status_code=401, detail="Invalid replication token")
    if is_network_isolated():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Node is in simulated network isolation mode.",
        )
    if op.target_node != os.getenv("NODE_ID", "node1"):
        raise HTTPException(status_code=409, detail="Replication target does not match this node")
    init_db()
    return apply_incoming_sync(op)


@app.get("/sync/manifest", tags=["sync"])
def local_manifest() -> dict:
    init_db()
    return get_manifest(os.getenv("NODE_ID", "node1"))


@app.get("/sync/manifests", tags=["sync"])
async def cluster_manifests() -> dict:
    local = local_manifest()
    async with httpx.AsyncClient(timeout=3.0) as client:
        async def fetch_peer(node, url):
            if node == local["node_id"]:
                return local
            try:
                response = await client.get(url + "/sync/manifest")
                response.raise_for_status()
                result = response.json()
                if result.get("node_id") != node:
                    raise ValueError("Unexpected node identity")
                return result
            except Exception:
                return {"node_id":node, "unavailable":True}
        nodes = await asyncio.gather(*(fetch_peer(n,u) for n,u in get_peer_urls().items()))
    consistent = all(not n.get("unavailable") and n.get("network_mode") == "connected"
                     and n.get("integrity_ok") is True
                     and n.get("pending_operations") == 0
                     and n.get("checksum") == local["checksum"] for n in nodes)
    return {"consistent":consistent, "nodes":nodes}


@app.post("/sync/flush", tags=["sync"])
async def sync_flush() -> dict:
    """Manually trigger delivery of pending outbox operations."""
    return await flush_outbox()


@app.get(
    "/sync/status",
    response_model=SyncStatusResponse,
    tags=["sync"],
)
def sync_status() -> dict:
    """Return outbox and idempotency statistics."""
    return get_sync_status(os.getenv("NODE_ID", "node1"))


@app.get(
    "/simulation/status",
    response_model=IsolationStatus,
    tags=["simulation"],
)
def simulation_status() -> dict:
    """Return current fault-injection state for this node."""
    isolated = is_network_isolated()
    return {
        "node_id": os.getenv("NODE_ID", "local-dev"),
        "network_isolated": isolated,
        "mode": "isolated" if isolated else "connected",
    }


@app.post(
    "/simulation/isolation",
    response_model=IsolationStatus,
    tags=["simulation"],
)
async def simulation_isolation(request: IsolationRequest) -> dict:
    """Toggle demo network isolation while keeping local API and DB available."""
    isolated = set_network_isolated(request.enabled)

    # After reconnect, immediately try to deliver accumulated outbox operations.
    if not isolated:
        await flush_outbox()

    return {
        "node_id": os.getenv("NODE_ID", "local-dev"),
        "network_isolated": isolated,
        "mode": "isolated" if isolated else "connected",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
