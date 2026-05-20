import uuid
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class OrderCreateRequest(BaseModel):
    pickup_address: str = Field(..., min_length=5, max_length=500)
    pickup_latitude: float = Field(..., ge=-90, le=90)
    pickup_longitude: float = Field(..., ge=-180, le=180)
    destination_address: str = Field(..., min_length=5, max_length=500)
    destination_latitude: float = Field(..., ge=-90, le=90)
    destination_longitude: float = Field(..., ge=-180, le=180)
    pickup_time: str
    comment: str | None = Field(None, max_length=1000)
    driver_id: uuid.UUID | None = None
    price_per_km: float = Field(default=50.0, ge=10.0, le=500.0) 


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    client_id: uuid.UUID
    driver_id: uuid.UUID | None
    status: str
    pickup_address: str
    pickup_latitude: float
    pickup_longitude: float
    destination_address: str
    destination_latitude: float
    destination_longitude: float
    pickup_time: datetime
    estimated_distance_km: float | None
    estimated_duration_min: int | None
    price: float | None
    comment: str | None
    cancellation_reason: str | None
    accepted_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    created_at: datetime
    updated_at: datetime


class OrderStatusUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(accepted|in_progress|completed|cancelled)$")
    cancellation_reason: str | None = None