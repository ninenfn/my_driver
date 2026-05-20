import pytest
from httpx import AsyncClient


class TestAdmin:
    @pytest.mark.asyncio
    async def test_get_pending_drivers(self, client: AsyncClient, admin_auth_headers: dict):
        response = await client.get("/api/admin/drivers/pending", headers=admin_auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_verify_driver(self, client: AsyncClient, admin_auth_headers: dict):
        reg = await client.post("/api/auth/register", json={
            "email": "pending_driver@test.com",
            "password": "pass123",
            "role": "driver",
        })
        token = reg.json()["access_token"]
        driver_headers = {"Authorization": f"Bearer {token}"}
        await client.post("/api/profile/driver", headers=driver_headers, json={
            "full_name": "Pending Driver",
            "experience_years": 2,
        })
        profile_resp = await client.get("/api/profile/driver", headers=driver_headers)
        driver_id = profile_resp.json()["id"]
        response = await client.patch(
            f"/api/admin/drivers/{driver_id}/verify",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["verification_status"] == "verified"

    @pytest.mark.asyncio
    async def test_reject_driver(self, client: AsyncClient, admin_auth_headers: dict):
        reg = await client.post("/api/auth/register", json={
            "email": "reject_driver@test.com",
            "password": "pass123",
            "role": "driver",
        })
        token = reg.json()["access_token"]
        driver_headers = {"Authorization": f"Bearer {token}"}
        
        await client.post("/api/profile/driver", headers=driver_headers, json={
            "full_name": "Reject Driver",
            "experience_years": 1,
        })
        
        profile_resp = await client.get("/api/profile/driver", headers=driver_headers)
        driver_id = profile_resp.json()["id"]
        
        response = await client.patch(
            f"/api/admin/drivers/{driver_id}/reject",
            headers=admin_auth_headers,
            params={"comment": "Документы нечитаемые"},
        )
        assert response.status_code == 200
        assert response.json()["verification_status"] == "rejected"

    @pytest.mark.asyncio
    async def test_get_all_users(self, client: AsyncClient, admin_auth_headers: dict):
        response = await client.get("/api/admin/users", headers=admin_auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()

    @pytest.mark.asyncio
    async def test_block_user(self, client: AsyncClient, admin_auth_headers: dict, auth_headers: dict):
        users_resp = await client.get("/api/admin/users", headers=admin_auth_headers)
        users = users_resp.json()["items"]
        non_admin = [u for u in users if u["role"] != "admin"]
        if not non_admin:
            pytest.skip("No non-admin users to block")
        user_id = non_admin[0]["id"]
        
        response = await client.patch(f"/api/admin/users/{user_id}/block", headers=admin_auth_headers)
        assert response.status_code == 200
        assert response.json()["is_blocked"] == True


    @pytest.mark.asyncio
    async def test_unblock_user(self, client: AsyncClient, admin_auth_headers: dict, auth_headers: dict):
        users_resp = await client.get("/api/admin/users", headers=admin_auth_headers)
        users = users_resp.json()["items"]
        non_admin = [u for u in users if u["role"] != "admin"]
        if not non_admin:
            pytest.skip("No non-admin users to unblock")
        user_id = non_admin[0]["id"]
        
        await client.patch(f"/api/admin/users/{user_id}/block", headers=admin_auth_headers)
        response = await client.patch(f"/api/admin/users/{user_id}/unblock", headers=admin_auth_headers)
        assert response.status_code == 200
        assert response.json()["is_blocked"] == False

    @pytest.mark.asyncio
    async def test_admin_statistics(self, client: AsyncClient, admin_auth_headers: dict):
        response = await client.get("/api/admin/statistics", headers=admin_auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "total_users" in data

    @pytest.mark.asyncio
    async def test_admin_access_denied(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/admin/users", headers=auth_headers)
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_logs(self, client: AsyncClient, admin_auth_headers: dict):
        response = await client.get("/api/admin/logs", headers=admin_auth_headers)
        assert response.status_code == 200