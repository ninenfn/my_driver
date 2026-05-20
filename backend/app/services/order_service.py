import uuid
from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.order import Order, OrderStatus
from app.models.user import User, UserRole
from app.models.profile import DriverProfile, VerificationStatus
from app.services.driver_service import DriverService
from app.services.notification_service import NotificationService
from app.utils.geocoding import calculate_distance_km, estimate_duration_min, calculate_price
from app.utils.logger import logger
from datetime import timedelta
from app.config import settings
from app.models.order_response import OrderResponse
from app.models.order_response import OrderResponse as OrderResponseModel


class OrderService:
    @staticmethod
    async def create_order(
        db: AsyncSession,
        client_id: uuid.UUID,
        data: dict,
    ) -> Order:
        from datetime import timedelta
        logger.info(f"pickup_time type: {type(data['pickup_time'])}, value: {data['pickup_time']}")
        
        pickup_time_value = data.get("pickup_time")
        if isinstance(pickup_time_value, str):
            pickup_time_value = pickup_time_value.replace("Z", "+00:00")
            try:
                pickup_time_value = datetime.fromisoformat(pickup_time_value)
            except (ValueError, TypeError):
                pickup_time_value = datetime.now(timezone.utc) + timedelta(hours=2)
        elif pickup_time_value is None:
            pickup_time_value = datetime.now(timezone.utc) + timedelta(hours=2)
        
        distance = calculate_distance_km(
            data["pickup_latitude"], data["pickup_longitude"],
            data["destination_latitude"], data["destination_longitude"]
        )
        duration = estimate_duration_min(distance)
        price_per_km = data.get("price_per_km", settings.PRICE_PER_KM)
        if price_per_km <= 0:
            price_per_km = settings.PRICE_PER_KM

        chargeable_distance = max(3.0, distance)
        price = max(settings.MIN_ORDER_PRICE, round(chargeable_distance * price_per_km, 2))
        
        order = Order(
            client_id=client_id,
            pickup_address=data["pickup_address"],
            pickup_latitude=data["pickup_latitude"],
            pickup_longitude=data["pickup_longitude"],
            destination_address=data["destination_address"],
            destination_latitude=data["destination_latitude"],
            destination_longitude=data["destination_longitude"],
            pickup_time=pickup_time_value,
            estimated_distance_km=round(distance, 2),
            estimated_duration_min=duration,
            price=price,
            comment=data.get("comment"),
            status=OrderStatus.SEARCHING,
        )
        db.add(order)
        await db.flush()
        await db.refresh(order)
        
        logger.info(f"Order created: {order.id} by client {client_id}")
        '''
        driver_id = data.get("driver_id")
        if driver_id:
            try:
                await OrderService._assign_driver(db, order, driver_id)
            except HTTPException:
                pass
        else:
            nearby = await DriverService.get_nearby_drivers(
                db, data["pickup_latitude"], data["pickup_longitude"]
            )
            if nearby:
                try:
                    best_driver = nearby[0]["driver"]
                    await OrderService._assign_driver(db, order, best_driver.id)
                except HTTPException:
                    pass
        
        await db.refresh(order)
        '''
        return order
        
    
    @staticmethod
    async def _assign_driver(
        db: AsyncSession,
        order: Order,
        driver_profile_id: uuid.UUID,
    ) -> None:
        result = await db.execute(
            select(DriverProfile).where(
                DriverProfile.id == driver_profile_id,
                DriverProfile.verification_status == VerificationStatus.VERIFIED,
                DriverProfile.is_available == True,
            )
        )
        driver = result.scalar_one_or_none()
        if not driver:
            raise HTTPException(status_code=400, detail="Водитель не найден или недоступен")
        
        order.driver_id = driver.user_id
        order.status = OrderStatus.ACCEPTED
        order.accepted_at = datetime.now(timezone.utc)
        driver.is_available = False
        
        await db.flush()
        logger.info(f"Driver {driver.id} assigned to order {order.id}")
        
        await NotificationService.create_notification(
            db, user_id=driver.user_id, type="new_order",
            title="Новый заказ", body="Вам назначен новый заказ",
            related_order_id=order.id,
        )
    
    @staticmethod
    async def get_order(db: AsyncSession, order_id: uuid.UUID) -> Order:
        result = await db.execute(select(Order).where(Order.id == order_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=404, detail="Заказ не найден")
        return order
    
    @staticmethod
    async def get_orders(
        db: AsyncSession,
        user_id: uuid.UUID,
        role: str,
        status_filter: str | None = None,
        page: int = 1,
        per_page: int = 10,
    ) -> tuple[list[Order], int]:
        if role == "client":
            query = select(Order).where(Order.client_id == user_id)
        elif role == "driver":
            query = select(Order).where(Order.driver_id == user_id)
        else:
            query = select(Order)
        
        if status_filter:
            query = query.where(Order.status == status_filter)
        
        query = query.order_by(Order.created_at.desc())
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0
        
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)
        
        result = await db.execute(query)
        orders = list(result.scalars().all())
        
        return orders, total
    
    @staticmethod
    async def assign_driver_to_order(
        db: AsyncSession,
        order_id: uuid.UUID,
        driver_id: uuid.UUID,
        client_id: uuid.UUID,
    ) -> Order:
        order = await OrderService.get_order(db, order_id)
        if order.client_id != client_id:
            raise HTTPException(status_code=403, detail="Только клиент может назначать водителя")
        await OrderService._assign_driver(db, order, driver_id)
        await db.refresh(order)
        return order
    
    @staticmethod
    async def update_order_status(
        db: AsyncSession,
        order_id: uuid.UUID,
        user_id: uuid.UUID,
        new_status: str,
        cancellation_reason: str | None = None,
    ) -> Order:
        order = await OrderService.get_order(db, order_id)
        new_status_enum = OrderStatus(new_status)
        user = await db.get(User, user_id)
        
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        
        if new_status_enum == OrderStatus.ACCEPTED:
            if user.role != UserRole.DRIVER or order.driver_id != user_id:
                raise HTTPException(status_code=403, detail="Только назначенный водитель может принять заказ")
            if order.status != OrderStatus.SEARCHING:
                raise HTTPException(status_code=400, detail="Неверный статус для принятия")
            order.accepted_at = datetime.now(timezone.utc)
            await NotificationService.create_notification(
                db, user_id=order.client_id, type="order_accepted",
                title="Водитель принял заказ", body="Ваш заказ принят",
                related_order_id=order.id,
            )
        
        elif new_status_enum == OrderStatus.IN_PROGRESS:
            if user.role != UserRole.DRIVER or order.driver_id != user_id:
                raise HTTPException(status_code=403, detail="Только водитель может начать поездку")
            if order.status != OrderStatus.ACCEPTED:
                raise HTTPException(status_code=400, detail="Сначала примите заказ")
            order.started_at = datetime.now(timezone.utc)
            await NotificationService.create_notification(
                db, user_id=order.client_id, type="order_started",
                title="Поездка началась", body="Водитель начал поездку",
                related_order_id=order.id,
            )
        
        elif new_status_enum == OrderStatus.COMPLETED:
            if user_id not in [order.client_id, order.driver_id]:
                raise HTTPException(status_code=403, detail="Нет прав")
            if order.status != OrderStatus.IN_PROGRESS:
                raise HTTPException(status_code=400, detail="Сначала начните поездку")
            order.completed_at = datetime.now(timezone.utc)
            
            if order.driver_id:
                driver_result = await db.execute(
                    select(DriverProfile).where(DriverProfile.user_id == order.driver_id)
                )
                driver = driver_result.scalar_one_or_none()
                if driver:
                    driver.is_available = True
                    driver.total_rides += 1
            
            await NotificationService.create_notification(
                db, user_id=order.client_id, type="order_completed",
                title="Поездка завершена", body="Оставьте отзыв о водителе",
                related_order_id=order.id,
            )
        
        elif new_status_enum == OrderStatus.CANCELLED:
            if user_id not in [order.client_id, order.driver_id]:
                raise HTTPException(status_code=403, detail="Нет прав на отмену")
            if order.status in [OrderStatus.COMPLETED, OrderStatus.CANCELLED]:
                raise HTTPException(status_code=400, detail="Заказ уже завершён или отменён")
            
            order.cancelled_at = datetime.now(timezone.utc)
            order.cancelled_by = user_id
            order.cancellation_reason = cancellation_reason or "Отменено пользователем"
            
            if order.driver_id:
                driver_result = await db.execute(
                    select(DriverProfile).where(DriverProfile.user_id == order.driver_id)
                )
                driver = driver_result.scalar_one_or_none()
                if driver:
                    driver.is_available = True
            
            notify_user_id = order.driver_id if user_id == order.client_id else order.client_id
            if notify_user_id:
                await NotificationService.create_notification(
                    db, user_id=notify_user_id, type="order_cancelled",
                    title="Заказ отменён", body=f"Причина: {cancellation_reason or 'не указана'}",
                    related_order_id=order.id,
                )
        
        order.status = new_status_enum
        await db.flush()
        await db.refresh(order)
        logger.info(f"Order {order_id} status -> {new_status}")
        return order
        
        
    @staticmethod
    async def accept_order(db: AsyncSession, order_id: uuid.UUID, driver_user_id: uuid.UUID) -> Order:
        order = await OrderService.get_order(db, order_id)
        
        if order.status != OrderStatus.SEARCHING:
            raise HTTPException(status_code=400, detail="Заказ уже не доступен")
        if order.driver_id is not None:
            raise HTTPException(status_code=400, detail="Водитель уже назначен")
        
        driver_result = await db.execute(
            select(DriverProfile).where(
                DriverProfile.user_id == driver_user_id,
                DriverProfile.verification_status == VerificationStatus.VERIFIED,
            )
        )
        driver = driver_result.scalar_one_or_none()
        if not driver:
            raise HTTPException(status_code=400, detail="Вы не верифицированы")
        
        order.driver_id = driver_user_id
        order.status = OrderStatus.ACCEPTED
        order.accepted_at = datetime.now(timezone.utc)
        driver.is_available = False
        
        await NotificationService.create_notification(
            db, user_id=order.client_id, type="order_accepted",
            title="Водитель принял заказ", body="Ваш заказ принят",
            related_order_id=order.id,
        )
        
        await db.flush()
        await db.refresh(order)
        return order
    '''
    @staticmethod
    async def respond_to_order(db: AsyncSession, order_id: uuid.UUID, driver_user_id: uuid.UUID) -> Order:
        order = await OrderService.get_order(db, order_id)
        if order.status != OrderStatus.SEARCHING:
            raise HTTPException(status_code=400, detail="Заказ уже не доступен")
        
        driver = await db.execute(
            select(DriverProfile).where(DriverProfile.user_id == driver_user_id, DriverProfile.verification_status == VerificationStatus.VERIFIED)
        )
        if not driver.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Вы не верифицированы")
        
        order.driver_id = driver_user_id
        order.status = OrderStatus.NEGOTIATING
        await db.flush()
        await db.refresh(order)
        
        await NotificationService.create_notification(
            db, user_id=order.client_id, type="new_message",
            title="Водитель откликнулся", body="Водитель хочет выполнить ваш заказ. Откройте чат.",
            related_order_id=order.id,
        )
        return order
    '''        
    @staticmethod
    async def hire_driver(db: AsyncSession, order_id: uuid.UUID, client_id: uuid.UUID) -> Order:
        order = await OrderService.get_order(db, order_id)
        if order.client_id != client_id:
            raise HTTPException(status_code=403)
        if order.status != OrderStatus.NEGOTIATING:
            raise HTTPException(status_code=400)

        driver = await db.execute(
            select(DriverProfile).where(DriverProfile.user_id == order.driver_id)
        )
        dp = driver.scalar_one_or_none()
        if not dp:
            raise HTTPException(status_code=400, detail="Водитель не найден")

        order.status = OrderStatus.ACCEPTED
        order.accepted_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(order)
        return order
        
        
    @staticmethod
    async def reject_driver(db: AsyncSession, order_id: uuid.UUID, user_id: uuid.UUID) -> Order:
        order = await OrderService.get_order(db, order_id)
        if user_id not in [order.client_id, order.driver_id]:
            raise HTTPException(status_code=403)
        if order.status not in [OrderStatus.NEGOTIATING, OrderStatus.ACCEPTED]:
            raise HTTPException(status_code=400)

        old_driver_id = order.driver_id
        order.driver_id = None
        order.status = OrderStatus.SEARCHING
        await db.flush()
        await db.refresh(order)

        # Освобождаем водителя
        if old_driver_id:
            driver = await db.execute(
                select(DriverProfile).where(DriverProfile.user_id == old_driver_id)
            )
            dp = driver.scalar_one_or_none()
            if dp:
                dp.is_available = True

        notify_user_id = order.client_id if user_id == old_driver_id else old_driver_id
        if notify_user_id:
            await NotificationService.create_notification(
                db, user_id=notify_user_id, type="order_cancelled",
                title="Отказ", body="Вторая сторона отказалась",
                related_order_id=order.id,
            )
        return order
        
        
    @staticmethod
    async def respond_to_order(db: AsyncSession, order_id: uuid.UUID, driver_user_id: uuid.UUID) -> dict:
        order = await OrderService.get_order(db, order_id)
        if order.status != OrderStatus.SEARCHING:
            raise HTTPException(status_code=400, detail="Заказ уже не доступен")

        # Проверяем что водитель свободен
        driver_check = await db.execute(
            select(DriverProfile).where(
                DriverProfile.user_id == driver_user_id,
                DriverProfile.verification_status == VerificationStatus.VERIFIED,
                DriverProfile.is_available == True,
            )
        )
        if not driver_check.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Вы не верифицированы или заняты")

        # Проверяем не откликался ли уже
        existing = await db.execute(
            select(OrderResponseModel).where(OrderResponseModel.order_id == order_id, OrderResponseModel.driver_id == driver_user_id)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Вы уже откликнулись")

        resp = OrderResponseModel(order_id=order_id, driver_id=driver_user_id)
        db.add(resp)
        await db.flush()

        await NotificationService.create_notification(
            db, user_id=order.client_id, type="new_order",
            title="Новый отклик", body="Водитель откликнулся на ваш заказ",
            related_order_id=order.id,
        )
        return {"message": "Отклик отправлен"}    


    @staticmethod
    async def choose_driver(db: AsyncSession, order_id: uuid.UUID, client_id: uuid.UUID, driver_user_id: uuid.UUID) -> Order:
        order = await OrderService.get_order(db, order_id)
        if order.client_id != client_id:
            raise HTTPException(status_code=403)
        if order.status != OrderStatus.SEARCHING:
            raise HTTPException(status_code=400)

        resp = await db.execute(
            select(OrderResponseModel).where(OrderResponseModel.order_id == order_id, OrderResponseModel.driver_id == driver_user_id)
        )
        if not resp.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Водитель не откликался")
        
        driver = await db.execute(
            select(DriverProfile).where(
                DriverProfile.user_id == driver_user_id,
                DriverProfile.is_available == True,
            )
        )
        dp = driver.scalar_one_or_none()
        if not dp:
            raise HTTPException(status_code=400, detail="Водитель уже занят")

        dp.is_available = False

        order.driver_id = driver_user_id
        order.status = OrderStatus.NEGOTIATING
        await db.flush()
        await db.refresh(order)

        await NotificationService.create_notification(
            db, user_id=driver_user_id, type="order_accepted",
            title="Вас выбрали", body="Клиент хочет обсудить заказ",
            related_order_id=order.id,
        )
        return order