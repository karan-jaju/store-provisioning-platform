from pydantic import BaseModel
from typing import Optional

class Store(BaseModel):
    store_id: str
    engine: str
    status: str
    health_status: Optional[str]
    url: Optional[str]
    created_at: Optional[str]

class StoreEvent(BaseModel):
    store_id: str
    actor: str
    event: str
    message: Optional[str]
    timestamp: str