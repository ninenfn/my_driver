import uuid
from math import cos, sin, asin, sqrt, radians
from sqlalchemy import select, func, and_, case
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User, UserRole
from app.models.profile import DriverProfile, VerificationStatus
from app.models.review import Review
from app.utils.logger import logger
from app.utils.geocoding import calculate_distance_km
from app.models.order import Order, OrderStatus
from app.models.order_response import OrderResponse as OrderResponseModel


class DriverService:
    @staticmethod
    async def get_drivers(
        db: AsyncSession,
        rating_min: float | None = None,
        rating_max: float | None = None,
        experience_min: int | None = None,
        experience_max: int | None = None,
        is_available: bool | None = None,
        verified_only: bool | None = None,
        search: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        radius_km: float | None = None,
        sort_by: str = "rating",
        sort_order: str = "desc",
        page: int = 1,
        per_page: int = 10,
    ) -> tuple[list[DriverProfile], int]:
        query = select(DriverProfile)
        
        filters = []
        
        if rating_min is not None:
            filters.append(DriverProfile.rating >= rating_min)
        if rating_max is not None:
            filters.append(DriverProfile.rating <= rating_max)
        if experience_min is not None:
            filters.append(DriverProfile.experience_years >= experience_min)
        if experience_max is not None:
            filters.append(DriverProfile.experience_years <= experience_max)
        if is_available is not None:
            filters.append(DriverProfile.is_available == is_available)
        if verified_only:
            filters.append(DriverProfile.verification_status == VerificationStatus.VERIFIED)
        if search:
            filters.append(DriverProfile.full_name.ilike(f"%{search}%"))
        
        if filters:
            query = query.where(and_(*filters))
        
        sort_column = getattr(DriverProfile, sort_by, DriverProfile.rating)
        if sort_order == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())
        
         result = await db.execute(query)
        all_drivers = list(result.scalars().all())
        
        if latitude is not None and longitude is not None and radius_km is not None:
            filtered_drivers = []
            for driver in all_drivers:
                if driver.current_latitude and driver.current_longitude:
                    distance = calculate_distance_km(
                        latitude, longitude,
                        driver.current_latitude, driver.current_longitude
                    )
                    if distance <= radius_km:
                        filtered_drivers.append(driver)
            all_drivers = filtered_drivers
        
        total = len(all_drivers)
        

        start = (page - 1) * per_page
        end = start + per_page
        drivers = all_drivers[start:end]
        
        return drivers, total
    
    @staticmethod
    async def get_driver_by_id(db: AsyncSession, driver_id: uuid.UUID) -> DriverProfile:
        result = await db.execute(
            select(DriverProfile).where(DriverProfile.id == driver_id)
        )
        driver = result.scalar_one_or_none()
        if not driver:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Водитель не найден")
        return driver
    
    @staticmethod
    async def get_nearby_drivers(
        db: AsyncSession,
        latitude: float,
        longitude: float,
        radius_km: float = 10.0,
        limit: int = 20,
    ) -> list[dict]:
        """Возвращает ближайших доступных водителей."""
        result = await db.execute(
            select(DriverProfile).where(
                and_(
                    DriverProfile.is_available == True,
                    DriverProfile.verification_status == VerificationStatus.VERIFIED,
                )
            )
        )
        drivers = result.scalars().all()
        
        nearby = []
        for driver in drivers:
            if driver.current_latitude and driver.current_longitude:
                distance = calculate_distance_km(
                    latitude, longitude,
                    driver.current_latitude, driver.current_longitude
                )
                if distance <= radius_km:
                    nearby.append({
                        "driver": driver,
                        "distance_km": round(distance, 2),
                    })
        
        nearby.sort(key=lambda x: x["distance_km"])
        
        return nearby[:limit]
    
    @staticmethod
    async def get_top_rated_drivers(db: AsyncSession, limit: int = 10) -> list[DriverProfile]:
        result = await db.execute(
            select(DriverProfile)
            .where(
                and_(
                    DriverProfile.verification_status == VerificationStatus.VERIFIED,
                    DriverProfile.total_reviews > 0,
                )
            )
            .order_by(DriverProfile.rating.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
        
        
    @staticmethod
    async def get_available_orders(db: AsyncSession, driver_id: uuid.UUID) -> list[Order]:
        driver = await db.execute(
            select(DriverProfile).where(
                DriverProfile.user_id == driver_id,
                DriverProfile.verification_status == VerificationStatus.VERIFIED,
            )
        )
        if not driver.scalar_one_or_none():
            return []  
        
        result = await db.execute(
            select(Order).where(
                Order.status == OrderStatus.SEARCHING,
                Order.driver_id == None,
            ).order_by(Order.created_at.desc())
        )
        return list(result.scalars().all())
        
    @staticmethod
    async def get_order_responses(db: AsyncSession, order_id: uuid.UUID) -> list[dict]:
        result = await db.execute(
            select(OrderResponseModel, DriverProfile)
            .join(DriverProfile, DriverProfile.user_id == OrderResponseModel.driver_id)
            .where(OrderResponseModel.order_id == order_id)
            .order_by(OrderResponseModel.created_at.desc())
        )
        rows = result.all()
        return [
            {"id": resp.id, "driver_id": resp.driver_id, "driver_name": dp.full_name,
             "rating": dp.rating, "experience": dp.experience_years, "created_at": resp.created_at,
             "profile_id": str(dp.id), "is_available": dp.is_available}
            for resp, dp in rows
        ]  

    @staticmethod
    async def choose_driver(db: AsyncSession, order_id: uuid.UUID, client_id: uuid.UUID, driver_user_id: uuid.UUID) -> Order:
        order = await OrderService.get_order(db, order_id)
        if order.client_id != client_id:
            raise HTTPException(status_code=403)
        if order.status != OrderStatus.SEARCHING:
            raise HTTPException(status_code=400)

        resp = await db.execute(
            select(OrderResponse).where(OrderResponse.order_id == order_id, OrderResponse.driver_id == driver_user_id)
        )
        if not resp.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Водитель не откликался")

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