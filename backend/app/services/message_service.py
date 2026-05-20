import uuid
from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.message import Message
from app.models.order import Order
from app.services.notification_service import NotificationService
from app.utils.logger import logger
from datetime import datetime, timezone


class MessageService:
    @staticmethod
    async def send_message(
        db: AsyncSession,
        order_id: uuid.UUID,
        sender_id: uuid.UUID,
        text: str,
        notification_service: NotificationService,
    ) -> Message:
        result = await db.execute(select(Order).where(Order.id == order_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=404, detail="Заказ не найден")

        if sender_id not in [order.client_id, order.driver_id]:
            raise HTTPException(status_code=403, detail="Вы не участвуете в этом заказе")

        message = Message(
            order_id=order_id,
            sender_id=sender_id,
            text=text,
            driver_id=order.driver_id,
        )
        db.add(message)
        await db.flush()

        recipient_id = order.driver_id if sender_id == order.client_id else order.client_id
        if recipient_id:
            await notification_service.create_notification(
                db,
                user_id=recipient_id,
                type="new_message",
                title="Новое сообщение",
                body=text[:100] + ("..." if len(text) > 100 else ""),
                related_order_id=order_id,
            )

        return message

    @staticmethod
    async def get_messages(
        db: AsyncSession,
        order_id: uuid.UUID,
        user_id: uuid.UUID,
        driver_id: uuid.UUID | None = None,
        page: int = 1,
        per_page: int = 50,
    ) -> tuple[list[Message], int]:
        result = await db.execute(select(Order).where(Order.id == order_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=404, detail="Заказ не найден")

        if user_id not in [order.client_id, order.driver_id]:
            raise HTTPException(status_code=403, detail="Нет доступа к чату")

        query = select(Message).where(Message.order_id == order_id)
        if driver_id:
            query = query.where(Message.driver_id == driver_id)
        query = query.order_by(Message.sent_at.asc())

        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)

        result = await db.execute(query)
        messages = list(result.scalars().all())

        now = datetime.now(timezone.utc)
        for msg in messages:
            if msg.sender_id != user_id and not msg.is_read:
                msg.is_read = True
                msg.read_at = now

        await db.flush()

        return messages, total

    @staticmethod
    async def mark_message_read(db: AsyncSession, message_id: uuid.UUID, user_id: uuid.UUID) -> Message:
        result = await db.execute(select(Message).where(Message.id == message_id))
        message = result.scalar_one_or_none()
        if not message:
            raise HTTPException(status_code=404, detail="Сообщение не найдено")

        message.is_read = True
        message.read_at = datetime.now(timezone.utc)
        await db.flush()
        return message