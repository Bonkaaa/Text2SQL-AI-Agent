# Danh Sách Các Quyết Định Kiến Trúc (Architectural Decision Records - ADR)

Thư mục này lưu trữ toàn bộ các biên bản quyết định kiến trúc kỹ thuật quan trọng của dự án **AI Agent Text-to-SQL Self-Service Analytics**, được lập theo chuẩn ADR để theo dõi lịch sử tiến hóa của hệ thống.

---

## Chỉ mục các bản ghi ADR

| Mã bản ghi | Tiêu đề quyết định | Trạng thái | Ngày quyết định | Tài liệu liên quan |
| :--- | :--- | :---: | :---: | :--- |
| [ADR-0001](file:///d:/Text2SQL-AI-Agent/docs/decisions/0001-hybrid-agent-architecture.md) | Lựa chọn Mô hình Hybrid (DeepAgents + LangGraph) và Chuẩn hóa trên TPC-H Benchmark | `Accepted` | 2026-09-08 | [agent-architecture-v2.md](file:///d:/Text2SQL-AI-Agent/docs/agent-architecture-v2.md) |
| [ADR-0002](file:///d:/Text2SQL-AI-Agent/docs/decisions/0002-error-diagnostic-agent-and-modular-control-pipeline.md) | Bổ sung Node Agentic "Error Diagnostic Agent" và Mô-đun Hóa Package Control Pipeline (Kiến trúc v3.0) | `Accepted` | 2026-09-11 | [agent-architecture-v3.md](file:///d:/Text2SQL-AI-Agent/docs/agent-architecture-v3.md) |
| [ADR-0003](file:///d:/Text2SQL-AI-Agent/docs/decisions/0003-agentic-analytics-architecture-v4.md) | Chuyển Đổi Từ Single-Query Text2SQL Sang Agentic Self-Service Analytics Engine (Kiến trúc v4.0) | `Accepted` | 2026-09-24 | [agent-architecture-v4.md](file:///d:/Text2SQL-AI-Agent/docs/agent-architecture-v4.md) |
| [ADR-0004](0004-chat-first-self-service-mvp.md) | QueryPilot ưu tiên chat và cho người gửi tự xác nhận truy vấn nặng | `Accepted` | 2026-11-10 | [Kế hoạch triển khai](../chat-first/CHAT_FIRST_IMPLEMENTATION_PLAN.md) |
| [ADR-0005](0005-analysis-trace-task-and-attempt-hierarchy.md) | Trace phân biệt nhiệm vụ phân tích với lần thử SQL | `Accepted, Implemented` | 2026-11-18 | [TraceView](../../src/frontend/components/workspace/views/TraceView.tsx) · [AnalysisTask](../../src/models/artifacts.py) |
| [ADR-0006](0006-duckdb-warehouse-status-and-reconnect.md) | Trạng thái kết nối DuckDB và luồng thử kết nối lại | `Accepted, Implemented` | 2026-11-18 | [DatabaseSwitcher](../../src/frontend/components/layout/DatabaseSwitcher.tsx) · [Health checks](../../src/api/main.py) |
| [ADR-0007](0007-user-theme-preference.md) | Tùy chọn giao diện sáng, tối và theo hệ thống | `Accepted, Implemented` | 2026-11-18 | [Settings](../../src/frontend/app/%28app%29/settings/page.tsx) · [Theme tokens](../../src/frontend/app/globals.css) |

---

## Quy trình cập nhật ADR

`Proposed` chỉ ghi nhận ý tưởng để xem xét, chưa phải quyết định đã duyệt hoặc cam kết triển khai. Chỉ chuyển trạng thái sau khi sản phẩm thống nhất phạm vi và hành vi.

1. Khi có sự thay đổi quan trọng về mặt kiến trúc, cấu trúc module, chiến lược an ninh bảo mật hoặc mô hình tích hợp, bắt buộc phải tạo một bản ghi ADR mới.
2. Mã bản ghi được đánh số tăng dần theo định dạng `000X-<ten-ngan-gon>.md`.
3. Cập nhật chỉ mục trong file `README.md` này sau khi tạo bản ghi mới.
