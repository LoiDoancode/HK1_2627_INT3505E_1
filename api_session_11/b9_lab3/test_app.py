import pytest
from app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_before_sunset_returns_headers_and_data(client):
    res = client.get("/api/v1/users/1")
    assert res.status_code == 200
    assert "Sunset" in res.headers
    assert res.headers["Deprecation"] == "true"
    assert 'rel="successor-version"' in res.headers.get("Link", "")
    assert res.get_json() == {"id": 1, "full_name": "Nguyễn Văn A"}


def test_after_sunset_returns_410_gone(client):
    res = client.get("/api/v0/users/1")
    assert res.status_code == 410
    data = res.get_json()
    assert data["error"] == "gone"
    assert data["use_instead"] == "/api/v2/users"
    assert "sunset" in data


def test_v2_active_without_sunset(client):
    res = client.get("/api/v2/users/1")
    assert res.status_code == 200
    assert "Sunset" not in res.headers
    assert "Deprecation" not in res.headers
    assert res.get_json() == {
        "id": 1,
        "first_name": "Văn A",
        "last_name": "Nguyễn"
    }
