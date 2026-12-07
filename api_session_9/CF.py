from flask import Flask
from flask.views import MethodView
from flask_smorest import Blueprint, abort, Api
from marshmallow import Schema, fields

app = Flask(__name__)
app.config["API_TITLE"] = "Bookstore APi(Code-First Demo)"
app.config["API_VERSION"] = "v1"
app.config["OPENAPI_VERSION"] = "3.0.3"
app.config["OPENAPI_URL_PREFIX"] = "/"
app.config["OPENAPI_SWAGGER_UI_PATH"] = "/swagger-ui"
app.config["OPENAPI_SWAGGER_UI_URL"] ="https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

api = Api(app)
class BookSchema(Schema):
    id = fields.Int(dump_only=True)
    title = fields.Str(required=True, metadata={"description": "Tên sách"})
    author = fields.Str(required=True, metadata={"description": "Tác giả"})
    price = fields.Float(required=True, metadata={"description": "Giá tiền"})

books_db = [
    {"id": 1, "title": "Loi code first", "author": "LoiD", "price": 18.0},
    {"id": 2, "title": "Loi design first", "author": "LoiD","price": 36.0},
]
book_blp = Blueprint("books", "books", url_prefix="/api/books", description="Nghiep vu quan li sach")

@book_blp.route("/")
class BookList(MethodView):
    @book_blp.response(200, BookSchema(many=True))
    def get(self):
        """Lấy danh sách tất cả các cuốn sách"""
        return books_db
    @book_blp.arguments(BookSchema)
    @book_blp.response(201, BookSchema)
    def post(self, new_data):
        new_id = max([b["id"] for b in books_db], default=0) + 1
        new_data["id"] = new_id
        books_db.append(new_data)
        return new_data
@book_blp.route("/<int:book_id>")
class BookDetail(MethodView):
    @book_blp.response(200, BookSchema)
    def get(self, book_id):
        book = next((b for b in books_db if b["id"] == book_id), None)
        if not book:
            abort(404, message="Không tìm thấy cuốn sách này.")
        return book
api.register_blueprint(book_blp)

if __name__ == "__main__"    :
    print("[Code-First] Server đang chạy.")
    print("Swagger UI tự động sinh tại: http://127.0.0.1:5000/swagger-ui")
    print("OpenAPI Spec JSON tại: http://127.0.0.1:5000/openapi.json")
    app.run(port=5000, debug=True)
