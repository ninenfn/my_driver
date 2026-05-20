import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    email: str
    role: str
    is_active: bool
    is_blocked: bool
    last_login_at: datetime | None = None
    created_at: datetime | None = None


class UserShortResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    email: str
    role: str