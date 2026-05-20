from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, Set
import json
from app.utils.logger import logger


class ConnectionManager:
    """Менеджер WebSocket-соединений."""
    
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        logger.info(f"WebSocket connected: user={user_id}, total connections={len(self.active_connections[user_id])}")
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
            logger.info(f"WebSocket disconnected: user={user_id}")
    
    async def send_personal_message(self, message: dict, user_id: str):
        """Отправляет сообщение конкретному пользователю."""
        if user_id in self.active_connections:
            dead_connections = set()
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_text(json.dumps(message, default=str))
                except Exception:
                    dead_connections.add(connection)
            # Чистим мёртвые соединения
            for conn in dead_connections:
                self.active_connections[user_id].discard(conn)
    
    async def send_to_chat_room(self, message: dict, order_id: str, exclude_user_id: str | None = None):
        """Отправляет сообщение всем участникам чата заказа."""
        # Этот метод должен вызываться с передачей списка участников
        pass
    
    async def broadcast(self, message: dict):
        """Отправляет сообщение всем подключённым пользователям."""
        for user_id in self.active_connections:
            await self.send_personal_message(message, user_id)
    
    def is_user_online(self, user_id: str) -> bool:
        """Проверяет, онлайн ли пользователь."""
        return user_id in self.active_connections and len(self.active_connections[user_id]) > 0


manager = ConnectionManager()