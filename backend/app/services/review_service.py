import uuid
from fastapi import HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.review import Review
from app.models.order import Order, OrderStatus
from app.models.profile import DriverProfile
from app.services.notification_service import NotificationService
from app.utils.logger import logger
from sqlalchemy import select, func


class ReviewService:
    @staticmethod
    async def create_review(
        db: AsyncSession,
        reviewer_id: uuid.UUID,
        order_id: uuid.UUID,
        rating: int,
        comment: str | None,
        notification_service: NotificationService,
    ) -> Review:
        # Проверяем заказ
        result = await db.execute(select(Order).where(Order.id == order_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=404, detail="Заказ не найден")
        
        if order.status != OrderStatus.COMPLETED:
            raise HTTPException(status_code=400, detail="Отзыв можно оставить только после завершения заказа")
        
        if reviewer_id not in [order.client_id, order.driver_id]:
            raise HTTPException(status_code=403, detail="Вы не участвовали в этом заказе")
        
        # Определяем цель отзыва
        target_user_id = order.driver_id if reviewer_id == order.client_id else order.client_id
        
        # Проверяем, нет ли уже отзыва
        existing = await db.execute(
            select(Review).where(
                Review.order_id == order_id,
                Review.reviewer_id == reviewer_id,
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Вы уже оставили отзыв на этот заказ")
        
        review = Review(
            order_id=order_id,
            reviewer_id=reviewer_id,
            target_user_id=target_user_id,
            rating=rating,
            comment=comment,
        )
        db.add(review)
        
        if target_user_id == order.driver_id:
            await ReviewService._update_driver_rating(db, order.driver_id)
        
        await db.flush()
        
        logger.info(f"Review created: {review.id} by {reviewer_id} for order {order_id}")
        
        # Уведомление
        await notification_service.create_notification(
            db,
            user_id=target_user_id,
            type="review_received",
            title="Новый отзыв",
            body=f"Вы получили новый отзыв с оценкой {rating}/5",
            related_order_id=order_id,
        )
        
        return review
    
    @staticmethod
    async def _update_driver_rating(db: AsyncSession, driver_user_id: uuid.UUID) -> None:
        """Пересчитывает рейтинг водителя."""
        result = await db.execute(
            select(func.avg(Review.rating), func.count(Review.id))
            .where(Review.target_user_id == driver_user_id)
        )
        avg_rating, total_reviews = result.one()
        
        driver_result = await db.execute(
            select(DriverProfile).where(DriverProfile.user_id == driver_user_id)
        )
        driver = driver_result.scalar_one_or_none()
        if driver:
            driver.rating = round(float(avg_rating or 0), 2)
            driver.total_reviews = total_reviews or 0
            await db.flush()
    
    @staticmethod
    async def get_reviews_about_user(
        db: AsyncSession, user_id: uuid.UUID, page: int = 1, per_page: int = 10
    ) -> tuple[list[Review], int]:
        query = select(Review).where(Review.target_user_id == user_id).order_by(Review.created_at.desc())
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0
        
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)
        
        result = await db.execute(query)
        reviews = list(result.scalars().all())
        
        return reviews, total
    
    @staticmethod
    async def get_reviews_by_user(
        db: AsyncSession, user_id: uuid.UUID, page: int = 1, per_page: int = 10
    ) -> tuple[list[Review], int]:
        query = select(Review).where(Review.reviewer_id == user_id).order_by(Review.created_at.desc())
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0
        
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)
        
        result = await db.execute(query)
        reviews = list(result.scalars().all())
        
        return reviews, total
    
    @staticmethod
    async def get_rating_stats(db: AsyncSession, user_id: uuid.UUID) -> dict:
        result = await db.execute(
            select(
                func.avg(Review.rating),
                func.count(Review.id),
            ).where(Review.target_user_id == user_id)
        )
        avg_rating, total_reviews = result.one()
        
        # Распределение по оценкам
        distribution = {}
        for rating_val in range(1, 6):
            count_result = await db.execute(
                select(func.count(Review.id)).where(
                    Review.target_user_id == user_id,
                    Review.rating == rating_val,
                )
            )
            distribution[str(rating_val)] = count_result.scalar() or 0
        
        return {
            "average_rating": round(float(avg_rating or 0), 2),
            "total_reviews": total_reviews or 0,
            "rating_distribution": distribution,
        }