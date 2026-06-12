import pytest
from httpx import AsyncClient
from tests.conftest import make_admin

pytestmark = pytest.mark.asyncio


async def _full_setup(client: AsyncClient, db_session):
    """Create admin + product + regular user, return (user_token, admin_token, product_id)"""
    # Admin
    r = await client.post("/api/v1/auth/register", json={
        "email": "orderadm@test.com", "username": "orderadm", "password": "adminpass",
    })
    admin_id = r.json()["id"]
    await make_admin(db_session, admin_id)
    r2 = await client.post("/api/v1/auth/login", json={"email": "orderadm@test.com", "password": "adminpass"})
    admin_token = r2.json()["access_token"]
    admin_h = {"Authorization": f"Bearer {admin_token}"}

    # Category + Product
    await client.post("/api/v1/categories/", json={"name": "Order Cat"}, headers=admin_h)
    r3 = await client.post("/api/v1/products/", json={"name": "Orderable Item", "price": 25.0, "quantity": 100}, headers=admin_h)
    product_id = r3.json()["id"]

    # Regular user
    r4 = await client.post("/api/v1/auth/register", json={
        "email": "orduser@test.com", "username": "orduser", "password": "userpass",
    })
    r5 = await client.post("/api/v1/auth/login", json={"email": "orduser@test.com", "password": "userpass"})
    user_token = r5.json()["access_token"]
    return user_token, admin_token, product_id


async def test_get_empty_cart(client: AsyncClient, db_session):
    await client.post("/api/v1/auth/register", json={"email": "cartuser@test.com", "username": "cartuser", "password": "pass123"})
    r = await client.post("/api/v1/auth/login", json={"email": "cartuser@test.com", "password": "pass123"})
    token = r.json()["access_token"]
    response = await client.get("/api/v1/cart/", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["total_items"] == 0


async def test_add_item_to_cart(client: AsyncClient, db_session):
    user_token, _, product_id = await _full_setup(client, db_session)
    response = await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 2},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["total_items"] == 2


async def test_add_nonexistent_product_to_cart(client: AsyncClient, db_session):
    await client.post("/api/v1/auth/register", json={"email": "c2@test.com", "username": "c2user", "password": "pass123"})
    r = await client.post("/api/v1/auth/login", json={"email": "c2@test.com", "password": "pass123"})
    token = r.json()["access_token"]
    response = await client.post(
        "/api/v1/cart/items",
        json={"product_id": 99999, "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 404


async def test_create_order_from_cart(client: AsyncClient, db_session):
    user_token, _, product_id = await _full_setup(client, db_session)
    headers = {"Authorization": f"Bearer {user_token}"}
    await client.post("/api/v1/cart/items", json={"product_id": product_id, "quantity": 1}, headers=headers)
    response = await client.post(
        "/api/v1/orders/",
        json={"shipping_address": "123 Main St"},
        headers=headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "pending"
    assert data["total_price"] == 25.0
    assert len(data["items"]) == 1


async def test_create_order_empty_cart(client: AsyncClient, db_session):
    await client.post("/api/v1/auth/register", json={"email": "empty@test.com", "username": "emptyuser", "password": "pass123"})
    r = await client.post("/api/v1/auth/login", json={"email": "empty@test.com", "password": "pass123"})
    token = r.json()["access_token"]
    response = await client.post("/api/v1/orders/", json={}, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


async def test_list_my_orders(client: AsyncClient, db_session):
    user_token, _, product_id = await _full_setup(client, db_session)
    headers = {"Authorization": f"Bearer {user_token}"}
    await client.post("/api/v1/cart/items", json={"product_id": product_id, "quantity": 1}, headers=headers)
    await client.post("/api/v1/orders/", json={}, headers=headers)
    response = await client.get("/api/v1/orders/", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) >= 1


async def test_admin_update_order_status(client: AsyncClient, db_session):
    user_token, admin_token, product_id = await _full_setup(client, db_session)
    user_h = {"Authorization": f"Bearer {user_token}"}
    admin_h = {"Authorization": f"Bearer {admin_token}"}
    await client.post("/api/v1/cart/items", json={"product_id": product_id, "quantity": 1}, headers=user_h)
    r = await client.post("/api/v1/orders/", json={}, headers=user_h)
    order_id = r.json()["id"]
    response = await client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "paid"},
        headers=admin_h,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "paid"


async def test_clear_cart(client: AsyncClient, db_session):
    user_token, _, product_id = await _full_setup(client, db_session)
    headers = {"Authorization": f"Bearer {user_token}"}
    await client.post("/api/v1/cart/items", json={"product_id": product_id, "quantity": 3}, headers=headers)
    response = await client.delete("/api/v1/cart/", headers=headers)
    assert response.status_code == 204
    cart = await client.get("/api/v1/cart/", headers=headers)
    assert cart.json()["total_items"] == 0
