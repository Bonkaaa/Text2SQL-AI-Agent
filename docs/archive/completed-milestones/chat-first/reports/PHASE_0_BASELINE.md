# Biên bản baseline Phase 0

Ngày 2026-11-10. Nhánh `feature/audit-frontend-backend`, commit nền cuối `765f435`. Năm commit nền gồm `33cb46c` (Analytics), `1dde0a2` (bộ kiểm thử agent), `406b7b0` (sơ đồ), `6f49514` (Graphify) và `765f435` (rà soát và lộ trình chat). Nhánh nguồn `feature/tpc-h` trỏ tới `865421f`. [Kế hoạch Phase 0](../plans/PHASE_0_IMPLEMENTATION_PLAN.md)

## Lệnh chạy lại và kết quả

Chạy từ thư mục gốc trên PowerShell với Python và các gói trong `requirements.txt`. Runner kiểm extension `tpch` đã cài cho đúng phiên bản DuckDB trước khi gọi seeder. Seeder có lệnh `INSTALL tpch` thường và tái sử dụng extension đã cài.

```powershell
ruff check . --no-cache
python -B scripts/run_chat_first_backend.py
npm.cmd --prefix src/frontend run type-check -- --incremental false
npm.cmd --prefix src/frontend test -- --reporter=dot
```

| Kiểm tra | Kết quả |
| --- | --- |
| Ruff 0.16.7 | Qua. |
| Pytest API/auth/hội thoại | 39 ca qua ở mỗi lần chạy. |
| Pytest pending store/control pipeline/response assembler | 29 ca qua ở mỗi lần chạy. |
| TypeScript 5.9.3 | Type-check qua. |
| Vitest 1.6.1 | 95 ca trong 26 file qua. |

Backend dùng Python 3.11.9, FastAPI 0.141.1, pytest 9.1.1, pytest-asyncio 1.4.0, DuckDB 1.5.5 và python-dotenv 1.2.3. Frontend dùng Node 24.16.0 và npm 12.2.1. Windows sandbox từ chối chạy Python của Windows Store, nên hai lượt backend dùng cùng interpreter trong `.venv` qua quyền thực thi đã được cấp. Vitest có cảnh báo Vite CJS, React `act` và kích thước biểu đồ trong jsdom.

Mỗi lượt khởi tạo hai tiến trình trong hai thư mục tạm mới. Cấu hình hiệu lực được kiểm trước khi seed hoặc thu thập test. Nhóm API kiểm đã tạo Application DB, checkpoint, pending DB, DuckDB, audit JSONL và trace probe trong thư mục tạm. Trace mặc định tắt và chỉ bật cục bộ trong ca probe. Cây tệp mồi từ tiến trình cha giữ nguyên, gồm cả nội dung từng tệp. Ảnh chụp đường dẫn, kích thước và mốc sửa đổi của `data/`, `outputs/` giữ nguyên. Runner chỉ chuyển các biến hệ điều hành cần thiết, tắt nạp `.env`, bỏ khóa provider kế thừa và tắt tracing LangSmith/LangChain.

## Hiện trạng tái hiện

| Ca | Hiện trạng xác nhận | Ranh giới kiểm |
| --- | --- | --- |
| AUTH-01 | Đăng ký tự xin Admin trả `201`. JWT có role Admin và đọc audit được với `200`. | FastAPI, JWT và SQLite thật qua ASGI, cấu hình production thử. |
| AUTH-03 | Chủ A đọc được với `200`. JWT của B nhận `404`. Request chỉ có header tự khai ID của A nhận `200` cho cùng hội thoại. | FastAPI, JWT và SQLite thật qua ASGI. |
| CHAT-01 | Hỏi trên hội thoại vừa tạo và hỏi tiếp hội thoại vừa mở lại đều trả `403` vì thiếu token phiên. Gửi câu đầu để tạo phiên ngầm trả `200`, lưu đủ cặp tin nhắn. | FastAPI và lưu trữ thật qua ASGI. Stub Supervisor chỉ được gọi cho lượt tạo phiên ngầm. |
| CHAT-03 | B vẫn đang được chọn và danh sách tin nhắn của B vẫn rỗng, nhưng kết quả hiện hành lấy từ phản hồi A đến muộn. | `useWorkspace` thật trong Vitest, phản hồi HTTP mô phỏng bằng Promise điều khiển. |

Các ca tái hiện khóa dấu hiệu lỗi hiện tại. Phase sửa lỗi chuyển từng ca tương ứng sang kỳ vọng theo ADR. Phase 0 dùng ASGI và jsdom. Nghiệm thu trình duyệt trên bản build dùng chung và lượt gọi mô hình thật thuộc Phase 7.

## Các đường HITL cho Phase 4

| Đường | Caller và dữ liệu chuyển tiếp | Kết quả baseline |
| --- | --- | --- |
| Pending record | Task executor lưu SQL và định danh phiên, plan, task, hash câu hỏi khi Control Pipeline trả `BLOCKED_HITL`. Workspace gọi `POST /api/v1/query/approve`. Gateway tra theo approval ID hoặc phiên và task, claim rồi thực thi và lưu kết quả. | Ca ASGI dùng SQLite pending và DuckDB thật với kết quả Control Pipeline giả lập. Hai quyết định cho cùng ID trả `SUCCESS`, `ALREADY_APPROVED`. Bộ đếm SQL bằng 1, audit có một bản ghi, nhánh checkpoint chưa được gọi. |
| Resume checkpoint | Khi không tìm được pending record theo request, Gateway tìm checkpoint theo `thread_id`, rồi gọi `Command(resume=...)` nếu có. Lifespan hiện dùng `AsyncSqliteSaver`. Gateway còn có nhánh đọc đồng bộ khi thiếu shared saver. | Ca ASGI gắn một graph thử có `interrupt` vào `AsyncSqliteSaver` trên file SQLite tạm. Resume đúng thread gọi node sau interrupt một lần. ID thiếu checkpoint vẫn nhận `SUCCESS`, với bộ đếm thực thi bằng 0. |
| Nạp kết quả đã duyệt | Khi task executor gặp lại đúng session, plan, task và hash câu hỏi, nó đọc bản ghi `APPROVED` chưa consume, đánh dấu `consumed` và trả artifact từ kết quả đã lưu. | Ca pending gọi lại task executor. Artifact lấy dữ liệu đã duyệt, bản ghi được consume, bộ đếm gọi sinh SQL và Control Pipeline giữ ở 1, bộ đếm thực thi DuckDB giữ ở 1. |

Phase 4 cần giữ liên kết giữa request, thread và đúng task. Chọn một đường có quyền thực thi cho mỗi quyết định để tránh trùng SQL khi pending record và checkpoint cùng có mặt. Giữ phân biệt lease xử lý hiện có với thời hạn xác nhận 900 giây của ADR. [Gateway](../../../src/api/routes/query.py#L264) · [Task executor](../../../src/agents/analytics/task_executor.py#L95)

## Chạy ứng dụng local với dữ liệu thử

Dùng hai cửa sổ PowerShell. Cửa sổ backend bắt đầu ở thư mục gốc, dùng Python môi trường dự án và thư mục dữ liệu mới.

```powershell
$phase0Repo = (Get-Location).Path
$phase0Python = (Resolve-Path .venv\Scripts\python.exe).Path
$phase0Work = Join-Path ([IO.Path]::GetTempPath()) ("querypilot-demo-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $phase0Work | Out-Null
$env:PYTHONPATH = $phase0Repo
$env:PYTHON_DOTENV_DISABLED = "1"
$env:APP_ENV = "testing"
$env:API_PREFIX = "/api/v1"
$env:JWT_SECRET_KEY = & $phase0Python -c "import secrets; print(secrets.token_urlsafe(32))"
$env:DATABASE_URL = "sqlite+aiosqlite:///./data/app.db"
$env:CHECKPOINTS_DB_PATH = "./data/checkpoints.sqlite"
$env:PENDING_APPROVALS_DB_PATH = "./data/pending.sqlite"
$env:DUCKDB_PATH = "./data/tpch.duckdb"
$env:TRACE_OUTPUT_DIR = "./trace"
$env:ENABLE_TRACE_LOGGING = "false"
$env:LANGCHAIN_TRACING = "false"
$env:LANGCHAIN_TRACING_V2 = "false"
$env:LANGSMITH_TRACING = "false"
"OPENAI_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY", "MISTRAL_API_KEY" |
    ForEach-Object { Remove-Item -LiteralPath "Env:$_" -ErrorAction SilentlyContinue }
Set-Location -LiteralPath $phase0Work
& $phase0Python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

Cửa sổ frontend chạy từ thư mục gốc.

```powershell
$env:NEXT_PUBLIC_API_URL = "http://localhost:8000"
npm.cmd --prefix src/frontend run dev
```

## Bộ hồi quy sau mỗi phase

- Chạy lại cả hai nhóm backend và bộ frontend bằng các lệnh trên. Giữ ca danh tính giả, người khác truy cập, mở lại phiên, phản hồi đến muộn và UI phản ánh lỗi backend.
- Giữ kiểm thử SELECT-only, RBAC, giới hạn chi phí, duyệt lặp và lỗi thực thi. Phase 4 bổ sung xác nhận của chủ lượt, hết hạn và duyệt/hủy cạnh tranh.
- Giữ `/workspace` là URL chính. Trong Phase 3, kiểm truy cập trực tiếp đã xác thực tới `/dashboard`, `/history`, `/saved-queries`, `/settings` và `/data-sources` khi các mục phụ được đưa ra khỏi menu chat.
