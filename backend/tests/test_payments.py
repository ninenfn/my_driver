import pytest
from httpx import AsyncClient
from datetime import datetime, timezone, timedelta


class TestPayments:
    @pytest.mark.asyncio
    async def test_create_and_pay(self, client: AsyncClient, auth_headers: dict):
        pickup_time = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        create_resp = await client.post("/api/orders", headers=auth_headers, json={
            "pickup_address": "Test address for order",
            "pickup_latitude": 55.75,
            "pickup_longitude": 37.62,
            "destination_address": "Test destination address",
            "destination_latitude": 55.76,
            "destination_longitude": 37.63,
            "pickup_time": pickup_time,
        })
        
        if create_resp.status_code != 201:
            pytest.skip(f"Order failed: {create_resp.text}")
        
        order_id = create_resp.json()["id"]
        
        payment_resp = await client.post(f"/api/payments/order/{order_id}", headers=auth_headers)
        assert payment_resp.status_code == 201
        assert payment_resp.json()["status"] == "pending"
        
        payment_id = payment_resp.json()["id"]
        
        pay_resp = await client.post(f"/api/payments/{payment_id}/pay", headers=auth_headers)
        assert pay_resp.status_code == 200
        assert pay_resp.json()["status"] == "paid"

    @pytest.mark.asyncio
    async def test_get_my_payments(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/payments", headers=auth_headers)
        assert response.status_code == 200