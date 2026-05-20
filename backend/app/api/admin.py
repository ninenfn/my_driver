import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.profile import DriverProfileResponse
from app.schemas.user import UserResponse
from app.schemas.document import DocumentResponse
from app.services.admin_service import AdminService
from app.services.notification_service import NotificationService
from app.api.dependencies import get_current_user, require_role
from app.models.user import User, UserRole
from app.utils.storage import storage
from app.models.document import Document
from fastapi.responses import Response
from sqlalchemy import select, func
from app.models.order import Order
from app.models.payment import Payment

router = APIRouter(prefix="/api/admin", tags=["Админ-панель"])


@router.get("/drivers/pending", response_model=list[DriverProfileResponse])
async def get_pending_drivers(
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Список водителей, ожидающих верификации."""
    drivers = await AdminService.get_pending_drivers(db)
    return [DriverProfileResponse.model_validate(d) for d in drivers]


@router.get("/drivers/{driver_id}/documents", response_model=list[DocumentResponse])
async def get_driver_documents(
    driver_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Документы водителя."""
    docs = await AdminService.get_driver_documents(db, driver_id)
    return [DocumentResponse.model_validate(d) for d in docs]


@router.patch("/drivers/{driver_id}/verify", response_model=DriverProfileResponse)
async def verify_driver(
    driver_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Верифицировать водителя."""
    notification_service = NotificationService()
    driver = await AdminService.verify_driver(db, driver_id, user.id, notification_service)
    return DriverProfileResponse.model_validate(driver)


@router.patch("/drivers/{driver_id}/reject", response_model=DriverProfileResponse)
async def reject_driver(
    driver_id: uuid.UUID,
    comment: str = Query(..., min_length=1),
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Отклонить верификацию водителя."""
    notification_service = NotificationService()
    driver = await AdminService.reject_driver(db, driver_id, user.id, comment, notification_service)
    return DriverProfileResponse.model_validate(driver)


@router.get("/users", response_model=dict)
async def get_all_users(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    role: str | None = Query(None, pattern="^(client|driver|admin)$"),
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    users, total = await AdminService.get_all_users(db, page, per_page, role)
    return {
        "items": users,
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@router.patch("/users/{user_id}/block", response_model=UserResponse)
async def block_user(
    user_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Заблокировать пользователя."""
    blocked = await AdminService.block_user(db, user_id)
    return UserResponse.model_validate(blocked)


@router.patch("/users/{user_id}/unblock", response_model=UserResponse)
async def unblock_user(
    user_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Разблокировать пользователя."""
    unblocked = await AdminService.unblock_user(db, user_id)
    return UserResponse.model_validate(unblocked)


@router.get("/statistics")
async def get_statistics(
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Статистика системы."""
    return await AdminService.get_statistics(db)


@router.get("/orders", response_model=dict)
async def get_all_orders(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Все заказы в системе."""
    from app.services.order_service import OrderService
    from app.schemas.order import OrderResponse
    orders, total = await OrderService.get_orders(db, user.id, "admin", None, page, per_page)
    return {
        "items": [OrderResponse.model_validate(o) for o in orders],
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@router.get("/logs")
async def get_logs(
    level: str | None = Query(None, pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$"),
    lines: int = Query(100, ge=1, le=1000),
    user: User = Depends(require_role(UserRole.ADMIN)),
):
    """Просмотр логов (последние строки)."""
    import os
    log_file = "logs/app.log"
    if not os.path.exists(log_file):
        return {"logs": []}
    
    with open(log_file, "r") as f:
        all_lines = f.readlines()
    
    if level:
        all_lines = [l for l in all_lines if f"| {level} " in l]
    
    return {"logs": all_lines[-lines:]}
    
@router.get("/documents/{document_id}/download")
async def admin_download_document(
    document_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Скачать документ (для админа)."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")
    
    file_content = await storage.download(doc.file_path)
    if not file_content:
        raise HTTPException(status_code=404, detail="Файл не найден в хранилище")
    
    return Response(
        content=file_content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'inline; filename="{doc.file_name}"'},
    )


@router.get("/documents/{document_id}/url")
async def admin_get_document_url(
    document_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Получить временную ссылку на документ (для админа)."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")
    
    url = await storage.get_url(doc.file_path)
    return {"url": url, "expires_in": 3600}

@router.get("/payments")
async def admin_payments(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    query = select(Payment).order_by(Payment.created_at.desc())
    count_result = await db.execute(select(func.count(Payment.id)))
    total = count_result.scalar() or 0
    offset = (page - 1) * per_page
    result = await db.execute(query.offset(offset).limit(per_page))
    payments = result.scalars().all()
    
    items = []
    for p in payments:
        order = await db.get(Order, p.order_id)
        client_email = None
        driver_email = None
        if order:
            client = await db.get(User, order.client_id)
            if client:
                client_email = client.email
            if order.driver_id:
                driver = await db.get(User, order.driver_id)
                if driver:
                    driver_email = driver.email
        
        items.append({
            "id": str(p.id), "order_id": str(p.order_id), "amount": p.amount,
            "status": p.status.value, "payment_method": p.payment_method.value,
            "transaction_id": p.transaction_id, "paid_at": p.paid_at, "created_at": p.created_at,
            "client_email": client_email, "driver_email": driver_email,
            "client_id": str(order.client_id) if order else None,
            "driver_id": str(order.driver_id) if order and order.driver_id else None,
        })
    
    return {"items": items, "total": total, "page": page, "per_page": per_page}
    
    
@router.get("/reviews")
async def admin_reviews(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    from app.models.review import Review
    from app.models.profile import DriverProfile
    
    count_result = await db.execute(select(func.count(Review.id)))
    total = count_result.scalar() or 0
    
    offset = (page - 1) * per_page
    result = await db.execute(
        select(Review).order_by(Review.created_at.desc()).offset(offset).limit(per_page)
    )
    reviews = result.scalars().all()
    
    items = []
    for r in reviews:
        reviewer_user = (await db.execute(select(User.email, User.role).where(User.id == r.reviewer_id))).first()
        target_user = (await db.execute(select(User.email, User.role).where(User.id == r.target_user_id))).first()
        
        reviewer_email = reviewer_user[0] if reviewer_user else str(r.reviewer_id)[:8]
        target_email = target_user[0] if target_user else str(r.target_user_id)[:8]
        target_role = target_user[1] if target_user else None
        
        target_profile_id = None
        if target_role == UserRole.DRIVER:
            dp_result = await db.execute(
                select(DriverProfile).where(DriverProfile.user_id == r.target_user_id)
            )
            dp = dp_result.scalar_one_or_none()
            if dp:
                target_profile_id = str(dp.id)
        
        items.append({
            "id": str(r.id),
            "order_id": str(r.order_id),
            "reviewer_id": str(r.reviewer_id),
            "target_user_id": str(r.target_user_id),
            "rating": r.rating,
            "comment": r.comment,
            "created_at": r.created_at,
            "reviewer_email": reviewer_email,
            "target_email": target_email,
            "target_profile_id": target_profile_id,
        })
    
    return {"items": items, "total": total, "page": page, "per_page": per_page}