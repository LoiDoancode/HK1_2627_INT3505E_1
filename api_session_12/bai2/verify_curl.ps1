$ErrorActionPreference = "Stop"

Write-Output "=== 1. Security Headers (Talisman) ==="
curl.exe -s -i http://127.0.0.1:5000/api/v1/books | Select-String -Pattern "HTTP/|X-Content-Type-Options|X-Frame-Options|Content-Security-Policy"

Write-Output "`n=== 2. JWT Required (401 on missing & invalid token) ==="
'{"title":"Test"}' | curl.exe -s -i -X POST http://127.0.0.1:5000/api/v1/books -H "Content-Type: application/json" --data-binary "@-" | Select-String -Pattern "HTTP/|unauthorized"
'{"title":"Test"}' | curl.exe -s -i -X POST http://127.0.0.1:5000/api/v1/books -H "Authorization: Bearer invalid.token" -H "Content-Type: application/json" --data-binary "@-" | Select-String -Pattern "HTTP/|unauthorized"

Write-Output "`n=== 3. Login ==="
$loginRaw = '{"username":"admin","password":"Admin@123456"}' | curl.exe -s -X POST http://127.0.0.1:5000/api/auth/login -H "Content-Type: application/json" --data-binary "@-"
$token = ($loginRaw | ConvertFrom-Json).access_token
Write-Output ("Token received (len=" + $token.Length + ")")

Write-Output "`n=== 4. Input Validation (400 on bad payload) ==="
'{"title":"","isbn":"bad","price_vnd":-10}' | curl.exe -s -i -X POST http://127.0.0.1:5000/api/v1/books -H "Authorization: Bearer $token" -H "Content-Type: application/json" --data-binary "@-" | Select-String -Pattern "HTTP/|validation_error"

Write-Output "`n=== 5. Valid CRUD (201 Created) ==="
'{"title":"Production APIs","isbn":"9789999999991","price_vnd":199000,"stock":15}' | curl.exe -s -i -X POST http://127.0.0.1:5000/api/v1/books -H "Authorization: Bearer $token" -H "Content-Type: application/json" --data-binary "@-" | Select-String -Pattern "HTTP/|Production APIs|X-RateLimit"

Write-Output "`n=== 6. Rate Limiting (429 after 10/minute on POST /api/v1/books) ==="
for ($i = 2; $i -le 11; $i++) {
    $isbn = "97899999990" + $i.ToString("00")
    $payload = "{`"title`":`"Book $i`",`"isbn`":`"$isbn`",`"price_vnd`":100000,`"stock`":1}"
    $code = $payload | curl.exe -s -o NUL -w "%{http_code}" -X POST http://127.0.0.1:5000/api/v1/books -H "Authorization: Bearer $token" -H "Content-Type: application/json" --data-binary "@-"
    Write-Output "Request $i -> HTTP $code"
}
