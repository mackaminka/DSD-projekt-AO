from pydantic import BaseModel, Field


class StationBase(BaseModel):
    station_code: str = Field(..., min_length=1, description="Name or code of the charging station")
    connector_type: str = Field(..., min_length=1, description="Connector type (e.g. CCS / Ultra-Fast, Type 2)")
    status: str = Field(default="free", description="Current status (e.g. free, charging, offline)")
    max_power_kw: int = Field(..., gt=0, description="Max charging power in kW")


class StationCreate(StationBase):
    pass


class StationStatusUpdate(BaseModel):
    status: str = Field(..., min_length=1, description="Updated status (e.g. free, charging, offline)")


class StationResponse(StationBase):
    id: int
    global_id: str
    origin_node: str
    version: int
