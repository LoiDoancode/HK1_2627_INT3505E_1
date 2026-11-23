# Buổi 9 / Session 11 — API Versioning & Lifecycle Management

Thư mục này triển khai đầy đủ các bài thực hành về chiến lược API Versioning và Lifecycle Management (Sunset / Blue-Green Routing) theo đúng nội dung bài giảng. Toàn bộ mã nguồn không sử dụng comment.

> **Lưu ý khi chạy trên Windows PowerShell:**
> - Luôn dùng **`curl.exe`** thay vì `curl` (để tránh bị PowerShell hiểu nhầm sang lệnh `Invoke-WebRequest`).
> - Luôn ghi rõ host: `http://127.0.0.1:5000` hoặc `http://localhost:5000` thay vì viết tắt `:5000`.
> - Khi truyền body JSON qua `-d`, cần bọc trong nháy đơn và escape dấu nháy kép: `-d '{\"key\":\"value\"}'` để tránh PowerShell parse sai cú pháp.

---

## Danh sách các bài thực hành

### 1. `b9_lab1` — URI Path Versioning với Flask Blueprint
- **Mục tiêu:** Tách URL space cho 2 phiên bản qua Blueprint (`/api/v1` và `/api/v2`).
- **File:** `app.py`, `blueprints/v1.py`, `blueprints/v2.py`, `blueprints/users_data.py`, `test_app.py`
- **Cách chạy test:**
  ```powershell
  cd b9_lab1
  python -m pytest -v
  ```
- **Lệnh curl.exe mẫu:**
  ```powershell
  python app.py

  curl.exe http://127.0.0.1:5000/api/v1/users/1
  curl.exe http://127.0.0.1:5000/api/v2/users/1
  ```

### 2. `b9_lab2` — Header Versioning với decorator `@api_version`
- **Mục tiêu:** Cùng URL `GET /users/{id}`, client chọn phiên bản qua header `X-API-Version`. Server trả thêm header `X-API-Version-Served`.
- **File:** `app.py`, `test_app.py`
- **Cách chạy test:**
  ```powershell
  cd b9_lab2
  python -m pytest -v
  ```
- **Lệnh curl.exe mẫu:**
  ```powershell
  python app.py

  # Default -> v2
  curl.exe -i http://127.0.0.1:5000/users/1

  # Chọn v1 rõ ràng
  curl.exe -i -H "X-API-Version: 1" http://127.0.0.1:5000/users/1

  # Chọn version theo ngày
  curl.exe -i -H "X-API-Version: 2024-06-20" http://127.0.0.1:5000/users/1

  # Version không hỗ trợ (trả 400)
  curl.exe -i -H "X-API-Version: 99" http://127.0.0.1:5000/users/1
  ```

### 3. `b9_lab3` — Sunset Middleware: Decorator `@deprecate_at` (RFC 8594)
- **Mục tiêu:** Trước deadline trả `200 OK` kèm header `Sunset`, `Deprecation: true`, `Link: <replacement>; rel="successor-version"`. Sau deadline trả `410 Gone`.
- **File:** `sunset.py`, `app.py`, `test_app.py`
- **Cách chạy test:**
  ```powershell
  cd b9_lab3
  python -m pytest -v
  ```
- **Lệnh curl.exe mẫu:**
  ```powershell
  python app.py

  # Trước sunset: trả HTTP 200 + header Sunset, Deprecation, Link
  curl.exe -i http://127.0.0.1:5000/api/v1/users/1

  # Sau sunset: trả HTTP 410 Gone
  curl.exe -i http://127.0.0.1:5000/api/v0/users/1
  ```

### 4. `b9_lab4` — Blue-Green Routing: Phân luồng v1/v2 theo cohort
- **Mục tiêu:** Cùng URL `POST /orders`, gateway định tuyến v1 hoặc v2 theo 3 tầng ưu tiên: header `X-Cohort: beta` -> account allow-list -> hash bucket %.
- **File:** `handlers.py`, `gateway.py`, `app.py`, `test_app.py`
- **Cách chạy test:**
  ```powershell
  cd b9_lab4
  python -m pytest -v
  ```
- **Lệnh curl.exe mẫu:**
  ```powershell
  python app.py

  # 1. Cohort beta -> ép sang v2 (HTTP 201)
  curl.exe -i -X POST -H "X-Cohort: beta" -H "Content-Type: application/json" -d '{\"account_id\":\"any\"}' http://127.0.0.1:5000/orders

  # 2. Account acct_42 trong allowlist -> ép sang v2 (HTTP 201)
  curl.exe -i -X POST -H "Content-Type: application/json" -d '{\"account_id\":\"acct_42\"}' http://127.0.0.1:5000/orders

  # 3. Account thường -> bucket quyết định (mặc định về v1, HTTP 200)
  curl.exe -i -X POST -H "Content-Type: application/json" -d '{\"account_id\":\"ordinary_user\"}' http://127.0.0.1:5000/orders
  ```

### 5. `b9_lab5` — Query Parameter & Media-Type Versioning
- **Mục tiêu:** Hoàn thiện 2 chiến lược versioning còn lại: qua query string (`?v=2`, `?version=2`) và qua media-type negotiation (`Accept: application/vnd.acme.user.v2+json`).
- **File:** `app.py`, `test_app.py`
- **Cách chạy test:**
  ```powershell
  cd b9_lab5
  python -m pytest -v
  ```
- **Lệnh curl.exe mẫu:**
  ```powershell
  python app.py

  # Default -> v1
  curl.exe -i http://127.0.0.1:5000/users/1

  # Chọn version qua query parameter
  curl.exe -i "http://127.0.0.1:5000/users/1?v=2"
  curl.exe -i "http://127.0.0.1:5000/users/1?version=2"

  # Chọn version qua header Accept (Media-Type negotiation)
  curl.exe -i -H "Accept: application/vnd.acme.user.v2+json" http://127.0.0.1:5000/users/1
  ```
