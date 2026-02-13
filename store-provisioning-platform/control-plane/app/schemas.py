"""Pydantic response models returned by FastAPI handlers."""

from pydantic import BaseModel
from typing import Optional

class Store(BaseModel):
    """A provisioned store and its control-plane metadata."""
    store_id: str
    engine: str
    status: str
    health_status: Optional[str]
    url: Optional[str]
    created_at: Optional[str]

class StoreEvent(BaseModel):
    """Lifecycle event for a store, for audit and UX timelines."""
    store_id: str
    actor: str
    event: str
    message: Optional[str]
    timestamp: str