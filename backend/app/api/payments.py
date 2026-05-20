import uuid
from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.schemas.payment import PaymentResponse, PaymentMethodRequest
from app.services.payment_service import PaymentService
from app.services.notification_service import NotificationService
from app.api.dependencies import get_current_user, require_role
from app.models.user import User, UserRole
from app.models.order import Order
from app.models.payment import Payment
from sqlalchemy import select, func

router = APIRouter(prefix="/api/payments", tags=["Платежи"])


@router.post("/order/{order_id}", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(
    order_id: uuid.UUID,
    payment_data: PaymentMethodRequest | None = None,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    """Создание платежа для заказа."""
    payment_method = payment_data.payment_method if payment_data else "card"
    return await PaymentService.create_payment(db, order_id, user.id, payment_method)


@router.post("/{payment_id}/pay", response_model=PaymentResponse)
async def process_payment(
    payment_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    """Оплата (имитация)."""
    notification_service = NotificationService()
    return await PaymentService.process_payment(db, payment_id, user.id, notification_service)


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Получение информации о платеже."""
    payment = await PaymentService.get_payment(db, payment_id)
    # Проверка доступа через заказ
    order_result = await db.execute(select(Order).where(Order.id == payment.order_id))
    order = order_result.scalar_one_or_none()
    if order and order.client_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Нет доступа")
    return payment


@router.get("", response_model=dict)
async def get_my_payments(
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Список моих платежей."""
    payments, total = await PaymentService.get_user_payments(db, user.id, page, per_page)
    return {
        "items": [PaymentResponse.model_validate(p) for p in payments],
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@router.post("/webhook")
async def payment_webhook():
    """Вебхук от платёжного шлюза (имитация)."""
    return {"status": "ok"}

@router.get("/all")
async def get_all_payments(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select, func
    from app.models.payment import Payment
    query = select(Payment).order_by(Payment.created_at.desc())
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    offset = (page - 1) * per_page
    result = await db.execute(query.offset(offset).limit(per_page))
    payments = result.scalars().all()
    return {
        "items": [PaymentResponse.model_validate(p) for p in payments],
        "total": total, "page": page, "per_page": per_page,
    }
    
@router.get("/driver")
async def get_driver_payments(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select, func
    query = select(Payment).join(Order, Payment.order_id == Order.id).where(Order.driver_id == user.id).order_by(Payment.created_at.desc())
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    offset = (page - 1) * per_page
    result = await db.execute(query.offset(offset).limit(per_page))
    payments = result.scalars().all()
    return {"items": [PaymentResponse.model_validate(p) for p in payments], "total": total, "page": page, "per_page": per_page}