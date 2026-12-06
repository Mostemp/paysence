import pytest

from backend.app import create_app


@pytest.fixture()
def app(tmp_path):
    db_file = tmp_path / "test_paysence.db"
    application = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(db_file),
            "JWT_SECRET_KEY": "test-jwt-secret",
            "HASH_SALT": "test-hash-salt",
        }
    )
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_headers(client):
    resp = client.post(
        "/api/auth/register",
        json={"name": "Tendai Trader", "phone": "0772123456", "password": "secret123"},
    )
    assert resp.status_code == 201
    token = resp.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}
