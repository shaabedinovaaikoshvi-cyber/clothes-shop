import pytest
from httpx import AsyncClient
from tests.conftest import make_admin

pytestmark = pytest.mark.asyncio


async def _setup_admin_and_category(client: AsyncClient, db_session):
    r = await client.post("/api/v1/auth/register", json={
        "email": "prodadmin@test.com", "username": "prodadmin", "password": "adminpass",
    })
    user_id = r.json()["id"]
    await make_admin(db_session, user_id)
    r2 = await client.post("/api/v1/auth/login", json={"email": "prodadmin@test.com", "password": "adminpass"})
    token = r2.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    r3 = await client.post("/api/v1/categories/", json={"name": "Prods Category"}, headers=headers)
    cat_id = r3.json()["id"]
    return token, cat_id


async def test_list_products_empty(client: AsyncClient):
    response = await client.get("/api/v1/products/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


async def test_create_product(client: AsyncClient, db_session):
    token, cat_id = await _setup_admin_and_category(client, db_session)
    response = await client.post(
        "/api/v1/products/",
        json={"name": "Cool T-Shirt", "price": 19.99, "quantity": 50, "size": "M", "color": "Blue", "category_id": cat_id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Cool T-Shirt"
    assert data["price"] == 19.99


async def test_create_product_invalid_price(client: AsyncClient, db_session):
    token, _ = await _setup_admin_and_category(client, db_session)
    response = await client.post(
        "/api/v1/products/",
        json={"name": "Bad Product", "price": -5.0, "quantity": 10},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


async def test_get_product(client: AsyncClient, db_session):
    token, cat_id = await _setup_admin_and_category(client, db_session)
    r = await client.post(
        "/api/v1/products/",
        json={"name": "Jeans 501", "price": 49.99, "quantity": 20, "category_id": cat_id},
        headers={"Authorization": f"Bearer {token}"},
    )
    prod_id = r.json()["id"]
    response = await client.get(f"/api/v1/products/{prod_id}")
    assert response.status_code == 200
    assert response.json()["id"] == prod_id


async def test_filter_products_by_price(client: AsyncClient, db_session):
    token, _ = await _setup_admin_and_category(client, db_session)
    await client.post("/api/v1/products/", json={"name": "Cheap Shirt", "price": 9.99, "quantity": 5},
                      headers={"Authorization": f"Bearer {token}"})
    await client.post("/api/v1/products/", json={"name": "Expensive Coat", "price": 199.99, "quantity": 3},
                      headers={"Authorization": f"Bearer {token}"})
    response = await client.get("/api/v1/products/?max_price=50")
    assert response.status_code == 200
    for p in response.json():
        assert p["price"] <= 50


async def test_search_products(client: AsyncClient, db_session):
    token, _ = await _setup_admin_and_category(client, db_session)
    await client.post("/api/v1/products/", json={"name": "UniqueSearchable Hoodie", "price": 39.99, "quantity": 8},
                      headers={"Authorization": f"Bearer {token}"})
    response = await client.get("/api/v1/products/?search=UniqueSearchable")
    assert response.status_code == 200
    assert any("UniqueSearchable" in p["name"] for p in response.json())


async def test_update_product(client: AsyncClient, db_session):
    token, _ = await _setup_admin_and_category(client, db_session)
    r = await client.post("/api/v1/products/", json={"name": "Update Me", "price": 29.99, "quantity": 10},
                          headers={"Authorization": f"Bearer {token}"})
    prod_id = r.json()["id"]
    response = await client.patch(
        f"/api/v1/products/{prod_id}",
        json={"price": 24.99, "quantity": 5},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["price"] == 24.99


async def test_delete_product(client: AsyncClient, db_session):
    token, _ = await _setup_admin_and_category(client, db_session)
    r = await client.post("/api/v1/products/", json={"name": "Delete Me", "price": 1.0, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})
    prod_id = r.json()["id"]
    response = await client.delete(f"/api/v1/products/{prod_id}",
                                   headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 204
