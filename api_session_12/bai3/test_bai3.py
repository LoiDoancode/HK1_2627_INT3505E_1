try:
    from .app import app
except ImportError:
    from app import app


def test_orders_and_metrics_exposed():
    client = app.test_client()

    health = client.get("/healthz")
    assert health.status_code == 200

    created = client.post("/orders", json={"item": "book"})
    assert created.status_code == 201

    err = client.get("/simulate/error")
    assert err.status_code == 500

    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    body = metrics_resp.get_data(as_text=True)
    assert "flask_http_request_duration_seconds_bucket" in body
    assert "flask_http_request_duration_seconds_count" in body
    assert "flask_http_request_total" in body
