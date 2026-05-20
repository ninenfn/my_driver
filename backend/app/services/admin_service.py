import uuid
from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User, UserRole
from app.models.profile import DriverProfile, VerificationStatus
from app.models.order import Order
from app.models.document import Document
from app.services.notification_service import NotificationService
from app.utils.logger import logger
from datetime import datetime, timezone


class AdminService:
    @staticmethod
    async def get_pending_drivers(db: AsyncSession) -> list[DriverProfile]:
        result = await db.execute(
            select(DriverProfile).where(
                DriverProfile.verification_status == VerificationStatus.PENDING
            )
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_driver_documents(db: AsyncSession, driver_id: uuid.UUID) -> list[Document]:
        result = await db.execute(
            select(Document).where(Document.driver_id == driver_id)
        )
        return list(result.scalars().all())
        
    @staticmethod
    async def verify_driver(
        db: AsyncSession,
        driver_id: uuid.UUID,
        admin_id: uuid.UUID,
        notification_service: NotificationService,
    ) -> DriverProfile:
        result = await db.execute(
            select(DriverProfile).where(DriverProfile.id == driver_id)
        )
        driver = result.scalar_one_or_none()
        if not driver:
            raise HTTPException(status_code=404, detail="Водитель не найден")
        
        driver.verification_status = VerificationStatus.VERIFIED
        driver.verified_at = datetime.now(timezone.utc)
        driver.verified_by = admin_id
        driver.verification_comment = None
        
        await db.flush()
        await db.refresh(driver)  # <-- ВОТ ЭТО НУЖНО
        
        logger.info(f"Driver {driver_id} verified by admin {admin_id}")
        
        await notification_service.create_notification(
            db,
            user_id=driver.user_id,
            type="verification_approved",
            title="Верификация пройдена",
            body="Поздравляем! Ваш аккаунт верифицирован.",
        )
        
        return driver
        
    @staticmethod
    async def reject_driver(
        db: AsyncSession,
        driver_id: uuid.UUID,
        admin_id: uuid.UUID,
        comment: str,
        notification_service: NotificationService,
    ) -> DriverProfile:
        result = await db.execute(
            select(DriverProfile).where(DriverProfile.id == driver_id)
        )
        driver = result.scalar_one_or_none()
        if not driver:
            raise HTTPException(status_code=404, detail="Водитель не найден")
        
        driver.verification_status = VerificationStatus.REJECTED
        driver.verification_comment = comment
        
        await db.flush()
        await db.refresh(driver)  # <-- И ТУТ
        
        logger.info(f"Driver {driver_id} rejected by admin {admin_id}: {comment}")
        
        await notification_service.create_notification(
            db,
            user_id=driver.user_id,
            type="verification_rejected",
            title="Верификация отклонена",
            body=f"Причина: {comment}",
        )
        
        return driver
    
    @staticmethod
    async def get_all_users(db: AsyncSession, page: int = 1, per_page: int = 20, role: str | None = None) -> tuple[list[dict], int]:
        query = select(User)
        if role:
            query = query.where(User.role == role)
        query = query.order_by(User.created_at.desc())
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0
        
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)
        
        result = await db.execute(query)
        users = result.scalars().all()
        
        user_list = []
        for u in users:
            user_dict = {
                "id": str(u.id),
                "email": u.email,
                "role": u.role.value,
                "is_active": u.is_active,
                "is_blocked": u.is_blocked,
                "created_at": u.created_at,
                "verification_status": None,
                "profile_id": None,
            }
            if u.role == UserRole.DRIVER:
                dp_result = await db.execute(
                    select(DriverProfile).where(DriverProfile.user_id == u.id)
                )
                dp = dp_result.scalar_one_or_none()
                if dp:
                    user_dict["verification_status"] = dp.verification_status.value
                    user_dict["profile_id"] = str(dp.id)
            user_list.append(user_dict)
        
        return user_list, total
    
    @staticmethod
    async def block_user(db: AsyncSession, user_id: uuid.UUID) -> User:
        user = await db.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        user.is_blocked = True
        await db.flush()
        logger.info(f"User {user_id} blocked")
        return user
    
    @staticmethod
    async def unblock_user(db: AsyncSession, user_id: uuid.UUID) -> User:
        user = await db.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        user.is_blocked = False
        await db.flush()
        logger.info(f"User {user_id} unblocked")
        return user
    
    @staticmethod
    async def get_statistics(db: AsyncSession) -> dict:
        total_users_result = await db.execute(select(func.count(User.id)))
        total_users = total_users_result.scalar() or 0
        
        total_clients = await db.execute(
            select(func.count(User.id)).where(User.role == UserRole.CLIENT)
        )
        total_drivers = await db.execute(
            select(func.count(User.id)).where(User.role == UserRole.DRIVER)
        )
        total_orders = await db.execute(select(func.count(Order.id)))
        completed_orders = await db.execute(
            select(func.count(Order.id)).where(Order.status == "completed")
        )
        
        total_revenue_result = await db.execute(
            select(func.sum(Order.price)).where(Order.status == "completed")
        )
        total_revenue = total_revenue_result.scalar() or 0
        
        verified_drivers_result = await db.execute(
            select(func.count(DriverProfile.id)).where(
                DriverProfile.verification_status == VerificationStatus.VERIFIED
            )
        )
        verified_drivers = verified_drivers_result.scalar() or 0
        
        return {
            "total_users": total_users,
            "total_clients": total_clients.scalar() or 0,
            "total_drivers": total_drivers.scalar() or 0,
            "verified_drivers": verified_drivers,
            "total_orders": total_orders.scalar() or 0,
            "completed_orders": completed_orders.scalar() or 0,
            "total_revenue": round(float(total_revenue), 2),
        }