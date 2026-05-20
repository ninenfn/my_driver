import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.profile import DriverProfileResponse, DriverPublicResponse
from app.schemas.review import ReviewResponse, RatingStatsResponse
from app.services.driver_service import DriverService
from app.services.review_service import ReviewService
from app.services.user_service import UserService
from app.api.dependencies import get_current_user
from app.models.user import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.profile import DriverProfile
from fastapi import HTTPException

router = APIRouter(prefix="/api/drivers", tags=["Водители"])


@router.get("", response_model=dict)
async def get_drivers(
    rating_min: float | None = Query(None, ge=0, le=5),
    rating_max: float | None = Query(None, ge=0, le=5),
    experience_min: int | None = Query(None, ge=0),
    experience_max: int | None = Query(None, ge=0),
    is_available: bool | None = None,
    verified_only: bool = True,
    search: str | None = None,
    latitude: float | None = Query(None, ge=-90, le=90),
    longitude: float | None = Query(None, ge=-180, le=180),
    radius_km: float | None = Query(None, ge=1, le=100),
    sort_by: str = Query("rating", pattern="^(rating|experience_years|total_rides)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Поиск и фильтрация водителей."""
    drivers, total = await DriverService.get_drivers(
        db,
        rating_min=rating_min,
        rating_max=rating_max,
        experience_min=experience_min,
        experience_max=experience_max,
        is_available=is_available,
        verified_only=verified_only,
        search=search,
        latitude=latitude,
        longitude=longitude,
        radius_km=radius_km,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        per_page=per_page,
    )
    return {
        "items": [DriverPublicResponse.model_validate(d) for d in drivers],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page if total > 0 else 0,
    }


@router.get("/nearby", response_model=list[dict])
async def get_nearby_drivers(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Получение ближайших доступных водителей."""
    nearby = await DriverService.get_nearby_drivers(db, latitude, longitude, radius_km)
    return [
        {
            "driver": DriverPublicResponse.model_validate(item["driver"]),
            "distance_km": item["distance_km"],
        }
        for item in nearby
    ]


@router.get("/top-rated", response_model=list[DriverPublicResponse])
async def get_top_rated_drivers(
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Топ водителей по рейтингу."""
    drivers = await DriverService.get_top_rated_drivers(db, limit)
    return [DriverPublicResponse.model_validate(d) for d in drivers]


@router.get("/{driver_id}", response_model=DriverPublicResponse)
async def get_driver(
    driver_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Детальная информация о водителе."""
    return await DriverService.get_driver_by_id(db, driver_id)


@router.get("/{driver_id}/reviews", response_model=dict)
async def get_driver_reviews(
    driver_id: uuid.UUID,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Отзывы о водителе."""
    driver = await DriverService.get_driver_by_id(db, driver_id)
    reviews, total = await ReviewService.get_reviews_about_user(db, driver.user_id, page, per_page)
    return {
        "items": [ReviewResponse.model_validate(r) for r in reviews],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page if total > 0 else 0,
    }
    
@router.get("/by-user/{user_id}", response_model=DriverPublicResponse)
async def get_driver_by_user_id(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Найти водителя по user_id."""
    result = await db.execute(
        select(DriverProfile).where(DriverProfile.user_id == user_id)
    )
    driver = result.scalar_one_or_none()
    if not driver:
        raise HTTPException(status_code=404, detail="Водитель не найден")
    return driver