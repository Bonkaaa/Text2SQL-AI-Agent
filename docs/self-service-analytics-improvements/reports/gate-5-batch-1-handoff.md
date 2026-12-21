# Gate 5 — Batch 1 implementation and Gemini handoff (C0–C2)

**Status:** C0–C2 implemented and independently reviewed Ready; this is a batch handoff, not a Gate 5 acceptance report.  
**Date:** 2026-12-11  
**Base commit:** `82573df39bda285f69027b8fe76e79da55f70290`  
**Candidate:** uncommitted working tree; scoped source/test manifest SHA-256 `55dd2c127131878c0f2d738ff901169b4348d91c7d5e61e4ce4cb44b1f403b05` (27 source/test files; report excluded from its own hash).

## 1. Kết quả đợt 1

### C0 — Contract và typed client

- Đã thêm DTO cho `SavedAnalysis`, snapshot version 1, create/update request và list response trong `src/models/saved_analysis_schemas.py`.
- Snapshot response dùng `SavedAnalysisTurnResponse`: các field lõi có thể vắng mặt để đọc legacy turn, field tương lai được giữ lại. Frontend dùng `Partial<QueryResponse>` tương ứng; không giả định `session_id`, `status` hoặc `question` luôn tồn tại.
- Đã thêm types và typed client methods: `createSavedAnalysis`, `fetchSavedAnalyses`, `fetchSavedAnalysis`, `updateSavedAnalysis`, `deleteSavedAnalysis`.
- Contract được kiểm bằng fixture answer/partial, restricted, legacy không provenance, trace-only, thiếu metadata và canonical decimal string; các test xác nhận giá trị decimal không bị chuyển sang float.

### C1 — SavedAnalysis persistence/API

- Thêm bảng `saved_analyses`, owner relationship, snapshot JSON, pin/title/timestamps và index. Bảng tạo theo schema-sync hiện có (`Base.metadata.create_all`); `upgrade_saved_analysis_schema` bổ sung unique index lặp an toàn cho một owner/source turn.
- Các endpoint đã có: `POST/GET /api/v1/analyses`, `GET/PATCH/DELETE /api/v1/analyses/{id}`.
- POST chỉ đọc assistant turn đã lưu trong DB, kiểm owner, trạng thái terminal và dữ liệu/fact dùng được. Rows do browser gửi không được nhận. Pending/error/turn không có dữ liệu bị từ chối.
- Cùng owner + conversation + turn tạo idempotent cùng một snapshot. PATCH chỉ sửa title/pin. Source conversation không phải foreign key nên xóa chat không xóa snapshot.
- List/detail luôn chiếu lại theo role hiện tại. Khi bị hạn chế, title và source title được ẩn cùng payload; API trả cờ `restricted` và snapshot đã redacted.

### C2 — Stored-result projection và history

- Dùng chung `project_stored_payload_for_user` cho conversation list/detail, SavedAnalysis list/detail, SQLRun GET/history và trace; giữ các điểm kiểm tra replay/approval hiện có.
- Projection hiện hành lấy role từ tài khoản trong DB. Legacy assistant turn không provenance, terminal narrative-only, trace-only không provenance và assistant message không metadata đều bị fail-closed; `analysis_context` đứng một mình không chứng minh nguồn của rows/trace. Mỗi result artifact phải gắn với SQL qua `task_id`/fact lineage; legacy `artifact_bundle` bị bảo vệ và redacted cho non-admin.
- KPI hydrate từ query task giữ `task_id`; KPI theo verified fact giữ cả `fact_id` và `task_id`. KPI không có task lineage hoặc verified fact bị fail-closed, kể cả khi package chỉ chứa một query.
- History chuẩn hóa `SUCCESS/PARTIAL/BLOCKED/ERROR/PENDING`, giữ `operation_status`, `response_type`, `verification`. Lọc, tìm kiếm, count và phân trang diễn ra sau projection để item bị hạn chế không còn xuất hiện trong tab SUCCESS hoặc bị tìm qua câu hỏi/SQL đã ẩn.
- Admin history có count PARTIAL và giữ response type/verification khi có trong turn.

## 2. Contract để Gemini làm đợt 2 (G1 → G2)

### API và payload

| Thao tác | Request | Hành vi |
| --- | --- | --- |
| Lưu lượt chat | `POST /api/v1/analyses` với `{ conversation_id, turn_id, title }` | Backend tự đọc turn đã lưu; retry cùng nguồn trả cùng `id` |
| Danh sách | `GET /api/v1/analyses?offset=&limit=&pinned=` | Chỉ trả snapshot của owner; list item báo `restricted` |
| Mở chi tiết | `GET /api/v1/analyses/{id}` | `snapshot` có thể null khi không hợp lệ; luôn kiểm quyền role hiện tại |
| Đổi title/pin | `PATCH /api/v1/analyses/{id}` với `{ title?, pinned? }` | Chỉ thay đổi metadata, không thay snapshot |
| Xóa | `DELETE /api/v1/analyses/{id}` | Xóa bản lưu của owner, không gọi warehouse |

`SavedAnalysis` có `id`, `title`, source IDs, `schema_version`, `snapshot`, `pinned`, `restricted`, `created_at`, `updated_at`. Snapshot version 1 có `source_conversation_id`, `source_turn_id`, `source_title`, `source_created_at`, `response`. Core turn fields của `response` có thể vắng mặt; render cần kiểm tra nullability.

History dùng status `SUCCESS`, `PARTIAL`, `BLOCKED`, `ERROR`, `PENDING`; item có `operation_status`, `response_type`, `verification`. `PARTIAL` và `insufficient_data` vẫn là trạng thái riêng, không gộp vào ERROR.

### Ranh giới đợt 2

- Gemini có thể làm component scope/verification và UI list/detail/overview CRUD bằng API client/types đã có.
- Không lưu rows hoặc snapshot vào `localStorage`, không gửi rows/facts từ browser lên API, và không gọi API giả trong production.
- Action follow-up/evidence/rerun/export/briefing còn chờ C3/C4 thì phải ẩn hoặc disable đúng trạng thái; chưa có callback backend để báo thành công.
- Sửa presentation, component, page, sidebar, locale và UI test theo phân công G1/G2. Backend, `useWorkspace`, API client/types, auth/projection và contract vẫn do Codex sở hữu. File dùng chung chỉ một người sửa tại một thời điểm.

## 3. Verification đã chạy

| Kiểm tra | Kết quả |
| --- | --- |
| `python scripts/run_chat_first_backend.py --group gate5` qua virtualenv | **17 passed** |
| `test_synthesize_multi_artifact_dashboard` | **1 passed; KPI giữ task_id của task nguồn** |
| Gate 2 replay/RBAC projection regression node | **1 passed** |
| Gate 1 approval replay downgrade regression node | **1 passed** |
| Ruff check trên file đợt 1 | **All checks passed** |
| Ruff format check trên file đợt 1 | **Gate 5 Python files formatted; historical Gate 2 fixture file đã có định dạng cũ khác chuẩn nhưng Ruff check vẫn pass** |
| `npm --prefix src/frontend run type-check` | **Pass** |
| Vitest history hook/page | **2 files, 5 tests passed** |
| `graphify update .` | **Pass sau khi thêm kiểm tra provenance artifact** |

Full suite, frontend build, live provider/warehouse smoke và nghiệm thu G5 chưa chạy; các việc đó vẫn nằm ở C5 hoặc đợt tích hợp tương ứng.

## 4. Việc chưa thuộc đợt này

- C3: gắn workspace/evidence/follow-up/rerun thật, fact/artifact binding và canonical numeric interactions.
- C4: server-backed HTML/CSV export, briefing và print.
- Gemini G1/G2: component và các trang/CRUD UI.
- C5: tích hợp, regression toàn luồng, candidate review và report nghiệm thu Gate 5.

**Review độc lập:** subagent review manifest `55dd2c127131878c0f2d738ff901169b4348d91c7d5e61e4ce4cb44b1f403b05` và kết luận **Ready**, không có Critical/Important. Các phát hiện về artifact không gắn SQL và KPI đa truy vấn thiếu `task_id` đã được sửa. Minor follow-up: thêm regression riêng cho KPI có `fact_id`, không có `task_id` trên artifact, nhưng fact đã verified và gắn với query; hiện code path hỗ trợ trường hợp này, chưa có test trực tiếp. Review vòng đầu cũng ghi nhận `useQueryHistory` có thể giữ rows cũ cho tới passive effect khi `sessionKey` đổi; lần follow-up tập trung lineage không recheck vấn đề UI này, nên để lại cho đợt xử lý sau.
