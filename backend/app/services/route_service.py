import uuid
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.route import Route
from app.models.order import Order
from app.utils.geocoding import calculate_distance_km, estimate_duration_min, calculate_price
from app.utils.logger import logger


class RouteService:
    @staticmethod
    async def calculate_and_save_route(db: AsyncSession, order_id: uuid.UUID) -> Route:
        result = await db.execute(select(Order).where(Order.id == order_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=404, detail="Заказ не найден")
        
        distance = calculate_distance_km(
            order.pickup_latitude, order.pickup_longitude,
            order.destination_latitude, order.destination_longitude
        )
        duration = estimate_duration_min(distance)
        price = calculate_price(distance)
        
        # Обновляем заказ
        order.estimated_distance_km = round(distance, 2)
        order.estimated_duration_min = duration
        order.price = price
        
        # Сохраняем или обновляем маршрут
        route_result = await db.execute(
            select(Route).where(Route.order_id == order_id)
        )
        route = route_result.scalar_one_or_none()
        
        if route:
            route.distance_km = round(distance, 2)
            route.estimated_duration_min = duration
        else:
            route = Route(
                order_id=order_id,
                distance_km=round(distance, 2),
                estimated_duration_min=duration,
                polyline=None,  # Заглушка, в реальности здесь была бы polyline от OSRM
            )
            db.add(route)
        
        await db.flush()
        logger.info(f"Route calculated for order {order_id}: {distance:.2f}km, {duration}min, {price}rub")
        
        return route
    
    @staticmethod
    async def get_route(db: AsyncSession, order_id: uuid.UUID) -> Route:
        result = await db.execute(select(Route).where(Route.order_id == order_id))
        route = result.scalar_one_or_none()
        if not route:
            raise HTTPException(status_code=404, detail="Маршрут не найден")
        return route