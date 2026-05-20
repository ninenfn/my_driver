import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    user_id: uuid.UUID
    type: str
    title: str
    body: str
    is_read: bool
    read_at: datetime | None = None
    related_order_id: uuid.UUID | None = None
    created_at: datetime | None = None


class UnreadCountResponse(BaseModel):
    count: int