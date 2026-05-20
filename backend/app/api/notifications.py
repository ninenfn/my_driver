import uuid
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.notification import NotificationResponse, UnreadCountResponse
from app.services.notification_service import NotificationService
from app.api.dependencies import get_current_user
from app.api.websocket import manager
from app.models.user import User
from app.utils.security import decode_token

router = APIRouter(prefix="/api/notifications", tags=["Уведомления"])


@router.get("", response_model=dict)
async def get_notifications(
    unread_only: bool = Query(False),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Получение списка уведомлений."""
    notifications, total = await NotificationService.get_notifications(
        db, user.id, unread_only, page, per_page
    )
    return {
        "items": [NotificationResponse.model_validate(n) for n in notifications],
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@router.get("/unread-count", response_model=UnreadCountResponse)
async def get_unread_count(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Количество непрочитанных уведомлений."""
    count = await NotificationService.get_unread_count(db, user.id)
    return {"count": count}


@router.patch("/{notification_id}/read")
async def mark_as_read(
    notification_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Отметить уведомление как прочитанное."""
    await NotificationService.mark_as_read(db, notification_id, user.id)
    return {"message": "Уведомление отмечено как прочитанное"}


@router.patch("/read-all")
async def mark_all_as_read(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Отметить все уведомления как прочитанные."""
    await NotificationService.mark_all_as_read(db, user.id)
    return {"message": "Все уведомления отмечены как прочитанные"}


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Удаление уведомления."""
    await NotificationService.delete_notification(db, notification_id, user.id)
    return {"message": "Уведомление удалено"}


@router.websocket("/ws")
async def websocket_notifications(
    websocket: WebSocket,
    token: str = Query(...),
):
    """WebSocket для получения уведомлений в реальном времени."""
    payload = decode_token(token)
    if not payload:
        await websocket.close(code=4001)
        return
    
    user_id = payload.get("sub")
    if not user_id:
        await websocket.close(code=4001)
        return
    
    await manager.connect(websocket, user_id)
    
    try:
        while True:
            # Keep-alive, ждём сообщений
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)