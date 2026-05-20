import pytest
from httpx import AsyncClient


class TestDrivers:
    @pytest.mark.asyncio
    async def test_get_drivers(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/drivers", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
    
    @pytest.mark.asyncio
    async def test_get_drivers_with_filters(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/drivers", headers=auth_headers, params={
            "rating_min": 4.0,
            "experience_min": 3,
            "is_available": True,
            "verified_only": True,
        })
        assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_get_nearby_drivers(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/drivers/nearby", headers=auth_headers, params={
            "latitude": 55.7558,
            "longitude": 37.6173,
            "radius_km": 10,
        })
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    @pytest.mark.asyncio
    async def test_get_top_rated_drivers(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/drivers/top-rated", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    @pytest.mark.asyncio
    async def test_get_driver_by_id(self, client: AsyncClient, auth_headers: dict):
        # Регистрируем водителя через API
        reg = await client.post("/api/auth/register", json={
            "email": "driver_by_id@test.com",
            "password": "driver123",
            "role": "driver",
        })
        token = reg.json()["access_token"]
        driver_headers = {"Authorization": f"Bearer {token}"}
        
        await client.post("/api/profile/driver", headers=driver_headers, json={
            "full_name": "Test Driver By ID",
            "experience_years": 5,
        })
        
        profile_resp = await client.get("/api/profile/driver", headers=driver_headers)
        driver_id = profile_resp.json()["id"]
        
        response = await client.get(f"/api/drivers/{driver_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["full_name"] == "Test Driver By ID"