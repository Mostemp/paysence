import io

from backend.db import get_db


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_register_login_and_hashed_phone(app, client):
    reg = client.post(
        "/api/auth/register",
        json={"name": "Rudo", "phone": "0772999888", "password": "mypassword"},
    )
    assert reg.status_code == 201
    assert "token" in reg.get_json()

    # Duplicate registration should fail with 409
    dup = client.post(
        "/api/auth/register",
        json={"name": "Rudo", "phone": "0772999888", "password": "mypassword"},
    )
    assert dup.status_code == 409
    assert dup.get_json()["code"] == "USER_EXISTS"

    # Phone number must be stored as a salted hash, never plain text
    with app.app_context():
        row = get_db().execute("SELECT phone_hash FROM users").fetchone()
        assert row["phone_hash"] != "0772999888"
        assert len(row["phone_hash"]) == 64

    login = client.post(
        "/api/auth/login",
        json={"phone": "0772999888", "password": "mypassword"},
    )
    assert login.status_code == 200
    assert "token" in login.get_json()


def test_protected_endpoint_requires_jwt(client):
    resp = client.get("/api/transactions")
    assert resp.status_code == 401
    assert resp.get_json()["code"] == "UNAUTHORIZED"


def test_import_csv_upload_filter_and_correct_category(client, auth_headers):
    csv_bytes = (
        b"date,description,amount,direction,balance\n"
        b"2026-12-01T08:00:00,EcoCash CashIn shop sales,25.00,in,125.00\n"
        b"2026-12-02T10:00:00,Payment to Mbare Wholesale stock,40.00,out,85.00\n"
    )
    resp = client.post(
        "/api/transactions/import",
        headers=auth_headers,
        data={"file": (io.BytesIO(csv_bytes), "history.csv")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["imported_count"] == 2
    assert body["latest_balance"] == 85.0

    # Filter by category
    filtered = client.get(
        "/api/transactions?category=stock+purchase&from=2026-12-02&to=2026-12-02",
        headers=auth_headers,
    )
    assert filtered.status_code == 200
    items = filtered.get_json()["transactions"]
    assert len(items) == 1
    tx_id = items[0]["id"]
    assert items[0]["category_source"] == "rule"

    # User corrects category
    patch = client.patch(
        f"/api/transactions/{tx_id}/category",
        headers=auth_headers,
        json={"category": "utilities"},
    )
    assert patch.status_code == 200
    assert patch.get_json()["category"] == "utilities"
    assert patch.get_json()["category_source"] == "user"


def test_import_sample_data_flag(client, auth_headers):
    resp = client.post(
        "/api/transactions/import",
        headers=auth_headers,
        json={"sample_data": True},
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["imported_count"] > 500
