import pytest
from app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_default_version_is_v2(client):
    res = client.get("/users/1")
    assert res.status_code == 200
    assert res.headers["X-API-Version-Served"] == "2"
    assert res.get_json() == {
        "id": 1,
        "first_name": "Văn",
        "last_name": "Nguyễn",
        "email": "a@vnu.vn"
    }


def test_explicit_v1_header(client):
    res = client.get("/users/1", headers={"X-API-Version": "1"})
    assert res.status_code == 200
    assert res.headers["X-API-Version-Served"] == "1"
    assert res.get_json() == {
        "id": 1,
        "full_name": "Văn Nguyễn",
        "email": "a@vnu.vn"
    }


def test_dated_version_header(client):
    res = client.get("/users/1", headers={"X-API-Version": "2024-06-20"})
    assert res.status_code == 200
    assert res.headers["X-API-Version-Served"] == "2024-06-20"
    assert res.get_json() == {
        "id": 1,
        "first_name": "Văn",
        "last_name": "Nguyễn",
        "email": "a@vnu.vn"
    }


def test_unsupported_version_returns_400(client):
    res = client.get("/users/1", headers={"X-API-Version": "99"})
    assert res.status_code == 400
    assert res.get_json() == {"error": "unsupported version"}


def test_user_not_found(client):
    res = client.get("/users/999")
    assert res.status_code == 404
    assert res.get_json() == {"error": "not found"}
