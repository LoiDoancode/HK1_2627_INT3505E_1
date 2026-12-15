import os
import re
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, g, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from sqlalchemy import Column, DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import sessionmaker

from analytics import Base, install_analytics

PRICING_VERSION = "2026-08-31"
PRICING_TIERS = {
    "free": {"monthly_usd": 0, "quota_calls": 1_000, "overage_per_1k_usd": None},
    "growth": {"monthly_usd": 29, "quota_calls": 50_000, "overage_per_1k_usd": 0.50},
    "enterprise": {"monthly_usd": 199, "quota_calls": 500_000, "overage_per_1k_usd": 0.25},
}

API_KEYS = {
    "sk_test_vietinvoice_001": "cust_demo_001",
    "sk_live_erp_002": "cust_erp_002",
}

# Simulated high-risk tax codes for realistic verification demo
RISKY_TAX_CODES = {"0319999999", "0108888888"}


class InvoiceVerification(Base):
    """SQLAlchemy model for verified e-invoices."""

    __tablename__ = "invoice_verifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(String(64), index=True, nullable=False)
    seller_tax_code = Column(String(20), index=True, nullable=False)
    invoice_number = Column(String(32), nullable=False)
    total_amount = Column(Float, nullable=False)
    currency = Column(String(8), default="VND", nullable=False)
    status = Column(String(24), index=True, nullable=False)
    risk_score = Column(Integer, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def to_dict(self):
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "seller_tax_code": self.seller_tax_code,
            "invoice_number": self.invoice_number,
            "total_amount": self.total_amount,
            "currency": self.currency,
            "status": self.status,
            "risk_score": self.risk_score,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


def _rate_limit_key():
    return request.headers.get("X-API-Key") or get_remote_address()


def create_app(test_config=None):
    app = Flask(__name__)
    db_path = os.path.join(os.path.dirname(__file__), "vietinvoice.db")
    app.config.update(
        DATABASE_URL=f"sqlite:///{db_path}",
        RATELIMIT_DEFAULT="60 per minute",
        RATELIMIT_HEADERS_ENABLED=True,
        RATELIMIT_STORAGE_URI="memory://",
    )
    if test_config:
        app.config.update(test_config)

    engine = create_engine(
        app.config["DATABASE_URL"],
        connect_args={"check_same_thread": False}
        if app.config["DATABASE_URL"].startswith("sqlite")
        else {},
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    limiter = Limiter(
        key_func=_rate_limit_key,
        app=app,
        default_limits=[app.config["RATELIMIT_DEFAULT"]],
        headers_enabled=app.config["RATELIMIT_HEADERS_ENABLED"],
        storage_uri=app.config["RATELIMIT_STORAGE_URI"],
    )

    install_analytics(app, SessionLocal)

    def require_api_key(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            api_key = request.headers.get("X-API-Key", "")
            customer_id = API_KEYS.get(api_key)
            if not customer_id:
                return (
                    jsonify(
                        {
                            "error": {
                                "code": "invalid_api_key",
                                "message": "Missing or invalid X-API-Key header.",
                                "doc_url": "https://docs.vietinvoice.vn/errors/invalid_api_key",
                            }
                        }
                    ),
                    401,
                )
            g.customer_id = customer_id
            return fn(*args, **kwargs)

        return wrapper

    @app.get("/health")
    @limiter.exempt
    def health():
        return {"status": "ok"}

    @app.get("/api/v1/pricing")
    @limiter.exempt
    def get_pricing():
        resp = jsonify({"version": PRICING_VERSION, "tiers": PRICING_TIERS})
        resp.headers["X-Pricing-Version"] = PRICING_VERSION
        resp.headers["Cache-Control"] = "public, max-age=60"
        return resp

    @app.get("/api/v1/invoices")
    @require_api_key
    def list_invoices():
        status_filter = request.args.get("status")
        tax_code_filter = request.args.get("tax_code")
        session = SessionLocal()
        try:
            query = session.query(InvoiceVerification).filter(
                InvoiceVerification.customer_id == g.customer_id
            )
            if status_filter:
                query = query.filter(InvoiceVerification.status == status_filter)
            if tax_code_filter:
                query = query.filter(InvoiceVerification.seller_tax_code == tax_code_filter)
            items = query.order_by(InvoiceVerification.id.desc()).limit(50).all()
            return jsonify({"data": [item.to_dict() for item in items], "count": len(items)})
        finally:
            session.close()

    @app.post("/api/v1/invoices/verify")
    @require_api_key
    def verify_invoice():
        payload = request.get_json(silent=True) or {}
        tax_code = str(payload.get("seller_tax_code", "")).strip()
        invoice_number = str(payload.get("invoice_number", "")).strip()
        total_amount = payload.get("total_amount")
        currency = str(payload.get("currency", "VND")).strip().upper()

        if not re.fullmatch(r"\d{10}(\d{3})?", tax_code):
            return (
                jsonify(
                    {
                        "error": {
                            "code": "invalid_tax_code",
                            "message": "seller_tax_code must be 10 or 13 digits.",
                            "doc_url": "https://docs.vietinvoice.vn/errors/invalid_tax_code",
                        }
                    }
                ),
                400,
            )
        if not invoice_number:
            return (
                jsonify(
                    {
                        "error": {
                            "code": "missing_invoice_number",
                            "message": "invoice_number is required.",
                        }
                    }
                ),
                400,
            )
        try:
            amount_val = float(total_amount)
            if amount_val <= 0:
                raise ValueError()
        except (TypeError, ValueError):
            return (
                jsonify(
                    {
                        "error": {
                            "code": "invalid_amount",
                            "message": "total_amount must be a positive number.",
                        }
                    }
                ),
                400,
            )

        is_risky = tax_code in RISKY_TAX_CODES
        status = "risk_warning" if is_risky else "valid"
        risk_score = 85 if is_risky else 5

        session = SessionLocal()
        try:
            record = InvoiceVerification(
                customer_id=g.customer_id,
                seller_tax_code=tax_code,
                invoice_number=invoice_number,
                total_amount=amount_val,
                currency=currency,
                status=status,
                risk_score=risk_score,
            )
            session.add(record)
            session.commit()
            session.refresh(record)
            result = record.to_dict()
            result["checks"] = {
                "tax_code_active": not is_risky,
                "digital_signature": "valid",
                "compliance_standard": "ND123_TT78",
            }
            return jsonify(result), 201
        finally:
            session.close()

    @app.get("/api/v1/invoices/<int:invoice_id>")
    @require_api_key
    def get_invoice(invoice_id):
        session = SessionLocal()
        try:
            record = (
                session.query(InvoiceVerification)
                .filter(
                    InvoiceVerification.id == invoice_id,
                    InvoiceVerification.customer_id == g.customer_id,
                )
                .first()
            )
            if not record:
                return (
                    jsonify(
                        {
                            "error": {
                                "code": "invoice_not_found",
                                "message": f"Invoice {invoice_id} not found.",
                            }
                        }
                    ),
                    404,
                )
            return jsonify(record.to_dict())
        finally:
            session.close()

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=5000, debug=True)
