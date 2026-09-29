from fastapi import FastAPI

from app.api.health import router as health_router

app = FastAPI(
    title="BranchDesk",
    version="0.1.0",
    description="Distributed service-ticket system for the DSD semester project.",
)

app.include_router(health_router)


@app.get("/", tags=["system"])
def root() -> dict[str, str]:
    """Basic endpoint proving that the API process is reachable."""
    return {
        "service": "BranchDesk",
        "message": "BranchDesk API is running.",
        "docs": "/docs",
    }
