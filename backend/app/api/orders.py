import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.order import OrderCreateRequest, OrderResponse, OrderStatusUpdateRequest
from app.services.order_service import OrderService
from app.services.route_service import RouteService
from app.api.dependencies import get_current_user, require_role
from app.models.user import User, UserRole
from app.services.driver_service import DriverService
from app.models.order import OrderStatus
from app.utils.geocoding import calculate_distance_km, estimate_duration_min
from app.config import settings
from app.schemas.order import OrderCreateRequest
from datetime import datetime
from sqlalchemy import select
from app.models.order_response import OrderResponse as OrderResponseModel

router = APIRouter(prefix="/api/orders", tags=["Заказы"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    data: OrderCreateRequest,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    """Создание нового заказа."""
    return await OrderService.create_order(db, user.id, data.model_dump())


@router.get("", response_model=dict)
async def get_my_orders(
    status_filter: str | None = Query(None, pattern="^(pending|searching|accepted|in_progress|completed|cancelled)$"),
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Получение списка заказов."""
    orders, total = await OrderService.get_orders(db, user.id, user.role.value, status_filter, page, per_page)
    return {
        "items": [OrderResponse.model_validate(o) for o in orders],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page if total > 0 else 0,
    }

@router.get("/available", response_model=dict)
async def get_available_orders(
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    orders = await DriverService.get_available_orders(db, user.id)
    return {
        "items": [OrderResponse.model_validate(o) for o in orders],
        "total": len(orders),
    }
    
    
@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Детали заказа."""
    order = await OrderService.get_order(db, order_id)
    if user.role not in [UserRole.ADMIN] and user.id not in [order.client_id, order.driver_id]:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Нет доступа")
    return order


@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: uuid.UUID,
    data: OrderStatusUpdateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Обновление статуса заказа."""
    return await OrderService.update_order_status(db, order_id, user.id, data.status, data.cancellation_reason)


@router.post("/{order_id}/assign/{driver_id}", response_model=OrderResponse)
async def assign_driver(
    order_id: uuid.UUID,
    driver_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    """Назначить водителя."""
    return await OrderService.assign_driver_to_order(db, order_id, driver_id, user.id)


@router.post("/{order_id}/accept", response_model=OrderResponse)
async def accept_order(
    order_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    return await OrderService.accept_order(db, order_id, user.id)


@router.post("/{order_id}/reject")
async def reject_order(
    order_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    order = await OrderService.get_order(db, order_id)
    if order.status != OrderStatus.SEARCHING:
        raise HTTPException(status_code=400, detail="Заказ уже недоступен")
    return {"message": "Заказ отклонён"}
    
    
@router.post("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: uuid.UUID,
    reason: str | None = None,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    """Отменить заказ."""
    return await OrderService.update_order_status(db, order_id, user.id, "cancelled", reason or "Отменено клиентом")


@router.post("/{order_id}/start", response_model=OrderResponse)
async def start_order(
    order_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    """Начать поездку."""
    return await OrderService.update_order_status(db, order_id, user.id, "in_progress")


@router.post("/{order_id}/complete", response_model=OrderResponse)
async def complete_order(
    order_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await OrderService.update_order_status(db, order_id, user.id, "completed")


@router.post("/{order_id}/route/calculate")
async def calculate_route(
    order_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Рассчитать маршрут."""
    route = await RouteService.calculate_and_save_route(db, order_id)
    return route


@router.get("/{order_id}/route")
async def get_route(
    order_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Получить маршрут."""
    return await RouteService.get_route(db, order_id)
    
@router.post("/{order_id}/hire", response_model=OrderResponse)
async def hire_driver(
    order_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    return await OrderService.hire_driver(db, order_id, user.id)

@router.post("/{order_id}/reject-driver", response_model=OrderResponse)
async def reject_driver(
    order_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await OrderService.reject_driver(db, order_id, user.id)


@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: uuid.UUID,
    data: OrderCreateRequest,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    order = await OrderService.get_order(db, order_id)
    if order.client_id != user.id:
        raise HTTPException(status_code=403, detail="Не ваш заказ")
    if order.status not in [OrderStatus.SEARCHING, OrderStatus.PENDING]:
        raise HTTPException(status_code=400, detail="Редактировать можно только не принятый заказ")
    
    order.pickup_address = data.pickup_address
    order.pickup_latitude = data.pickup_latitude
    order.pickup_longitude = data.pickup_longitude
    order.destination_address = data.destination_address
    order.destination_latitude = data.destination_latitude
    order.destination_longitude = data.destination_longitude
    
    # Парсим pickup_time
    pickup_time_value = data.pickup_time
    if isinstance(pickup_time_value, str):
        pickup_time_value = datetime.fromisoformat(pickup_time_value)
    order.pickup_time = pickup_time_value
    
    order.comment = data.comment
    
    distance = calculate_distance_km(data.pickup_latitude, data.pickup_longitude, data.destination_latitude, data.destination_longitude)
    order.estimated_distance_km = round(distance, 2)
    order.estimated_duration_min = estimate_duration_min(distance)
    
    price_per_km = data.price_per_km if hasattr(data, 'price_per_km') else settings.PRICE_PER_KM
    order.price = max(settings.MIN_ORDER_PRICE, round(distance * price_per_km, 2))
    
    await db.flush()
    await db.refresh(order)
    return order

@router.get("/{order_id}/responses")
async def get_order_responses(
    order_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await DriverService.get_order_responses(db, order_id)

@router.post("/{order_id}/choose/{driver_id}", response_model=OrderResponse)
async def choose_driver(
    order_id: uuid.UUID,
    driver_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
):
    return await OrderService.choose_driver(db, order_id, user.id, driver_id)

@router.post("/{order_id}/respond")
async def respond_to_order(
    order_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    return await OrderService.respond_to_order(db, order_id, user.id)
    
@router.get("/{order_id}/has-responded")
async def has_responded(
    order_id: uuid.UUID,
    user: User = Depends(require_role(UserRole.DRIVER)),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(
        select(OrderResponseModel).where(
            OrderResponseModel.order_id == order_id,
            OrderResponseModel.driver_id == user.id,
        )
    )
    return {"responded": existing.scalar_one_or_none() is not None}