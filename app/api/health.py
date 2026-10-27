import os

from fastapi import APIRouter

from app.db import check_database, get_database_backend

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict[str, str]:
    """Return runtime and database state of the current node."""
    db_ok = check_database()

    return {
        "status": "ok" if db_ok else "degraded",
        "service": "branchdesk",
        "node_id": os.getenv("NODE_ID", "local-dev"),
        "database": "ok" if db_ok else "error",
        "database_backend": get_database_backend(),
    }
