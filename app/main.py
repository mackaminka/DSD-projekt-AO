import asyncio
from contextlib import asynccontextmanager
import os
from pathlib import Path
import sys

# Ensure project root is in sys.path so direct execution or scripts work smoothly
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import httpx
import sqlite3
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

from app.api.health import router as health_router
from app.db import get_db_connection, init_db
from app.models.station import StationCreate, StationResponse, StationStatusUpdate
from app.models.sync import SyncApplyResponse, SyncOperationPayload, SyncStatusResponse
from app.services.sync import (
    apply_incoming_sync,
    flush_outbox,
    get_sync_status,
    record_outbox_operation,
)

DASHBOARD_HTML_PATH = PROJECT_ROOT / "app" / "templates" / "dashboard.html"


async def sync_background_worker() -> None:
    """Background task that periodically flushes pending outbox operations to online peers."""
    while True:
        try:
            await flush_outbox()
        except Exception:
            pass
        await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    worker_task = asyncio.create_task(sync_background_worker())
    yield
    worker_task.cancel()


app = FastAPI(
    title="BranchDesk",
    version="0.1.0",
    description="Distributed system for the DSD semester project.",
    lifespan=lifespan,
)

app.include_router(health_router)


@app.get("/", tags=["system"])
def root(request: Request):
    """Basic endpoint proving that the API process is reachable."""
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
    """Serve the user-friendly charging stations and cluster health dashboard."""
    if DASHBOARD_HTML_PATH.exists():
        content = DASHBOARD_HTML_PATH.read_text(encoding="utf-8")
        return HTMLResponse(content=content)
    return HTMLResponse(content="<h1>Dashboard file not found.</h1>", status_code=500)


@app.get("/nodes/status", tags=["system"])
async def get_nodes_status() -> dict:
    """Return runtime and database status for all 3 cluster nodes."""
    current_node = os.getenv("NODE_ID", "node1")

    # Pre-configured node definitions for local / docker cluster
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

    # Test local database connectivity
    db_ok = False
    station_count = 0
    try:
        init_db()
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM charging_stations")
            station_count = cursor.fetchone()[0]
            db_ok = True
    except Exception:
        db_ok = False

    results = []
    async with httpx.AsyncClient(timeout=0.6) as client:
        for node in default_nodes:
            is_self = node["id"] == current_node
            if is_self:
                results.append(
                    {
                        "id": node["id"],
                        "name": node["name"],
                        "url": node["url"],
                        "status": "online",
                        "db_status": "online" if db_ok else "error",
                        "station_count": station_count,
                        "is_self": True,
                        "message": (
                            f"Aktívny uzol (DB pripojená, {station_count} staníc)"
                            if db_ok
                            else "Chyba databázy"
                        ),
                    }
                )
            else:
                try:
                    res = await client.get(f"{node['url']}/health")
                    if res.status_code == 200:
                        data = res.json()
                        results.append(
                            {
                                "id": node["id"],
                                "name": node["name"],
                                "url": node["url"],
                                "status": "online",
                                "db_status": "online",
                                "station_count": None,
                                "is_self": False,
                                "message": f"Dostupný ({data.get('node_id', 'ok')})",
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
                                "message": f"HTTP {res.status_code}",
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
    """Return all charging stations from the database."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, station_code, connector_type, status, max_power_kw FROM charging_stations"
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


@app.get("/stations/{station_id}", response_model=StationResponse, tags=["stations"])
def get_station(station_id: int) -> dict:
    """Return a single charging station by ID."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, station_code, connector_type, status, max_power_kw FROM charging_stations WHERE id = ?",
            (station_id,),
        )
        row = cursor.fetchone()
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
def create_station(station: StationCreate, background_tasks: BackgroundTasks) -> dict:
    """Create a new charging station."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO charging_stations (station_code, connector_type, status, max_power_kw)
                VALUES (?, ?, ?, ?)
                """,
                (
                    station.station_code,
                    station.connector_type,
                    station.status,
                    station.max_power_kw,
                ),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Station with code '{station.station_code}' already exists.",
            )
        new_id = cursor.lastrowid
        conn.commit()

        cursor.execute(
            "SELECT id, station_code, connector_type, status, max_power_kw FROM charging_stations WHERE id = ?",
            (new_id,),
        )
        row = cursor.fetchone()

        # Record change into durable Outbox for replication to peer nodes
        current_node = os.getenv("NODE_ID", "node1")
        record_outbox_operation(
            origin_node=current_node,
            entity_code=station.station_code,
            operation_type="UPSERT",
            payload={
                "connector_type": station.connector_type,
                "status": station.status,
                "max_power_kw": station.max_power_kw,
            },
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
    """Update status of an existing charging station (e.g. free, charging, offline)."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM charging_stations WHERE id = ?",
            (station_id,),
        )
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Station with ID {station_id} not found",
            )

        cursor.execute(
            "UPDATE charging_stations SET status = ? WHERE id = ?",
            (update.status, station_id),
        )
        conn.commit()

        cursor.execute(
            "SELECT id, station_code, connector_type, status, max_power_kw FROM charging_stations WHERE id = ?",
            (station_id,),
        )
        row = cursor.fetchone()

        # Record change into durable Outbox for replication to peer nodes
        current_node = os.getenv("NODE_ID", "node1")
        record_outbox_operation(
            origin_node=current_node,
            entity_code=row["station_code"],
            operation_type="UPSERT",
            payload={
                "connector_type": row["connector_type"],
                "status": row["status"],
                "max_power_kw": row["max_power_kw"],
            },
        )
        background_tasks.add_task(flush_outbox)

        return dict(row)


@app.delete("/stations/{station_id}", tags=["stations"])
def delete_station(
    station_id: int,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    """Delete a charging station by ID."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT station_code FROM charging_stations WHERE id = ?",
            (station_id,),
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Station with ID {station_id} not found",
            )
        station_code = row["station_code"]

        cursor.execute(
            "DELETE FROM charging_stations WHERE id = ?",
            (station_id,),
        )
        conn.commit()

        # Record deletion into durable Outbox for replication to peer nodes
        current_node = os.getenv("NODE_ID", "node1")
        record_outbox_operation(
            origin_node=current_node,
            entity_code=station_code,
            operation_type="DELETE",
            payload={},
        )
        background_tasks.add_task(flush_outbox)

        return {"message": f"Station with ID {station_id} was successfully deleted."}


# --- Synchronization & Outbox Endpoints ---


@app.post("/sync/apply", response_model=SyncApplyResponse, tags=["sync"])
def sync_apply(op: SyncOperationPayload) -> dict:
    """Idempotently apply a replication operation received from another node."""
    init_db()
    return apply_incoming_sync(op)


@app.post("/sync/flush", tags=["sync"])
async def sync_flush() -> dict:
    """Manually trigger flush of pending outbox operations to online peer nodes."""
    return await flush_outbox()


@app.get("/sync/status", response_model=SyncStatusResponse, tags=["sync"])
def sync_status() -> dict:
    """Get current outbox and idempotency statistics."""
    current_node = os.getenv("NODE_ID", "node1")
    return get_sync_status(current_node)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
