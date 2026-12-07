# Buổi 11 & 12 / Session 13 — Bài tập về nhà: Phân tích API Design Patterns

Phân tích **GitHub REST API** (`https://api.github.com`) theo 5 họ API Design Patterns trong bài giảng và chỉ ra các anti-pattern.

---

## 1. Các API Design Patterns được GitHub REST API sử dụng

### 1.1. CRUD lõi (Standard Methods, Partial Update, Custom Methods)
- **Standard Methods (`GET`, `POST`, `PATCH`, `DELETE`):**
  - `GET /repos/{owner}/{repo}` — đọc thông tin repository (an toàn, idempotent).
  - `POST /repos/{owner}/{repo}/issues` — tạo mới issue (`201 Created`).
  - `DELETE /repos/{owner}/{repo}/issues/{issue_number}/lock` — mở khóa issue.
- **Partial Update (`PATCH`):**
  - `PATCH /repos/{owner}/{repo}/issues/{issue_number}` chỉ gửi các trường cần cập nhật (ví dụ `{"state": "closed"}`), tránh bẫy ghi đè của `PUT`.
- **Custom Methods:**
  - `POST /repos/{owner}/{repo}/forks` hoặc `POST /repos/{owner}/{repo}/dispatches` cho các hành động nghiệp vụ không thuần CRUD.

### 1.2. Truy vấn & Batch (Pagination, Filtering)
- **Filtering qua Query Params:**
  - `GET /repos/{owner}/{repo}/issues?state=open&labels=bug&sort=updated`
- **Pagination:**
  - Hỗ trợ `per_page` & `page` kết hợp header `Link` (`rel="next"`, `rel="last"`) để client duyệt trang tiếp theo ổn định.

### 1.3. Quan hệ tài nguyên (Cross References & Association Resources)
- **Nhúng gọn có chọn lọc (Selective Embedding):**
  - Trong response của `GET /repos/{owner}/{repo}/issues`, trường `user` chỉ nhúng gọn các thông tin hay dùng (`login`, `id`, `avatar_url`, `url`) thay vì toàn bộ profile.
- **Tài nguyên cầu nối (Association Resource):**
  - `GET/PUT/DELETE /orgs/{org}/teams/{team_slug}/memberships/{username}` lưu thêm metadata của mối liên kết như `role` (`member` / `maintainer`) và `state` (`active` / `pending`).

### 1.4. Bất đồng bộ (Long-Running Operations & Webhooks)
- **Long-Running Operation:**
  - `POST /orgs/{org}/migrations` trả về `202 Accepted` kèm `id` để client poll trạng thái qua `GET /orgs/{org}/migrations/{migration_id}`.
- **Webhook (Push):**
  - Gửi `POST` tới endpoint đã đăng ký khi có sự kiện (`push`, `pull_request`, `issues`).

### 1.5. Bền vững (Idempotency, Rate Limiting & Retry)
- **Webhook Deduplication & Security:**
  - Mỗi lần gửi kèm header `X-GitHub-Delivery` (event ID duy nhất để receiver chống xử lý trùng) và `X-Hub-Signature-256` (HMAC-SHA256 để xác thực).
- **Rate Limiting & Retry:**
  - Trả về `403` / `429` kèm `X-RateLimit-Remaining`, `X-RateLimit-Reset`, và `Retry-After` để client thực hiện backoff.

---

## 2. Anti-patterns trong GitHub REST API

1. **Hierarchies quá sâu (Deeply Nested Hierarchies):**
   - Ví dụ: `GET /orgs/{org}/teams/{team_slug}/repos/{owner}/{repo}` hoặc `/repos/{owner}/{repo}/actions/runs/{run_id}/jobs`.
   - **Vấn đề:** Tạo phụ thuộc chặt vào cấu trúc phân cấp, URL dài, khó tái sử dụng khi tài nguyên con (như `job` hoặc `repo`) có định danh riêng và có thể truy cập trực tiếp.
2. **Dùng `PUT` cho hành động khóa/mở khóa (`PUT /repos/{owner}/{repo}/issues/{issue_number}/lock`):**
   - **Vấn đề:** `PUT` theo chuẩn HTTP mang nghĩa thay thế toàn bộ biểu diễn tài nguyên, nhưng ở đây lại dùng như một custom action (bật trạng thái lock). Nếu dùng `POST .../issues/{issue_number}:lock` hoặc `PATCH` trường `locked` sẽ đúng ngữ nghĩa hơn.

---

## 3. Kiểm chứng nhanh bằng Python

Chạy script kiểm chứng gọi thử GitHub REST API công khai (không cần token):

```powershell
.\.venv\Scripts\python.exe api_session_13\verify_github_api.py
```

