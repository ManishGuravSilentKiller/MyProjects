import os
os.environ["TESTING"] = "1"

import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.db.postgres import init_db


async def get_test_client():
    await init_db()
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.mark.asyncio
async def test_admin_user_login_success():
    """Verify default seeded Admin account (admin@example.com) can log in and receives role='admin'"""
    async with await get_test_client() as ac:
        admin_login_payload = {
            "email": "admin@example.com",
            "password": "admin"
        }
        res = await ac.post("/api/auth/login", json=admin_login_payload)
        assert res.status_code == 200, res.text
        data = res.json()
        assert "access_token" in data
        assert data["user"]["email"] == "admin@example.com"
        assert data["user"]["role"] == "admin"
        assert data["user"]["first_name"] == "System"


@pytest.mark.asyncio
async def test_admin_gmail_user_login_success():
    """Verify admin@gmail.com with password 'admin' logs in successfully with role='admin'"""
    async with await get_test_client() as ac:
        gmail_admin_login_payload = {
            "email": "admin@gmail.com",
            "password": "admin"
        }
        res = await ac.post("/api/auth/login", json=gmail_admin_login_payload)
        assert res.status_code == 200, res.text
        data = res.json()
        assert "access_token" in data
        assert data["user"]["email"] == "admin@gmail.com"
        assert data["user"]["role"] == "admin"


@pytest.mark.asyncio
async def test_user_registration_success():
    """Verify self-registration creates a user with default role='user' and stripped password"""
    async with await get_test_client() as ac:
        reg_payload = {
            "first_name": "Alice",
            "last_name": "Smith",
            "email": "alice.smith@example.com",
            "date_of_birth": "1998-08-20",
            "phone": "+1987654321",
            "password": "Password123!"
        }
        res = await ac.post("/api/auth/register", json=reg_payload)
        assert res.status_code == 201, res.text
        data = res.json()
        assert data["email"] == "alice.smith@example.com"
        assert data["first_name"] == "Alice"
        assert data["last_name"] == "Smith"
        assert data["role"] == "user"
        assert "password" not in data
        assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_duplicate_email_registration_failure():
    """Verify registering a duplicate email returns 400 Bad Request"""
    async with await get_test_client() as ac:
        reg_payload = {
            "first_name": "Bob",
            "last_name": "Jones",
            "email": "bob.jones@example.com",
            "password": "Password123!"
        }
        res1 = await ac.post("/api/auth/register", json=reg_payload)
        assert res1.status_code == 201

        # Duplicate registration
        res2 = await ac.post("/api/auth/register", json=reg_payload)
        assert res2.status_code == 400
        assert "already registered" in res2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_user_login_invalid_password_failure():
    """Verify login with incorrect password returns 401 Unauthorized"""
    async with await get_test_client() as ac:
        reg_payload = {
            "first_name": "Charlie",
            "last_name": "Brown",
            "email": "charlie@example.com",
            "password": "CorrectPassword123!"
        }
        await ac.post("/api/auth/register", json=reg_payload)

        login_payload = {
            "email": "charlie@example.com",
            "password": "WrongPassword!"
        }
        res = await ac.post("/api/auth/login", json=login_payload)
        assert res.status_code == 401
        assert "invalid email or password" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_user_login_success_returns_jwt():
    """Verify valid credentials return 200 OK with Bearer access token"""
    async with await get_test_client() as ac:
        reg_payload = {
            "first_name": "David",
            "last_name": "Miller",
            "email": "david@example.com",
            "password": "SecurePassword123!"
        }
        await ac.post("/api/auth/register", json=reg_payload)

        login_payload = {
            "email": "david@example.com",
            "password": "SecurePassword123!"
        }
        res = await ac.post("/api/auth/login", json=login_payload)
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["email"] == "david@example.com"


@pytest.mark.asyncio
async def test_get_current_user_profile_with_token():
    """Verify GET /api/auth/me with valid Bearer token retrieves user profile"""
    async with await get_test_client() as ac:
        reg_payload = {
            "first_name": "Eve",
            "last_name": "Wilson",
            "email": "eve@example.com",
            "password": "SecurePassword123!"
        }
        await ac.post("/api/auth/register", json=reg_payload)

        login_res = await ac.post("/api/auth/login", json={"email": "eve@example.com", "password": "SecurePassword123!"})
        token = login_res.json()["access_token"]

        me_res = await ac.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_res.status_code == 200
        me_data = me_res.json()
        assert me_data["email"] == "eve@example.com"
        assert me_data["first_name"] == "Eve"
        assert me_data["last_name"] == "Wilson"


@pytest.mark.asyncio
async def test_get_current_user_profile_invalid_token_failure():
    """Verify GET /api/auth/me with invalid token returns 401 Unauthorized"""
    async with await get_test_client() as ac:
        res = await ac.get("/api/auth/me", headers={"Authorization": "Bearer invalid_token_123"})
        assert res.status_code == 401


@pytest.mark.asyncio
async def test_update_user_profile_success():
    """Verify PATCH /api/auth/profile updates non-email user details (first_name, last_name, phone, date_of_birth)"""
    async with await get_test_client() as ac:
        reg_payload = {
            "first_name": "Frank",
            "last_name": "Castle",
            "email": "frank.castle@example.com",
            "password": "PunisherPassword123!"
        }
        await ac.post("/api/auth/register", json=reg_payload)
        login_res = await ac.post("/api/auth/login", json={"email": "frank.castle@example.com", "password": "PunisherPassword123!"})
        token = login_res.json()["access_token"]

        update_payload = {
            "first_name": "Francis",
            "last_name": "Castiglione",
            "phone": "+1 555-987-6543",
            "date_of_birth": "1980-04-12"
        }
        patch_res = await ac.patch(
            "/api/auth/profile",
            json=update_payload,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert patch_res.status_code == 200, patch_res.text
        updated_data = patch_res.json()
        assert updated_data["first_name"] == "Francis"
        assert updated_data["last_name"] == "Castiglione"
        assert updated_data["phone"] == "+1 555-987-6543"
        assert updated_data["date_of_birth"] == "1980-04-12"
        # Email remains untouched
        assert updated_data["email"] == "frank.castle@example.com"


@pytest.mark.asyncio
async def test_update_user_profile_unauthorized():
    """Verify PATCH /api/auth/profile without valid token returns 401 Unauthorized"""
    async with await get_test_client() as ac:
        res = await ac.patch(
            "/api/auth/profile",
            json={"first_name": "Test"},
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert res.status_code == 401
