from pydantic import BaseModel


class IsolationRequest(BaseModel):
    enabled: bool


class IsolationStatus(BaseModel):
    node_id: str
    network_isolated: bool
    mode: str
