import uuid
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class ReviewCreateRequest(BaseModel):
    order_id: uuid.UUID
    rating: int = Field(..., ge=1, le=5)
    comment: str | None = Field(None, max_length=2000)


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    order_id: uuid.UUID
    reviewer_id: uuid.UUID
    target_user_id: uuid.UUID
    rating: int
    comment: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class RatingStatsResponse(BaseModel):
    average_rating: float
    total_reviews: int
    rating_distribution: dict[str, int]