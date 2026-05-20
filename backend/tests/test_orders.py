import pytest
from httpx import AsyncClient
from datetime import datetime, timezone, timedelta


class TestOrders:
    @pytest.mark.asyncio
    async def test_create_order(self, client: AsyncClient):
        # Регистрируем клиента
        reg = await client.post("/api/auth/register", json={
            "email": "orderclient@test.com",
            "password": "client123",
            "role": "client",
        })
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        pickup_time = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        response = await client.post("/api/orders", headers=headers, json={
            "pickup_address": "Москва, Красная площадь, 1",
            "pickup_latitude": 55.7539,
            "pickup_longitude": 37.6208,
            "destination_address": "Москва, Арбат, 1",
            "destination_latitude": 55.7512,
            "destination_longitude": 37.6000,
            "pickup_time": pickup_time,
            "comment": "Тестовый заказ",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "searching"
        assert data["price"] is not None

    @pytest.mark.asyncio
    async def test_get_my_orders(self, client: AsyncClient):
        reg = await client.post("/api/auth/register", json={
            "email": "orderlist@test.com",
            "password": "client123",
            "role": "client",
        })
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        response = await client.get("/api/orders", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_create_order_unauthorized(self, client: AsyncClient):
        response = await client.post("/api/orders", json={
            "pickup_address": "Test",
            "pickup_latitude": 55.75,
            "pickup_longitude": 37.62,
            "destination_address": "Test2",
            "destination_latitude": 55.75,
            "destination_longitude": 37.63,
            "pickup_time": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        })
        assert response.status_code == 401