"""
DF.py - Tiếp cận Design-First (Có file openapi.yaml trước, code sau)
"""
import connexion

# Giả lập Database trong bộ nhớ
books_db = [
    {"id": 1, "title": "Clean Code", "author": "Robert C. Martin", "price": 35.0},
    {"id": 2, "title": "Design Patterns", "author": "GoF", "price": 45.0},
]

# Các hàm Controller tương ứng chính xác với 'operationId' khai báo trong openapi.yaml

def get_books():
    """Tương ứng operationId: DF.get_books"""
    return books_db, 200

def create_book(body):
    """
    Tương ứng operationId: DF.create_book
    Đặc biệt: Connexion tự động đọc schema 'BookInput' trong file YAML
    để validate 'body'. Nếu thiếu field hoặc sai kiểu, nó tự trả về HTTP 400 Bad Request!
    """
    new_id = max([b["id"] for b in books_db], default=0) + 1
    new_book = {
        "id": new_id,
        "title": body["title"],
        "author": body["author"],
        "price": body["price"]
    }
    books_db.append(new_book)
    return new_book, 201

def get_book_by_id(book_id):
    """Tương ứng operationId: DF.get_book_by_id"""
    book = next((b for b in books_db if b["id"] == book_id), None)
    if not book:
        return {"detail": "Không tìm thấy cuốn sách này", "status": 404}, 404
    return book, 200

# Khởi tạo Connexion App (lõi chạy trên Flask)
app = connexion.FlaskApp(__name__, specification_dir=".")

# Nạp bản hợp đồng API vào ứng dụng
app.add_api("openapi.yaml", arguments={"title": "Bookstore API"})

if __name__ == "__main__":
    print("[Design-First] Server đang chạy.")
    print("Swagger UI (xem từ hợp đồng YAML) tại: http://127.0.0.1:5001/api/ui")
    app.run(port=5001)