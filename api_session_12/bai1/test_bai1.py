try:
    from .app import app
except ImportError:
    from app import app


def test_healthz():
    client = app.test_client()
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_readyz():
    client = app.test_client()
    resp = client.get("/readyz")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ready"}


def test_list_and_create_items():
    client = app.test_client()
    resp = client.get("/api/v1/items")
    assert resp.status_code == 200
    assert len(resp.get_json()["items"]) >= 2

    bad = client.post("/api/v1/items", json={"name": ""})
    assert bad.status_code == 400

    created = client.post("/api/v1/items", json={"name": "CI/CD Flask"})
    assert created.status_code == 201
    assert created.get_json()["name"] == "CI/CD Flask"
