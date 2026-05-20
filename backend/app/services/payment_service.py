import uuid
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.payment import Payment, PaymentStatus, PaymentMethod
from app.models.order import Order, OrderStatus
from app.services.notification_service import NotificationService
from app.utils.logger import logger
from datetime import datetime, timezone
from sqlalchemy import select, func


class PaymentService:
    @staticmethod
    async def create_payment(
        db: AsyncSession,
        order_id: uuid.UUID,
        user_id: uuid.UUID,
        payment_method: str = "card",
    ) -> Payment:
        result = await db.execute(select(Order).where(Order.id == order_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=404, detail="Заказ не найден")
        
        if order.client_id != user_id:
            raise HTTPException(status_code=403, detail="Только клиент может оплатить заказ")
        
        if order.price is None:
            raise HTTPException(status_code=400, detail="Стоимость заказа не рассчитана")
        
        existing_result = await db.execute(
            select(Payment).where(Payment.order_id == order_id)
        )
        if existing_result.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Платёж уже создан")
        
        payment = Payment(
            order_id=order_id,
            amount=order.price,
            payment_method=PaymentMethod(payment_method),
            status=PaymentStatus.PENDING,
        )
        db.add(payment)
        await db.flush()
        
        logger.info(f"Payment created: {payment.id} for order {order_id}, amount={payment.amount}")
        
        return payment
    
    @staticmethod
    async def process_payment(
        db: AsyncSession,
        payment_id: uuid.UUID,
        user_id: uuid.UUID,
        notification_service: NotificationService,
    ) -> Payment:
        result = await db.execute(select(Payment).where(Payment.id == payment_id))
        payment = result.scalar_one_or_none()
        if not payment:
            raise HTTPException(status_code=404, detail="Платёж не найден")
        
        # Получаем заказ
        order_result = await db.execute(select(Order).where(Order.id == payment.order_id))
        order = order_result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=404, detail="Заказ не найден")
        
        if order.client_id != user_id:
            raise HTTPException(status_code=403, detail="Только клиент может оплатить")
        
        if payment.status != PaymentStatus.PENDING:
            raise HTTPException(status_code=400, detail="Платёж уже обработан")
        
        # Имитация оплаты
        import uuid as uuid_lib
        payment.status = PaymentStatus.PAID
        payment.paid_at = datetime.now(timezone.utc)
        payment.transaction_id = f"txn_{uuid_lib.uuid4().hex[:16]}"
        
        await db.flush()
        
        logger.info(f"Payment {payment_id} processed successfully, transaction: {payment.transaction_id}")
        
        # Уведомление
        await notification_service.create_notification(
            db,
            user_id=user_id,
            type="payment_received",
            title="Оплата прошла успешно",
            body=f"Оплата заказа в размере {payment.amount} руб. подтверждена",
            related_order_id=payment.order_id,
        )
        
        return payment
    
    @staticmethod
    async def get_payment(db: AsyncSession, payment_id: uuid.UUID) -> Payment:
        result = await db.execute(select(Payment).where(Payment.id == payment_id))
        payment = result.scalar_one_or_none()
        if not payment:
            raise HTTPException(status_code=404, detail="Платёж не найден")
        return payment
    
    @staticmethod
    async def get_user_payments(
        db: AsyncSession, user_id: uuid.UUID, page: int = 1, per_page: int = 10
    ) -> tuple[list[Payment], int]:
        from sqlalchemy import func
        
        query = (
            select(Payment)
            .join(Order, Payment.order_id == Order.id)
            .where(Order.client_id == user_id)
            .order_by(Payment.created_at.desc())
        )
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0
        
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)
        
        result = await db.execute(query)
        payments = list(result.scalars().all())
        
        return payments, total