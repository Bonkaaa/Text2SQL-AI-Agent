# Phase 0 · Môi trường kiểm thử và đường cơ sở

Kế hoạch áp dụng cho QueryPilot trên nhánh `feature/audit-frontend-backend`, tách từ `feature/tpc-h` tại `865421f`. Các thay đổi đã có được chia thành năm commit theo phần Analytics, bộ kiểm thử agent, sơ đồ kiến trúc, Graphify và lộ trình chat. Cấu hình VS Code riêng của máy và các tệp làm việc cục bộ được giữ trong cây làm việc. [Kế hoạch tổng](../../CHAT_FIRST_IMPLEMENTATION_PLAN.md#phase-0--môi-trường-kiểm-thử-và-đường-cơ-sở) · [ADR-0004](../../decisions/0004-chat-first-self-service-mvp.md)

## Thiết lập

1. Dùng runner backend chung để khởi chạy nhóm API và HITL trong hai tiến trình, mỗi nhóm có thư mục tạm riêng. Thiết lập cấu hình trước khi import ứng dụng. Application DB, checkpoint, pending store, DuckDB, audit và trace dùng dữ liệu thử.
2. Chặn nạp `.env`, loại cấu hình provider kế thừa và tắt tracing ra ngoài. Xác nhận extension TPC-H đã cài cho phiên bản DuckDB đang dùng trước khi seed. Dùng một instance FastAPI và SQLite cho môi trường local.
3. Chạy ASGI với route, xác thực và SQLite thật. Stub Supervisor khi cần dữ liệu chat xác định. Dùng Vitest với hook thật và phản hồi HTTP mô phỏng. Smoke mô hình thật dùng cấu hình demo riêng.
4. Xác minh đường dẫn hiệu lực, đối chiếu các tệp mồi truyền từ tiến trình cha và so sánh trạng thái `data/`, `outputs/` trước và sau.

## Ca nền cần xác nhận

| Ca | Bằng chứng |
| --- | --- |
| AUTH-01 | Đăng ký tự xin Admin, JWT nhận quyền Admin và truy cập audit. |
| AUTH-03 | JWT của B bị từ chối đọc hội thoại A, trong khi header tự khai ID của A đọc được. |
| CHAT-01 | Analyst gửi câu đầu trên chat vừa tạo hoặc hỏi tiếp chat vừa mở lại bị `403` khi thiếu token phiên. Supervisor chưa được gọi cho request bị chặn. |
| CHAT-03 | Kết quả A cập nhật màn hình sau khi người dùng đã mở B. |
| HITL pending | Task tạo bản ghi chờ, Gateway thực thi một lần dù duyệt lặp, task nạp và consume kết quả đúng định danh. |
| HITL checkpoint | Gateway resume đúng thread khi có checkpoint. Ghi riêng kết quả API và số lần thực thi khi thiếu checkpoint. |

Mỗi ca tái hiện kiểm đúng dấu hiệu lỗi đã quan sát. Phase sở hữu lỗi chuyển ca tương ứng sang hành vi theo ADR khi sửa.

## Cổng nghiệm thu

Chạy Ruff, hai nhóm backend, type-check và Vitest. Chạy lại backend từ thư mục tạm mới và so sánh kết quả từng ca. Ghi hành vi, số liệu và giới hạn kiểm thử trong [biên bản baseline](../reports/PHASE_0_BASELINE.md). Cập nhật Graphify sau thay đổi code và tách commit Phase 0 khỏi năm commit nền.
