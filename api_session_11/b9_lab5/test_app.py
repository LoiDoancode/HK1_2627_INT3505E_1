import pytest
from app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_default_version_is_v1(client):
    res = client.get("/users/1")
    assert res.status_code == 200
    assert res.get_json() == {
        "id": 1,
        "full_name": "Văn Nguyễn",
        "email": "van.nguyen@example.com"
    }


def test_query_param_version_2(client):
    for q in ("/users/1?v=2", "/users/1?version=2"):
        res = client.get(q)
        assert res.status_code == 200
        assert res.get_json() == {
            "id": 1,
            "first_name": "Văn",
            "last_name": "Nguyễn",
            "email": "van.nguyen@example.com"
        }


def test_media_type_header_version_2(client):
    res = client.get(
        "/users/1",
        headers={"Accept": "application/vnd.acme.user.v2+json"}
    )
    assert res.status_code == 200
    assert "application/vnd.acme.user.v2+json" in res.headers["Content-Type"]
    assert res.get_json() == {
        "id": 1,
        "first_name": "Văn",
        "last_name": "Nguyễn",
        "email": "van.nguyen@example.com"
    }


def test_not_found(client):
    res = client.get("/users/999")
    assert res.status_code == 404
    assert res.get_json() == {"error": "not found"}
