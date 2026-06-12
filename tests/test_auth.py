import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_user(client: AsyncClient):
    response = await client.post("/api/v1/auth/register", json={
        "email": "newuser@test.com",
        "username": "newuser",
        "password": "secure123",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@test.com"
    assert data["username"] == "newuser"
    assert "id" in data
    assert "hashed_password" not in data


async def test_register_duplicate_email(client: AsyncClient):
    await client.post("/api/v1/auth/register", json={
        "email": "dup@test.com", "username": "dup1", "password": "pass123",
    })
    response = await client.post("/api/v1/auth/register", json={
        "email": "dup@test.com", "username": "dup2", "password": "pass123",
    })
    assert response.status_code == 400
    assert "Email" in response.json()["detail"]


async def test_register_duplicate_username(client: AsyncClient):
    await client.post("/api/v1/auth/register", json={
        "email": "u1@test.com", "username": "dupname", "password": "pass123",
    })
    response = await client.post("/api/v1/auth/register", json={
        "email": "u2@test.com", "username": "dupname", "password": "pass123",
    })
    assert response.status_code == 400


async def test_register_short_password(client: AsyncClient):
    response = await client.post("/api/v1/auth/register", json={
        "email": "short@test.com", "username": "shortpass", "password": "123",
    })
    assert response.status_code == 422


async def test_login_success(client: AsyncClient):
    await client.post("/api/v1/auth/register", json={
        "email": "login@test.com", "username": "loginuser", "password": "mypassword",
    })
    response = await client.post("/api/v1/auth/login", json={
        "email": "login@test.com", "password": "mypassword",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


async def test_login_wrong_password(client: AsyncClient):
    await client.post("/api/v1/auth/register", json={
        "email": "wrongpwd@test.com", "username": "wrongpwduser", "password": "correct",
    })
    response = await client.post("/api/v1/auth/login", json={
        "email": "wrongpwd@test.com", "password": "wrong",
    })
    assert response.status_code == 401


async def test_login_unknown_email(client: AsyncClient):
    response = await client.post("/api/v1/auth/login", json={
        "email": "nobody@test.com", "password": "anything",
    })
    assert response.status_code == 401
