import os

from fastapi import APIRouter

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict[str, str]:
    """Return the basic runtime state of the current node."""
    return {
        "status": "ok",
        "service": "branchdesk",
        "node_id": os.getenv("NODE_ID", "local-dev"),
    }
