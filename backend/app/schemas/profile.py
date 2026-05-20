import uuid
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class ClientProfileCreate(BaseModel):
    full_name: str
    phone: str | None = None
    car_brand: str | None = Field(None, max_length=100)
    car_model: str | None = Field(None, max_length=100)
    car_year: int | None = Field(None, ge=1900, le=2100)
    car_number: str | None = Field(None, max_length=20)
    car_color: str | None = Field(None, max_length=50)


class ClientProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    phone: str | None = None
    car_brand: str | None = None
    car_model: str | None = None
    car_year: int | None = None
    car_number: str | None = None
    car_color: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class DriverProfileCreate(BaseModel):
    full_name: str
    phone: str | None = None
    experience_years: int = Field(default=0, ge=0, le=50)
    about_me: str | None = Field(None, max_length=2000)


class DriverProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    phone: str | None = None
    experience_years: int = 0
    about_me: str | None = None
    rating: float = 0.0
    total_rides: int = 0
    total_reviews: int = 0
    is_available: bool = True
    verification_status: str = "pending"
    verification_comment: str | None = None
    verified_at: datetime | None = None
    current_latitude: float | None = None
    current_longitude: float | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class DriverPublicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    full_name: str
    experience_years: int = 0
    about_me: str | None = None
    rating: float = 0.0
    total_rides: int = 0
    total_reviews: int = 0
    is_available: bool = True


class UpdateLocationRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class UpdateAvailabilityRequest(BaseModel):
    is_available: bool