import pytest
from httpx import AsyncClient


class TestNotifications:
    @pytest.mark.asyncio
    async def test_get_notifications(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/notifications", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
    
    @pytest.mark.asyncio
    async def test_get_unread_count(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/notifications/unread-count", headers=auth_headers)
        assert response.status_code == 200
        assert "count" in response.json()
    
    @pytest.mark.asyncio
    async def test_mark_all_read(self, client: AsyncClient, auth_headers: dict):
        response = await client.patch("/api/notifications/read-all", headers=auth_headers)
        assert response.status_code == 200