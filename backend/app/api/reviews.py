import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.review import ReviewCreateRequest, ReviewResponse, RatingStatsResponse
from app.services.review_service import ReviewService
from app.services.notification_service import NotificationService
from app.api.dependencies import get_current_user
from app.models.user import User
from app.models.user import User
from app.models.review import Review
from sqlalchemy import select
from app.models.user import User, UserRole
from app.models.profile import DriverProfile
from sqlalchemy import select

router = APIRouter(prefix="/api/reviews", tags=["Отзывы"])


@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    data: ReviewCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Создание отзыва."""
    notification_service = NotificationService()
    return await ReviewService.create_review(
        db, user.id, data.order_id, data.rating, data.comment, notification_service
    )


@router.get("/about-me", response_model=dict)
async def get_reviews_about_me(
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    reviews, total = await ReviewService.get_reviews_about_user(db, user.id, page, per_page)
    items = []
    for r in reviews:
        reviewer = await db.get(User, r.reviewer_id)
        items.append({
            "id": str(r.id),
            "order_id": str(r.order_id),
            "reviewer_id": str(r.reviewer_id),
            "target_user_id": str(r.target_user_id),
            "rating": r.rating,
            "comment": r.comment,
            "created_at": r.created_at,
            "updated_at": r.updated_at,
            "reviewer_email": reviewer.email if reviewer else None,
        })
    return {"items": items, "total": total, "page": page, "per_page": per_page}

@router.get("/written-by-me", response_model=dict)
async def get_my_reviews(
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    reviews, total = await ReviewService.get_reviews_by_user(db, user.id, page, per_page)
    items = []
    for r in reviews:
        target = await db.get(User, r.target_user_id)
        # Ищем profile_id если водитель
        target_profile_id = None
        if target and target.role == UserRole.DRIVER:
            dp = await db.execute(select(DriverProfile).where(DriverProfile.user_id == r.target_user_id))
            dpr = dp.scalar_one_or_none()
            if dpr:
                target_profile_id = str(dpr.id)
        items.append({
            "id": str(r.id),
            "order_id": str(r.order_id),
            "reviewer_id": str(r.reviewer_id),
            "target_user_id": str(r.target_user_id),
            "rating": r.rating,
            "comment": r.comment,
            "created_at": r.created_at,
            "updated_at": r.updated_at,
            "target_email": target.email if target else None,
            "target_profile_id": target_profile_id,
        })
    return {"items": items, "total": total, "page": page, "per_page": per_page}


@router.get("/order/{order_id}", response_model=ReviewResponse | None)
async def get_order_review(
    order_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Получение отзыва по заказу (своего)."""
    from sqlalchemy import select
    from app.models.review import Review
    result = await db.execute(
        select(Review).where(
            Review.order_id == order_id,
            Review.reviewer_id == user.id,
        )
    )
    review = result.scalar_one_or_none()
    return ReviewResponse.model_validate(review) if review else None


@router.get("/stats/{user_id}", response_model=RatingStatsResponse)
async def get_rating_stats(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Статистика рейтинга пользователя."""
    return await ReviewService.get_rating_stats(db, user_id)

@router.get("/user/{user_id}")
async def get_user_reviews(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Review).where(Review.target_user_id == user_id).order_by(Review.created_at.desc()).limit(20)
    )
    reviews = result.scalars().all()
    
    items = []
    for r in reviews:
        reviewer = await db.get(User, r.reviewer_id)
        items.append({
            "id": str(r.id),
            "rating": r.rating,
            "comment": r.comment,
            "created_at": r.created_at,
            "reviewer_email": reviewer.email if reviewer else None,
        })
    
    return items