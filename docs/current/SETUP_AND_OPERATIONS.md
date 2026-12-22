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


## Cấu hình truy cập cho staging và production

Đặt `CORS_ORIGINS` thành danh sách JSON các origin HTTPS của giao diện, ví dụ `["https://analytics.example.com"]`. Danh sách trống trong production từ chối mọi origin trình duyệt. URL API khi build frontend được cấu hình riêng bằng `NEXT_PUBLIC_API_URL`.

Production mặc định tắt đăng ký công khai và bật giới hạn sử dụng. Có thể điều chỉnh bằng `PUBLIC_REGISTRATION_ENABLED`, `RATE_LIMITS_ENABLED`, `LOGIN_IP_LIMIT`, `LOGIN_ACCOUNT_LIMIT`, `AUTH_WINDOW_SECONDS`, `AI_TURN_LIMIT` và `AI_WINDOW_SECONDS`. Mặc định cho phép 30 lần đăng nhập mỗi IP và 10 lần mỗi tài khoản trong 300 giây, cùng 20 lượt phân tích mỗi tài khoản trong 3.600 giây. Khi vượt giới hạn, API trả 429 cùng `Retry-After`.

Giới hạn được lưu trong bộ nhớ của một tiến trình. Khởi động lại sẽ đặt lại bộ đếm. Khi dùng nhiều worker hoặc nhiều instance, cần kho đếm dùng chung trước khi mở rộng. Nếu đặt sau reverse proxy, chỉ tin header chuyển tiếp từ proxy đã cấu hình tin cậy.

### Cấp tài khoản

Trong container backend đang chạy, sử dụng CLI tương tác. Mật khẩu được nhập qua lời nhắc và cần ít nhất 12 ký tự, tối đa 72 byte UTF-8.

```sh
docker compose exec backend python -m scripts.provision_user --email admin@example.com --name "Administrator" --role Admin
docker compose exec backend python -m scripts.provision_user --email analyst@example.com --name "Analyst" --role Analyst
```

CLI dùng kết nối database của backend. Chạy lại với tài khoản cùng vai trò sẽ giữ nguyên mật khẩu. Tài khoản có vai trò khác hoặc bị khóa sẽ bị từ chối. Với môi trường tự động, có thể truyền mật khẩu qua secret `TEXT2SQL_PROVISION_PASSWORD` và xóa biến khỏi môi trường sau khi dùng. Không lưu mật khẩu trong Git hoặc lệnh shell.

### Readiness của LLM

Ở production, `/ready` trả 503 khi thiếu khóa cho `LLM_PROVIDER`, thiếu tên model tier 1 hoặc tier 2, hoặc đang dùng khóa mẫu trong `.env.example`. Trạng thái nằm trong `checks.llm_configuration`. `/health` vẫn kiểm tra tiến trình và không gọi provider. Môi trường development và testing có thể chạy khi chưa cấu hình LLM.

Readiness chỉ xác nhận cấu hình cục bộ. Khả năng kết nối, quyền truy cập model, quota và chất lượng câu trả lời cần được xác minh bằng một lượt hỏi có kiểm soát trên staging với ngân sách đã thống nhất. Đặt khóa trong secret của backend và không đưa vào biến `NEXT_PUBLIC_*`.

### Kiểm thử triển khai và phục hồi

`scripts.deployment_smoke` kiểm tra health, readiness, đăng nhập hai vai trò, quyền sở hữu hội thoại, chặn PII và SQL. Lệnh tạo hội thoại và lượt SQL mới, vì vậy dùng tài khoản thử trên staging. Cấp các biến `SMOKE_ANALYST_EMAIL`, `SMOKE_ANALYST_PASSWORD`, `SMOKE_ADMIN_EMAIL`, `SMOKE_ADMIN_PASSWORD` qua môi trường bảo mật rồi chạy

```sh
python -m scripts.deployment_smoke --origin https://api-staging.example.com --require-approval
```

`--require-approval` yêu cầu luồng SQL phát sinh phê duyệt. Cấu hình ngưỡng HITL phù hợp trên staging thử nghiệm. Lệnh không gọi LLM. Kiểm tra riêng luồng hỏi AI, SSE qua HTTPS, lưu và xuất phân tích trong trình duyệt khi đã có ngân sách thử nghiệm.

Sao lưu khi mọi tiến trình ghi đã dừng sạch. Công cụ yêu cầu bốn file `app.db`, `checkpoints.sqlite`, `pending_approvals.sqlite`, `tpch.duckdb` cùng thư mục. Công cụ từ chối ghi đè đích và từ chối warehouse còn WAL. Ví dụ trên máy có quyền truy cập thư mục dữ liệu đã dừng

```sh
python -m scripts.backup_state backup /path/to/data /secure/backups/snapshot-001 --offline
python -m scripts.backup_state verify /secure/backups/snapshot-001 --offline
python -m scripts.backup_state restore /secure/backups/snapshot-001 /path/to/new-state --offline
```

`--offline` là xác nhận của người vận hành rằng không còn writer. Công cụ từ chối SQLite còn file WAL, SHM hoặc journal. Khi dùng Docker, dừng backend và các writer khác, gắn volume nguồn vào container chạy công cụ, gắn thư mục hoặc volume đích riêng có quyền ghi cho UID 10001. Giữ bản sao ở nơi được bảo vệ ngoài máy chủ. Manifest SHA-256 giúp phát hiện hỏng file. Quyền truy cập và tính xác thực của bản sao cần được bảo vệ riêng.

Để phục hồi, kiểm tra thư mục mới, trỏ đồng bộ `DATABASE_URL`, `CHECKPOINTS_DB_PATH`, `PENDING_APPROVALS_DB_PATH` và `DUCKDB_PATH` vào đó, sau đó khởi động một instance. Để tiếp tục phê duyệt đang chờ, giữ đường dẫn warehouse trong container như trước khi sao lưu. Thay đổi định danh hoặc nội dung nguồn có thể làm phê duyệt hết hiệu lực. Xác minh `/ready`, đăng nhập, lịch sử và phê duyệt đang chờ. Giữ nguyên dữ liệu cũ cho đến khi xác nhận phục hồi thành công. Các file trace và log bên ngoài bốn kho trên cần chính sách lưu giữ riêng.
