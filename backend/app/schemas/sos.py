from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SosCreateRequest(BaseModel):
    client_event_id: Optional[str] = Field(default=None, max_length=80)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    location_source: Literal["gps", "last_known", "manual", "unavailable"] = "gps"
    location_address: Optional[str] = Field(default=None, max_length=350)
    message: Optional[str] = Field(default=None, max_length=1000)
    synced_from_offline: bool = False
    client_created_at: Optional[datetime] = None


class SosBatchSyncRequest(BaseModel):
    events: List[SosCreateRequest] = Field(..., min_length=1, max_length=25)


class SosStatusUpdateRequest(BaseModel):
    status: Literal["acknowledged", "resolved", "cancelled"]
    resolution_notes: Optional[str] = Field(default=None, max_length=1000)
