import uuid
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    order_id: uuid.UUID
    amount: float
    status: str
    payment_method: str
    transaction_id: str | None = None
    paid_at: datetime | None = None
    created_at: datetime | None = None


class PaymentMethodRequest(BaseModel):
    payment_method: str = Field(..., pattern="^(card|cash)$")