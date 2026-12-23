# Tài liệu Kỹ thuật Dự án — Text-to-SQL Self-Service Analytics AI Agent

**Triển khai lên Internet** · [Release 1 · Oracle Always Free, Vercel Hobby và SQLite](plans/DEPLOYMENT_IMPLEMENTATION_PLAN.md#release-1) · [Release 2 · PostgreSQL nếu có dịch vụ miễn phí bền vững](plans/DEPLOYMENT_IMPLEMENTATION_PLAN.md#release-2) · [Phương án Railway từng được cân nhắc](plans/DEPLOYMENT_PLAN.md)

Thư mục `docs/` được tổ chức tách bạch giữa **tài liệu chuẩn hiện hành** (*Single Source of Truth*), **quyết định kiến trúc (ADR)**, **kế hoạch Gate đang triển khai**, **tài nguyên đánh giá thực nghiệm** và **kho lưu trữ lịch sử**.

> **Quy tắc cho Kỹ sư & AI Coding Assistant**: Luôn đọc các tệp trong **`docs/current/`** đầu tiên khi tìm hiểu hệ thống hoặc viết báo cáo khóa luận. Không trích dẫn thông số từ `docs/archive/` như trạng thái hiện hành của mã nguồn.

---

## 1. Cấu trúc thư mục `docs/`

| Thư mục | Trạng thái | Mục đích & Khi nào cần đọc |
| :--- | :---: | :--- |
| **[`current/`](current/)** | **Chuẩn hiện hành** | **Đọc đầu tiên**. Bộ 7 tài liệu phản ánh chính xác 100% mã nguồn hệ thống hiện tại (Kiến trúc 3 tầng, AI Agent v4, Schema TPC-H & App DB, PRD, Hợp đồng dữ liệu, Giao diện, Vận hành). |
| **[`decisions/`](decisions/)** | **Chuẩn hiện hành** | 7 bản **Architecture Decision Records (ADR 0001–0007)** ghi lại lý do lựa chọn và đánh đổi kỹ thuật qua các mốc thiết kế. |
| **[`plans/`](plans/) & [`self-service-analytics-improvements/`](self-service-analytics-improvements/)** | **Đang thực hiện (WIP)** | Kế hoạch tổng thể và hồ sơ triển khai/kiểm duyệt theo chuỗi **Gate 0 – Gate 6** (hiện đang thực hiện tiếp Gate 4–5). Giữ nguyên đường dẫn gốc để không ảnh hưởng luồng công việc đang chạy. |
| **[`evaluations/`](evaluations/)** | **Thực nghiệm & Kiểm thử** | Bộ câu hỏi chuẩn (`BUSINESS_ANALYTICS_GOLDEN_DATASET.md`), kế hoạch kiểm thử thành phần, câu hỏi demo và báo cáo chạy thực nghiệm (`live-reports/`). Phục vụ trực tiếp cho Chương 5 khóa luận. |
| **[`archive/`](archive/)** | **Lưu trữ lịch sử** | Bảo lưu đề tài cũ (`DETAI_OLD.md`), tài liệu tham chiếu vẽ sơ đồ (`chapter-03.md`), kiến trúc v2/v3 cũ (`legacy-architecture/`), lịch sử chuyển đổi TPC-H (`migrations/`), các đợt milestone đã đóng (`completed-milestones/`) và bản nháp sơ đồ (`diagrams-draft/`). |

---

## 2. Danh mục 7 tài liệu chuẩn trong `docs/current/`

1. **[`SYSTEM_ARCHITECTURE.md`](current/SYSTEM_ARCHITECTURE.md)** — Kiến trúc tổng quan 3 tầng (Frontend Next.js 14, Backend FastAPI, Lõi AI Agent), mô hình lưu trữ dữ liệu kép (OLAP vs. OLTP + Checkpoints), truyền phát tiến trình SSE và cơ chế chia sẻ `Control Pipeline` với SQL Workbench.
2. **[`AGENT_ARCHITECTURE.md`](current/AGENT_ARCHITECTURE.md)** — Kiến trúc chi tiết hệ thống AI Agent v4: Tiền kiểm 2 tầng (`regex_guard` + `preflight_gatekeeper`), phân giải ngữ cảnh đa lượt, `Master Supervisor` (Pure Orchestrator), `QueryBudget`, nhánh `consultation-agent`, đồ thị `Analytics Subgraph` (7 nút), `Control & Diagnostic Pipeline` (8 nút, Fail-Closed RBAC, Composite Risk HITL) và Gate 4 Verification & `ResponseSynthesizer`.
3. **[`DATABASE_SCHEMA.md`](current/DATABASE_SCHEMA.md)** — Thiết kế kho dữ liệu phân tích **TPC-H 8 bảng** trên DuckDB (kèm Semantic Catalog v1.0.0, 11 chỉ số chuẩn, 6 cột PII) và **CSDL nghiệp vụ & quản trị 8 bảng** trên SQLAlchemy 2.0 (`users`, `conversations`, `messages`, `saved_queries`, `audit_logs`, `account_activity`, `pending_approvals`, `sql_runs`).
4. **[`PRD.md`](current/PRD.md)** — Đặc tả yêu cầu sản phẩm cập nhật: bài toán, vai trò người dùng (`Analyst` vs. `Admin`), 4 phân hệ chức năng (`UC-01..04`) và 12 yêu cầu phi chức năng (`NFR-01..12`).
5. **[`DATA_FLOW_AND_CONTRACTS.md`](current/DATA_FLOW_AND_CONTRACTS.md)** — Hợp đồng dữ liệu định kiểu mạnh giữa các tác nhân (Pydantic v2 & `TypedDict`) và luồng xử lý đầu-cuối (Chat Analytics, Clarification, HITL Resume, Manual SQL Run).
6. **[`FRONTEND_SPEC.md`](current/FRONTEND_SPEC.md)** — Thiết kế giao diện người dùng Next.js 14 App Router gồm 8 màn hình, kết xuất biểu đồ Recharts từ `ResponsePackage`, luồng SSE `turn_trace`, hộp thoại phê duyệt HITL, chế độ Sáng/Tối và song ngữ Việt–Anh.
7. **[`SETUP_AND_OPERATIONS.md`](current/SETUP_AND_OPERATIONS.md)** — Hướng dẫn thiết lập môi trường phát triển, biến cấu hình `.env` (`src/config.py`), lệnh chạy dịch vụ, kiểm tra chất lượng mã nguồn (`ruff`, `pytest`) và chạy benchmark.
