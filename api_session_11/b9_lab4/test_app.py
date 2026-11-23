import pytest
import gateway
from app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_beta_cohort_routes_to_v2(client):
    res = client.post(
        "/orders",
        json={"account_id": "any"},
        headers={"X-Cohort": "beta"}
    )
    assert res.status_code == 201
    assert res.headers["X-Order-Handler"] == "v2"
    assert res.get_json()["version"] == "v2"


def test_force_account_routes_to_v2(client):
    res = client.post(
        "/orders",
        json={"account_id": "acct_42"}
    )
    assert res.status_code == 201
    assert res.headers["X-Order-Handler"] == "v2"
    assert res.get_json()["version"] == "v2"


def test_ordinary_account_when_v2_percent_zero(client, monkeypatch):
    monkeypatch.setattr(gateway, "V2_PERCENT", 0)
    res = client.post(
        "/orders",
        json={"account_id": "acct_normal_123"}
    )
    assert res.status_code == 200
    assert res.headers["X-Order-Handler"] == "v1"
    assert res.get_json()["version"] == "v1"


def test_ordinary_account_when_v2_percent_hundred(client, monkeypatch):
    monkeypatch.setattr(gateway, "V2_PERCENT", 100)
    res = client.post(
        "/orders",
        json={"account_id": "acct_normal_123"}
    )
    assert res.status_code == 201
    assert res.headers["X-Order-Handler"] == "v2"
    assert res.get_json()["version"] == "v2"
