import os
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
CREDS = {"email": "admin@bytebox.local", "password": "ByteBox123!"}


def test_public_menu_and_unauthenticated_staff():
    session = requests.Session()
    menu = session.get(f"{BASE_URL}/api/menu")
    assert menu.status_code == 200
    data = menu.json()
    assert len(data) == 12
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