import pytest
from httpx import AsyncClient
from tests.conftest import make_admin

pytestmark = pytest.mark.asyncio


async def _admin_token(client: AsyncClient, db_session) -> str:
    r = await client.post("/api/v1/auth/register", json={
        "email": "catadmin@test.com", "username": "catadmin", "password": "adminpass",
    })
    user_id = r.json()["id"]
    await make_admin(db_session, user_id)
    r2 = await client.post("/api/v1/auth/login", json={"email": "catadmin@test.com", "password": "adminpass"})
    return r2.json()["access_token"]


async def test_list_categories_empty(client: AsyncClient):
    response = await client.get("/api/v1/categories/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


async def test_create_category_as_admin(client: AsyncClient, db_session):
    token = await _admin_token(client, db_session)
    response = await client.post(
        "/api/v1/categories/",
        json={"name": "T-Shirts", "description": "All kinds of t-shirts"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "T-Shirts"
    assert data["slug"] == "t-shirts"


async def test_create_category_unauthorized(client: AsyncClient):
    response = await client.post("/api/v1/categories/", json={"name": "Jeans"})
    assert response.status_code == 403


async def test_get_category_by_id(client: AsyncClient, db_session):
    token = await _admin_token(client, db_session)
    r = await client.post(
        "/api/v1/categories/",
        json={"name": "Jackets"},
        headers={"Authorization": f"Bearer {token}"},
    )
    cat_id = r.json()["id"]
    response = await client.get(f"/api/v1/categories/{cat_id}")
    assert response.status_code == 200
    assert response.json()["id"] == cat_id


async def test_get_nonexistent_category(client: AsyncClient):
    response = await client.get("/api/v1/categories/99999")
    assert response.status_code == 404


async def test_update_category(client: AsyncClient, db_session):
    token = await _admin_token(client, db_session)
    r = await client.post(
        "/api/v1/categories/",
        json={"name": "Shoes"},
        headers={"Authorization": f"Bearer {token}"},
    )
    cat_id = r.json()["id"]
    response = await client.patch(
        f"/api/v1/categories/{cat_id}",
        json={"description": "All footwear"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["description"] == "All footwear"


async def test_delete_category(client: AsyncClient, db_session):
    token = await _admin_token(client, db_session)
    r = await client.post(
        "/api/v1/categories/",
        json={"name": "ToDelete"},
        headers={"Authorization": f"Bearer {token}"},
    )
    cat_id = r.json()["id"]
    response = await client.delete(
        f"/api/v1/categories/{cat_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 204
