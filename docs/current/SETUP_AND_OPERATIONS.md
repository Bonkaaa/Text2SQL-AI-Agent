# Hướng dẫn Cài đặt, Cấu hình và Vận hành (Setup & Operations)

> **Trạng thái**: Chuẩn hiện hành (khớp `src/config.py`, `pyproject.toml`, `requirements.txt`)

---

## 1. Yêu cầu môi trường

- **Hệ điều hành**: Windows (PowerShell), Linux hoặc macOS.
- **Backend**: Python **3.11+**, môi trường ảo `.venv`.
- **Frontend**: Node.js **18+** và `npm`.
- **Dữ liệu cục bộ**: Thư mục `data/` chứa kho dữ liệu phân tích `tpch.duckdb` (8 bảng TPC-H), CSDL ứng dụng `app.db` và kho lưu trạng thái `checkpoints.sqlite`.

---

## 2. Cài đặt và cấu hình biến môi trường

```powershell
# 1. Kích hoạt môi trường ảo Python (Windows PowerShell)
.venv\Scripts\Activate.ps1

# 2. Cài đặt thư viện Python và Frontend
pip install -r requirements.txt
npm --prefix src/frontend install

# 3. Tạo tệp cấu hình môi trường từ bản mẫu
Copy-Item .env.example .env
```

Các nhóm biến môi trường cốt lõi được quản lý tập trung qua `Settings` (`src/config.py`):
- **Xác thực & API**: `APP_ENV` (`development` / `production` / `testing`), `JWT_SECRET_KEY` (bắt buộc tối thiểu 32 byte riêng biệt ở `production`), `ENABLE_DEMO_AUTH=false` ở `production`.
- **Nhà cung cấp LLM & Phân tầng mô hình**: `LLM_PROVIDER` (`openai` | `gemini` | `deepseek` | `mistral`), khóa API tương ứng và cặp mô hình `TIER1_MODEL` / `TIER2_MODEL`, `LLM_TEMPERATURE=0.0`.
- **Lưu trữ dữ liệu**: `DUCKDB_PATH=./data/tpch.duckdb`, `DATABASE_URL=sqlite+aiosqlite:///./data/app.db` (hoặc chuỗi kết nối PostgreSQL khi triển khai), `CHECKPOINTS_DB_PATH=./data/checkpoints.sqlite`.
- **Ngưỡng kiểm soát an toàn & Ngân sách**: `DEFAULT_ROW_LIMIT=1000`, `MAX_RETRIES=3`, `QUERY_TIMEOUT_SECONDS=30`, `MAX_BYTES_SCANNED=1073741824`, `HITL_ENABLED=true`, `HITL_BUDGET_RATIO_THRESHOLD=0.4`, `HITL_ROWS_THRESHOLD=1500000`, `MAX_ANALYSIS_TASKS=3`, `MAX_ANALYSIS_QUERIES=5`, `MAX_ANALYSIS_RUNTIME_SECONDS=120`.

---

## 3. Khởi chạy ứng dụng và kiểm thử chất lượng

```powershell
# Khởi chạy FastAPI Backend (cổng 8000)
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Khởi chạy Next.js Frontend (cổng 3000)
npm --prefix src/frontend run dev

# Kiểm tra chất lượng mã nguồn và định dạng với Ruff
ruff check .
ruff format --check .

# Chạy bộ kiểm thử tự động Pytest
pytest tests/ -v
```

## 4. Candidate local G6-C05

Candidate C05 dùng project Docker `g6-c05-20261216-123547-clean`. UI chỉ mở tại
[http://127.0.0.1:13006](http://127.0.0.1:13006), API tại
[http://127.0.0.1:18086](http://127.0.0.1:18086). Các cổng chỉ bind loopback.
Tệp Compose và khóa riêng nằm trong thư mục tạm của tài khoản Windows đã dựng
candidate. Cấu hình công khai và fingerprint được lưu trong
[hồ sơ C05](../self-service-analytics-improvements/reports/gate-6-c05-report.md).

```powershell
$candidate = Join-Path $env:TEMP 'querypilot-g6-c05-20261216T123547Z-c05'
docker compose -f "$candidate/compose.json" ps
docker compose -f "$candidate/compose.json" start
Invoke-RestMethod http://127.0.0.1:18086/ready
docker compose -f "$candidate/compose.json" stop
```

Nếu cần tạo lại container từ image đã build, dùng
`docker compose -f "$candidate/compose.json" up -d --no-build --wait`.
Giữ nguyên volume khi dừng. Warehouse là bản sao gắn read-only, còn app,
checkpoint, pending và trace dùng volume riêng. Project thử build ban đầu đã
dừng và giữ lại để truy vết.

Hai tài khoản smoke nằm trong `$candidate/ui-accounts.private.json`. Giữ tệp
này ở máy local, không đưa vào Git hoặc evidence. Đăng nhập bằng tài khoản
Analyst hoặc Admin theo trường `full_name`. Nếu thư mục tạm hoặc tệp private
không còn, cấu hình lại từ hồ sơ C05 trước khi chạy. Khóa Gemini và JWT nằm
trong `candidate.private.env` và không được xuất cùng Compose.

Kịch bản UI cho người review nằm trong báo cáo C05. Các bước UI và nghiệm thu
toàn bộ vẫn cần evidence riêng.
