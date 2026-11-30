import os
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import Flask, g, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman
from marshmallow import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

try:
    from .models import Book, Category, User, db
    from .schemas import BookCreateSchema, BookUpdateSchema, LoginSchema
except ImportError:
    from models import Book, Category, User, db
    from schemas import BookCreateSchema, BookUpdateSchema, LoginSchema


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)

    # (1) Secrets & config from environment (never hardcode production secrets)
    jwt_secret = (test_config or {}).get("JWT_SECRET") or os.environ.get("JWT_SECRET")
    if not jwt_secret:
        if os.environ.get("ENV") == "production":
            raise RuntimeError("JWT_SECRET environment variable is required in production")
        jwt_secret = "dev-only-fallback-secret-change-in-prod-32b"

    app.config["JWT_SECRET"] = jwt_secret
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///bookstore_secure.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["DEBUG"] = False

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    # (2) HTTPS / Security Headers via Flask-Talisman
    force_https = os.environ.get("FORCE_HTTPS", "false").lower() == "true"
    Talisman(
        app,
        force_https=force_https,
        strict_transport_security=True,
        content_security_policy={"default-src": "'none'"},
        frame_options="DENY",
    )

    @app.after_request
    def protect_sensitive(resp):
        if request.path in ("/api/auth/login", "/api/me"):
            resp.cache_control.no_store = True
        return resp

    # (3) Rate limiting: verified JWT user_id or client IP
    def client_key() -> str:
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            try:
                claims = jwt.decode(
                    auth[7:],
                    app.config["JWT_SECRET"],
                    algorithms=["HS256"],
                    options={"require": ["sub", "exp"]},
                )
                return f"u:{claims['sub']}"
            except (jwt.PyJWTError, KeyError):
                pass
        return f"ip:{get_remote_address()}"

    limiter = Limiter(
        client_key,
        app=app,
        storage_uri=app.config.get(
            "RATELIMIT_STORAGE_URI",
            os.environ.get("RATELIMIT_STORAGE_URI", "memory://"),
        ),
        default_limits=["200/hour", "60/minute"],
        headers_enabled=True,
    )

    @app.errorhandler(429)
    def too_many(e):
        return jsonify(error="too_many_requests", message="rate limit exceeded"), 429

    # (4) JWT authentication decorator
    def jwt_required(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            auth = request.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                return jsonify(error="unauthorized", message="missing token"), 401
            try:
                g.user = jwt.decode(
                    auth[7:],
                    app.config["JWT_SECRET"],
                    algorithms=["HS256"],
                    options={"require": ["sub", "exp"]},
                )
            except jwt.PyJWTError:
                return jsonify(error="unauthorized", message="invalid or expired token"), 401
            return f(*args, **kwargs)

        return wrapper

    login_schema = LoginSchema()
    book_create_schema = BookCreateSchema()
    book_update_schema = BookUpdateSchema()

    def parse_json(schema):
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return None, (jsonify(error="bad_request", message="JSON body required"), 400)
        try:
            return schema.load(body), None
        except ValidationError as err:
            return None, (jsonify(error="validation_error", details=err.messages), 400)

    @app.post("/api/auth/login")
    @limiter.limit("5/minute;20/hour", key_func=get_remote_address)
    def login():
        data, err = parse_json(login_schema)
        if err:
            return err

        user = db.session.scalar(select(User).where(User.username == data["username"]))
        if not user or not user.check_password(data["password"]):
            return jsonify(error="unauthorized", message="invalid credentials"), 401

        now = datetime.now(timezone.utc)
        token = jwt.encode(
            {
                "sub": str(user.id),
                "username": user.username,
                "role": user.role,
                "iat": now,
                "exp": now + timedelta(hours=1),
            },
            app.config["JWT_SECRET"],
            algorithm="HS256",
        )
        return jsonify(access_token=token, token_type="Bearer"), 200

    @app.get("/api/me")
    @jwt_required
    def me():
        return jsonify(
            id=g.user["sub"],
            username=g.user.get("username"),
            role=g.user.get("role"),
        ), 200

    @app.get("/api/v1/books")
    def list_books():
        limit = min(max(request.args.get("limit", 20, type=int) or 20, 1), 100)
        offset = max(request.args.get("offset", 0, type=int) or 0, 0)
        books = db.session.scalars(
            select(Book).order_by(Book.id.asc()).offset(offset).limit(limit)
        ).all()
        return jsonify(data=[b.to_dict() for b in books]), 200

    @app.get("/api/v1/books/<int:book_id>")
    def get_book(book_id: int):
        book = db.session.get(Book, book_id)
        if not book:
            return jsonify(error="not_found", message="book not found"), 404
        return jsonify(book.to_dict()), 200

    @app.post("/api/v1/books")
    @limiter.limit("10/minute")
    @jwt_required
    def create_book():
        data, err = parse_json(book_create_schema)
        if err:
            return err

        if data.get("category_id") is not None:
            if not db.session.get(Category, data["category_id"]):
                return jsonify(error="bad_request", message="category_id does not exist"), 400

        book = Book(**data)
        db.session.add(book)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify(error="conflict", message="ISBN already exists"), 409
        return jsonify(book.to_dict()), 201

    @app.patch("/api/v1/books/<int:book_id>")
    @jwt_required
    def update_book(book_id: int):
        book = db.session.get(Book, book_id)
        if not book:
            return jsonify(error="not_found", message="book not found"), 404

        data, err = parse_json(book_update_schema)
        if err:
            return err
        if not data:
            return jsonify(error="bad_request", message="no fields to update"), 400

        if data.get("category_id") is not None:
            if not db.session.get(Category, data["category_id"]):
                return jsonify(error="bad_request", message="category_id does not exist"), 400

        for key, value in data.items():
            setattr(book, key, value)

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify(error="conflict", message="ISBN already exists"), 409
        return jsonify(book.to_dict()), 200

    @app.delete("/api/v1/books/<int:book_id>")
    @jwt_required
    def delete_book(book_id: int):
        book = db.session.get(Book, book_id)
        if not book:
            return jsonify(error="not_found", message="book not found"), 404
        db.session.delete(book)
        db.session.commit()
        return "", 204

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            seed_demo_data()

    return app


def seed_demo_data() -> None:
    if not db.session.scalar(select(User).where(User.username == "admin")):
        admin = User(username="admin", role="admin")
        admin.set_password(os.environ.get("DEMO_ADMIN_PASSWORD", "Admin@123456"))
        db.session.add(admin)

    if not db.session.scalar(select(Category).where(Category.slug == "tech")):
        tech = Category(name="Technology", slug="tech")
        db.session.add(tech)
        db.session.flush()
        db.session.add(
            Book(
                title="Service-Oriented Architecture",
                isbn="9780131858589",
                price_vnd=250000,
                stock=10,
                category_id=tech.id,
            )
        )
    db.session.commit()


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=False)
