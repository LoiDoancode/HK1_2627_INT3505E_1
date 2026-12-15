# VietInvoice Verify API — Flask MVP

API xác thực hóa đơn điện tử & kiểm tra rủi ro mã số thuế cho doanh nghiệp SME và phần mềm kế toán/ERP (tuân thủ NĐ 123/2020/NĐ-CP & TT 78/2021/TT-BTC).

## Cài đặt & Chạy local

```bash
pip install -r requirements.txt
python app.py
```

Server chạy mặc định tại `http://localhost:5000`.

## Ví dụ sử dụng (`curl`)

### 1. Xác thực hóa đơn (`POST /api/v1/invoices/verify`)

```bash
curl -i -X POST http://localhost:5000/api/v1/invoices/verify \
  -H "Content-Type: application/json" \
  -H "X-API-Key: sk_test_vietinvoice_001" \
  -d '{"seller_tax_code":"0101234567","invoice_number":"INV-2026-001","total_amount":1500000}'
```

Expected response (`201 Created`, kèm header `X-RateLimit-Remaining`):

```json
{
  "id": 1,
  "customer_id": "cust_demo_001",
  "seller_tax_code": "0101234567",
  "invoice_number": "INV-2026-001",
  "total_amount": 1500000.0,
  "currency": "VND",
  "status": "valid",
  "risk_score": 5,
  "checks": {"tax_code_active": true, "digital_signature": "valid", "compliance_standard": "ND123_TT78"}
}
```

### 2. Danh sách & Chi tiết hóa đơn (`GET /api/v1/invoices`, `GET /api/v1/invoices/<id>`)

```bash
curl -s http://localhost:5000/api/v1/invoices -H "X-API-Key: sk_test_vietinvoice_001"
curl -s http://localhost:5000/api/v1/invoices/1 -H "X-API-Key: sk_test_vietinvoice_001"
```

### 3. Analytics & Pricing (`GET /api/v1/admin/metrics`, `GET /api/v1/pricing`)

```bash
curl -s http://localhost:5000/api/v1/admin/metrics
# {"total_calls": 3, "api_mau_30d": 1, "avg_latency_ms": 2.15, "error_5xx_rate": 0.0}
```

## Chạy kiểm thử

```bash
python -m pytest -v tests/
```

![Pytest Results](img/pytest_results.png)
