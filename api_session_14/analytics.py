import time
from datetime import datetime, timedelta, timezone
from flask import g, request
from sqlalchemy import Column, DateTime, Float, Integer, String, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class ApiEvent(Base):
    """SQLAlchemy model storing per-request API analytics events."""

    __tablename__ = "api_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(String(64), index=True, nullable=False)
    endpoint = Column(String(128), index=True, nullable=False)
    method = Column(String(10), nullable=False)
    status = Column(Integer, index=True, nullable=False)
    latency_ms = Column(Float, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
        nullable=False,
    )


def install_analytics(app, session_factory):
    """Attach before_request/after_request middleware and admin metrics endpoint."""

    @app.before_request
    def _start_timer():
        g.t0 = time.perf_counter()

    @app.after_request
    def _record_event(response):
        if request.path.startswith(("/api/v1/admin", "/health")):
            return response

        elapsed_ms = (time.perf_counter() - getattr(g, "t0", time.perf_counter())) * 1000.0
        customer_id = getattr(g, "customer_id", None) or request.headers.get("X-API-Key", "anon")[:16]
        session = session_factory()
        try:
            session.add(
                ApiEvent(
                    customer_id=customer_id,
                    endpoint=request.endpoint or request.path,
                    method=request.method,
                    status=response.status_code,
                    latency_ms=round(elapsed_ms, 3),
                )
            )
            session.commit()
        finally:
            session.close()
        return response

    @app.get("/api/v1/admin/metrics")
    def admin_metrics():
        session = session_factory()
        try:
            cutoff_30d = datetime.now(timezone.utc) - timedelta(days=30)
            total_calls = session.query(func.count(ApiEvent.id)).scalar() or 0
            api_mau_30d = (
                session.query(func.count(func.distinct(ApiEvent.customer_id)))
                .filter(ApiEvent.created_at >= cutoff_30d)
                .scalar()
                or 0
            )
            avg_latency = session.query(func.avg(ApiEvent.latency_ms)).scalar() or 0.0
            error_5xx = (
                session.query(func.count(ApiEvent.id))
                .filter(ApiEvent.status >= 500)
                .scalar()
                or 0
            )
            return {
                "total_calls": total_calls,
                "api_mau_30d": api_mau_30d,
                "avg_latency_ms": round(float(avg_latency), 2),
                "error_5xx_rate": round(error_5xx / total_calls, 4) if total_calls else 0.0,
            }
        finally:
            session.close()
