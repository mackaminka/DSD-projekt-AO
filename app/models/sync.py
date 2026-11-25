from typing import Any, Literal
from uuid import UUID
from pydantic import BaseModel, Field, model_validator
from app.db import station_global_id


class OperationVersion(BaseModel):
    global_id: UUID
    origin_node: Literal["node1", "node2", "node3", "legacy", "local-dev"]
    version: int = Field(ge=1, le=9223372036854775807)
    writer: Literal["node1", "node2", "node3", "local-dev"]
    event_id: UUID


class SyncOperationPayload(BaseModel):
    operation_id: str = Field(..., description="Unique UUID of the synchronization operation")
    origin_node: str = Field(..., description="Node where the change originated")
    target_node: str = Field(..., description="Target node to receive this operation")
    entity_type: str = Field(default="station", description="Type of entity (station)")
    entity_code: str = Field(..., min_length=1, max_length=255, description="Natural unique identifier (station_code)")
    operation_type: Literal["UPSERT", "DELETE"]
    payload: dict[str, Any] = Field(default_factory=dict, description="Entity attributes dictionary")

    @model_validator(mode="after")
    def validate_version(self):
        meta = OperationVersion.model_validate(self.payload.get("_meta"))
        if str(meta.global_id) != station_global_id(self.entity_code):
            raise ValueError("global_id does not match station code")
        if meta.writer != self.origin_node:
            raise ValueError("writer must match operation origin")
        if self.entity_type != "station" or self.target_node not in {"node1","node2","node3","local-dev"}:
            raise ValueError("Invalid replication target/entity")
        self.operation_id = str(UUID(self.operation_id))
        if self.operation_type == "UPSERT":
            from app.models.station import StationCreate
            station = StationCreate.model_validate({"station_code": self.entity_code, **{k: self.payload.get(k) for k in ("connector_type","status","max_power_kw")}})
            self.payload.update(station.model_dump(exclude={"station_code"}))
        self.payload["_meta"] = meta.model_dump(mode="json")
        return self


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
