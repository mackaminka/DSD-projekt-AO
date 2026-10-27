import os

from fastapi import APIRouter

from app.db import check_database, get_database_backend
from app.simulation import is_network_isolated

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict[str, str]:
    """Return runtime, database, and simulated network state."""
    db_ok = check_database()
    isolated = is_network_isolated()

    return {
        "status": "ok" if db_ok else "degraded",
        "service": "branchdesk",
        "node_id": os.getenv("NODE_ID", "local-dev"),
        "database": "ok" if db_ok else "error",
        "database_backend": get_database_backend(),
        "network_mode": "isolated" if isolated else "connected",
    }
