import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from app import create_app


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE_URL": f"sqlite:///{db_file}",
            "RATELIMIT_DEFAULT": "5 per minute",
        }
    )
    return app.test_client()


AUTH_HEADERS = {"X-API-Key": "sk_test_vietinvoice_001"}


def test_auth_missing_key_returns_401(client):
    resp = client.get("/api/v1/invoices")
    assert resp.status_code == 401
    assert resp.get_json()["error"]["code"] == "invalid_api_key"


def test_auth_invalid_key_returns_401(client):
    resp = client.get("/api/v1/invoices", headers={"X-API-Key": "wrong_key"})
    assert resp.status_code == 401


def test_verify_invoice_success_and_rate_limit_header(client):
    resp = client.post(
        "/api/v1/invoices/verify",
        headers=AUTH_HEADERS,
        json={
            "seller_tax_code": "0101234567",
            "invoice_number": "INV-2026-001",
            "total_amount": 1500000,
        },
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["status"] == "valid"
    assert data["checks"]["compliance_standard"] == "ND123_TT78"
    assert "X-RateLimit-Remaining" in resp.headers


def test_verify_risky_tax_code_flagged(client):
    resp = client.post(
        "/api/v1/invoices/verify",
        headers=AUTH_HEADERS,
        json={
            "seller_tax_code": "0319999999",
            "invoice_number": "INV-2026-002",
            "total_amount": 2500000,
        },
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["status"] == "risk_warning"
    assert data["risk_score"] >= 80


def test_verify_invalid_tax_code_returns_400(client):
    resp = client.post(
        "/api/v1/invoices/verify",
        headers=AUTH_HEADERS,
        json={
            "seller_tax_code": "ABC",
            "invoice_number": "INV-2026-003",
            "total_amount": 100000,
        },
    )
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "invalid_tax_code"


def test_list_and_get_invoice_by_id(client):
    created = client.post(
        "/api/v1/invoices/verify",
        headers=AUTH_HEADERS,
        json={
            "seller_tax_code": "0101234567",
            "invoice_number": "INV-2026-004",
            "total_amount": 500000,
        },
    ).get_json()

    list_resp = client.get("/api/v1/invoices", headers=AUTH_HEADERS)
    assert list_resp.status_code == 200
    assert list_resp.get_json()["count"] >= 1

    detail_resp = client.get(f"/api/v1/invoices/{created['id']}", headers=AUTH_HEADERS)
    assert detail_resp.status_code == 200
    assert detail_resp.get_json()["invoice_number"] == "INV-2026-004"


def test_get_invoice_not_found_returns_404(client):
    resp = client.get("/api/v1/invoices/99999", headers=AUTH_HEADERS)
    assert resp.status_code == 404
    assert resp.get_json()["error"]["code"] == "invoice_not_found"


def test_rate_limit_hit_returns_429(client):
    for _ in range(5):
        r = client.get("/api/v1/invoices", headers=AUTH_HEADERS)
        assert r.status_code == 200
    blocked = client.get("/api/v1/invoices", headers=AUTH_HEADERS)
    assert blocked.status_code == 429


def test_admin_metrics_records_calls(client):
    client.get("/api/v1/invoices", headers=AUTH_HEADERS)
    metrics = client.get("/api/v1/admin/metrics")
    assert metrics.status_code == 200
    body = metrics.get_json()
    assert body["total_calls"] >= 1
    assert body["api_mau_30d"] >= 1
