import pytest
from httpx import AsyncClient


class TestAuth:
    @pytest.mark.asyncio
    async def test_register_client(self, client: AsyncClient):
        response = await client.post("/api/auth/register", json={
            "email": "newclient@test.com",
            "password": "password123",
            "role": "client",
        })
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_register_driver(self, client: AsyncClient):
        response = await client.post("/api/auth/register", json={
            "email": "newdriver@test.com",
            "password": "password123",
            "role": "driver",
        })
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, client: AsyncClient):
        await client.post("/api/auth/register", json={
            "email": "duplicate@test.com",
            "password": "password123",
            "role": "client",
        })
        response = await client.post("/api/auth/register", json={
            "email": "duplicate@test.com",
            "password": "password456",
            "role": "client",
        })
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient):
        await client.post("/api/auth/register", json={
            "email": "logintest@test.com",
            "password": "logintest123",
            "role": "client",
        })
        response = await client.post("/api/auth/login", json={
            "email": "logintest@test.com",
            "password": "logintest123",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client: AsyncClient):
        await client.post("/api/auth/register", json={
            "email": "wrongpw@test.com",
            "password": "correct123",
            "role": "client",
        })
        response = await client.post("/api/auth/login", json={
            "email": "wrongpw@test.com",
            "password": "wrongpassword",
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client: AsyncClient):
        response = await client.post("/api/auth/login", json={
            "email": "nonexistent@test.com",
            "password": "password123",
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_me(self, client: AsyncClient):
        reg = await client.post("/api/auth/register", json={
            "email": "getme@test.com",
            "password": "getme123",
            "role": "client",
        })
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        response = await client.get("/api/auth/me", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "getme@test.com"
        assert data["role"] == "client"

    @pytest.mark.asyncio
    async def test_get_me_unauthorized(self, client: AsyncClient):
        response = await client.get("/api/auth/me")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_refresh_token(self, client: AsyncClient):
        reg = await client.post("/api/auth/register", json={
            "email": "refresh@test.com",
            "password": "refresh123",
            "role": "client",
        })
        refresh_token = reg.json()["refresh_token"]
        
        response = await client.post("/api/auth/refresh", json={
            "refresh_token": refresh_token,
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    @pytest.mark.asyncio
    async def test_change_password(self, client: AsyncClient):
        reg = await client.post("/api/auth/register", json={
            "email": "changepw@test.com",
            "password": "oldpass123",
            "role": "client",
        })
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        response = await client.patch("/api/auth/change-password", headers=headers, json={
            "old_password": "oldpass123",
            "new_password": "newpass456",
        })
        assert response.status_code == 200
        
        login_resp = await client.post("/api/auth/login", json={
            "email": "changepw@test.com",
            "password": "oldpass123",
        })
        assert login_resp.status_code == 401
        
        login_resp = await client.post("/api/auth/login", json={
            "email": "changepw@test.com",
            "password": "newpass456",
        })
        assert login_resp.status_code == 200