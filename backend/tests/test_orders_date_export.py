"""Backend tests for date-filtered admin orders and CSV export (iteration 4)."""
import os
import uuid
import io
import csv
from datetime import datetime, timezone
from pathlib import Path

import requests
import pytest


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
TODAY = datetime.now(timezone.utc).date().isoformat()


def _login(creds):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json=creds)
    assert r.status_code == 200, r.text
    return s


# ---------- date filter on /api/admin/orders ----------
def test_admin_orders_default_is_today():
    s = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/orders")
    assert r.status_code == 200
    orders = r.json()
    for o in orders:
        assert o["created_at"].startswith(TODAY), f"order outside today: {o['created_at']}"


def test_admin_orders_explicit_today():
    s = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/orders", params={"date": TODAY})
    assert r.status_code == 200
    assert all(o["created_at"].startswith(TODAY) for o in r.json())


def test_admin_orders_past_date_filters():
    s = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/orders", params={"date": "2024-01-01"})
    assert r.status_code == 200
    orders = r.json()
    for o in orders:
        assert o["created_at"].startswith("2024-01-01")


def test_admin_orders_all_returns_full_history():
    s = _login(OWNER)
    r_all = s.get(f"{BASE_URL}/api/admin/orders", params={"date": "all"})
    r_today = s.get(f"{BASE_URL}/api/admin/orders")
    assert r_all.status_code == 200
    assert len(r_all.json()) >= len(r_today.json())


def test_admin_orders_invalid_date_400():
    s = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/orders", params={"date": "not-a-date"})
    assert r.status_code == 400


def test_admin_orders_summary_count_matches_today():
    s = _login(OWNER)
    today_orders = s.get(f"{BASE_URL}/api/admin/orders").json()
    summary = s.get(f"{BASE_URL}/api/admin/summary").json()
    assert summary["total_orders"] == len(today_orders)


# ---------- CSV export ----------
def test_export_requires_auth_anonymous_401():
    r = requests.get(f"{BASE_URL}/api/admin/orders/export")
    assert r.status_code == 401


def test_export_forbidden_for_staff_403():
    s = _login(STAFF)
    r = s.get(f"{BASE_URL}/api/admin/orders/export")
    assert r.status_code == 403


def test_export_invalid_date_400():
    s = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/orders/export", params={"date": "not-a-date"})
    assert r.status_code == 400


def test_export_default_today_headers_and_filename():
    s = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/orders/export")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    disp = r.headers.get("content-disposition", "")
    assert f'filename="bytebox-orders-{TODAY}.csv"' in disp
    reader = csv.reader(io.StringIO(r.text))
    rows = list(reader)
    assert rows[0] == ["Token", "Customer", "Reference", "Status", "Payment", "Items",
                       "Subtotal", "Total", "Placed At", "Cancellation Reason"]
    # every data row's Placed At column (idx 8) must be in today
    for row in rows[1:]:
        assert row[8].startswith(TODAY)


def test_export_all_filename_and_contains_order():
    # create a brand-new order so export has at least one data row
    public = requests.Session()
    menu = public.get(f"{BASE_URL}/api/menu").json()
    item = next(x for x in menu if x["is_available"])
    order = public.post(f"{BASE_URL}/api/orders", json={
        "customer_name": f"TEST_EXPORT_{uuid.uuid4().hex[:6]}",
        "items": [{"menu_item_id": item["id"], "quantity": 2}],
        "payment_method": "Cash at Counter",
    }).json()
    token = order["token_number"]

    s = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/orders/export", params={"date": "all"})
    assert r.status_code == 200
    assert 'filename="bytebox-orders-all.csv"' in r.headers.get("content-disposition", "")
    rows = list(csv.reader(io.StringIO(r.text)))
    tokens = [row[0] for row in rows[1:]]
    assert token in tokens


def test_export_specific_date_filename():
    s = _login(OWNER)
    r = s.get(f"{BASE_URL}/api/admin/orders/export", params={"date": "2024-01-01"})
    assert r.status_code == 200
    assert 'filename="bytebox-orders-2024-01-01.csv"' in r.headers.get("content-disposition", "")


# ---------- menu edit image URL persistence ----------
def test_menu_edit_image_url_persists_and_shows_in_public_menu():
    s = _login(OWNER)
    new_url = f"https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=600&q=80&t={uuid.uuid4().hex[:6]}"
    payload = {
        "name": f"TEST_IMG_{uuid.uuid4().hex[:6]}",
        "description": "image test",
        "category": "Snacks & Fast Food",
        "price": 30,
        "image_url": "https://example.com/old.jpg",
        "food_type": "Veg",
        "is_available": True,
    }
    created = s.post(f"{BASE_URL}/api/admin/menu", json=payload).json()
    item_id = created["id"]
    try:
        payload["image_url"] = new_url
        upd = s.put(f"{BASE_URL}/api/admin/menu/{item_id}", json=payload)
        assert upd.status_code == 200
        assert upd.json()["image_url"] == new_url

        # GET /api/menu reflects the new image_url
        menu = requests.get(f"{BASE_URL}/api/menu").json()
        match = next((x for x in menu if x["id"] == item_id), None)
        assert match is not None
        assert match["image_url"] == new_url
    finally:
        s.delete(f"{BASE_URL}/api/admin/menu/{item_id}")
