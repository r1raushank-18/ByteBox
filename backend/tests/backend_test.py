import os
import uuid
import requests
import pytest
from pathlib import Path

def _load_url():
    url = os.environ.get("REACT_APP_BACKEND_URL")
    if url:
        return url.rstrip("/")
    env_file = Path("/app/frontend/.env")
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith("REACT_APP_BACKEND_URL="):
                return line.split("=", 1)[1].strip().rstrip("/")
    raise RuntimeError("REACT_APP_BACKEND_URL not set")

BASE_URL = _load_url()
STAFF = {"email": "9110927412", "password": "bytebox123"}
OWNER = {"email": "2222222222", "password": "bytebox123"}


def _login(creds):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json=creds)
    assert r.status_code == 200, r.text
    return s, r.json()


# -------- Auth --------
def test_public_endpoints_no_auth():
    s = requests.Session()
    assert s.get(f"{BASE_URL}/api/menu").status_code == 200
    assert s.get(f"{BASE_URL}/api/staff/orders").status_code == 401
    assert s.get(f"{BASE_URL}/api/admin/summary").status_code == 401
    assert s.get(f"{BASE_URL}/api/admin/menu").status_code == 401
    assert s.get(f"{BASE_URL}/api/admin/orders").status_code == 401


def test_staff_login_and_role():
    s, user = _login(STAFF)
    assert user["role"] == "staff"
    assert user["email"] == "9110927412"
    assert "access_token" in s.cookies
    me = s.get(f"{BASE_URL}/api/auth/me").json()
    assert me["role"] == "staff"


def test_owner_login_and_role():
    s, user = _login(OWNER)
    assert user["role"] == "admin"
    assert user["email"] == "2222222222"


def test_staff_cannot_access_admin():
    s, _ = _login(STAFF)
    assert s.get(f"{BASE_URL}/api/admin/summary").status_code == 403
    assert s.get(f"{BASE_URL}/api/admin/menu").status_code == 403
    assert s.get(f"{BASE_URL}/api/admin/orders").status_code == 403


def test_owner_can_access_staff_and_admin():
    s, _ = _login(OWNER)
    assert s.get(f"{BASE_URL}/api/staff/orders").status_code == 200
    assert s.get(f"{BASE_URL}/api/admin/summary").status_code == 200


def test_invalid_login_returns_401():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "9110927412", "password": "wrong"})
    assert r.status_code == 401


# -------- Admin CRUD menu --------
def test_admin_menu_crud_and_veg_forced():
    s, _ = _login(OWNER)
    payload = {
        "name": f"TEST_Item_{uuid.uuid4().hex[:6]}",
        "description": "test item",
        "category": "Snacks & Fast Food",
        "price": 42,
        "image_url": "https://example.com/x.jpg",
        "food_type": "Non-Veg",
        "is_available": True,
    }
    created = s.post(f"{BASE_URL}/api/admin/menu", json=payload)
    assert created.status_code == 200
    item = created.json()
    assert item["food_type"] == "Veg"
    item_id = item["id"]

    # Verify present in public /menu
    menu = s.get(f"{BASE_URL}/api/menu").json()
    assert any(x["id"] == item_id for x in menu)

    # Update
    payload["price"] = 99
    payload["name"] = payload["name"] + "_edited"
    upd = s.put(f"{BASE_URL}/api/admin/menu/{item_id}", json=payload)
    assert upd.status_code == 200
    assert upd.json()["price"] == 99
    assert upd.json()["name"].endswith("_edited")
    assert upd.json()["food_type"] == "Veg"

    # Delete
    d = s.delete(f"{BASE_URL}/api/admin/menu/{item_id}")
    assert d.status_code == 200
    menu2 = s.get(f"{BASE_URL}/api/menu").json()
    assert not any(x["id"] == item_id for x in menu2)


# -------- Admin summary and orders --------
def test_admin_summary_fields():
    s, _ = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/summary")
    assert r.status_code == 200
    data = r.json()
    for k in ("total_orders", "active_orders", "completed_orders", "cancelled_orders", "order_value", "recent"):
        assert k in data


def test_admin_orders_list():
    s, _ = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/orders")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


# -------- E2E: Customer -> Staff -> Owner --------
def test_e2e_order_flow():
    # Customer places order
    public = requests.Session()
    menu = public.get(f"{BASE_URL}/api/menu").json()
    item = next(x for x in menu if x["is_available"])
    r = public.post(f"{BASE_URL}/api/orders", json={
        "customer_name": "TEST_E2E", "customer_reference": "TEST-ref",
        "items": [{"menu_item_id": item["id"], "quantity": 1}],
        "payment_method": "Cash at Counter",
    })
    assert r.status_code == 200
    order = r.json()
    oid = order["id"]
    assert order["status"] == "Preparing"
    assert order["token_number"].startswith("B-")

    # Staff moves it along
    staff, _ = _login(STAFF)
    assert staff.patch(f"{BASE_URL}/api/staff/orders/{oid}", json={"status": "Ready for Pickup"}).status_code == 200
    assert staff.patch(f"{BASE_URL}/api/staff/orders/{oid}", json={"status": "Completed"}).status_code == 200

    # Owner sees completed order
    owner, _ = _login(OWNER)
    orders = owner.get(f"{BASE_URL}/api/admin/orders").json()
    match = next((o for o in orders if o["id"] == oid), None)
    assert match is not None
    assert match["status"] == "Completed"


def test_invalid_status_transition():
    public = requests.Session()
    menu = public.get(f"{BASE_URL}/api/menu").json()
    item = next(x for x in menu if x["is_available"])
    r = public.post(f"{BASE_URL}/api/orders", json={
        "customer_name": "TEST_bad", "items": [{"menu_item_id": item["id"], "quantity": 1}],
        "payment_method": "Cash at Counter",
    })
    oid = r.json()["id"]
    staff, _ = _login(STAFF)
    bad = staff.patch(f"{BASE_URL}/api/staff/orders/{oid}", json={"status": "Completed"})
    assert bad.status_code == 400


# -------- Lockout --------
def test_brute_force_lockout():
    # Use a unique identifier so we don't affect other tests
    ident = f"lockout_{uuid.uuid4().hex[:8]}"
    s = requests.Session()
    for _ in range(5):
        s.post(f"{BASE_URL}/api/auth/login", json={"email": ident, "password": "wrong"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": ident, "password": "wrong"})
    assert r.status_code == 429
