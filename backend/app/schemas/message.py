import uuid
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class MessageCreateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    order_id: uuid.UUID
    sender_id: uuid.UUID
    text: str
    is_read: bool
    read_at: datetime | None = None
    sent_at: datetime | None = None