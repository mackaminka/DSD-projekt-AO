from typing import Any
from pydantic import BaseModel, Field


class SyncOperationPayload(BaseModel):
    operation_id: str = Field(..., description="Unique UUID of the synchronization operation")
    origin_node: str = Field(..., description="Node where the change originated")
    target_node: str = Field(..., description="Target node to receive this operation")
    entity_type: str = Field(default="station", description="Type of entity (station)")
    entity_code: str = Field(..., description="Natural unique identifier (station_code)")
    operation_type: str = Field(..., description="Operation type: UPSERT or DELETE")
    payload: dict[str, Any] = Field(default_factory=dict, description="Entity attributes dictionary")


class SyncApplyResponse(BaseModel):
    status: str
    operation_id: str
    message: str


class SyncStatusResponse(BaseModel):
    current_node: str
    pending_count: int
    delivered_count: int
    applied_count: int
    pending_operations: list[dict[str, Any]]
