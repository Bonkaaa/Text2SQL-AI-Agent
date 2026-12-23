# Hợp đồng Dữ liệu Liên Tác nhân và Luồng Chuyển tiếp (Data Flow & Contracts)

> **Trạng thái**: Chuẩn hiện hành (khớp `src/models/state.py`, `src/models/analysis.py`, `src/models/artifacts.py`, `src/agents/`)

---

## 1. Hợp đồng dữ liệu định kiểu mạnh (Typed Contracts)

Thay vì truyền văn bản tự do dễ gây mất mát ngữ nghĩa hoặc vỡ giao diện, mọi giao tiếp giữa các tầng trong hệ thống đều tuân thủ các lược đồ **Pydantic v2** và **`TypedDict`** nghiêm ngặt:

| Tên hợp đồng (Model / State) | Tệp định nghĩa | Bên phát sinh $\rightarrow$ Bên tiêu thụ | Vai trò kỹ thuật cốt lõi |
| :--- | :--- | :--- | :--- |
| `UserContext` | `src/models/rbac.py` | FastAPI Auth $\rightarrow$ Agent & Control Pipeline | Mang định danh `user_id`, vai trò (`Analyst` / `Admin`), tập bảng được phép và ngân sách byte tối đa `max_cost_bytes`. |
| `QueryBudget` | `src/agents/analytics/query_budget.py` | FastAPI Route $\rightarrow$ Analytics & Control Pipeline | Trần tài nguyên bất biến cho mỗi lượt hỏi (`3 tasks`, `5 SQL dispatches`, `3 retries/task`, `16 EXPLAIN probes`, `120s active clock`). |
| `InputPreflightEvaluation` | `src/agents/preflight_gatekeeper.py` | Preflight Gatekeeper $\rightarrow$ Query Route | Kết quả thẩm định an toàn đầu vào, cờ `needs_clarification`, câu hỏi làm rõ kèm gợi ý chọn nhanh và bản nháp `intent_draft`. |
| `AnalysisContext` & `AnalysisRequirement` | `src/models/analysis.py` | Turn Resolution $\rightarrow$ Supervisor & Analytics Subgraph | Đóng băng phạm vi phân tích đã phân giải qua nhiều lượt (kỳ gốc, kỳ so sánh, bộ lọc kế thừa, chỉ số bắt buộc trả lời) và dấu vân tay nguồn dữ liệu `SourceIdentity`. |
| `SchemaContextResult` | `src/models/state.py` | Schema Retriever $\rightarrow$ SQL Generator | Tập bảng liên thông (đã bù bảng cầu nối qua BFS), điều kiện `JOIN`, công thức chỉ số chuẩn và bộ lọc giá trị danh mục khớp qua `rapidfuzz`. |
| `AnalysisPlan` & `AnalysisTask` | `src/models/analysis.py` | Router / Planner $\rightarrow$ Task Executor | Danh sách nhiệm vụ phân tích có thứ tự (1 nhiệm vụ cho `DIRECT`, tối đa 3 cho `MULTI_STEP`). |
| `ControlState` | `src/models/state.py` | Task Executor / SQL Workbench $\rightarrow$ Control Pipeline (8 nút) | Trạng thái kiểm duyệt câu lệnh SQL: `canonical_sql`, bảng/cột tham chiếu, ước lượng chi phí, điểm rủi ro HITL, kết quả thực thi chuẩn hóa `typed-v1` hoặc chẩn đoán lỗi có cấu trúc. |
| `TaskEvidence` & `VerifiedFact` | `src/models/analysis.py` | Evidence & Gate 4 Verification $\rightarrow$ Completion & Synthesizer | Bằng chứng dữ liệu thực tế kèm danh sách khẳng định số học đã qua kiểm chứng hậu thực thi và dòng dõi bao phủ `ArtifactCoverageLineage`. |
| `ResponsePackage` | `src/models/artifacts.py` | Response Synthesizer $\rightarrow$ FastAPI & Next.js Frontend | Gói đầu ra chuẩn hóa chứa lời tóm tắt điều hành và danh sách thành phần hiển thị định kiểu (`KpiArtifact`, `ChartArtifact`, `TableArtifact`, `CalloutArtifact`). |

---

## 2. Luồng chuyển tiếp dữ liệu theo 6 pha xử lý

1. **Pha 1 — Tiếp nhận & Tiền kiểm biên**:
   - Yêu cầu `QueryRequest` đi kèm JWT được xác thực thành `UserContext`, khởi tạo `QueryBudget` và kênh phát sự kiện SSE `turn_trace`.
   - Chuỗi `regex_guard` $\rightarrow$ `preflight_gatekeeper` kiểm tra an ninh và độ rõ ràng. Nếu thiếu thông tin lọc trọng yếu, hệ thống trả ngay phản hồi `CLARIFICATION_REQUIRED` mà không kích hoạt đồ thị phân tích.
2. **Pha 2 — Phân giải ngữ cảnh & Điều phối**:
   - `turn_resolution` hợp nhất câu hỏi hiện tại với lịch sử phiên thành `AnalysisContext` cố định.
   - `Master Supervisor` nạp checkpoint từ `SqliteSaver` theo `thread_id` và định tuyến sang `consultation-agent` (nếu hỏi siêu dữ liệu/lược đồ) hoặc `analytics-subagent` (nếu phân tích số liệu).
3. **Pha 3 — Lập kế hoạch & Sinh truy vấn theo nhiệm vụ**:
   - Trong `analytics-subagent`, nút `router` phân nhánh `DIRECT` hoặc `MULTI_STEP` (`planner`).
   - Với từng `AnalysisTask`, nút `executor` gọi `retrieve_schema_context` $\rightarrow$ `agenerate_sql` $\rightarrow$ `verify_sql_pre_execution`.
4. **Pha 4 — Kiểm soát tất định, Phê duyệt HITL & Tự sửa lỗi**:
   - Câu lệnh đi qua `ast_check` $\rightarrow$ `rbac_check` $\rightarrow$ `cost_guard` $\rightarrow$ `hitl_gate`.
   - Nếu điểm rủi ro $\ge 45$, hồ sơ lưu vào `pending_approvals` và tạm dừng luồng. Khi người dùng gọi `/approve`, hệ thống đối chiếu bất biến `canonical_sql` + `SourceIdentity` + quyền RBAC trước khi vào nút `execute`.
   - Nếu phát sinh lỗi cú pháp/runtime có thể khắc phục và số lần thử $k < 3$, nhánh `err_node` $\rightarrow$ `diagnostic` sinh hướng dẫn sửa lỗi trả ngược về `executor`. Mọi lượt chạy đều kết thúc qua nút `audit`.
5. **Pha 5 — Kiểm chứng hậu thực thi & Đánh giá hoàn thành**:
   - Nút `verification` đối soát kết quả thô để sinh `VerifiedFact` và chứng minh tính cộng gộp phân vùng.
   - Nút `completion` kiểm tra độ phủ các `AnalysisRequirement`; nếu thiếu và còn ngân sách `QueryBudget`, kích hoạt lập kế hoạch bù một vòng có kiểm soát.
6. **Pha 6 — Tổng hợp 2 nhịp & Lưu trữ bền vững**:
   - `ResponseSynthesizer` thực hiện quyết định trình bày (`SynthesisDecision`), đối soát lời văn với `VerifiedFact` và bơm dữ liệu gốc tất định vào `ResponsePackage`, lưu vào `messages.metadata_json` và trả về giao diện.
