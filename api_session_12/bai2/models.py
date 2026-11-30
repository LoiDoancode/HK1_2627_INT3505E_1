from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="user", nullable=False)

    def __init__(self, username: str, role: str = "user", **kwargs):
        super().__init__(**kwargs)
        self.username = username
        self.role = role

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)

    books = db.relationship("Book", back_populates="category", cascade="all, delete-orphan")

    def __init__(self, name: str, slug: str, **kwargs):
        super().__init__(**kwargs)
        self.name = name
        self.slug = slug


class Book(db.Model):
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    isbn = db.Column(db.String(13), unique=True, nullable=False)
    price_vnd = db.Column(db.Float, default=0.0, index=True)
    stock = db.Column(db.Integer, default=0)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    category = db.relationship("Category", back_populates="books")

    def __init__(
        self,
        title: str,
        isbn: str,
        price_vnd: float = 0.0,
        stock: int = 0,
        category_id: int | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.title = title
        self.isbn = isbn
        self.price_vnd = price_vnd
        self.stock = stock
        self.category_id = category_id

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "isbn": self.isbn,
            "price_vnd": self.price_vnd,
            "stock": self.stock,
            "category": {
                "id": self.category.id,
                "name": self.category.name,
                "slug": self.category.slug,
            } if self.category else None,
            "created_at": self.created_at.isoformat(),
        }
