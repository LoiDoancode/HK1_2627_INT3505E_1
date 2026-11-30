from datetime import datetime, timedelta, timezone
import jwt
import pytest

try:
    from .app_secure import create_app
    from .models import Category, User, db
except ImportError:
    from app_secure import create_app
    from models import Category, User, db

TEST_SECRET = "test-only-32-byte-secret-key-1234"


@pytest.fixture()
def app():
    app = create_app(
        {
            "TESTING": True,
            "JWT_SECRET": TEST_SECRET,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "RATELIMIT_STORAGE_URI": "memory://",
        }
    )
    with app.app_context():
        user = User(username="alice", role="user")
        user.set_password("Secret@123")
        cat = Category(name="Tech", slug="tech")
        db.session.add_all([user, cat])
        db.session.commit()
    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


def get_token(client) -> str:
    resp = client.post(
        "/api/auth/login",
        json={"username": "alice", "password": "Secret@123"},
    )
    assert resp.status_code == 200
    return resp.get_json()["access_token"]


def test_security_headers_from_talisman(client):
    resp = client.get("/api/v1/books")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Content-Security-Policy") == "default-src 'none'"


def test_jwt_required_rejects_missing_invalid_expired(client):
    assert client.post("/api/v1/books", json={"title": "A"}).status_code == 401
    assert (
        client.post(
            "/api/v1/books",
            headers={"Authorization": "Bearer invalid.token.here"},
            json={"title": "A"},
        ).status_code
        == 401
    )

    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=5)},
        TEST_SECRET,
        algorithm="HS256",
    )
    assert (
        client.post(
            "/api/v1/books",
            headers={"Authorization": f"Bearer {expired}"},
            json={"title": "A"},
        ).status_code
        == 401
    )


def test_input_validation_and_crud(client):
    token = get_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    bad = client.post(
        "/api/v1/books",
        headers=headers,
        json={"title": "", "isbn": "bad-isbn", "price_vnd": -5},
    )
    assert bad.status_code == 400
    assert bad.get_json()["error"] == "validation_error"

    created = client.post(
        "/api/v1/books",
        headers=headers,
        json={"title": "Clean APIs", "isbn": "9781234567890", "price_vnd": 150000, "stock": 5},
    )
    assert created.status_code == 201
    book_id = created.get_json()["id"]

    patched = client.patch(
        f"/api/v1/books/{book_id}",
        headers=headers,
        json={"stock": 12},
    )
    assert patched.status_code == 200
    assert patched.get_json()["stock"] == 12

    deleted = client.delete(f"/api/v1/books/{book_id}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/books/{book_id}").status_code == 404


def test_rate_limiting_returns_429(client):
    token = get_token(client)
    headers = {"Authorization": f"Bearer {token}"}
    statuses = []
    for i in range(11):
        resp = client.post(
            "/api/v1/books",
            headers=headers,
            json={
                "title": f"Book {i}",
                "isbn": f"97800000000{i:02d}",
                "price_vnd": 100000,
                "stock": 1,
            },
        )
        statuses.append(resp.status_code)
    assert 429 in statuses
