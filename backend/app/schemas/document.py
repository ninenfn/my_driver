import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    driver_id: uuid.UUID
    document_type: str
    file_name: str
    file_size: int
    is_valid: bool
    uploaded_at: datetime | None = None