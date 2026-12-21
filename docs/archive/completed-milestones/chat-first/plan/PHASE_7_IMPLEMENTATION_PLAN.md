# Kế hoạch triển khai Phase 7 · Nghiệm thu bản demo dùng chung

Ngày lập: 2026-11-14. Phạm vi theo [Phase 7 của kế hoạch tổng](../CHAT_FIRST_IMPLEMENTATION_PLAN.md#phase-7--nghiệm-thu-bản-demo-dùng-chung) và [ADR-0004](../../decisions/0004-chat-first-self-service-mvp.md#tiêu-chuẩn-nghiệm-thu-bản-demo). Mục tiêu là nghiệm thu **bản build triển khai** với hai tài khoản, dữ liệu riêng và ít nhất một lượt phân tích TPC-H qua mô hình thật. Chỉ sửa cấu hình hoặc mã cản trở cổng nghiệm thu; không mở rộng Dashboard, đổi Application DB sang PostgreSQL hay thêm hạ tầng thông báo.

## Hiện trạng và điều kiện đầu vào

- Phase 6 đã qua type-check và 125 test frontend, nhưng [báo cáo nghiệm thu](../reports/PHASE_6_ACCEPTANCE_REPORT.md) chưa xác minh backend runner vì interpreter khi đó thiếu `duckdb`, cũng chưa kiểm trình duyệt đã đăng nhập nối backend thật. Phase 4–5 đã kiểm API/HITL bằng kho cô lập và UI với API giả lập; không coi các ca này là bằng chứng triển khai.
- **OPS-01 còn hiện hữu:** [API client](../../../src/frontend/lib/api-client.ts) đọc `NEXT_PUBLIC_API_URL` và rơi về `localhost:8000`; [Compose](../../../docker-compose.yml) đặt `NEXT_PUBLIC_API_BASE_URL` ở runtime; [Dockerfile frontend](../../../src/frontend/Dockerfile) build trước đó. Máy truy cập từ xa sẽ gọi nhầm localhost của chính nó.
- **OPS-02 còn hiện hữu:** [health endpoint](../../../src/api/main.py) luôn trả `healthy/connected`; Compose dùng nó làm healthcheck. Khi DuckDB không khởi tạo được, lifespan chỉ ghi cảnh báo. Cần phân biệt tiến trình còn sống với khả năng phục vụ truy vấn thật.
- [DuckDBConnector](../../../src/utils/db_connector.py) dùng một kết nối singleton; `estimate_query_cost` dùng kết nối đó và `execute_query` có thể gọi `interrupt()` khi timeout. Chưa có bằng chứng hai lượt độc lập không ảnh hưởng nhau lúc chạy đồng thời.
- Cây làm việc lúc lập plan đã có diff của Phase 6 và các tệp khác, gồm thay đổi ở `src/frontend`, `graphify-out/graph.json`, `.vscode/settings.json`, `agent_architecture.mmd` và việc chuyển kế hoạch tổng sang `docs/chat-first/`. Giữ nguyên toàn bộ diff này. Trước khi triển khai, kiểm lại `git status` và chạy baseline trên đúng cây làm việc lúc đó.

Chốt kỹ thuật cho demo: **một instance backend, một Application DB SQLite, một DuckDB TPC-H và các kho checkpoint/pending riêng trên volume bền vững**. Đây là cấu hình đã được kế hoạch tổng cho phép; không suy rộng thành cấu hình nhiều worker hoặc production nhiều người dùng. Địa chỉ public của frontend/API và credential nhà cung cấp mô hình là đầu vào vận hành khi dựng demo, không ghi vào repository hoặc báo cáo.

## Trình tự thực hiện

### 7A · Chốt môi trường thử và đường cơ sở

1. Ghi commit, diff có sẵn, phiên bản Python/Node/Docker và khả năng chạy Docker daemon. Chạy Ruff, backend runner cô lập và type-check/Vitest. Nếu runner vẫn thiếu `duckdb` hoặc extension `tpch`, sửa môi trường kiểm thử trước; không thay kết quả chưa chạy bằng kết quả Phase 5.
2. Chọn URL mà **trình duyệt của máy khác** truy cập được, giao thức HTTP(S) thống nhất cho trang và API; kiểm CORS/preflight thực tế. Tách secrets khỏi source: JWT production ngẫu nhiên đủ dài, provider/model hợp lệ, `ENABLE_DEMO_AUTH=false`. Không in `.env`, token, URL kết nối có mật khẩu hoặc nội dung câu hỏi trong log nghiệm thu. Tracing ngoài tắt nếu chưa được cấu hình riêng.
3. Dùng Compose project/volume riêng cho Phase 7. Kiểm đường dẫn hiệu lực của Application DB, DuckDB, checkpoint, pending store, audit và trace đều nằm trên volume dự định; đặt `PENDING_APPROVALS_DB_PATH` rõ ràng thay vì chỉ trông vào mặc định theo working directory. Giữ một backend worker. Kiểm TPC-H đủ tám bảng và dữ liệu seed ở scale factor demo trước khi cho người dùng thử.

### 7B · Sửa các điểm cản trở bản build

1. **OPS-01:** dùng thống nhất `NEXT_PUBLIC_API_URL` trong client, Dockerfile và Compose; truyền public API URL vào **build stage** bằng build arg. Không coi biến runtime của Next.js là cách đổi URL đã nhúng trong bundle. Bản build demo phải có URL thật, không dựa vào fallback `localhost`. Ghi cách rebuild khi URL đổi. Kiểm ở DevTools của máy khác rằng đăng ký, đăng nhập, đọc chat, gửi câu hỏi và duyệt đều đi tới đúng API; với HTTPS, không có mixed content.
2. **OPS-02:** giữ `/health` cho liveness và thêm readiness trả `200` khi Application DB truy vấn được, DuckDB mở được cùng bộ bảng TPC-H; trả `503` khi một trong hai lỗi. Kiểm checkpoint và pending store trong bước khởi tạo/preflight để tránh báo sẵn sàng khi đường lưu HITL không dùng được. Chuyển Compose healthcheck/`depends_on` sang readiness. Trạng thái không sẵn sàng phải có mã HTTP và thông điệp ngắn, không rò đường dẫn hay credential. Nếu lỗi lúc startup đang làm app tắt trước khi liveness có thể trả lời, điều chỉnh lifespan để vẫn báo sống nhưng readiness fail-closed; các API phụ thuộc vẫn trả lỗi, không báo thành công giả.
3. Thêm ca tự động cho URL build và readiness ở mức phù hợp; tạo lỗi Application DB và DuckDB **độc lập** bằng dữ liệu thử để chứng minh `503`, rồi khôi phục và chứng minh `200`. Kiểm Compose đã dùng endpoint mới. Rà toàn bộ caller và fixture trước khi đổi contract health hoặc API client; giữ `/api/v1/health` tương thích nếu còn caller cũ.
4. Chạy ca đồng thời ở 7D trước khi chọn cách sửa connector. Nếu timeout của C1 làm hỏng C2 hoặc `EXPLAIN`/`execute` tranh cùng connection, cô lập thao tác trên kết nối ở **lớp DuckDBConnector**. Ưu tiên khóa tuần tự cả estimate và execute trên singleton hiện có, chỉ giữ khóa khi thật sự dùng kết nối; đảm bảo nhánh timeout kết thúc/interrupt xong trước khi lượt khác dùng nó. Thêm một regression test với DuckDB thật. Không đưa quyết định an toàn SQL, RBAC hay cost guard sang LLM.

### 7C · Nghiệm thu quyền, chat và kết quả trên bản triển khai

Dùng hai tài khoản thử độc lập U1/U2. Chạy qua trình duyệt trên bản build; gọi API trực tiếp để kiểm quyền với ID thật vừa tạo. Một ca có fixture hoặc stub phải được ghi rõ là mô phỏng.

| Ca | Kết quả cần thấy | Bằng chứng |
| --- | --- | --- |
| U1 đăng ký, đăng nhập, tạo chat C1, hỏi, xem bảng/biểu đồ/SQL đúng lượt, hỏi tiếp, refresh và mở lại | Tài khoản mới là Analyst; hai lượt và kết quả đã lưu xuất hiện đúng, không chạy lại SQL khi chỉ đọc lịch sử. | Trình duyệt + `GET /conversations/{id}` + trạng thái backend. |
| U2 truy cập ID hội thoại/lượt/approval của U1 | Đọc, đổi tên, xóa và xác nhận đều bị từ chối; không rò metadata hay dữ liệu; JWT/header tự khai không nâng quyền. | API trực tiếp bằng JWT U2; ghi HTTP status, không ghi token. |
| Việt/Anh, sidebar, đăng xuất rồi đăng nhập lại | Nhãn UI đổi; nội dung đã lưu giữ nguyên; chat cũ tải lại đúng tài khoản. | Trình duyệt desktop và 375 px. |
| Một câu hỏi TPC-H thật qua model và Control Pipeline | Có SQL `SELECT` hợp lệ, dùng ngày tự nhiên và công thức doanh thu thuần khi câu hỏi yêu cầu; dữ liệu thật trả về đúng bảng/biểu đồ và audit gắn đúng lượt. | Trình duyệt + API + đối chiếu read-only với DuckDB; ghi provider/model và thời điểm, không ghi secret. |
| 401, API mất kết nối, kết quả rỗng hoặc lỗi backend | UI báo đúng trạng thái và cách phục hồi, không hiển thị thành công khi server trả lỗi. | Trình duyệt và log HTTP đã lược bỏ dữ liệu nhạy cảm. |

### 7D · Nghiệm thu ranh giới tài nguyên và đồng thời

| Ca | Kết quả cần thấy | Cách kiểm |
| --- | --- | --- |
| SELECT hợp lệ dưới ngưỡng; chạm ngưỡng cảnh báo; vượt giới hạn cứng | Lần lượt chạy thường, chờ đúng chủ lượt xác nhận, và bị chặn không có nút chạy tiếp. AST/RBAC/SELECT-only vẫn được kiểm trước thực thi. | Fixture chi phí xác định qua backend thật, UI trên build triển khai; thêm một SQL an toàn chạy DuckDB thật. |
| Tiếp tục, hủy, hết hạn 900 giây, gửi lại quyết định | Thực thi tối đa một lần; hủy/hết hạn kết thúc phần chưa chạy; refresh khôi phục trạng thái chính xác; U2 không duyệt thay U1. | API + browser; đồng hồ giả chỉ cho ranh giới hết hạn. |
| Lượt nhiều bước có một phần kết quả | Bước đã chạy còn bảng/biểu đồ/SQL đúng task; bước chưa chạy và lý do được nêu; có nhãn kết quả chưa đầy đủ. | Fixture nhiều task qua backend/UI, ghi rõ phần mô phỏng. |
| Gửi ở C1 rồi C2, cho C2 trả trước | Mỗi kết quả nằm đúng chat, toast/chấm dẫn về đúng lượt; mở/refresh không phát lại toast cũ. | Hai request điều khiển thứ tự trên build triển khai và trình duyệt. |
| Một SQL ở C1 timeout khi C2 đang chạy | C1 báo timeout; C2 hoàn tất hoặc báo lỗi riêng, không bị `interrupt()` nhầm, không lẫn checkpoint/pending/audit. | DuckDB thật với phép thử đồng thời có kiểm soát; kiểm dữ liệu theo `conversation_id`/`turn_id`. |

Không ép các ranh giới chi phí hoặc timeout bằng câu hỏi tự nhiên ngẫu nhiên; dùng fixture cố định ở agent/cost boundary để kiểm luồng tất định. Ít nhất một lượt TPC-H thật ở 7C phải không dùng fixture. Test connector phải chứng minh cách sửa nếu phát hiện lỗi, kể cả `EXPLAIN` chạy đồng thời với truy vấn timeout.

### 7E · Lưu trữ, sao lưu, khôi phục và bàn giao

1. Dừng backend hoặc dùng cơ chế snapshot nhất quán trước khi sao lưu các file SQLite/WAL và DuckDB; bao gồm Application DB, checkpoint, pending store, audit/trace cần giữ. Không copy file DB đang ghi một cách tùy tiện. Lưu bản sao ngoài volume demo với quyền truy cập phù hợp, không đưa vào Git.
2. Khởi động lại cùng volume: U1 đăng nhập và đọc lịch sử/kết quả; yêu cầu chờ còn hiệu lực hoặc được đánh dấu hết hạn theo thời gian server. Khôi phục bản sao vào **volume thử mới**, kiểm lại danh tính, hội thoại, kết quả và trạng thái approval; không thực thi lại SQL chỉ vì restore.
3. Ghi thủ tục tái triển khai/rollback cho cùng phiên bản schema, gồm thời điểm backup, cách dừng, cách restore và phép kiểm sau restore. Nếu có thay đổi schema trong Phase 7, sao lưu trước, kiểm đọc dữ liệu cũ và quay về build trước trên bản sao; không thử rollback trên volume đang được dùng chung.
4. Báo cáo nghiệm thu theo từng hàng của ADR-0004 và các ca trên: kết quả, loại bằng chứng (mock/ASGI/API thật/browser thật), lệnh, build/commit, URL chỉ ở mức origin công khai, giới hạn còn mở. Chỉ kết luận **sẵn sàng dùng chung** nếu quyền truy cập, lưu hội thoại, cảnh báo tài nguyên, lỗi quan trọng, đồng thời và phục hồi đều đạt trên bản triển khai.

## File dự kiến và cổng kiểm

Chỉ chỉnh file có lỗi đã tái hiện: `docker-compose.yml`, `src/frontend/Dockerfile`, `src/frontend/lib/api-client.ts`, `src/api/main.py`, `src/config.py`/`.env.example` nếu cần đồng bộ cấu hình, và `src/utils/db_connector.py` nếu ca đồng thời thất bại. Bổ sung test sát module đã sửa và một báo cáo tại `docs/chat-first/reports/PHASE_7_ACCEPTANCE_REPORT.md`. Không thêm endpoint nghiệp vụ, bảng mới hoặc dependency chỉ để chạy demo.

```powershell
git -c safe.directory=D:/Text2SQL-AI-Agent status --short
ruff check . --no-cache
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py
npm.cmd --prefix src/frontend run type-check -- --incremental false
npm.cmd --prefix src/frontend test -- --reporter=dot
docker compose -p querypilot-phase7 build
docker compose -p querypilot-phase7 up -d
docker compose -p querypilot-phase7 ps
git -c safe.directory=D:/Text2SQL-AI-Agent -c core.whitespace=cr-at-eol diff --check
graphify update .  # Sau khi sửa code
```

Các lệnh Compose chỉ chạy sau khi đặt URL build và secrets qua cấu hình riêng, kiểm Docker daemon và xác nhận project/volume đích. Không in `docker compose config` đầy đủ vì nó có thể lộ secrets. Nếu môi trường hiện tại không có Docker daemon, browser từ máy thứ hai hoặc model thật, ghi **chưa xác minh** đúng mục và tiếp tục các ca độc lập; chưa đóng Phase 7 bằng kết quả mock.
