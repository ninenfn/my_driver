import uuid
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.message import MessageCreateRequest, MessageResponse
from app.services.message_service import MessageService
from app.services.notification_service import NotificationService
from app.api.dependencies import get_current_user
from app.api.websocket import manager
from app.models.user import User
from app.utils.security import decode_token
import json

router = APIRouter(prefix="/api/orders", tags=["Чат"])


@router.get("/{order_id}/messages", response_model=dict)
async def get_messages(
    order_id: uuid.UUID,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
    driver_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    messages, total = await MessageService.get_messages(db, order_id, user.id, driver_id, page, per_page)
    return {
        "items": [MessageResponse.model_validate(m) for m in messages],
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@router.post("/{order_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    order_id: uuid.UUID,
    data: MessageCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Отправка сообщения."""
    notification_service = NotificationService()
    message = await MessageService.send_message(db, order_id, user.id, data.text, notification_service)
    
    # Отправка через WebSocket получателю (если онлайн)
    from sqlalchemy import select
    from app.models.order import Order
    order_result = await db.execute(select(Order).where(Order.id == order_id))
    order = order_result.scalar_one_or_none()
    if order:
        recipient_id = str(order.driver_id) if str(user.id) == str(order.client_id) else str(order.client_id)
        if recipient_id:
            ws_message = {
                "type": "new_message",
                "data": MessageResponse.model_validate(message).model_dump(),
            }
            await manager.send_personal_message(ws_message, recipient_id)
    
    return message


@router.patch("/{order_id}/messages/{message_id}/read")
async def mark_message_read(
    order_id: uuid.UUID,
    message_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Отметить сообщение прочитанным."""
    await MessageService.mark_message_read(db, message_id, user.id)
    return {"message": "Сообщение отмечено как прочитанное"}


@router.websocket("/ws/chat/{order_id}")
async def websocket_chat(
    websocket: WebSocket,
    order_id: str,
    token: str = Query(...),
):
    """WebSocket для чата заказа."""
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
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            await manager.send_personal_message(
                {
                    "type": "new_message",
                    "data": {
                        "order_id": order_id,
                        "sender_id": user_id,
                        "text": message_data.get("text", ""),
                    },
                },
                user_id,
            )
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)