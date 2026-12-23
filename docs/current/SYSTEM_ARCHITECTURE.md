# Kiến trúc Tổng quan Hệ thống (System Architecture)

> **Trạng thái**: Chuẩn hiện hành (khớp mã nguồn `src/api/`, `src/agents/`, `src/database/`, `src/frontend/`)

---

## 1. Mô hình kiến trúc ba tầng kết hợp lưu trữ dữ liệu kép

Hệ thống **Text-to-SQL Self-Service Analytics** được tổ chức theo kiến trúc phân tầng ba lớp ứng dụng kết hợp với hai không gian lưu trữ dữ liệu tách biệt và tầng kết nối nhà cung cấp mô hình ngôn ngữ lớn (LLM):

1. **Tầng trình diễn (Presentation Layer — `src/frontend/`)**:
   - Xây dựng trên **Next.js 14 (App Router, React 18, TypeScript, Tailwind CSS)** kết hợp thư viện trực quan hóa **Recharts**.
   - Cung cấp 8 màn hình chức năng phục vụ hai vai trò (`Analyst` và `Admin`), hiển thị tiến trình suy luận theo thời gian thực qua luồng **Server-Sent Events (SSE)**, kết xuất thẻ chỉ số KPI, biểu đồ tương tác, bảng dữ liệu phân trang và hộp thoại phê duyệt **Human-in-the-Loop (HITL)**.
   - Nguyên tắc cô lập an ninh: Trình duyệt chỉ giao tiếp với Backend qua REST API và SSE có xác thực JWT; không kết nối trực tiếp tới kho dữ liệu hay dịch vụ LLM.

2. **Tầng dịch vụ ứng dụng và điều phối biên (Application & API Gateway Layer — `src/api/`)**:
   - Xây dựng trên **FastAPI** bất đồng bộ (`async/await`), tổ chức thành **11 nhóm định tuyến** dưới tiền tố `/api/v1`:
     - `auth`: Đăng nhập, đăng ký, làm mới thông tin hồ sơ cá nhân, đổi mật khẩu và xác thực JWT (`HS256`).
     - `query`: Điểm vào xử lý câu hỏi ngôn ngữ tự nhiên (`POST /query/ask`) và phê duyệt/từ chối truy vấn HITL (`POST /query/approve`).
     - `conversations`: Quản lý phiên hội thoại, tin nhắn và kênh truyền phát sự kiện tiến trình SSE (`GET /conversations/{id}/events`).
     - `sql_runs`: Thực thi truy vấn SQL thủ công từ SQL Workbench (`POST /sql-runs`) và quyết định phê duyệt HITL cho truy vấn viết tay (`POST /sql-runs/{run_id}/decision`).
     - `saved_queries`: Quản lý thư viện truy vấn và phân tích đã lưu của người dùng.
     - `history` & `audit`: Tra cứu lịch sử truy vấn cá nhân, lịch sử toàn hệ thống (Admin) và nhật ký kiểm toán an ninh (`audit_logs`).
     - `dashboard`: Tổng hợp chỉ số vận hành và giám sát hệ thống dành cho Quản trị viên.
     - `data_dictionary` & `warehouse`: Khám phá từ điển lược đồ TPC-H 8 bảng, kiểm tra trạng thái kết nối và kết nối lại kho dữ liệu DuckDB.
     - `notifications`: Hộp thư thông báo sự kiện hệ thống và trạng thái phê duyệt.
   - Đảm nhiệm cấp phát ngân sách thực thi (`QueryBudget`), gắn ngữ cảnh định danh người dùng (`UserContext`) và quản lý khóa phiên chống thực thi trùng lặp.

3. **Tầng lõi tác nhân thông minh lai (Hybrid AI Agent Core — `src/agents/`)**:
   - Kết hợp khả năng điều phối phân cấp của **DeepAgents** với đồ thị trạng thái tất định **LangGraph**.
   - Bao gồm vành đai tiền kiểm 2 tầng, bộ phân giải ngữ cảnh hội thoại đa lượt, `Master Supervisor` (Pure Orchestrator), tác nhân tư vấn lược đồ (`consultation-agent`), đồ thị phân tích đa bước (`analytics-subagent` 7 nút) và đường ống kiểm soát an toàn tất định (`Control & Diagnostic Pipeline` 8 nút).

4. **Tầng lưu trữ dữ liệu kép (Dual Storage Layer)**:
   - **Kho dữ liệu phân tích chỉ đọc (Analytical Data Warehouse — OLAP)**: Sử dụng **DuckDB** (`data/tpch.duckdb`) mở ở chế độ `read_only=True` và vô hiệu hóa truy cập ngoại vi (`enable_external_access=false`), chứa 8 bảng chuẩn **TPC-H**. Tầng kết nối được trừu tượng hóa qua giao diện `BaseWarehouseConnector` (`src/utils/db_connector.py`), cài đặt sẵn `DuckDBConnector` và `BigQueryConnector` để hỗ trợ mở rộng sang kho dữ liệu đám mây.
   - **Cơ sở dữ liệu nghiệp vụ, quản trị và trạng thái phiên (Application & State Store — OLTP)**:
     - CSDL ứng dụng quản lý 8 bảng nghiệp vụ qua **SQLAlchemy 2.0 ORM** (mặc định chạy SQLite chế độ WAL tại `data/app.db` trong môi trường phát triển và chuyển đổi sang **PostgreSQL** qua `DATABASE_URL` khi triển khai).
     - Kho lưu trữ trạng thái đồ thị LangGraph (`SqliteSaver`) tách riêng tại `data/checkpoints.sqlite` (chế độ WAL) để bảo toàn ngữ cảnh đa lượt theo `thread_id` và khôi phục nguyên trạng phiên làm việc sau điểm ngắt HITL.

5. **Tầng dịch vụ mô hình ngôn ngữ lớn (External LLM Tiering)**:
   - Hỗ trợ cấu hình linh hoạt đa nhà cung cấp (`openai`, `gemini`, `deepseek`, `mistral` trong `src/config.py`) theo chiến lược phân tầng 2 mức mô hình:
     - **Tier 1 Model** (ví dụ `gpt-4o`, `gemini-1.5-pro`, `deepseek-reasoner`): Đảm nhiệm lập kế hoạch phân tích phức tạp, sinh truy vấn SQL với `temperature = 0.0` và tổng hợp quyết định trình bày.
     - **Tier 2 Model** (ví dụ `gpt-4o-mini`, `gemini-1.5-flash`, `deepseek-chat`): Đảm nhiệm tiền kiểm đầu vào, làm rõ câu hỏi và tra cứu ngữ cảnh nhanh với độ trễ thấp.

---

## 2. Hai luồng giao tiếp và thực thi đầu-cuối

### 2.1. Luồng phân tích tự phục vụ qua hội thoại (Chat Analytics + SSE + HITL)
1. Người dùng gửi câu hỏi tiếng Việt từ màn hình Workspace (`POST /api/v1/query/ask`) kèm định danh hội thoại.
2. Song song với yêu cầu chính, trình duyệt lắng nghe luồng sự kiện một chiều **SSE** (`text/event-stream` từ `src/utils/turn_trace.py`). Mỗi khi tác nhân đi qua một chặng (tiền kiểm, lập kế hoạch, liên kết lược đồ, sinh SQL, kiểm duyệt AST/RBAC/Cost, thực thi, xác minh), Backend phát sự kiện tiến trình tức thời giúp giao diện cập nhật trực quan từng bước xử lý.
3. Nếu câu hỏi mơ hồ, hệ thống dừng sớm ở tầng tiền kiểm và trả về câu hỏi làm rõ kèm các lựa chọn gợi ý.
4. Nếu câu lệnh SQL vượt ngưỡng điểm rủi ro tổng hợp tại `hitl_gate`, hệ thống lưu hồ sơ phê duyệt vào bảng `pending_approvals` (gắn dấu vân tay `SourceIdentity` và `canonical_sql`), đóng băng trạng thái đồ thị và trả thông báo tạm dừng về giao diện. Khi người dùng xác nhận qua `POST /api/v1/query/approve`, Backend kiểm tra tính bất biến của câu lệnh và nguồn dữ liệu trước khi tiếp tục thực thi và trả về gói `ResponsePackage` hoàn chỉnh.

### 2.2. Luồng thực thi SQL thủ công dùng chung đường ống an toàn (SQL Workbench)
- Tại màn hình SQL Workbench (`/sql`), người dùng có thể soạn thảo và gửi câu lệnh SQL trực tiếp qua `POST /api/v1/sql-runs`.
- Thay vì mở đường kết nối tắt xuống DuckDB, Backend định tuyến câu lệnh viết tay đi qua **cùng một lõi `Control & Diagnostic Pipeline`** như câu lệnh do AI sinh ra. Thiết kế này bảo đảm mọi truy vấn trong hệ thống đều chịu chung kỷ luật chỉ đọc (`SELECT`-only), chặn truy xuất cột PII theo vai trò (`BLOCKED_RBAC`), giới hạn dòng trả về (`LIMIT 1000`), kiểm soát chi phí/HITL và ghi nhật ký kiểm toán (`audit_logs` + `sql_runs`).
