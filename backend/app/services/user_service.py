import uuid
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.profile import ClientProfile, DriverProfile
from app.utils.security import get_password_hash, verify_password
from app.utils.logger import logger


class UserService:
    @staticmethod
    async def get_current_user(db: AsyncSession, user_id: uuid.UUID) -> User:
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        return user
    
    @staticmethod
    async def change_password(
        db: AsyncSession, user_id: uuid.UUID, old_password: str, new_password: str
    ) -> None:
        user = await UserService.get_current_user(db, user_id)
        
        if not verify_password(old_password, user.password_hash):
            raise HTTPException(status_code=400, detail="Неверный текущий пароль")
        
        user.password_hash = get_password_hash(new_password)
        await db.flush()
        
        logger.info(f"Password changed for user: {user_id}")
    
    @staticmethod
    async def create_client_profile(
        db: AsyncSession, user_id: uuid.UUID, data: dict
    ) -> ClientProfile:
         result = await db.execute(
            select(ClientProfile).where(ClientProfile.user_id == user_id)
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Профиль клиента уже существует")
        
        profile = ClientProfile(user_id=user_id, **data)
        db.add(profile)
        await db.flush()
        await db.refresh(profile)
        logger.info(f"Client profile created for user: {user_id}")
        return profile
    
    @staticmethod
    async def update_client_profile(
        db: AsyncSession, user_id: uuid.UUID, data: dict
    ) -> ClientProfile:
        result = await db.execute(
            select(ClientProfile).where(ClientProfile.user_id == user_id)
        )
        profile = result.scalar_one_or_none()
        if not profile:
            raise HTTPException(status_code=404, detail="Профиль клиента не найден")
        
        for key, value in data.items():
            if value is not None:
                setattr(profile, key, value)
        
        await db.flush()
        await db.refresh(profile)
        logger.info(f"Client profile updated for user: {user_id}")
        return profile
    
    @staticmethod
    async def get_client_profile(db: AsyncSession, user_id: uuid.UUID) -> ClientProfile:
        result = await db.execute(
            select(ClientProfile).where(ClientProfile.user_id == user_id)
        )
        profile = result.scalar_one_or_none()
        if not profile:
            raise HTTPException(status_code=404, detail="Профиль клиента не найден")
        return profile
    
    @staticmethod
    async def create_driver_profile(
        db: AsyncSession, user_id: uuid.UUID, data: dict
    ) -> DriverProfile:
        result = await db.execute(
            select(DriverProfile).where(DriverProfile.user_id == user_id)
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Профиль водителя уже существует")
        
        profile = DriverProfile(user_id=user_id, **data)
        db.add(profile)
        await db.flush()
        await db.refresh(profile)
        logger.info(f"Driver profile created for user: {user_id}")
        return profile
    
    @staticmethod
    async def update_driver_profile(
        db: AsyncSession, user_id: uuid.UUID, data: dict
    ) -> DriverProfile:
        result = await db.execute(
            select(DriverProfile).where(DriverProfile.user_id == user_id)
        )
        profile = result.scalar_one_or_none()
        if not profile:
            raise HTTPException(status_code=404, detail="Профиль водителя не найден")
        
        for key, value in data.items():
            if value is not None:
                setattr(profile, key, value)
        
        await db.flush()
        await db.refresh(profile)
        logger.info(f"Driver profile updated for user: {user_id}")
        return profile
    
    @staticmethod
    async def get_driver_profile(db: AsyncSession, user_id: uuid.UUID) -> DriverProfile:
        result = await db.execute(
            select(DriverProfile).where(DriverProfile.user_id == user_id)
        )
        profile = result.scalar_one_or_none()
        if not profile:
            raise HTTPException(status_code=404, detail="Профиль водителя не найден")
        return profile
    
    @staticmethod
    async def update_driver_location(
        db: AsyncSession, user_id: uuid.UUID, latitude: float, longitude: float
    ) -> DriverProfile:
        profile = await UserService.get_driver_profile(db, user_id)
        profile.current_latitude = latitude
        profile.current_longitude = longitude
        from datetime import datetime, timezone
        profile.location_updated_at = datetime.now(timezone.utc)
        await db.flush()
        return profile
    
    @staticmethod
    async def update_driver_availability(
        db: AsyncSession, user_id: uuid.UUID, is_available: bool
    ) -> DriverProfile:
        profile = await UserService.get_driver_profile(db, user_id)
        profile.is_available = is_available
        await db.flush()
        logger.info(f"Driver {user_id} availability changed to: {is_available}")
        return profile