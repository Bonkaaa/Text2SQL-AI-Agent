# Gate 2 — Implementation & Verification Report (G2-T0..G2-T7)

**Status:** `APPROVED_BY_CODEX — G2 TECHNICAL RE-REVIEW, 2026-12-16`
**Latest external sign-off:** [Codex final review](gate-2-codex-final-review.md), candidate runtime `9ab0996b…` / Python `6c640e70…`; R01–R10 resolved trong scope. Nội dung triển khai/commands/runs ngày 06/12 bên dưới là lịch sử, không phải tests vừa chạy lại. Chưa G6 quality acceptance.
**Date:** 2026-12-06
**Branch / Base HEAD:** `codex/chat-first-baseline` @ `82573df39bda285f69027b8fe76e79da55f70290`
**Plan:** [Gate 2 implementation plan](../plan/gate-2-implementation-plan.md)
**Master plan:** [Self-service analytics generalization](../../plans/self-service-analytics-generalization.md)
**Prior Gate Approvals:** [Gate 0 Report](gate-0-report.md) (`CLOSED_ACCEPTED_WITH_KNOWN_ISSUES`), [Gate 1 Report](gate-1-report.md) & [Gate 1 Codex Approval](gate-1-codex-approval.md) (`APPROVED_BY_CODEX`)

---

## 1. Tóm tắt hoàn thành & Ranh giới Gate 2

- Gate 2 (`T0`–`T7`) hoàn tất triển khai cơ chế **context đa lượt bền vững, clarification có pending draft riêng, đồng hồ nghiệp vụ cố định theo turn, và binding trước dispatch** theo đúng [gate-2-implementation-plan.md](../plan/gate-2-implementation-plan.md) và 10 invariant bắt buộc, đồng thời đã khắc phục dứt điểm **10/10 findings** (`G2-R01`–`G2-R10`, gồm cả 2 blocker Vòng 2 của External Codex Review đối với `G2-R10` và phần còn lại của `G2-R04`).
- **Ranh giới bảo toàn:**
  - Không triển khai budget reservation (`G3`), VerifiedFact/completeness loop (`G4`), hay SavedAnalysis/history scope bar toàn app (`G5`).
  - Không sửa hoặc chạy live trên `evals/datasets/self_service_holdout_vi.json` (`SHA-256: c36be2d569b6b0062ee3283054f36e7018c7d3c68c0ad06551a77e18298bbeb7`, không đọc/mở).
  - Giữ nguyên hoàn toàn `data/tpch.duckdb` (`SHA-256: c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`), `outputs/self-service-analytics/gate-0/` và `outputs/self-service-analytics/gate-1/` (clean/unmodified).
  - Toàn bộ logic sản xuất (`src/`) tổng quát theo contract/metadata; không hardcode DEV ID, câu hỏi, giá trị thực thể mẫu, hay ánh xạ ngày hiện tại về năm demo 1995.

---

## 2. Mapping Hạng mục `T0`–`T7` & 10 Invariants

| Hạng mục | Thành phần chính | Tóm tắt thay đổi | Kiểm chứng chính |
| --- | --- | --- | --- |
| **T0** | `src/config.py`, `.env.example`, `evals/self_service_runner.py`, `scripts/run_chat_first_backend.py` | Xác nhận nền G1 (`G1-R01`..`G1-R07` đóng); bổ sung `analytics_reference_date`, `analytics_timezone` (validate fail-fast qua `ZoneInfo`), `resolve_business_reference_clock()`, đăng ký nhóm test `gate2` vào harness cô lập | `tests/api/test_analysis_context.py`, `--group gate2` (`48 passed`) |
| **T1** | `src/models/api_schemas.py`, `src/api/analysis_context.py`, `src/api/conversation_turns.py` | Thêm `reference_turn_id: UUID \| None` vào `AskQueryRequest`; đọc persisted `Message.metadata_json` cùng conversation & owner; từ chối cross-owner/cross-chat/invalid explicit reference (422) và chặn fallback; gắn `_legacy_unverified` cho turn cũ thiếu `analysis_context` | `test_g2_chain_heads_supersession_explicit_ancestor_and_invalid_reference_fails_closed` |
| **T2** | `src/agents/preflight_gatekeeper.py`, `src/agents/prompts/preflight_prompt.py`, `src/models/artifacts.py`, `src/models/analysis.py` | Tier 1 chạy nguyên văn câu hỏi gốc; gắn `eligible_heads_summary`, `pending_clarification_summary`, `explicit_reference_summary` dưới `<untrusted_conversation_context_json>` trong cùng 1 structured Tier 2 call; fail-closed (`ERROR`, 0 SQL) khi provider/schema lỗi; bổ sung `_sanitize_llm_intent_draft` chuẩn hóa delta/aliases/empty lists; xóa bỏ bypass `skip_clarification` khỏi `run_supervisor` / `arun_supervisor` | `tests/agents/test_preflight_gatekeeper.py`, `test_g2_provider_error_and_missing_draft_fail_closed`, `test_g2_direct_cli_no_skip_clarification_and_tier1_raw_safety` |
| **T3** | `src/api/analysis_context.py`, `src/api/routes/query.py`, `src/agents/analytics/intent.py`, `src/agents/supervisor.py` | Giải quyết scope theo thứ tự: non-SQL -> explicit ref -> pending clarification merge -> standalone self-contained -> eligible chain heads (chỉ chọn duy nhất tương thích); chuẩn hóa `lineitem`->`line_count` kèm RBAC bảng; lưu riêng `requested_reference_turn_id` và `resolved_reference_turn_id`; bind context/hash qua transaction ngắn CAS trước dispatch (không giữ DB lock qua LLM); trả 409 khi cùng turn đổi reference hoặc question | `test_g2_replay_409_conflict_cas_failure_and_concurrent_sessions`, `tests/agents/test_analysis_intent.py` |
| **T4** | `src/agents/supervisor.py`, `src/agents/analytics/{graph,nodes,task_executor,semantic_validator}.py`, `src/utils/session_context.py`, `scripts/test_agent.py` | Truyền `original_question`, `analysis_context`, `requirements`, `business_reference_date`, `analytics_timezone` qua sync/async, CLI, DIRECT/MULTI_STEP, planner/executor/synthesizer; `TurnScopeBinding` immutable + `bind_turn_scope`/`reset_turn_scope` trong `finally`; `_build_supervisor_message_content` gắn canonical scope cho lượt kế thừa/clarification merge; `semantic_validator.py` nhận `authorized_years` đủ khoảng `start..end_exclusive` | `test_build_supervisor_message_content_includes_canonical_scope_for_analytics`, `--group all` (`602 passed`), live chains `DEV-07..12` |
| **T5** | `src/utils/response_assembler.py`, `src/utils/response_projection.py`, `src/api/resource_approval.py`, `src/api/routes/conversations.py` | Lưu canonical context + provenance + `_pending_clarification` vào `Message.metadata_json`; công khai `Giả định:` trên cả `final_answer`, `response_package.direct_answer` và `PARTIAL` continuation; `continue_approval` bind `TurnScopeBinding` & `current_session_id` và revalidate owner/role/AST/hash/source trước dispatch; read projection kiểm RBAC & `_is_explicit_non_sql_turn` trên `/ask`, `/approve`, `/conversations/{id}` và replay | `test_g2_hitl_invalidation_discard_checkpoint_and_downgraded_projection`, `test_g2_continue_approval_binds_turn_scope_and_authorizes_year_span`, `test_assemble_query_response_prepends_assumption_to_direct_answer` |
| **T6** | `src/frontend/types/api.ts`, `src/frontend/lib/api-client.ts`, `src/frontend/hooks/useWorkspace.ts`, `src/frontend/app/(app)/workspace/page.tsx`, `src/frontend/locales/{en,vi}.ts` | Thêm optional `reference_turn_id` & G2 metadata types; composer mặc định `null` (không auto-gắn latest message); retry giữ nguyên exact `reference_turn_id` (UUID hoặc `null`); không dùng `Message.id` legacy thay `turn_id`; hiển thị thông báo clarification/restricted và giữ cô lập khi chuyển session/account | `src/frontend/hooks/__tests__/useWorkspace-multiturn.test.ts` (`27 passed`), targeted G1/G2 (`53 passed`), `type-check` & `build` pass |
| **T7** | `evals/datasets/self_service_development_vi.json`, `tests/evals/test_self_service_dataset.py`, `outputs/self-service-analytics/gate-2/` | Giữ nguyên `DEV-01`..`DEV-06`, append `DEV-07`..`DEV-10` (`dev-g2-scope-override-clear`) và `DEV-11`..`DEV-12` (`dev-g2-clarification-resume`) với oracle verified trên DuckDB; chạy T3 smoke, preflight, full live & 3x repeat `DEV-04` | Live runs `20261206T104018Z-f8defcd7`, `20261206T104025Z-e18d3d3f`, `20261206T104622Z-41f7b50a`, `20261206T104731Z-39b7c621`, `20261206T104834Z-fc75f995` |

---

## 3. Chi tiết kỹ thuật: Request Binding, Merge Matrix, Đồng hồ và Projection

### 3.1. Phân tách 4 tầng bằng chứng (Storage vs Graph vs Business Scope vs SQL Semantics)

1. **Storage Checkpointing (`data/checkpoints.sqlite` / `AsyncSqliteSaver`):**
   - Mỗi lượt thực thi dùng thread cô lập `{session_id}:{turn_id}`.
   - Lỗi bind/interrupt/discard checkpoint ở một turn không làm hỏng context bền vững trước đó (context chỉ đọc từ `Message.metadata_json` của turn terminal hợp lệ).
2. **Graph Restoration (`src/api/resource_approval.py`):**
   - Approval snapshot giữ `original_question`, `analysis_context`, `requirements`, `context_hash`, `sql`, `source_identity`, `business_reference_date`, `analytics_timezone`, và numeric metadata.
   - Trước resume và trước dispatch, `continue_approval` revalidate owner, current RBAC role trên cả SQL và `analysis_context`, AST, `context_hash`, `validate_approval_resume_source`, và bind `TurnScopeBinding` / `current_session_id` trong `try ... finally` trước `build_analytics_graph().ainvoke(...)`.
   - Execute-once giữ nguyên; `CANCELLED`/`EXPIRED`/`INVALIDATED` không trở thành head kế thừa hợp lệ.
3. **Business Scope Restoration (`src/api/analysis_context.py`, `src/agents/analytics/intent.py`):**
   - `requested_reference_turn_id` (do client gửi, chuẩn hóa omitted/`null` -> `None`) và `resolved_reference_turn_id` (backend chọn) được lưu tách biệt. Fingerprint idempotency chỉ tính từ `question` + `requested_reference_turn_id`; đổi reference cùng `turn_id` trả **409** trước model/SQL; retry giữ nguyên binding cũ.
   - Eligible chain heads loại bỏ các turn bị supersede bởi follow-up thành công trong chuỗi; một chain hỏng/cancelled không supersede head hợp lệ; câu tự đủ scope giải quyết độc lập dù lịch sử stale hay đa nhánh.
   - `_pending_clarification` giữ pending draft, `missing_fields`, và `base_reference_turn_id`; hỗ trợ tiếp tục cả follow-up ngắn (`scope_action="inherit"` reset về `"auto"` khi `base_ctx is None`) và multi-head disambiguation chọn 1 head qua `source_turn_ids`.
4. **SQL & DuckDB Semantics (chứng minh qua SQL + dữ liệu thực trên DuckDB):**
   - Trên cả suite mock DuckDB (`tests/api/test_analysis_context.py`) và các live run cuối (`20261206T104025Z-e18d3d3f` + 3 repeat `DEV-04`), scope kế thừa/đổi/xóa phản ánh trực tiếp vào SQL `WHERE`, `GROUP BY`, `ORDER BY`, `HAVING COUNT(*) >= 100`, `LIMIT`, và số liệu DuckDB:
     - `DEV-03 -> DEV-04`: `260320364.72` -> `50873949.85` (`c.c_mktsegment = 'MACHINERY'`, `o.o_orderdate` tháng 1/1995, 3/3 repeat khớp tuyệt đối).
     - `DEV-07 -> DEV-08 -> DEV-09 -> DEV-10`: `1762` -> `389` (`BUILDING` T2/1995) -> `372` (`BUILDING` T3/1995) -> `1923` (bỏ filter T3/1995).
     - `DEV-11 -> DEV-12`: `DEV-11` dừng `CLARIFICATION_REQUIRED` (0 SQL) -> `DEV-12` merge `"Trong quý 1 năm 1995."` và trả `BUILDING: 1158`, `AUTOMOBILE: 1134`, `HOUSEHOLD: 1132`, ...

### 3.2. Bảng merge (§2.2), Đồng hồ nghiệp vụ & Nguồn/Phiên bản

- **Bảng merge §2.2 đã kiểm đủ qua `test_g2_merge_matrix_dimensions_metrics_snapshot_baseline_sort_reset_set_clear` & live chains:**
  - Set/override filter không tự biến thành `GROUP BY`; `clear_filter_columns` xóa đúng cột; đổi metric xóa `sort`/`sample_floor` không tương thích và hỏi lại; đổi dimension xóa `sort`/`tie_breaker` bám dimension cũ và giữ `top_n` hợp lệ; đổi kỳ tính lại `derived previous_period` kèm `assumptions`, hoặc hỏi lại khi baseline cũ là `explicit`; `scope_action="reset"` mở phân tích độc lập; `set+clear` xung đột dừng ở clarification (0 SQL); `inventory_value` chặn kỳ lịch sử / `baseline`.
- **Đồng hồ nghiệp vụ:** `analytics_reference_date` (ISO date) & `analytics_timezone` (`UTC` mặc định; từ chối timezone không hợp lệ; fail-fast khi thiếu `tzdata` cho `Asia/Ho_Chi_Minh` trên Windows) được chốt một lần mỗi turn và persist vào `analysis_context` + `metadata`; ngày tương đối dùng đúng năm nhuận/biên quý theo clock đã chốt, không dùng timezone máy hay ánh xạ về 1995.
- **Projection tối thiểu trên các đường G2 chạm (`src/utils/response_projection.py`):** Áp dụng trên `/api/v1/query/ask`, `/api/v1/query/approve`, `GET /api/v1/conversations/{session_id}` và replay turn; chặn trả narrative/SQL/data/analysis_context khi role bị hạ cấp không còn quyền bảng/cột hoặc bản ghi legacy có dữ liệu/quyền admin không phải explicit non-SQL turn. Projection hợp nhất toàn app (SavedAnalysis, exports, SQL runs history) giữ đúng ranh giới thuộc **G5**.

---

## 4. Khắc phục External Codex Review (`G2-R01` – `G2-R10`, Vòng 1 & Vòng 2)

Tài liệu review ngoài [gate-2-codex-review.md](gate-2-codex-review.md) (`NEEDS CHANGES` trên snapshot cũ `e9e248af...`) được giữ nguyên hoàn toàn không chỉnh sửa. Toàn bộ `G2-R01`–`G2-R09` từ Vòng 1 và **2 blocker Vòng 2 (`G2-R10` & `G2-R04` phần còn lại)** đã được đối chiếu lại mã nguồn gốc, khắc phục tổng quát theo contract/catalog, và khóa bằng regression tests + controls cố định trong repository:

| Mã | Mức độ | Nguyên nhân gốc đã xác nhận | Khắc phục chính (tệp & cơ chế) | Kiểm chứng & Controls |
| --- | --- | --- | --- | --- |
| **G2-R01** | P1 | `decision_response()` sao chép `data`/`columns`/`message` trực tiếp từ `approval.execution_result` thô dù `turn` đã bị project | `src/utils/response_projection.py` (`project_approval_response_for_user`, giữ `invalidation_reason` khi redact), `src/api/resource_approval.py` (`decision_response`), `src/api/routes/query.py` (truyền `user_context` ở 4 đường `/approve`), `src/api/routes/conversations.py` (chặn `trace_events` khi mất quyền) | `test_g2_r01_approve_replay_projects_outer_envelope_after_role_downgrade` + Codex Repro A (`ANALYST c_phone` `outer=None, nested=None, restricted=True`; `Admin` & `Analyst c_name` & `cross-owner 404` pass) |
| **G2-R02** | P1 | `continue_approval()` chỉ kiểm `pending.sql` và `analysis_context`, đẩy `snapshot["artifacts"]` & `plan.tasks[].query_artifact` thô từ bước Admin trước đó vào `build_analytics_graph().ainvoke()` | `src/api/resource_approval.py` (`_validate_restored_artifacts_rbac` kiểm SQL provenance + AST + `enforce_rbac_policy` cả trên `snapshot["artifacts"]` lẫn `plan.tasks[].query_artifact` trước `run_control_pipeline` và graph) | `test_g2_r02_continue_approval_revalidates_prior_artifacts_and_plan_tasks_rbac` + Codex Repro B (`ANALYST_PII_PRIOR` `executions=0, continued=False, UNAUTHORIZED_COLUMN`; `PRIOR_ARTIFACT_PROVENANCE_MISSING` + `Admin`/safe controls pass) |
| **G2-R03** | P1 | `_build_preflight_context_hints()` & `eligible_history` đẩy `eligible_heads`, `explicit_reference`, `pending_clarification`, `conversation_history` vào Tier 2 LLM trước kiểm RBAC & source version | `src/api/analysis_context.py` (`is_candidate_allowed_for_preflight`, `is_pending_draft_allowed_for_preflight`), `src/agents/supervisor.py` (lọc toàn bộ hints/history trước Tier 2 nhưng giữ `scope_state` cho post-Tier-2 denial; bọc `reset_current_session_id` trong `finally`), `src/api/conversation_turns.py`, `src/api/routes/query.py` | `test_g2_r03_preflight_excludes_unauthorized_and_stale_contexts_before_llm_call` (cả follow-up & standalone & stale source bị chặn trước LLM; `Admin` control nhận marker; resolver vẫn từ chối tái sử dụng) |
| **G2-R04** | P1 | *(Vòng 1)* `_TEMPORAL_CUE_PATTERN` chỉ chạy trong `if is_inheriting:`. *(Vòng 2)* `_EXPLICIT_ALL_AVAILABLE_PATTERN` & `_TEMPORAL_CUE_PATTERN` chấp nhận lượng từ trần (`toàn bộ`, `tất cả`, `không giới hạn`, `từ đầu`, `all available`), khiến câu như `"Doanh thu theo phân khúc cho tất cả khách hàng."` vẫn lọt `all_available`/`relative`/`range` | `src/agents/preflight_gatekeeper.py` (siết `_EXPLICIT_ALL_AVAILABLE_PATTERN` bắt buộc có danh từ thời gian/lịch sử; bỏ `toàn bộ|tất cả thời gian` khỏi `_TEMPORAL_CUE_PATTERN` và thêm ranh giới từ `\b`; tách `_has_period_cue_for_draft` phân biệt `all_available` với `range`/`relative` trên cả fresh và inherit), `src/agents/prompts/preflight_prompt.py` | `test_g2_r04_fresh_question_without_temporal_cue_strips_fabricated_period_and_halts`, **`test_g2_r04_non_temporal_quantifiers_never_authorize_period_and_explicit_history_controls`** (10 câu lượng từ VI/EN × 3 loại `PeriodDraft` -> `period=None`, `clarification_required`; 8 cụm lịch sử tường minh & follow-up controls pass) |
| **G2-R05** | P1 | `resetAllWorkspaceState()` xóa `reads`/`revisions` về rỗng khiến Account B mở cùng `convId` (404) dùng lại counter `1` / `undefined`, nhận nhầm 200 trễ của Account A; `protectedFetch` không chặn đổi token giữa chừng | `src/frontend/lib/api-client.ts` (`protectedFetch` ném `ApiError(401)` nếu `sessionVersion` hoặc token đổi sau `await fetch`), `src/frontend/hooks/useWorkspace.ts` (`accountGeneration`, `readSequence`, `revisionSequence` tăng đơn điệu không reset, kiểm `epoch === accountGeneration.current` ở mọi đường `loadConversation`/`readConversation`/`submitQuery`/`approveHitl`/`refreshConversations`/`deleteConversation`/trace + `catch`/`finally`) | `useWorkspace-multiturn.test.ts` + `api-client-phase3.test.ts` + Codex Probe E (`4/4 pass`, từ chối `ACCOUNT_A_SECRET` ở cả mock helper lẫn `protectedFetch` thật) |
| **G2-R06** | P2 | `merge_clarification_drafts()` ghi đè `clear_fields` và `clear_filter_columns` bằng patch mới, làm mất lệnh clear ở bước làm rõ trước đó | `src/api/analysis_context.py` (tích lũy `clear_fields` & `clear_filter_columns` dạng delta qua chuỗi clarification, chỉ gỡ khi patch thực sự set lại trường/cột tương ứng, giữ conflict cùng lượt cho `_check_patch_conflicts`) | `test_g2_r06_r07_r08_r09_scope_merge_aliases_snapshots_and_clock` (synthetic DuckDB count = `2`) |
| **G2-R07** | P2 | So chuỗi thô `flt.column.strip().lower()` trước canonicalization khi override filter bằng alias khác (`customer_segment` vs `customer.c_mktsegment`) | `src/agents/analytics/intent.py` (`canonicalize_filter_column_key`), `src/api/analysis_context.py` (`merge_clarification_drafts`), `src/agents/preflight_gatekeeper.py` (bỏ `_FILTER_COLUMN_ALIASES` tĩnh, dùng chung catalog) | `test_g2_r06_r07_r08_r09_scope_merge_aliases_snapshots_and_clock` (chỉ còn 1 filter `AUTOMOBILE`, synthetic DuckDB count = `1`) |
| **G2-R08** | P2 | `_is_standalone_self_contained()` hardcode `{"inventory_value", "tồn kho", "giá trị tồn kho"}` bỏ qua aliases & custom snapshot catalog | `src/api/analysis_context.py` (`_metric_draft_is_snapshot_or_entity_standalone` dùng `_resolve_metric_draft` + `is_snapshot` / `default_date_role == "snapshot"` và `set(_extract_expression_tables(...)).isdisjoint({"orders", "lineitem"})`) | `test_g2_r06_r07_r08_r09_scope_merge_aliases_snapshots_and_clock` (tất cả aliases của `inventory_value`, custom `stock_asset_position`/`warehouse_brand`, ad-hoc `supplier.s_suppkey`/`vendor_label`) |
| **G2-R09** | P2 | `resolve_turn_scope()` luôn dùng `business_reference_date` của lượt mới khi clarification reply chỉ bổ sung `metrics` (`draft.period is None`) | `src/api/analysis_context.py` (`use_pending_clock` dùng `pending.business_reference_date` / `pending.analytics_timezone` khi giữ pending period; dùng clock mới khi user nêu period mới), `src/agents/supervisor.py` (đồng bộ `eff_date`/`eff_tz` theo context) | `test_g2_r06_r07_r08_r09_scope_merge_aliases_snapshots_and_clock` (`2032-03-31` -> `"Net revenue"` ngày `2032-04-01` giữ `[2032-03-01, 2032-04-01)`; explicit `"this month"` sang `[2032-04-01, 2032-05-01)`) |
| **G2-R10** | P1 | *(Vòng 2)* `_validate_analysis_context_rbac()` trong `src/utils/response_projection.py:125` bắt `_ResolutionError` nhưng `_revalidate_inherited_context()` trả tuple `(reason, detail)` nên caller bỏ qua kết quả từ chối và luôn trả `(True, None)` | `src/utils/response_projection.py` (`_validate_analysis_context_rbac` đọc `reason, detail = _revalidate_inherited_context(...)` và từ chối mọi `reason is not None` với `"UNAUTHORIZED_ACCESS"` khi vi phạm quyền; kiểm tất cả `analysis_context` top-level/nested và `_pending_clarification`; `redact_restricted_payload` xóa `clarification_question`/`suggested_options`), `src/agents/analytics/intent.py` (`_revalidate_inherited_context` kiểm RBAC phụ thuộc trước kiểm version drift và chỉ cho phép `date_role="not_applicable"` khi `period.kind == "all_available"`) | **`test_g2_r10_context_rbac_projection_and_resume_enforce_denial_tuple`** (`filters`/`dimensions`/`sort`/ad-hoc/`all_available` PII với safe SQL -> Analyst bị redact ở projection, `GET /conversations/{id}`, `/ask` replay, `ApprovalResponse`, `continue_approval` = 0 SQL, thắng cả version drift; Admin + Analyst non-PII kể cả sau WAL drift pass) |

---

## 5. Kết quả Kiểm thử Tự động, Lint & Graphify (Trên bản cuối Vòng 2 `3821bf16...`)

| Hạng mục kiểm chứng | Lệnh thực thi | Kết quả thực tế |
| --- | --- | --- |
| **Isolated Backend Suite (Full)** | `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all` | **Exit 0 — 609 passed, 0 failed** (`api: 121` 43.70s, `hitl: 35` 8.23s, `evals: 95` 5.35s, `gate1: 305` 57.93s, `gate2: 53` 13.79s); `Inherited canaries and checkout data/ and outputs/ are unchanged.` |
| **Targeted G2 Remediation Backend Tests** | `.venv\Scripts\python.exe -B -m pytest tests/agents/test_preflight_gatekeeper.py tests/api/test_analysis_context.py -v` + review subagent (`tests/agents/test_analysis_intent.py tests/api/test_approval_resume_invalidation.py`) | **Exit 0 — 32/32 passed** (`test_g2_r04_...`, `test_g2_r10_...` & toàn bộ case G2) + **116/116 passed** trên `test_analysis_intent.py` + `test_approval_resume_invalidation.py` |
| **Codex Repro Probes A, B, E (Vòng 1)** | Repro A, Repro B, Probe E trên snapshot Vòng 1 | **Exit 0 — Cả 3 pass**; và ở Vòng 2 External Codex xác nhận `G2-R01`–`G2-R03`, `G2-R05`–`G2-R09` pass cùng Probe E `4/4` |
| **Frontend TypeScript Check** | `cd src/frontend && npx tsc --noEmit --incremental false` | **Exit 0** |
| **Frontend Targeted G1/G2 Suite** | `npm --prefix src/frontend run test -- hooks/__tests__/useWorkspace-multiturn.test.ts hooks/__tests__/useWorkspace.test.ts lib/__tests__/api-client.test.ts lib/__tests__/api-client-phase3.test.ts context/__tests__/auth.test.tsx context/__tests__/AuthContext.test.tsx components/workspace/views/ChartView.test.tsx` | **Exit 0 — 7/7 files, 55/55 tests passed** |
| **Frontend Full Vitest Baseline** | `npm --prefix src/frontend run test` (`vitest run`) | Không chạy lại full suite legacy trong vòng remediation này; trên snapshot `e9e248af...` trước đó đạt **22/35 files (108/147)** với **39/39 failures trùng khớp hoàn toàn HEAD cô lập** |
| **Frontend Production Build** | `npm --prefix src/frontend run build` | **Exit 0 — 12/12 pages built** |
| **Ruff Lint** | `.venv\Scripts\python.exe -B -m ruff check .` | **Exit 0 — All checks passed!** |
| **Git Diff Whitespace/Conflict Check** | `git diff --check` | **Exit 0** |
| **Graphify Knowledge Graph** | `graphify update .` | **Exit 0 — Rebuilt 5,876 nodes, 17,340 edges, 266 communities** |

---

## 6. Live Runs & Hiệu chuẩn Thực nghiệm

- **Dataset development:** `evals/datasets/self_service_development_vi.json`
  - Pre-append SHA-256: `aa321b6d2f540e0f768d056a4f007b64708521e60c1ee7783e0be50b19c9c8be` (`DEV-01`..`DEV-06`, giữ nguyên nguyên văn `question` & `expected_behavior`).
  - Post-append SHA-256: `7a397a2252e719d773ee469b31312de37f488cb396524628bca0f455efecca02` (thêm `DEV-07`..`DEV-10` chuỗi override/clear và `DEV-11`..`DEV-12` chuỗi clarification thiếu kỳ -> merge).

- **Lịch sử các lần chạy bảo toàn trong `outputs/self-service-analytics/gate-2/`:**
  1. *Pre-calibration & Mid-calibration (giữ làm artifact lịch sử):* `20261206T091154Z-8b7d0751`..`20261206T101753Z-37c6a07b`.
  2. *Pre-remediation snapshot (`app_source_sha256: e9e248af10c54c999b3dedc4844cadc2ea4f59e333d2d63a1ac70ea262d3972b`, giữ nguyên không thay đổi):*
     - `t3-provider-smoke.json` (`all_passed=true`), `20261206T104018Z-f8defcd7` (`--preflight`), `20261206T104025Z-e18d3d3f` (`DEV-03 -> DEV-04`, `DEV-07..10`, `DEV-11..12` numeric oracle pass; `DEV-06` từng bị `G2-R04`), và 3x repeat `DEV-04` (`20261206T104622Z-41f7b50a`, `20261206T104731Z-39b7c621`, `20261206T104834Z-fc75f995`: 3/3 `DEV-03 -> DEV-04` `260320364.72` -> `50873949.85`, `provider_errors_total=0`).
  3. **Post-remediation trên fingerprint code cuối (`app_source_sha256: 059d14704b0b4d753e0f9f8e1d11994023b1024035607d538009572818c1133f`):**
     - **T3 Provider Smoke R2** (`outputs/self-service-analytics/gate-2/t3-provider-smoke-r2.json`): `provider="gemini"`, `model="gemini-3.5-flash-lite"`, `all_passed=true` (`4/4` cases passed).
     - **Full Live Remediation Run 1** (`20261206T140243Z-4a9e86c4`, `--route full --live`): `integrity_status="passed"`, `cleanup_status="passed"`, `oracle_status="passed"`, `capture_status="worker_error"` (`provider_errors_total=4` do chạm `GoogleRateLimitError` ở nửa sau):
       - **`DEV-01`..`DEV-06` hoàn tất không lỗi provider:**
         - `DEV-01`: `COMPLETED`, `2` SQL (`MACHINERY: 149171143.5700 -> 161931744.0891`, `+12760600.5191`).
         - `DEV-02`: `COMPLETED`, `1` SQL (`late_delivery_rate`, top `Supplier#000000684` 75/101 = `74.26%`, `Supplier#000000780` 77/104 = `74.04%`).
         - `DEV-03 -> DEV-04`: `COMPLETED`, `1` SQL mỗi ca (`260320364.72` -> `50873949.85`, `resolved_reference_turn_id` trỏ đúng `DEV-03` `74702eeb-f6dc-4964-8532-ca9141f285de`).
         - `DEV-05`: `PARTIAL`, `3` SQL (`1995-03: 263822125.53 / 1923` -> `1995-04: 255384350.40 / 1880`).
         - **`DEV-06` (nghiệm thu trọng tâm `G2-R04` trên code cuối):** `CLARIFICATION_REQUIRED`, **`0` SQL**, `analysis_context = None` (`ctx_hash = None`) — chấm dứt hoàn toàn việc tự bịa năm cho câu hỏi fresh thiếu kỳ.
       - **`DEV-07..12` trong `20261206T140243Z-4a9e86c4`:** `DEV-07`, `DEV-09`, `DEV-11`, `DEV-12` gặp `GoogleRateLimitError` tại Tier 2 preflight và **fail-closed** đúng chuẩn (`ERROR`, `0` SQL; `DEV-08`, `DEV-10` dừng ở `CLARIFICATION_REQUIRED` với `0` SQL do thiếu turn tiền đề hợp lệ).
     - **Full Live Remediation Run 2** (`20261206T141926Z-abd60f77`, chạy sau >8 phút chờ): tất cả `12/12` ca gặp `GoogleRateLimitError` ngay tại `PREFLIGHT_PROVIDER_ERROR` (`provider_errors_total=12`, `0` SQL dispatch), xác nhận hạn mức Gemini RPD trong ngày trên môi trường hiện tại đã hết. (Chưa chạy lại được 3x `DEV-04` repeat và `DEV-07..12` live trên `059d1470...` do giới hạn quota ngoài này; hành vi tương ứng được bảo phủ 100% bởi suite cô lập `--group gate2` / `t3-provider-smoke-r2.json` và lịch sử `e9e248af...`.)

  4. **Post-remediation Vòng 2 trên code cuối (`app_source_sha256: 3821bf16577c63eb52a7aaa7136a9f58997a7db469cd351f14285bc7be7735ff`):**
     - **Probe trước khi đổi key:** `outputs/self-service-analytics/gate-2/t3-r04-round2-live-probe.json` ghi nhận trung thực trạng thái fail-closed khi key cũ cạn RPD (`PREFLIGHT_PROVIDER_ERROR` / `GoogleRateLimitError`).
     - **Live Probe `G2-R04` sau khi cấp API key mới (`outputs/self-service-analytics/gate-2/t3-r04-round2-live-probe-verified.json`):** Câu `"Doanh thu theo phân khúc cho tất cả khách hàng."` -> `decision="CLARIFICATION_REQUIRED"`, `tier="tier2_llm"`, `error_code=null`, `intent_draft.metrics=[{"metric_ref": "net_revenue"}]`, `intent_draft.dimensions=["customer_segment"]`, `intent_draft.period=null`, `resolver_outcome={"status": "clarification_required", "missing_fields": ["period"], "has_context": false}` (`0` SQL).
     - **Full Live Development Run (`20261206T153615Z-81c9ec55`, `--route full --live`, `DEV-01`..`DEV-12`):** `capture_status="captured"`, `integrity_status="passed"`, `cleanup_status="passed"`, `oracle_status="passed"`, **`provider_errors_total=0`**, **`provider_fallback_events_total=0`**:
       - `DEV-01`: `COMPLETED`, `1` SQL (`MACHINERY: 149171143.57 -> 161931744.09`, `+12760600.52`), `segment_contribution` pass.
       - `DEV-02`: `COMPLETED`, `1` SQL (`Supplier#000000684` 75/101 = `74.26%`, `Supplier#000000780` 77/104 = `74.04%`).
       - `DEV-03 -> DEV-04`: `COMPLETED`, `1` SQL mỗi ca (`260320364.72` -> `50873949.85`, `resolved_reference_turn_id=0a15bbc5-cc68-4119-b159-7c746c4e694f`, oracle pass).
       - `DEV-05`: `COMPLETED`, `3` SQL (`AIR: 39509253.71 -> 36274367.65`, `-3234886.06`).
       - `DEV-06`: `CLARIFICATION_REQUIRED`, **`0` SQL**, `analysis_context=None`.
       - `DEV-07 -> DEV-08 -> DEV-09 -> DEV-10`: `COMPLETED`, `1` SQL mỗi ca (`1762` -> `389` -> `372` -> `1923` với chuỗi `resolved_reference_turn_id` kế thừa liên tục; cả 4 numeric oracle pass).
       - `DEV-11 -> DEV-12`: `DEV-11` dừng `CLARIFICATION_REQUIRED` (`0` SQL) -> `DEV-12` merge trả `COMPLETED` (`BUILDING: 1158`, `AUTOMOBILE: 1134`, `HOUSEHOLD: 1132`, oracle pass).
     - **3x Live Repeats `DEV-03 -> DEV-04` (`--repeat 3 --case-ids DEV-04`):** `20261206T154147Z-84144715`, `20261206T154255Z-1c5d51ed`, `20261206T154359Z-261fc2b5` — **3/3 pass** (`capture_status="captured"`, `oracle_status="passed"`, `integrity_status="passed"`, `cleanup_status="passed"`, **`provider_errors_total=0`**, `260320364.72` -> `50873949.85` với `resolved_reference_turn_id` khớp `DEV-03` ở cả 3 lần).

---

## 7. Review Độc lập (Antigravity Read-Only Audit) & SHA-256 Fingerprints cuối

- **Reviewer nội bộ Antigravity:** Subagent `research` read-only (`377bb096-928f-4803-963c-a7354ab24030` ở Vòng 1–2; `3b9a9a21-5c00-4ba9-afc1-20423f596709` ở Vòng 3 sau remediation `G2-R01`–`G2-R09`; `d9818e71-5bc6-4cc7-be8c-0845bc211f9a` ở Vòng 4 sau remediation `G2-R10` & `G2-R04` Vòng 2, model `inherit`). *(Ghi chú minh bạch: đây là reviewer nội bộ Antigravity, **không phải** `gpt-6.1-sol / xhigh` ngoài phiên; Gate 2 giữ trạng thái `READY_FOR_EXTERNAL_REVIEW` để external Codex rà soát và ký duyệt theo §9 của plan).*
- **Vòng 1 (`REQUIRES_FIXES`, pre-remediation):** 0 `Critical`, **2 `Important`** (`skip_clarification` bypass ở `supervisor.py` / `benchmark_runner.py`; thiếu `TurnScopeBinding`/`current_session_id` trong `continue_approval`), **4 `Minor`** — đã đóng.
- **Vòng 2 (`NO_BLOCKERS_APPROVED`, `e9e248af...`):** 0 `Critical`, 0 `Important`, 0 `Minor` trên 30/30 SHA-256 trước review ngoài.
- **Vòng 3 (`NO_BLOCKERS_APPROVED`, `059d1470...` — sau khắc phục `G2-R01`–`G2-R09`):** Subagent `3b9a9a21-5c00-4ba9-afc1-20423f596709` xác nhận toàn bộ `G2-R01`–`G2-R09` ở source/callers/tests và chạy độc lập `ruff check .`, `git diff --check`, `tsc --noEmit`, targeted Vitest `33/33`, `--group gate2` `51/51`, `test_approval_resume_invalidation.py` `35/35`. *(Ghi chú minor về `toàn bộ|tất cả thời gian` trong `_TEMPORAL_CUE_PATTERN` đã được xử lý triệt để ở Vòng 4).*
- **Vòng 4 (`NO_BLOCKERS_APPROVED`, `3821bf16...` — sau khắc phục `G2-R10` & `G2-R04` Vòng 2):** Subagent `d9818e71-5bc6-4cc7-be8c-0845bc211f9a` xác nhận **0 `Critical`, 0 `Important`, 0 `Minor`** trên tất cả callers của `_revalidate_inherited_context` / `_validate_analysis_context_rbac` / `check_payload_projection_access` và toàn bộ pattern/sanitizer của `G2-R04` (tổng quát, không hardcode), đồng thời chạy lại `ruff check .` (0), `git diff --check` (0), `32 passed` (`test_preflight_gatekeeper.py` + `test_analysis_context.py`) và `116 passed` (`test_analysis_intent.py` + `test_approval_resume_invalidation.py`).

### Bảng SHA-256 Fingerprints (Bản giao cuối sau Remediation Vòng 2 `G2-R10` & `G2-R04`)

- **Python `app_source_sha256` (`_code_fingerprint()`):** `3821bf16577c63eb52a7aaa7136a9f58997a7db469cd351f14285bc7be7735ff`

| Nhóm / Tệp | SHA-256 |
| --- | --- |
| `data/tpch.duckdb` *(read-only warehouse, unchanged)* | `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` |
| `evals/datasets/self_service_development_vi.json` | `7a397a2252e719d773ee469b31312de37f488cb396524628bca0f455efecca02` |
| `evals/datasets/self_service_holdout_vi.json` *(untouched, never read)* | `c36be2d569b6b0062ee3283054f36e7018c7d3c68c0ad06551a77e18298bbeb7` |
| `docs/self-service-analytics-improvements/reports/gate-2-codex-review.md` *(untouched)* | `b0eaecb88f56de5494e5c9b28826749984c29afb158b91d75c015514c5ea59c3` |
| `.env.example` | `45544edaae922391a1ac05e2420c22bd39ba05207321a29393d7e7ecaeaebd12` |
| `src/config.py` | `f99a1ba2fecde83affafd5925e283a266be575d7a18ca731c1ff109df0399bc7` |
| `src/models/analysis.py` | `7a85c8a0239f70496ffcd90d2269ad72992f6196e7f27580c13f8af75922b203` |
| `src/models/api_schemas.py` | `8130ffdaf77c6d8fae4a1ad432a1f90c42be24c23388b175ac1c506a3fc7828f` |
| `src/models/artifacts.py` | `e2376b10eb91d17c1779316a37d2b8ff9b53120a10ce9ea57f960b8c1454c614` |
| `src/models/state.py` | `f82a402147d0de0f3b3406674a163457bb25f6434d3463f7b096f4e6c5caaa05` |
| `src/utils/session_context.py` | `baf09a47e7796b995983bf1e6bf0f6b980a25ae5319331cb9420f9935f742df6` |
| `src/utils/response_projection.py` | `cc847ddeda1c4136a190ca45af1eca571f3405e4ce6df4a1774852d608ba823b` |
| `src/utils/response_assembler.py` | `a058a2885a769b46ad2fe20f9a725609efdbf413fa0c1fce4141ce7cab39233c` |
| `src/api/analysis_context.py` | `4171509c7979dec20bc0564c4cc55460d394178e48ae37c8aab5dbab55bd15e9` |
| `src/api/conversation_turns.py` | `8c7ccac2e44c15be42c4273183307a47b086072505b0b5de274e0186ef096647` |
| `src/api/resource_approval.py` | `a0d4e45d9a4bc36a88bfbf64ef8ca464b24ca55ad1124e37a393abf036db7709` |
| `src/api/routes/conversations.py` | `1dbdd6ee7f21e091f6bdc663f804629124277320e7977a852345c9d57531c214` |
| `src/api/routes/query.py` | `88e6b36e1d70d54389cecc83a1dc1d8abda770b3d48d931e21becdf91a879fea` |
| `src/agents/prompts/preflight_prompt.py` | `5b09759701cf0854dd051ad97065f8e16a51b564ebdda49d9a810499f2d3b4da` |
| `src/agents/preflight_gatekeeper.py` | `e36001da04fbbc3fa505071825f843da493440a39b3c7ac6da60075be7a54221` |
| `src/agents/supervisor.py` | `d98a96be93076d68a5be9e45194aa9a0314c3f7269c85e0d3e791a45872c0adc` |
| `src/agents/analytics/intent.py` | `dd786df401db6bb0914db8983b6521208386818322622ee55d3f522d4f419130` |
| `src/agents/analytics/graph.py` | `5fa6505baeec068f67c31194b5c243e6283a74233db24e9cca567618987ed98b` |
| `src/agents/analytics/nodes.py` | `8916dba9fea5138a61ebaad218131b3711212854eec562e790b056f2e3e68706` |
| `src/agents/analytics/task_executor.py` | `a09c9f86a2a2b57f93be889d3e3b35b8496d09f0ca93110973bead827caddb17` |
| `src/agents/analytics/semantic_validator.py` | `a14f5a075dd82438ba8f35751abc5a5efc6f0c23b6ec1d3ed06e0035331b590a` |
| `evals/benchmark_runner.py` | `f3cdda5b2749072e901ad5429d030b5aea33194acbe80e18f216c1316fb0e04e` |
| `evals/self_service_runner.py` | `146b3ebe6d8e5ef9d56945e39f7a447ebda118fe03634cd34db865b70077f2b3` |
| `scripts/run_chat_first_backend.py` | `825a6a58e4fde4f9f0bf8c51467950c7f211ab3f84048828603a68b285df9670` |
| `tests/api/test_analysis_context.py` | `1e47b9e6c570611713b7b49044a238bc11f15a97eda932016510f8f29d6de1be` |
| `tests/api/test_approval_resume_invalidation.py` | `0c09dad1940ec823985c96cbd7d7be9d73105981a559b04b03588deb281ec330` |
| `tests/agents/test_preflight_gatekeeper.py` | `04762216b1084a7d70e6161e3d510f5be62c33ad83b027c2a726849c1040b6e9` |
| `tests/test_response_assembler.py` | `3e47b7f7e7b609de340e5c6860788a07ca245d1752380964866ce82c345bfb8b` |
| `tests/agents/test_analysis_completeness.py` | `e0eae6ce3990ce3b51641fe6f76777d18fa2d8be4fe0fd4e3cb0de63ec65510a` |
| `tests/agents/test_multi_turn_context.py` | `f4e4b3ed58cd5bf2a6f5c29d8d09c8c834fc4420c0aa3e9cf3669446999a0395` |
| `tests/test_agents/test_supervisor_hitl.py` | `c9d0675630dbe1c84ed299c34c43491b2976e1609298d7cfca9155723db5261e` |
| `src/frontend/hooks/useWorkspace.ts` | `406094cf3652af7511dd1ab726122bd78225fa73dafc7ed7b5447fc61b36d7ff` |
| `src/frontend/lib/api-client.ts` | `8ee2c3d3f6f6dc33de893c09a31976bd5e6351d1019c312e550109a9e98a050c` |
| `src/frontend/types/api.ts` | `e26aa60d9f824646b06fbc83b40baeb862e26f8acceb0ec363efd2e88e6515ab` |
| `src/frontend/hooks/__tests__/useWorkspace-multiturn.test.ts` | `b8ffcd10c7747bd0d8d069d53927b2b8aaccec4df239c2da8185d74942b51900` |
| `src/frontend/lib/__tests__/api-client-phase3.test.ts` | `f74d63e8488ea510ea850aa84fd78ea6b91940fc705adf17c139a24d547b54c0` |

---

## 8. Giới hạn còn lại & Bàn giao G3 / G4 / G5

- **Chuyển sang G3:** Execution budgets và cost reservation cho đa bước.
- **Chuyển sang G4:** VerifiedFact / completeness gate kiểm tra tiêu chí đa bước (`DEV-01`, `DEV-05` breakdown/ranking, tiếp tục/replan khi thiếu bước SQL hoặc LLM bỏ qua SQL như mẫu `DEV-02`/`DEV-06`).
- **Chuyển sang G5:** Hợp nhất projection/RBAC và SavedAnalysis trên toàn bộ endpoint lịch sử/SQL-run/export còn lại của app, kèm UI scope bar chọn tham chiếu liên lượt và chỉnh sửa/đồng bộ các suite Vitest baseline ngoài phạm vi G2.


## 9. External Codex final sign-off — 16/12/2026

[G2 final review](gate-2-codex-final-review.md) khép R01–R10 trên candidate hiện tại: 53 scoped G2 backend, 2 approval-boundary và 37 frontend tests đạt; không product test failure, không thay runtime. Hai canary wrapper sạch. Review cũ NEEDS CHANGES trên e9e248af… giữ nguyên để truy vết, không đại diện verdict hiện tại. Một lỗi import trong config TEMP của reviewer xảy ra trước frontend collection và đã được ghi/rerun minh bạch.

Phê duyệt là kỹ thuật G2, không thay kết quả oracle/narrative/live acceptance G6. [Holdout incident disposition](gate-6-holdout-disposition.md) giữ frozen hash với exposure limitation; [C01 closure](gate-6-c01-closure-report.md) xác nhận đủ đầu vào C02, chưa thực thi C02.
