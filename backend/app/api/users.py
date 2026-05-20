import uuid
from fastapi import APIRouter, Depends, UploadFile, File, status, HTTPException
from fastapi.responses import FileResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.schemas.profile import (
    ClientProfileCreate, ClientProfileResponse,
    DriverProfileCreate, DriverProfileResponse,
    UpdateLocationRequest, UpdateAvailabilityRequest,
)
from app.schemas.document import DocumentResponse
from app.services.user_service import UserService
from app.api.dependencies import get_current_user, require_role
from app.models.user import User, UserRole
from app.models.document import Document, DocumentType
from app.utils.storage import storage
from app.config import settings
from app.utils.logger import logger
from fastapi import HTTPException
from sqlalchemy import select
from app.models.profile import DriverProfile, ClientProfile

router = APIRouter(prefix="/api/profile", tags=["Профили"])


# ===== Клиент =====

@router.post("/client", response_model=ClientProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_client_profile(
    data: ClientProfileCreate,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    return await UserService.create_client_profile(db, user.id, data.model_dump(exclude_none=True))


@router.get("/client", response_model=ClientProfileResponse)
async def get_client_profile(
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    return await UserService.get_client_profile(db, user.id)


@router.patch("/client", response_model=ClientProfileResponse)
async def update_client_profile(
    data: ClientProfileCreate,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    return await UserService.update_client_profile(db, user.id, data.model_dump(exclude_none=True))


# ===== Водитель =====

@router.post("/driver", response_model=DriverProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_driver_profile(
    data: DriverProfileCreate,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    return await UserService.create_driver_profile(db, user.id, data.model_dump(exclude_none=True))


@router.get("/driver", response_model=DriverProfileResponse)
async def get_driver_profile(
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    return await UserService.get_driver_profile(db, user.id)


@router.patch("/driver", response_model=DriverProfileResponse)
async def update_driver_profile(
    data: DriverProfileCreate,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    return await UserService.update_driver_profile(db, user.id, data.model_dump(exclude_none=True))


@router.patch("/driver/location", response_model=DriverProfileResponse)
async def update_location(
    data: UpdateLocationRequest,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    return await UserService.update_driver_location(db, user.id, data.latitude, data.longitude)


@router.patch("/driver/availability", response_model=DriverProfileResponse)
async def update_availability(
    data: UpdateAvailabilityRequest,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    return await UserService.update_driver_availability(db, user.id, data.is_available)


# ===== Документы водителя =====

@router.post("/driver/documents", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    document_type: str = "driver_license",
    file: UploadFile = File(...),
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    """Загрузка документа водителя (в S3 или локально)."""
    if document_type not in ["driver_license", "passport"]:
        raise HTTPException(status_code=400, detail="Недопустимый тип документа")
    
    # Проверяем размер
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"Файл превышает {settings.MAX_UPLOAD_SIZE_MB}MB")
    
    # Получаем профиль водителя
    driver = await UserService.get_driver_profile(db, user.id)
    
    # Загружаем в хранилище
    file_path = await storage.upload(
        file_content=content,
        filename=file.filename or f"document_{uuid.uuid4()}",
        folder=str(user.id),
    )
    
    # Запись в БД
    doc = Document(
        driver_id=driver.id,
        document_type=DocumentType(document_type),
        file_path=file_path,
        file_name=file.filename or "unknown",
        file_size=len(content),
        storage_type=settings.STORAGE_TYPE,
    )
    db.add(doc)
    await db.flush()
    
    logger.info(f"Document uploaded: {doc.id} by user {user.id} -> {file_path} (storage={settings.STORAGE_TYPE})")
    
    return doc


@router.get("/driver/documents", response_model=list[DocumentResponse])
async def get_documents(
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    """Список загруженных документов."""
    driver = await UserService.get_driver_profile(db, user.id)
    result = await db.execute(
        select(Document).where(Document.driver_id == driver.id)
    )
    return list(result.scalars().all())


@router.get("/driver/documents/{document_id}/download")
async def download_document(
    document_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    """Скачать файл документа."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")
    
    driver = await UserService.get_driver_profile(db, user.id)
    if doc.driver_id != driver.id:
        raise HTTPException(status_code=403, detail="Нет доступа")
    
    file_content = await storage.download(doc.file_path)
    if not file_content:
        raise HTTPException(status_code=404, detail="Файл не найден в хранилище")
    
    return Response(
        content=file_content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{doc.file_name}"'},
    )


@router.get("/driver/documents/{document_id}/url")
async def get_document_url(
    document_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    """Получить временную ссылку на документ."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")
    
    driver = await UserService.get_driver_profile(db, user.id)
    if doc.driver_id != driver.id:
        raise HTTPException(status_code=403, detail="Нет доступа")
    
    url = await storage.get_url(doc.file_path)
    return {"url": url, "expires_in": 3600}


@router.delete("/driver/documents/{document_id}")
async def delete_document(
    document_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    """Удаление документа."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")
    
    driver = await UserService.get_driver_profile(db, user.id)
    if doc.driver_id != driver.id:
        raise HTTPException(status_code=403, detail="Нет доступа")
    
    # Удаляем из хранилища
    await storage.delete(doc.file_path)
    
    await db.delete(doc)
    await db.flush()
    
    return {"message": "Документ удалён"}

@router.get("/user/{user_id}")
async def get_user_info(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    target = await db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    result = {"id": str(target.id), "email": target.email, "role": target.role.value, "full_name": target.email}
    
    if target.role == UserRole.DRIVER:
        dp = await db.execute(select(DriverProfile).where(DriverProfile.user_id == user_id))
        dpr = dp.scalar_one_or_none()
        if dpr:
            result["full_name"] = dpr.full_name
            result["phone"] = dpr.phone
            result["rating"] = dpr.rating
            result["total_rides"] = dpr.total_rides
            result["total_reviews"] = dpr.total_reviews
            result["about_me"] = dpr.about_me
            result["experience_years"] = dpr.experience_years
    elif target.role == UserRole.CLIENT:
        cp = await db.execute(select(ClientProfile).where(ClientProfile.user_id == user_id))
        cpr = cp.scalar_one_or_none()
        if cpr:
            result["full_name"] = cpr.full_name
            result["phone"] = cpr.phone
            result["car_brand"] = cpr.car_brand
            result["car_model"] = cpr.car_model
            result["car_year"] = cpr.car_year
            result["car_number"] = cpr.car_number
    
    return result