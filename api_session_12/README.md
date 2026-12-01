# Buổi 10 / Session 12 — Service Operation: Change Strategy, Security & Monitoring


---

## Bài 1 (`bai1/`) — CI/CD & Dockerfile cho Flask API
- **Mục tiêu:** Đóng gói Flask API với multi-stage `Dockerfile` (non-root `USER 65532:65532`, `gunicorn`) và GitHub Actions workflow (`test` → `publish` image tag theo `github.sha` lên GHCR → `deploy` qua SSH).
- **Files:**
  - `bai1/app.py` (`GET /healthz`, `GET /readyz`, `GET/POST /api/v1/items`)
  - `bai1/test_bai1.py`
  - `bai1/Dockerfile`, `bai1/.dockerignore`, `bai1/requirements.txt`, `bai1/deploy.sh`
  - `.github/workflows/ci.yml` (ở root repo để GitHub Actions tự động kích hoạt) và bản sao tại `bai1/.github/workflows/ci.yml`
- **Chạy test:**
  ```powershell
  cd api_session_12\bai1
  ..\..\.venv\Scripts\python.exe -m pytest -v
  ```

- **Chạy server & kiểm tra endpoint bằng `curl.exe`:**
  ```powershell
  cd api_session_12\bai1
  ..\..\.venv\Scripts\python.exe app.py
  ```
  Mở terminal khác để gọi thử các endpoint:
  ```powershell
  curl.exe -i http://127.0.0.1:8000/healthz
  curl.exe -i http://127.0.0.1:8000/readyz
  curl.exe -i http://127.0.0.1:8000/api/v1/items
  curl.exe -i -X POST -H "Content-Type: application/json" -d '{\"name\":\"item1\"}' http://127.0.0.1:8000/api/v1/items
  ```

---

## Bài 2 (`bai2/`) — 4 lớp bảo vệ cho Flask Bookstore API (từ Buổi 6)
- **Mục tiêu:** Bổ sung 4 lớp bảo vệ cho Bookstore CRUD API:
  1. **Secrets qua environment:** `JWT_SECRET`, `DATABASE_URL`, `DEBUG=False` (kèm `.env.example`).
  2. **Security headers (`flask-talisman`):** `Strict-Transport-Security`, `Content-Security-Policy: default-src 'none'`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, và `Cache-Control: no-store` cho `/api/auth/login`, `/api/me`.
  3. **Rate limiting (`flask-limiter`):** `client_key()` phân biệt user đã xác thực JWT (`u:<sub>`) hoặc IP (`ip:<addr>`), trả về HTTP `429` và header `X-RateLimit-*`.
  4. **JWT Auth + Input Validation + Parameterized SQLAlchemy:** `@jwt_required` kiểm tra `HS256` + `sub`/`exp`, validate JSON bằng `marshmallow` (`LoginSchema`, `BookCreateSchema`, `BookUpdateSchema`).
- **Files:** `bai2/app_secure.py`, `bai2/models.py`, `bai2/schemas.py`, `bai2/test_bai2.py`, `bai2/verify_curl.ps1`, `bai2/.env.example`, `bai2/requirements.txt`
- **Chạy test & kiểm chứng `curl.exe`:**
  ```powershell
  cd api_session_12\bai2
  ..\..\.venv\Scripts\python.exe -m pytest -v
  ```
  Chạy server thật và script `verify_curl.ps1`:
  ```powershell
  $env:JWT_SECRET="demo-secret-key-at-least-32-bytes-long"
  .\.venv\Scripts\python.exe api_session_12\bai2\app_secure.py
  # Terminal khác:
  powershell -ExecutionPolicy Bypass -File api_session_12\bai2\verify_curl.ps1
  ```

---

## Bài 3 (`bai3/`) — Prometheus + Grafana RED Dashboard & Alert Rule
- **Mục tiêu:** Instrument Flask API bằng `prometheus_flask_exporter` (`/metrics`), cấu hình Prometheus scrape thật, tạo 2 alert rules (`ApiP95High`, `ApiHigh5xxRate`) và Grafana dashboard gồm 4 panel RED (Request Rate, 5xx Error Rate, p95 Latency, p50 & p99 Latency).
- **Files:**
  - `bai3/app.py`, `bai3/test_bai3.py`, `bai3/requirements.txt`, `bai3/Dockerfile`
  - `bai3/prometheus.yml`, `bai3/rules/alert.yml`, `bai3/docker-compose.yml`
  - `bai3/grafana/provisioning/datasources/datasource.yml`
  - `bai3/grafana/provisioning/dashboards/dashboard.yml`
  - `bai3/grafana/dashboards/flask_red_dashboard.json`
- **Chạy test:**
  ```powershell
  cd api_session_12\bai3
  ..\..\.venv\Scripts\python.exe -m pytest -v
  ```
- **Khởi chạy stack thật (yêu cầu Docker Desktop đang chạy) & xuất PNG dashboard:**
  ```powershell
  cd api_session_12\bai3
  docker compose up -d --build
  ```
  - Flask `/metrics`: `http://localhost:8000/metrics`
  - Prometheus UI & Alerts: `http://localhost:9090`
  - Grafana (`admin`/`admin`): `http://localhost:3000` → mở dashboard **Flask API - RED Dashboard** → **Share → Export → Save as PNG** (hoặc chụp màn hình dashboard).
- **Tạo traffic mẫu để hiển thị dữ liệu trên Grafana RED Dashboard:**
  ```powershell
  1..20 | ForEach-Object { curl.exe -s http://localhost:8000/api/orders | Out-Null }
  ```
