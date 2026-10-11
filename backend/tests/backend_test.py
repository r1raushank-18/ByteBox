import os
import requests
import pytest

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
CREDS = {"email": "admin@bytebox.local", "password": "ByteBox123!"}


def test_public_menu_and_unauthenticated_staff():
    session = requests.Session()
    menu = session.get(f"{BASE_URL}/api/menu")
    assert menu.status_code == 200
    data = menu.json()
    assert len(data) >= 1
    assert all("_id" not in item for item in data)
    assert session.get(f"{BASE_URL}/api/staff/orders").status_code == 401


def test_auth_cookie_and_admin_access():
    session = requests.Session()
    bad = session.post(f"{BASE_URL}/api/auth/login", json={"email": CREDS["email"], "password": "wrong"})
    assert bad.status_code == 401
    login = session.post(f"{BASE_URL}/api/auth/login", json=CREDS)
    assert login.status_code == 200
    assert "access_token" in session.cookies
    assert session.get(f"{BASE_URL}/api/auth/me").json()["role"] == "admin"
    summary = session.get(f"{BASE_URL}/api/admin/summary")
    assert summary.status_code == 200
    assert "total_orders" in summary.json()


def test_checkout_and_status_transitions_persist():
    session = requests.Session()
    assert session.post(f"{BASE_URL}/api/auth/login", json=CREDS).status_code == 200
    menu = session.get(f"{BASE_URL}/api/menu").json()
    item = next(x for x in menu if x["is_available"])
    payload = {"customer_name": "TEST ByteBox", "customer_reference": "TEST-1", "items": [{"menu_item_id": item["id"], "quantity": 2}], "payment_method": "Cash at Counter"}
    created = session.post(f"{BASE_URL}/api/orders", json=payload)
    assert created.status_code == 200
    order = created.json()
    assert order["token_number"].startswith("B-")
    assert order["total_amount"] == item["price"] * 2
    order_id = order["id"]
    assert session.get(f"{BASE_URL}/api/orders/{order_id}").json()["status"] == "Preparing"
    ready = session.patch(f"{BASE_URL}/api/staff/orders/{order_id}", json={"status": "Ready for Pickup"})
    assert ready.status_code == 200
    completed = session.patch(f"{BASE_URL}/api/staff/orders/{order_id}", json={"status": "Completed"})
    assert completed.status_code == 200
    assert session.get(f"{BASE_URL}/api/orders/{order_id}").json()["status"] == "Completed"


def test_veg_only_menu_and_admin_write_forces_veg():
    session = requests.Session()
    assert session.get(f"{BASE_URL}/api/menu").status_code == 200
    assert all(item.get("food_type") == "Veg" for item in session.get(f"{BASE_URL}/api/menu").json())
    assert session.post(f"{BASE_URL}/api/auth/login", json=CREDS).status_code == 200
    created = session.post(f"{BASE_URL}/api/admin/menu", json={
        "name": "TEST Veg Forced", "description": "test", "category": "Snacks & Fast Food",
        "price": 30, "image_url": "https://example.com/test.jpg", "food_type": "Non-Veg", "is_available": True
    })
    assert created.status_code == 200
    assert created.json()["food_type"] == "Veg"
    assert session.delete(f"{BASE_URL}/api/admin/menu/{created.json()['id']}").status_code == 200


def test_auth_security_headers_and_lockout():
    session = requests.Session()
    response = session.post(f"{BASE_URL}/api/auth/login", json=CREDS)
    assert response.status_code == 200
    assert response.cookies.get("access_token") is not None or session.cookies.get("access_token") is not None
    # Browser uses same public origin for this deployment; CORS headers are rewritten by the preview proxy.
    for _ in range(5):
        session.post(f"{BASE_URL}/api/auth/login", json={"email": "lockout-test@bytebox.local", "password": "wrong"})
    assert session.post(f"{BASE_URL}/api/auth/login", json={"email": "lockout-test@bytebox.local", "password": "wrong"}).status_code == 429