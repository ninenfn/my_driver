import pytest
from httpx import AsyncClient
from datetime import datetime, timezone, timedelta


class TestReviews:
    @pytest.mark.asyncio
    async def test_create_review(self, client: AsyncClient, auth_headers: dict, driver_auth_headers: dict):
        pickup_time = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        create_resp = await client.post("/api/orders", headers=auth_headers, json={
            "pickup_address": "Test address for order",
            "pickup_latitude": 55.75,
            "pickup_longitude": 37.62,
            "destination_address": "Test destination address",
            "destination_latitude": 55.76,
            "destination_longitude": 37.63,
            "pickup_time": pickup_time,
        })
        order_id = create_resp.json()["id"]
        
        # Водитель принимает, начинает, завершает
        await client.post(f"/api/orders/{order_id}/accept", headers=driver_auth_headers)
        await client.post(f"/api/orders/{order_id}/start", headers=driver_auth_headers)
        await client.post(f"/api/orders/{order_id}/complete", headers=driver_auth_headers)
        
        response = await client.post("/api/reviews", headers=auth_headers, json={
            "order_id": order_id,
            "rating": 5,
            "comment": "Отличный водитель!",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["rating"] == 5

    @pytest.mark.asyncio
    async def test_create_duplicate_review(self, client: AsyncClient, auth_headers: dict, driver_auth_headers: dict):
        pickup_time = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        create_resp = await client.post("/api/orders", headers=auth_headers, json={
            "pickup_address": "Test address for order",
            "pickup_latitude": 55.75,
            "pickup_longitude": 37.62,
            "destination_address": "Test destination address",
            "destination_latitude": 55.76,
            "destination_longitude": 37.63,
            "pickup_time": pickup_time,
        })
        order_id = create_resp.json()["id"]
        
        await client.post(f"/api/orders/{order_id}/accept", headers=driver_auth_headers)
        await client.post(f"/api/orders/{order_id}/start", headers=driver_auth_headers)
        await client.post(f"/api/orders/{order_id}/complete", headers=driver_auth_headers)
        
        await client.post("/api/reviews", headers=auth_headers, json={
            "order_id": order_id,
            "rating": 5,
            "comment": "Отлично",
        })
        
        response = await client.post("/api/reviews", headers=auth_headers, json={
            "order_id": order_id,
            "rating": 4,
            "comment": "Ещё раз",
        })
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_get_reviews_about_me(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/reviews/about-me", headers=auth_headers)
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_rating_stats(self, client: AsyncClient, driver_user):
        response = await client.get(f"/api/reviews/stats/{driver_user.id}")
        assert response.status_code == 200