# Gate 3 — Implementation & Verification Report (G3-T0..G3-T6)

**Status:** `READY_FOR_EXTERNAL_REVIEW` *(Internal Independent Read-Only Audit: Vòng 2 `APPROVE` (`4acfba78...`); External Codex CR R1 `G3-CR-01`..`04` -> Vòng 3 `APPROVE` (`c9b1a429...`); External Codex CR R2 `G3-CR-02` `MULTI_STEP` & `G3-CR-05` đã khắc phục -> Internal Vòng 4 **`APPROVE` / `Ready to proceed` (`0` Critical / `0` Important / `0` Minor)** trên fingerprint `5b2de5303406cbcd36838fa562997586ad292acd6ff11f99c8b80e44e71c771b`)*  
**Date:** 2026-12-07  
**Base Commit (pre-G0/G1/G2/G3):** `82573df39bda285f69027b8fe76e79da55f70290`  
**Input G2 Fingerprint:** `3821bf16577c63eb52a7aaa7136a9f58997a7db469cd351f14285bc7be7735ff`  
**Final Approved G3 Python Fingerprint (`_code_fingerprint()`):** `5b2de5303406cbcd36838fa562997586ad292acd6ff11f99c8b80e44e71c771b`  
**Plan:** [Gate 3 implementation plan](../plan/gate-3-implementation-plan.md)  
**External Codex Review (Input CR R1):** [Gate 3 Codex Code Review](../code-review/gate-3-code-review.md)  
**Master Plan:** [Self-service analytics generalization (§G3)](../../plans/self-service-analytics-generalization.md)  
**Prior Gates:** [Gate 0 Report](gate-0-report.md) (`CLOSED_ACCEPTED_WITH_KNOWN_ISSUES`), [Gate 1 Report](gate-1-report.md) & [Gate 1 Codex Approval](gate-1-codex-approval.md), [Gate 2 Report](gate-2-report.md) (`APPROVED` input baseline)

---

## 1. Tóm tắt hoàn thành & Ranh giới Gate 3

- Gate 3 (`T0`–`T6`) triển khai **ngân sách thực thi dùng chung (`AnalysisQueryBudget`) và vòng đời kiểm soát đồng nhất** cho toàn bộ các đường chạy: `DIRECT`, `MULTI_STEP`, sync/async Supervisor, CLI (`scripts/test_agent.py`), self-correction standalone, control-pipeline runnable, semantic/diagnostic probe, G4 verification caller stub, HITL approval/resume/replay/crash recovery, và `SQLRun` (ngân sách độc lập per-run qua cùng Control Pipeline).
- **Trần ngân sách backend cố định (không nới theo benchmark hoặc mẫu câu):**
  - Tối đa **3 task** (`HARD_MAX_TASKS = 3`)
  - Tối đa **5 data SQL dispatch** (`HARD_MAX_SQL_DISPATCHES = 5`)
  - Tối đa **120.0 giây active time** (`HARD_MAX_ACTIVE_SECONDS = 120.0`, loại trừ thời gian chờ người dùng duyệt)
  - **1 lần sinh ban đầu + tối đa 3 retry/task** (`HARD_MAX_RETRIES_PER_TASK = 3`, đếm trước mỗi lần gọi generator kể cả khi SQL fail trước dispatch)
- **Ranh giới bảo toàn:**
  - Không triển khai vòng completeness/replan `G4`, `SavedAnalysis` hoặc UI `G5`; chỉ cung cấp G4 API (`execute_budgeted_verification_query`, `aexecute_budgeted_verification_query`) chia sẻ đúng ngân sách turn và khóa bypass.
  - Không chỉnh sửa công thức G1, cơ chế context G2, `data/tpch.duckdb`, `evals/datasets/*.json`, hay `outputs/self-service-analytics/gate-{0,1,2}/`.
  - Không hardcode ID/giá trị demo trong `src/`; toàn bộ kiểm thử mới cô lập storage qua harness G0.

---

## 2. T0 Baseline, Cấu hình & Caller Map (Không còn đường bypass)

### 2.1. Môi trường, Cấu hình & SDK đã xác minh
- **Cấu hình runtime thực tế (`src/config.py` / `get_settings()`):**
  - `llm_provider="gemini"`, `tier1_model="gemini-3.5-flash-lite"`, `tier2_model="gemini-3.5-flash-lite"`, `llm_temperature=0.0`
  - `default_row_limit=1000`, `max_retries=3`, `max_bytes_scanned=1073741824`, `query_timeout_seconds=30`
  - `llm_call_timeout_seconds=45.0`, `warehouse_cleanup_grace_seconds=2.0`, `warehouse_explain_timeout_seconds=5.0`
  - `max_analysis_tasks=3`, `max_analysis_queries=5`, `max_analysis_runtime_seconds=120`
  - `hitl_lease_timeout_seconds=60`, `sql_run_approval_ttl_seconds=900`
  - `duckdb_path="./data/tpch.duckdb"`, `database_url="sqlite+aiosqlite:///./data/app.db"`, `checkpoints_db_path="./data/checkpoints.sqlite"`, `pending_approvals_db_path="./data/pending_approvals.sqlite"`
- **Phiên bản thư viện cài đặt trong `.venv` (đã xác minh trực tiếp):**
  - `langchain-google-genai==4.4.0`
  - `langchain-openai==1.6.2`
  - `google-genai==2.23.0`
  - `sqlglot==30.18.0`
  - `duckdb==1.5.5`

### 2.2. Caller Map từ Entrypoint đến Provider / Warehouse

| Đường thực thi | Điểm cấp & bind `AnalysisQueryBudget` | Kiểm soát LLM / Provider | Kiểm soát Reserve / Dispatch / Warehouse | Bền vững & Phục hồi |
| --- | --- | --- | --- | --- |
| **Chat HTTP (`POST /api/v1/query/ask`)** | Cấp `execution_scope="chat_turn"` ngay sau admission ở `src/api/routes/query.py` (`bind_query_budget` trong `try...finally`) | `get_chat_model` đọc active budget -> tiêm per-call `timeout` + `max_retries`; `arun_with_budget_deadline` chặn deadline | `executor_node`/`task_executor` gọi `begin_sql_generation`, `reserve_sql_attempt`, `commit_sql_dispatch` trong `execute_node` | Persist `budget_summary` & `query_budget` ở `Message.metadata_json`; lease timeout đóng budget an toàn (`conversation_turns.py`) |
| **Approval Resume (`POST /api/v1/query/approve`)** | Tải & validate `snapshot_version=1` + `query_budget` từ `PendingApprovalStore` (`resource_approval.py`) | Giai đoạn continuation chạy `build_analytics_graph().ainvoke(..., query_budget=budget)` dưới cùng token | Revalidate owner/role (SQL + context + artifacts)/AST/SQL hash/`context_hash`/source; `begin_query_dispatch` CAS execute-once | `pause_for_approval`/`resume_from_approval` trừ thời gian chờ; restart mất monotonic segment -> fail-closed `recovery_budget_unavailable` |
| **Manual SQL Editor (`POST /api/v1/sql/runs`, `/decide`)** | Cấp `execution_scope="sql_run"` độc lập per-run tại `src/api/routes/sql_runs.py` | Không gọi LLM (manual SQL) | `reserve_sql_attempt` -> AST (`restrict_external_functions=True, reject_row_references=True`) -> atomic `SQLRun` CAS (`PENDING_APPROVAL` & `dispatch_record_json IS NULL`) -> `commit_sql_dispatch` | Lưu `budget_json` & `dispatch_record_json` trong bảng `sql_runs`; legacy run thiếu budget bị từ chối fail-closed |
| **Sync/Async Supervisor & CLI (`scripts/test_agent.py`)** | `cli_turn` hoặc fallback trong `run_supervisor` / `arun_supervisor` (`execution_scope="cli_turn"` / `"standalone"`) | `@before_model` hooks `stop_when_budget_exhausted_{sync,async}` & `_budget_exhausted_middleware_jump` + `run_with_budget_deadline_sync` (sync preflight + agent) / `arun_with_budget_deadline` + `_raise_if_overrun_or_late` | `generate_analysis_plan` cấp UUID `plan_id` backend & dedupe `task_*`; key theo `plan_id:task_id` | Progress store khóa atomic theo `(session_id, execution_id)` & chặn worker detached ghi đè lượt mới; trả `PARTIAL` giữ `SUCCESS` artifact |
| **Legacy Callers (`run_self_correction_loop`, `create_control_pipeline_runnable`, `run_control_pipeline`)** | Nhận active budget hoặc tự cấp `"standalone"` budget ngắn hạn, bind quanh invocation & close/reset trong `finally` | Clamp retry `<= 3` (`HARD_MAX_RETRIES_PER_TASK`); `error_diagnostic_node` nhìn thấy timeout budget qua ContextVar | Đi qua `reserve_sql_attempt` / `commit_sql_dispatch` dùng chung | Không còn cửa sau không giới hạn ở `self_correction.py` hoặc `builder.py` |
| **Semantic Probe & G4 Verification Caller (`_budgeted_probe_executor`, `execute_budgeted_verification_query`)** | Bắt buộc tái sử dụng đúng `AnalysisQueryBudget` của turn (từ chối sai owner/session/role với `binding_invalidated`) | Bị chặn nếu active time cạn (`<= 0.02s`) hoặc đã terminal | Reserve/commit trên **cùng bộ đếm 5 SQL** (không tạo budget con); quarantine được truyền thẳng thành `DB_ERROR` | Không có đường verification/probe thoát cap G3 |

---

## 3. Chi tiết triển khai `T1`–`T5` theo từng lớp kiểm soát

1. **Model & Transition Engine (`src/models/analysis.py`, `src/agents/analytics/query_budget.py`):**
   - `AnalysisQueryBudget` (`budget_version=1`) giữ `execution_id`, `execution_scope`, `owner_user_id`, `session_id`, `turn_id`, `sql_run_id`, hard caps (`max_tasks=3`, `max_sql_dispatches=5`, `max_active_seconds=120.0`, `max_retries_per_task=3`, `max_explain_probes=16`), danh sách `AnalysisSQLAttempt` (`reserved`, `waiting_approval`, `dispatched`, `completed`, `failed`, `timed_out`, `released`, `rejected_before_dispatch`), `ExplainProbeRecord`, `CancellationDiagnostic`, `BudgetBinding` (`sql_hash`, `approved_sql_hash`, `context_hash`, `role`, `policy_max_bytes`, `source_identity`), đồng hồ active segment (`_PROCESS_BOOT_ID`, `active_segment_process_id`, `active_segment_started_mono`) và `terminal_reason`.
   - `sha256_sql` chuẩn hóa AST bằng `sqlglot` trước khi băm, fallback về normalized SQL nếu parse lỗi.
   - `begin_sql_generation` tăng `task_retry_counts` **trước** khi gọi generator, chặn lần retry thứ 4 ngay cả khi pre-dispatch parse/semantic precheck fail (dispatch count = 0). `is_non_retryable_policy_violation` chặn retry với vi phạm RBAC/AST/safety policy (`safety_policy_blocked`).
   - `reserve_sql_attempt` kiểm `occupied_sql_slots()` (`reserved`, `waiting_approval`, `dispatched`, `completed`, `failed`, `timed_out`) trước mọi bước; `commit_sql_dispatch` chỉ tăng `sql_dispatched_count` đúng **1 lần** tại điểm warehouse thực sự sắp chạy; `release_sql_attempt` giải phóng slot `reserved`/`waiting_approval` khi reject/invalidate/cancel mà vẫn giữ audit trail.

2. **Active Clock, Pause/Resume & Crash Fail-Closed (`BudgetClock`):**
   - Dùng `time.monotonic()` trong tiến trình để cộng dồn `elapsed_active_seconds` qua Preflight, LLM, planning, Control Pipeline, semantic validation và synthesis.
   - `pause_for_approval` đóng active segment hiện tại vào `elapsed_active_seconds` và ghi `paused_at_wall_epoch`. `resume_from_approval` cộng thời gian chờ duyệt **riêng vào `waiting_approval_seconds`**, không cộng vào active time và **không cấp lại trần 120s**.
   - Nếu segment đang mở thuộc `process_id != _PROCESS_BOOT_ID` (server restart/crash), không dùng lại monotonic timestamp cũ và dừng an toàn với `recovery_budget_unavailable`.
   - Approval/pending legacy thiếu `snapshot_version == 1` hoặc `query_budget` hợp lệ bị từ chối fail-closed với `LEGACY_BUDGET_UNVERIFIED`.

3. **Per-Call Provider Timeout, Retry Caps & Late-Result Discard (`src/services/llm_service.py`, `query_budget.py`):**
   - `get_chat_model` đọc `get_active_query_budget()` và gọi `compute_provider_call_params(budget, provider=...)` truyền tham số **theo từng call / instance** qua `_get_cached_chat_model` cache key `(provider, model_name, temp, timeout, max_retries)`, **tuyệt đối không mutate singleton `Settings` hay client của session khác**.
   - Tham số đã đối chiếu trực tiếp với SDK cài trong `.venv`:
     - `langchain-google-genai 4.4.0` (`ChatGoogleGenerativeAI`): nhân `timeout` thành milliseconds (`int(timeout * 1000)`) nên đặt sàn `>= 0.001s` (`round(call_deadline, 3)`); `HttpRetryOptions.attempts` tính tổng số lần thử nên đặt `max_retries=1` khi tight deadline (`< 4.0s`) và `2` khi đủ headroom (`per_attempt = call_deadline / 2.2`).
     - `langchain-openai 1.6.2` (`ChatOpenAI` / DeepSeek / Mistral): ánh xạ `timeout` -> `request_timeout` và hỗ trợ `max_retries=0` khi `< 4.0s`, `1` khi đủ headroom.
   - `arun_with_budget_deadline` thực thi bằng `asyncio.wait_for` kèm `add_done_callback` hút exception task nền tránh "Task exception was never retrieved"; phân tách rõ `client_state="stopped_waiting"`, `local_worker_state` (`"stopped"` vs `"still_running_detached"`), và `remote_compute_state` (`"remote_cancellation_unknown"` cho LLM từ xa vs `"not_applicable"` cục bộ). Kết quả trả muộn sau deadline hoặc terminal state bị loại bỏ (`late_results_discarded += 1`), trừ trường hợp synchronous `cleanup_incomplete` do `execute_node` trả về có cấu trúc trong hạn deadline.

4. **Warehouse Interrupt, Grace Join, Connector Quarantine & Cost Calibration (`src/utils/db_connector.py`):**
   - `DuckDBConnector._run_cursor_bounded` mở cursor riêng do execution sở hữu, thực thi trên worker thread có `worker_done` Event, khi vượt `query_timeout` gọi `cursor.interrupt()` và chờ `worker_done.wait(timeout=max(0.05, cleanup_grace_seconds))`.
   - Nếu worker không dừng kịp trong `cleanup_grace`, `DuckDBConnector` đánh dấu `self._mark_quarantined(...)`, trả `worker_state="cleanup_incomplete"`, `connector_quarantined=True`, `error_code="CLEANUP_INCOMPLETE_QUARANTINED"`.
   - Connector bị quarantine **fail-closed trên mọi session** ở `get_source_identity`, `estimate_query_cost`, `_run_cursor_bounded`, `cost_guard_node`, `execute_node`, `check_duckdb_connection`, và chỉ phục hồi qua `reconnect_duckdb_connector()` sau khi mở connection mới xác minh `is_trusted` + probe đủ 8 bảng TPC-H.
   - **EXPLAIN Cost Calibration:** `cost_guard_node` chạy qua `can_run_explain_probe` / `record_explain_probe` và `compute_warehouse_query_timeout` với deadline `< remaining_active_seconds`, ghi nguồn & đơn vị trực tiếp từ DuckDB `EXPLAIN (FORMAT JSON)` (`estimate_unit="bytes"`, `estimate_source="duckdb_explain_json_scan_cardinality_x_projected_cols_x_12_bytes"`, `explain_latency_ms`), **không suy bytes từ `row_count`** và fail-closed nếu EXPLAIN lỗi/timeout.

5. **Control Pipeline, Partial Result & Audit/Trace (`src/agents/control_pipeline/`, `src/utils/turn_trace.py`, `src/utils/response_assembler.py`):**
   - `PendingApprovalStore` bảo đảm CAS trên `transition_chat`, `begin_query_dispatch` (chặn double approve/replay/crash recovery với `APPROVAL_DISPATCH_CONFLICT`), và `claim_for_processing` có lease expiration (`LEASE_EXPIRED_BUDGET_CLOSED`).
   - Khi cạn budget giữa chừng, `presentation_node` / `_budget_exhausted_supervisor_result` / `assemble_query_response` giữ toàn bộ `QueryArtifact(status="SUCCESS")` hiện có dưới trạng thái `PARTIAL` (`is_partial=True`) kèm `budget_terminal_reason` và callout cảnh báo (không gán `COMPLETED` hay `verified` giả). `EvidenceAnalyzer` và `ResponseSynthesizer` propagate `BudgetExhaustedError` thay vì nuốt thành lỗi chung.
   - `TraceEvent` và `Message.metadata_json` persist đầy đủ `execution_id`, `attempt_id`, `attempt_kind`, `sql_dispatched_count`, `active_elapsed_ms`, `waiting_approval_ms`, `terminal_reason`, `budget_summary`, sống sót qua reload/projection (`response_projection.py` redact khi downgrade quyền).

---

## 4. Kết quả Kiểm thử Tự động, Lint & Graphify

| Hạng mục kiểm chứng | Lệnh thực thi | Snapshot `4acfba78...` (R2 APPROVE) | Snapshot `c9b1a429...` (Sau CR R1 -> R3 APPROVE) | Snapshot `5b2de530...` (Sau CR R2 `G3-CR-02`/`05` -> R4 APPROVE) |
| --- | --- | --- | --- | --- |
| **Isolated Backend Suite (Full)** | `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all` | Exit `0` — `650 passed` (`gate3: 41`) | Exit `0` — `654 passed` (`gate3: 45`) | **Exit `0` — `656 passed, 0 failed`** (`api: 121` 37.20s, `hitl: 35` 7.31s, `evals: 95` 2.87s, `gate1: 305` 55.87s, `gate2: 53` 16.61s, **`gate3: 47`** 17.85s); `"Inherited canaries and checkout data/ and outputs/ are unchanged."` |
| **Ruff Lint** | `.venv\Scripts\python.exe -B -m ruff check .` | Exit `0` | Exit `0` | **Exit `0` — `All checks passed!`** |
| **Git Diff Check** | `git diff --check` | Exit `0` | Exit `0` | **Exit `0`** |
| **Graphify Sync** | `graphify update .` | `6,058 nodes` | `6,086 nodes` | **Exit `0` — `6,104 nodes, 18,778 edges, 264 communities`** |

### Bao phủ các test bắt buộc trong `--group gate3` (`47/47 passed`)
- Giới hạn trần & chia sẻ bộ đếm (`tests/agents/test_analysis_budget.py`): SQL thứ 6 không chạm warehouse, task thứ 4 bị chặn (`SKIPPED` + `PARTIAL`), `primary` / `retry` / `probe` / `verification` dùng chung bộ đếm (`sql_dispatched_count <= 5`).
- Tăng retry trước dispatch (`begin_sql_generation`): 3 lần lỗi AST/parse pre-dispatch -> đúng 4 lượt sinh (0 dispatch), chặn lần retry thứ 4; vi phạm RBAC/multi-statement AST dừng ở 0 retry (`safety_policy_blocked`) trên cả `task_executor` và `self_correction.py` (`test_self_correction_halts_immediately_on_policy_violation`).
- Đồng hồ Fake Clock & HITL wait vs crash/restart: loại trừ `waiting_approval_seconds` khỏi `elapsed_active_seconds`; cross-process segment kích hoạt `recovery_budget_unavailable` fail-closed.
- Double/concurrent approve, replay, stale binding & legacy fail-closed (`test_resource_approval_phase2.py`, `test_approval_resume_invalidation.py`, `sql_runs`): execute-once dưới concurrent approve; vô hiệu hóa approval khi đổi SQL/role/source/context; từ chối `LEGACY_BUDGET_UNVERIFIED`.
- Tight deadline, SDK timeout & isolation (`test_llm_service.py`, `test_analysis_budget.py`): `ChatGoogleGenerativeAI` và `ChatOpenAI` nhận per-call timeout & retry cap không mutate shared `Settings`/session song song; late callback bị discard (`late_results_discarded`) và ghi `remote_cancellation_unknown`.
- Warehouse timeout, local worker thật & quarantine (`test_analysis_budget.py`): test trên real worker thread chứng minh cursor treo quá `cleanup_grace` đánh dấu `is_quarantined=True`, fail-closed mọi session tiếp theo cho tới khi `reconnect_duckdb_connector()` pass, và `aexecute_analysis_task` / probe trả `DB_ERROR` (`CLEANUP_INCOMPLETE_QUARANTINED`) thay vì ghi đè `TIMEOUT` hoặc `SEMANTIC_ERROR`.
- Standalone legacy callers & G4 handoff: kiểm chứng `run_self_correction_loop`, `create_control_pipeline_runnable`, `execute_budgeted_verification_query` (fail-closed `binding_invalidated` khi lệch session/owner/role), `analyze_collected_evidence` propagate `BudgetExhaustedError`, và chuỗi nối `G2 context -> G3 reservation -> approval/restart -> G4 stub`.
- 4 regression tests public-boundary cho External Codex CR R1 (`G3-CR-01`–`G3-CR-04`):
  - `test_g3_cr01_sync_supervisor_enforces_deadline_and_discards_late_answer` (`tests/agents/test_analysis_budget.py`): sync agent & sync preflight overrun dưới `BudgetClock` giả lập trả `TIMEOUT` / `active_time_exhausted`, bỏ đáp án muộn và ghi `late_results_discarded >= 1`.
  - `test_g3_cr02_multiple_direct_plans_enforce_three_task_cap_and_single_initial_gen` (`tests/agents/test_analysis_budget.py`): 4 lượt `DIRECT` liên tiếp chia sẻ ngân sách buộc plan thứ 4 `SKIPPED` (`PARTIAL`, `task_budget_exhausted`, 3 task / 3 SQL) và 2 lần gọi `is_retry=False` cùng `(plan_id, task_id)` ghi `task_retry_counts=1`, `task_generation_counts=2`.
  - `test_g3_cr03_async_supervisor_timeout_mid_second_task_preserves_first_task_partial` (`tests/agents/test_analysis_budget.py`): DuckDB thực ở bước 1 được giữ nguyên dạng `PARTIAL` (`budget_terminal_reason="active_time_exhausted"`) khi `arun_supervisor` timeout ở bước 2.
  - `test_g3_cr04_approval_timeout_after_prior_task_success_persists_partial_turn_and_context_head` (`tests/test_resource_approval_phase2.py`): `/api/v1/query/approve` timeout ở task 2 sau khi task 1 đã `SUCCESS` trả `status="TIMEOUT"`, persist `turn.status="PARTIAL"` (`is_partial=True`), giữ artifact & data task 1 và giữ `turn_id` trong `scope_state.eligible_heads`.
- 2 regression tests bổ sung cho External Codex CR R2 (`G3-CR-02` `MULTI_STEP` & `G3-CR-05`):
  - `test_g3_cr02_multistep_backend_mints_plan_ids_dedupes_tasks_and_preserves_resume` (`tests/agents/test_analysis_budget.py`): 4 lượt `MULTI_STEP` trả cùng `plan_id="plan_1"`, `task_id="task_1"` nhận 4 UUID backend riêng biệt và chặn task 4 với `task_budget_exhausted`; plan có task ID trùng/không chuẩn (`["task_1", "task_1", "step_c"]`) được chuẩn hóa thành `["task_1", "task_2", "task_3"]` kèm remap `depends_on` không chu trình; resume plan bảo toàn `plan_id` và không đếm lại `task_1`.
  - `test_g3_cr05_detached_old_worker_cannot_overwrite_new_execution_progress` (`tests/agents/test_analysis_budget.py`): tái hiện đúng chuỗi `Event` 5 bước trên `session_id` dùng chung: worker A timeout tách nền (`old_budget.is_terminal=True`), execution B lưu `[{"n": 2}]`, worker A kết thúc muộn bị từ chối checkpoint (`get_late_checkpoint_discard_count >= 1`, `old_budget.late_results_discarded >= 1`), tiến độ execution B giữ nguyên `PARTIAL` `[{"n": 2}]`, đồng thời bằng chứng hợp lệ trước timeout của execution bị detach vẫn đọc được bình thường.

---

## 5. Live Evaluation History (`outputs/self-service-analytics/gate-3/`)

Toàn bộ live run chạy bằng `--route full --live --output-dir outputs/self-service-analytics/gate-3` với storage/warehouse copy cô lập của harness G0:

| Run ID | Fingerprint | Label / Phạm vi | Trạng thái & Telemetry thực tế |
| --- | --- | --- | --- |
| `20261206T170753Z-76d371da` | Pre-live G3 | `gate-3-budget-preflight` (`--preflight`) | Exit `0`, `capture_status="captured"`, `oracle_status="passed"`, `integrity_status="passed"`, `cleanup_status="passed"` |
| `20261206T170808Z-0a65dadb` | `a4fb7763...` | `gate-3-budget` (Run 1 diagnostic) | `capture_status="worker_error"` (phát hiện `TypeError: 'stop_when_budget_exhausted_sync' object is not callable`, đã sửa bằng `_budget_exhausted_middleware_jump()`) |
| `20261206T171638Z-d49d60b2` | `8a4b35bc...` | `gate-3-budget` (Full DEV-01..12) | **Exit `0`**, `capture_status="captured"`, **`oracle_status="passed"`**, **`integrity_status="passed"`**, **`cleanup_status="passed"`**, `provider_errors_total=0`, `provider_fallback_events_total=0`, `provider_warnings_total=13`: `DEV-06`, `DEV-11` `CLARIFICATION_REQUIRED` (`0` SQL); 10 ca còn lại `COMPLETED`, toàn bộ numeric oracle khớp |
| `20261207T020157Z-a5e45928` | **`4acfba78...`** | `gate-3-budget` (Full DEV-01..12 trên code cuối) | **11/12 `captured`** (`DEV-01`..`DEV-11`: `DEV-02`, `DEV-06`, `DEV-11` `CLARIFICATION_REQUIRED`; `DEV-01`, `DEV-03`–`DEV-05`, `DEV-07`–`DEV-10` `COMPLETED`), `oracle_status="passed"`, `integrity_status="passed"`, `cleanup_status="passed"`; **`DEV-12` gặp `GoogleRateLimitError` tại `PreflightGatekeeper`** (`capture_status="worker_error"`, `provider_errors_total=1`, `provider_fallback_events_total=0`, giữ nguyên raw evidence và fail-closed đúng quy tắc) |
| `20261207T020730Z-ce821df2` | `4acfba78...` | `gate-3-budget-dev12-retry` (`--case-ids DEV-12`) | **Exit `0`**, `capture_status="captured"` (`DEV-11` `CLARIFICATION_REQUIRED`, `DEV-12` `COMPLETED`, `attempts=2`, `probes=2`, `duration_ms=12281.0`, `numeric_verdicts=['pass']`), `oracle_status="passed"`, `integrity_status="passed"`, `cleanup_status="passed"`, `provider_errors_total=0`, `provider_fallback_events_total=0` |
| `20261207T032017Z-873132e7` | **`c9b1a429...`** | `gate-3-cr-remediation` (Full DEV-01..12 trên code cuối) | **10/12 `captured`** (`DEV-01`, `DEV-03`–`DEV-04`, `DEV-07`–`DEV-10` `COMPLETED`; `DEV-02`, `DEV-06` `CLARIFICATION_REQUIRED`; **`DEV-05` `PARTIAL`** với `sql_dispatched_count=5`, `terminal_reason="sql_budget_exhausted"`, giữ 2 task `COMPLETED` hợp lệ + fallback `ResponseSynthesizer` khi `GoogleRateLimitError`), `oracle_status="passed"`, `integrity_status="passed"`, `cleanup_status="passed"`; **`DEV-11`, `DEV-12` gặp `GoogleRateLimitError` tại `PreflightGatekeeper`** (`capture_status="worker_error"`, `provider_errors_total=2`, `provider_fallback_events_total=2`, giữ nguyên raw evidence và fail-closed) |
| `20261207T032558Z-d4fc7aea` | `c9b1a429...` | `gate-3-cr-remediation-retry` (`--case-ids DEV-05 --case-ids DEV-12`) | **Exit `0`**, `capture_status="captured"` (`DEV-05` `COMPLETED`, `tasks=2`, `sql=2`, `duration_ms=20781.0`; `DEV-11` `CLARIFICATION_REQUIRED`; `DEV-12` `COMPLETED`, `tasks=1`, `sql=1`, `duration_ms=11860.0`, `numeric_verdicts=['pass']`), `oracle_status="passed"`, `integrity_status="passed"`, `cleanup_status="passed"`, `provider_errors_total=0`, `provider_fallback_events_total=0` |
| `20261207T040223Z-9ffa9285` | **`5b2de530...`** | `gate-3-cr2-remediation` (`--case-ids DEV-05 --case-ids DEV-12` trên code cuối) | **Exit `0`**, `capture_status="captured"` (`DEV-05` `COMPLETED`, `tasks=3`, `sql=3`, `duration_ms=23937.0`, UUID `plan_id` backend `128b2950-b316-40fc-937f-95ead99c23a8`; `DEV-11` `CLARIFICATION_REQUIRED`; `DEV-12` `COMPLETED`, `tasks=1`, `sql=1`, `duration_ms=11250.0`, `numeric_verdicts=['pass']`), `oracle_status="passed"`, `integrity_status="passed"`, `cleanup_status="passed"`, **`provider_errors_total=0`**, `provider_fallback_events_total=0` |

*Lưu ý về nguồn provider:* Trên `c9b1a429...`, run đầy đủ `20261207T032017Z-873132e7` vừa ghi nhận trung thực lỗi quota `GoogleRateLimitError` ở cuối batch (`DEV-05` synthesizer fallback, `DEV-11`/`DEV-12` preflight), vừa chứng minh trực tiếp hành vi live của Gate 3 trên `DEV-05` (`PARTIAL` giữ kết quả hợp lệ khi chạm ngưỡng 5 SQL). Run `20261207T040223Z-9ffa9285` trên fingerprint cuối `5b2de530...` xác nhận `MULTI_STEP` `DEV-05` và chuỗi `DEV-11` -> `DEV-12` đạt `capture_status="captured"`, `provider_errors_total=0`, `oracle_status="passed"`. Toàn bộ `provider_warnings_total` còn lại chỉ là cảnh báo AFC nội bộ chuẩn của `google-genai`.

---

## 6. Independent & External Code Review (Internal R1–R2 -> Codex CR R1–R2 -> Internal R4 `APPROVE`)

- **Reviewer nội bộ độc lập (read-only `research` agent):** [Gate 3 Code Reviewer](conversation://466c61cf-bece-4ebc-b712-27d3a5dc37b8).
- **Review ngoài từ Codex (Đợt 2 — [gate-3-code-review.md](../code-review/gate-3-code-review.md) Mục 5) trên `c9b1a429...`:** Xác nhận `G3-CR-01`, `G3-CR-03`, `G3-CR-04` và nhánh `DIRECT` của `G3-CR-02` đã xử lý; nêu 2 phát hiện `[P2]` còn lại (đã khắc phục toàn bộ trên `5b2de530...`):
  1. **`G3-CR-02` (`MULTI_STEP` branch) [P2]:** `generate_analysis_plan()` giữ `plan_id` từ model structured output khiến các plan `MULTI_STEP` độc lập đụng key `plan_1:task_1` và vượt trần 3 task. -> **Đã sửa** bằng deep-clone output, **cấp mới UUID `plan.plan_id` từ backend** trong `src/agents/analytics/planner.py`, `_normalize_generated_plan_tasks` dedupe toàn bộ `task_id` trùng/lệch chuẩn & remap `depends_on` không chu trình, propagate `BudgetExhaustedError`, chuẩn hóa `next_task` ở `evidence_node` và khóa `task.plan_id` ở `executor_node` (`src/agents/analytics/nodes.py`), đồng thời dùng `canonical_budget_task_key` cho `task.retry_count` ở `task_executor.py:460` (đóng note Minor Vòng 3).
  2. **`G3-CR-05` [P2] Checkpoint từ worker cũ/detached ghi đè tiến độ lượt mới:** `checkpoint_session_analytics_progress` lưu 1 entry theo `session_id` nên worker đồng bộ quá hạn thoát muộn có thể ghi đè tiến độ execution mới trong cùng session. -> **Đã sửa** bằng `_execution_store` khóa `(session_id, execution_id)`, `_active_execution_by_session`, `_closed_or_superseded_executions` (`activate_session_execution`, `mark_execution_detached`, `get_late_checkpoint_discard_count`) trong `src/utils/session_context.py`, kiểm tra quyền ghi atomic dưới `_lock` và ghi nhận `record_late_result_discarded` ngoài `_lock` (tránh lock-order inversion), gắn lifecycle hooks vào `supervisor.py`, `analytics/graph.py`, `analytics/nodes.py` và `query_budget.py` mà vẫn giữ nguyên `SUCCESS` evidence trước timeout của chính execution bị ngắt.
- **Vòng 4 (`5b2de5303406cbcd36838fa562997586ad292acd6ff11f99c8b80e44e71c771b`) — `Ready to proceed: Yes` (`APPROVE`):**
  - Reviewer độc lập kiểm tra toàn bộ `G3-CR-02` `MULTI_STEP`, `G3-CR-05`, note Minor Vòng 3, 2 regression tests mới (`47/47` `--group gate3`), và xác nhận **0 Critical, 0 Important, 0 Minor**.

### Tóm tắt Codex CR Đợt 1 (`G3-CR-01`..`G3-CR-04`) -> Vòng 3 (`c9b1a429...`)

- **Review ngoài từ Codex (Đợt 1 — [gate-3-code-review.md](../code-review/gate-3-code-review.md)) trên `4acfba78...` (`4` phát hiện `G3-CR-01`..`G3-CR-04`, đã xác minh đúng và khắc phục toàn bộ):**
  1. **`G3-CR-01` [P1] Sync Supervisor thiếu per-call deadline & late-result discard:** `_run_supervisor_impl` gọi sync `evaluate_input_preflight` và `active_agent.invoke` không qua deadline wrapper. -> **Đã sửa** bằng `_raise_if_overrun_or_late` + `run_with_budget_deadline_sync` (`ThreadPoolExecutor(max_workers=1)` + `contextvars.copy_context().run`, kiểm `remaining_active_seconds <= 0.0` trước & sau call) tại `query_budget.py` và bọc cả 2 call trong `src/agents/supervisor.py`.
  2. **`G3-CR-02` [P2] Key ngân sách task chỉ dùng `task_id` & cho phép reset `is_retry=False`:** Đa plan `DIRECT` cùng sinh `task_1` không chạm trần 3 task; gọi lại cùng `(plan_id, task_id)` với `is_retry=False` không đếm retry. -> **Đã sửa** bằng `canonical_budget_task_key(task_id, plan_id=None)` (`"{plan_id}:{task_id}"`), truyền `plan_id` từ `nodes.py` / `task_executor.py`, và ép `effective_is_retry = is_retry or (prior_gens > 0)` trong `begin_sql_generation`.
  3. **`G3-CR-03` [P2] Timeout giữa multi-step làm mất artifact bước trước khi trả `PARTIAL`:** Timeout xảy ra khi `presentation_node` chưa kịp tổng hợp khiến `_budget_exhausted_supervisor_result` trả mảng kết quả rỗng. -> **Đã sửa** bằng `get_session_analytics(..., execution_id=...)` và `checkpoint_session_analytics_progress(...)` theo `execution_id` trong `src/utils/session_context.py`, checkpoint từng bước tại `analytics/nodes.py` & `analytics/graph.py`, và dựng `PARTIAL` `response_package` / `output_artifacts` trong `src/agents/supervisor.py`.
  4. **`G3-CR-04` [P2] Timeout/lỗi ở HITL continuation ghi đè turn thành `FAILED` làm rơi kết quả bước 1:** Khi task 2 chờ duyệt bị timeout/lỗi hậu kiểm tra, `continue_approval` trả `FAILED` thay vì giữ artifact hợp lệ của task 1 dưới dạng `PARTIAL`. -> **Đã sửa** bằng `_validate_restored_artifacts_rbac`, `_record_partial_continuation` và thống nhất các nhánh lỗi sau validation tại `src/api/resource_approval.py` (`pending.status = "FAILED"`, response continuation giữ status thực ví dụ `"TIMEOUT"`, còn turn lưu `status="PARTIAL"`, `is_partial=True` để tiếp tục tái sử dụng ở `ELIGIBLE_CONTEXT_STATUSES`).
- **Xử lý bổ sung ghi chú Minor Vòng 2:** Thêm `extract_user_budget_binding(user_context, settings)` chuẩn hóa `.role.value` và `policy_max_bytes` cho toàn bộ 6 điểm `"standalone"` fallback (`analytics/nodes.py`, `analytics/graph.py`, `control_pipeline/builder.py`, `self_correction.py`).
- **Vòng 3 (`c9b1a42953c4ce42e659f62001dad0cf9969a8de5fe2231d973b96e5163e43d4`) — `Ready to proceed: Yes` (`APPROVE`):**
  - Reviewer độc lập kiểm tra toàn bộ `G3-CR-01`..`G3-CR-04`, 4 tests hồi quy mới (`45/45` `--group gate3`), và xác nhận **0 Critical, 0 Important, 1 Minor non-blocking** (`src/agents/analytics/task_executor.py:460` tra `task.retry_count` hiển thị theo bare `task.task_id` dù biến dự phòng `attempt` đã đúng trên luồng thực thi và logic chặn dùng canonical key).

### Tóm tắt Vòng 1 -> Vòng 2 (Lịch sử trước Codex CR)

- **Reviewer độc lập (read-only `research` agent):** [Gate 3 Code Reviewer](conversation://466c61cf-bece-4ebc-b712-27d3a5dc37b8).
- **Vòng 1 (`8a4b35bc...`) — `Fixes needed`:** 0 `Critical`, **3 `Important`**, **8 `Minor`**, và **3 khoảng trống test**:
  1. *(Important #1)* `arun_with_budget_deadline` trong `query_budget.py` đè nhãn `cleanup_incomplete` thành `late_results_discarded` / `TIMEOUT`; `execute_node` thiếu check `connector.is_quarantined` sau semantic probe. -> **Đã sửa**, và test integration mới còn phát hiện + vá thêm lỗi `NoneType` trong `_map_pipeline_status` của `task_executor.py`.
  2. *(Important #2 & Minor #5)* `run_self_correction_loop`, `create_control_pipeline_runnable` và `run_control_pipeline` thiếu standalone budget / ContextVar binding + retry clamping `<= 3`. -> **Đã sửa** ở `self_correction.py` và `control_pipeline/builder.py`.
  3. *(Important #3)* `analyze_collected_evidence` và `ResponseSynthesizer._synthesize` nuốt `BudgetExhaustedError` trong `except Exception:`. -> **Đã sửa** bằng `except BudgetExhaustedError: raise`.
  4. *(Minor #1–#4, #6–#8 & Test Gaps #1–#3)* Xóa block trùng trong `task_executor.py`, gán `stopped_reason` khi `SEMANTIC_ERROR` hết retry, gọi `release_sql_attempt` khi HITL provenance fail tại `executor_node`, tránh chèn trùng `PARTIAL` `CalloutArtifact` tại `presentation_node`, bọc toàn bộ continuation sau `bind_query_budget` trong một `try...finally` ở `resource_approval.py`, truyền đầy đủ cờ AST ở `decide_sql_run`, đồng bộ `tests/agents/test_self_correction.py` + đăng ký vào `--group gate3`, và bổ sung 4 tests mới vào `tests/agents/test_analysis_budget.py`.
- **Vòng 2 (`4acfba7815002d1e901f8da5c08dbc2ed50fd5acb7328eb5350cf2ed7087b4fb`) — `Ready to proceed` (`APPROVE`):**
  - Reviewer xác nhận **0 Critical, 0 Important** trên toàn bộ chuỗi callers/persistence/timeout/quarantine/CAS/tests.
  - **1 Minor note non-blocking còn lại (để đồng bộ ở đầu G4 mà không làm thay đổi fingerprint `4acfba78...` đã duyệt):** 6 điểm tạo `"standalone"` fallback (`analytics/nodes.py:104-107, 214-217`, `analytics/graph.py:221-224`, `control_pipeline/builder.py:210-211, 415-418`, `self_correction.py:86-87`) dùng `str(getattr(user_context, "role", ...))` (ra `"UserRole.ANALYST"` thay vì `.value` `"Analyst"`) và `max_bytes_limit` (thay vì `user_context.max_cost_bytes` / `settings.max_bytes_scanned`). Không ảnh hưởng RBAC/Cost Guard thực thi và không chạm API/Supervisor/TaskExecutor/SQLRun vốn đã truyền đúng `.role.value` và `max_cost_bytes`.

---

## 7. SHA-256 Fingerprints & Khả năng Rollback

- **Python Code Fingerprint cuối (`_code_fingerprint()`):** `5b2de5303406cbcd36838fa562997586ad292acd6ff11f99c8b80e44e71c771b` (`clean_tree=True`).
- **Tài nguyên bảo toàn (unchanged):**
  - `data/tpch.duckdb`: `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`
  - `evals/datasets/self_service_development_vi.json`: `7a397a2252e719d773ee469b31312de37f488cb396524628bca0f455efecca02`
  - `evals/datasets/self_service_holdout_vi.json`: `c36be2d569b6b0062ee3283054f36e7018c7d3c68c0ad06551a77e18298bbeb7`

<details>
<summary>Bảng SHA-256 từng tệp mã nguồn & kiểm thử Gate 3 trên snapshot 5b2de530...</summary>

| Tệp | SHA-256 |
| --- | --- |
| `.env.example` | `45544edaae922391a1ac05e2420c22bd39ba05207321a29393d7e7ecaeaebd12` |
| `src/config.py` | `7b58bb9a57ec0848d0f60384092a335011bc987d257fed58af404d188f61aaec` |
| `src/models/analysis.py` | `9327874b614361ea8f90a95c52c45eda2864f4ee6e772a4b29e7388a98d1ee87` |
| `src/models/artifacts.py` | `066ce45a441f05bb94e005272c317b7c2868f87b0bb2f4baed023f676e6fe60c` |
| `src/models/state.py` | `51ef69710a18a127c2fba309a95333c43254d71e611447fc1023799184d977c9` |
| `src/models/api_schemas.py` | `233915ecc06836e1632f2de54f1c1f555d620ed5bd80700fa4674d06f645bde1` |
| `src/agents/analytics/query_budget.py` | `2bd710e840687fe9f2f15636291b1a30241ab7896896d370bda354bd2a0469e3` |
| `src/agents/analytics/planner.py` | `689bb88bcc6c5aba11aca01f8504b4b9fff72dfa432cf746eae61a04203d9b8f` |
| `src/agents/analytics/task_executor.py` | `56838dacec6165fae4fbd74df5bd91393195f82204ef1389ff9e4a286d861d8e` |
| `src/agents/analytics/nodes.py` | `42573022db8acc00cc9a5bcc1f3c6407352f29e9d2f99b36da75b3cc148ea376` |
| `src/agents/analytics/graph.py` | `e42c1e9e88d640a769d883ca1afb7c468b3850d4ee18ef6c84abd3451a41f0f0` |
| `src/agents/analytics/semantic_validator.py` | `2093b39cb467827844ed6b9a2605ad71e249a263e72437531d1466f0722e17a3` |
| `src/agents/analytics/evidence_analyzer.py` | `48efa988c18b6c03911f556fd5a0992146e46291e006c4350864d1f30471e2d0` |
| `src/agents/analytics/response_synthesizer.py` | `45b65ea0678e323bd98926f173c89d2c1a6a5904daf520f2b416c9ec152cccbf` |
| `src/agents/control_pipeline/nodes.py` | `39df2aa117fe005e7e40c99474929244ee11904c8344c9f07d06072c531495a9` |
| `src/agents/control_pipeline/builder.py` | `e9017eea3d292a2730857c0ac3232ea8f196810e6d1a37fc1df1325f43fe119a` |
| `src/agents/control_pipeline/diagnostic.py` | `f815eab09c1296c55528ad3ae82c7c4c2eb8d8f05870172f449a44599f98c745` |
| `src/agents/control_pipeline/pending_store.py` | `b4f8317df896c1c1e7c54716197e1b9141970a804c539d4ed9f749c376efcfea` |
| `src/agents/supervisor.py` | `adbeffbf0f58d7bffc3d608d90394963d358ea8747ecd1993445c3b5e3c2dd83` |
| `src/agents/sql_generator.py` | `27bd857a0ba33c86ecb21d63d77fe9f4863ac80a9eae426cc018e5d873ff6bd2` |
| `src/agents/self_correction.py` | `2e708d6806ccb5a26e3b00b9bb740566bbe0ce64317a15d5bcfc69560d3c3328` |
| `src/agents/preflight_gatekeeper.py` | `2db7d6d3fa812fb7b6102eafe31eebb00e1cbcca3b1837d5b9eed7239d78a4b5` |
| `src/services/llm_service.py` | `500702bcadcbabc5ca09decf70a33a7f86aab2471f6a967ade5d685779b5853d` |
| `src/utils/db_connector.py` | `d807dad0179b3c80b260daf338011d185a16876ee262b8d23f230073d08f27cf` |
| `src/utils/session_context.py` | `367fa76f6212fadec20005107d064859657a2a4451a29eb6eb68a05f079858dc` |
| `src/utils/turn_trace.py` | `650bcfa89fdd58360170c7e5aecdb8ba41d6f3209e750a6b29af2688171472ee` |
| `src/utils/response_assembler.py` | `cccbdcac2a528dd00658d1f7aa8da9cba896d8cb4941fc274bb6abf0e5c4bd41` |
| `src/utils/response_projection.py` | `ce9f7da147486d258b64f2bf9643aa758b6e217b1aad95293901e0e7644b68be` |
| `src/database/models.py` | `997fa539f20328ad3d456a48c7890e82e8ffcf5728bafa1876cadfbdd6ed0836` |
| `src/database/session.py` | `fdf495019cbd32d520bcb56348cf549daa38a12fc26ed6acc22e740df853798c` |
| `src/api/resource_approval.py` | `02f3db3744cefb9e1e2cb396abfbaa1b231005982730c475c21248735990d5b6` |
| `src/api/conversation_turns.py` | `3f509b7a877610eb236bc0f6ab55a0fc82a65d1149b9c56e59976d656e897c2b` |
| `src/api/analysis_context.py` | `4171509c7979dec20bc0564c4cc55460d394178e48ae37c8aab5dbab55bd15e9` |
| `src/api/routes/query.py` | `6b3595dc9ea9d21ddc8c7223355e0351e0827589ef22e4bfacbc864f4aac583d` |
| `src/api/routes/sql_runs.py` | `48a4c21e9ae339be09ccb381cf044edaa809ef5d3846de8424487a821f6b4e37` |
| `scripts/test_agent.py` | `205e4304b24a1daa03a5619829f155e2be1da6595230e4bb94e6b42907f8a991` |
| `scripts/run_chat_first_backend.py` | `7783fdc302f9464c7406465ab7d4ecd5dee065e384e3e88eb92a4dcffc169159` |
| `tests/agents/test_analysis_budget.py` | `edf0bb49e8710d71357f624ab32a5d88354ff306a08ee6897a64bbc20ffd8ad3` |
| `tests/agents/test_self_correction.py` | `674135e6a1aee00d84ea186c9fdee7f2a1c1e658fa4aefade380db55761db6dc` |
| `tests/test_resource_approval_phase2.py` | `b37910ff6fa9b17780dffc545de24902e00e5112530eac3314deb1b3c944bc39` |

</details>

- **Rollback & Schema Versioning:** `AnalysisQueryBudget` (`budget_version=1`) và pending snapshot (`snapshot_version=1`) giữ tương thích tiến theo schema mới; mọi pending/run legacy thiếu budget version đều fail-closed (`LEGACY_BUDGET_UNVERIFIED`) không chạy unbudgeted. Khi rollback không được dùng worker cũ không hiểu `budget_version=1`/`dispatch_record` để phục hồi pending của version mới.

---

## 8. Bàn giao cho Gate 4 (`G4`)

- **API nhận sẵn từ G3:** `execute_budgeted_verification_query` và `aexecute_budgeted_verification_query` trong `src/agents/analytics/query_budget.py` bảo đảm mọi truy vấn đối soát/lấp bằng chứng/replan của G4 tiêu thụ **chung** trần `3 task / 5 data SQL / 120s active time / 3 retry` và kế thừa ràng buộc `session_id` / `owner_user_id` / `role`.
- **Trạng thái review sạch 0/0/0:** Toàn bộ các ghi chú Minor từ Vòng 2–Vòng 3 đều đã được xử lý triệt để (`extract_user_budget_binding` và `canonical_budget_task_key` tại `task_executor.py:460`), Vòng 4 đạt **0 Critical / 0 Important / 0 Minor**.
