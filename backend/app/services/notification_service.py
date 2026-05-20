import uuid
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.notification import Notification, NotificationType
from app.utils.logger import logger
from typing import Optional


class NotificationService:
    @staticmethod
    async def create_notification(
        db: AsyncSession,
        user_id: uuid.UUID,
        type: str,
        title: str,
        body: str,
        related_order_id: Optional[uuid.UUID] = None,
    ) -> Notification:
        notification = Notification(
            user_id=user_id,
            type=NotificationType(type),
            title=title,
            body=body,
            related_order_id=related_order_id,
        )
        db.add(notification)
        await db.flush()
        
        logger.info(f"Notification created for user {user_id}: {type} - {title}")
        return notification
    
    @staticmethod
    async def get_notifications(
        db: AsyncSession,
        user_id: uuid.UUID,
        unread_only: bool = False,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[Notification], int]:
        query = select(Notification).where(Notification.user_id == user_id)
        
        if unread_only:
            query = query.where(Notification.is_read == False)
        
        query = query.order_by(Notification.created_at.desc())
        
        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0
        
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)
        
        result = await db.execute(query)
        notifications = list(result.scalars().all())
        
        return notifications, total
    
    @staticmethod
    async def get_unread_count(db: AsyncSession, user_id: uuid.UUID) -> int:
        result = await db.execute(
            select(func.count()).where(
                Notification.user_id == user_id,
                Notification.is_read == False,
            )
        )
        return result.scalar() or 0
    
    @staticmethod
    async def mark_as_read(db: AsyncSession, notification_id: uuid.UUID, user_id: uuid.UUID) -> Notification:
        result = await db.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
        )
        notification = result.scalar_one_or_none()
        if not notification:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Уведомление не найдено")
        
        from datetime import datetime, timezone
        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)
        await db.flush()
        return notification
    
    @staticmethod
    async def mark_all_as_read(db: AsyncSession, user_id: uuid.UUID) -> None:
        from datetime import datetime, timezone
        result = await db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.is_read == False,
            )
        )
        notifications = result.scalars().all()
        for n in notifications:
            n.is_read = True
            n.read_at = datetime.now(timezone.utc)
        await db.flush()
        logger.info(f"All notifications marked as read for user {user_id}")
    
    @staticmethod
    async def delete_notification(db: AsyncSession, notification_id: uuid.UUID, user_id: uuid.UUID) -> None:
        result = await db.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
        )
        notification = result.scalar_one_or_none()
        if not notification:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Уведомление не найдено")
        
        await db.delete(notification)
        await db.flush()