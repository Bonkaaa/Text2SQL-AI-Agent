# Gate 4 — Implementation & Verification Report (G4-T0..G4-T6)

**Status:** `APPROVE — GATE 4 DEVELOPMENT SCOPE` — Final candidate `b6e8c3f55ace265966dbaaf502d0f6d85c8ab2943ccd42bf557d0878c73b4135` passed the full local harness and targeted live smoke for both required demos. Independent reviewer approved the final remediation diff; see [review mục 19](../code-review/gate-4-code-review.md#19-final-follow-up-review--unverifiable-headlines-and-completion-notices). Repeat coverage for all 12 development cases was accumulated on the immediately preceding fingerprint `4a7793b4...`; the final fingerprint was live-smoked on DEV-01/DEV-05, not rerun across all 12. G5/G6 and holdout remain outside this approval.
**Date:** 2026-12-10  
**Branch / Base Commit (pre-G0/G1/G2/G3/G4):** `codex/chat-first-baseline` / `82573df39bda285f69027b8fe76e79da55f70290`  
**Input G3 Fingerprint:** `5b2de5303406cbcd36838fa562997586ad292acd6ff11f99c8b80e44e71c771b`  
**Current Gate 4 Python Fingerprint (`_code_fingerprint()`):** `b6e8c3f55ace265966dbaaf502d0f6d85c8ab2943ccd42bf557d0878c73b4135` *(dirty=`True`; final live smoke uses this fingerprint)*  
**Scoped Gate 4 33-File Manifest SHA-256 (sorted `path  sha256` lines, UTF-8/LF; loại trừ `self_service_holdout_vi.json`):** `8f7503743d69089218dd41352b2a2e01cae8b205d7a2c28e5ae0306f6a6e2b0d`  
**Warehouse SHA-256 (`data/tpch.duckdb`):** `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` *(không đổi)*  
**Plans & Handover Inputs:** [Gate 4 Implementation Plan](../plan/gate-4-implementation-plan.md), [Self-Service Analytics Generalization (§4.3, §4.4, §G4, §8)](../../plans/self-service-analytics-generalization.md), [Remediation Plan (§8–§9)](../plan/remediation-implementation-plan.md), [Gate 0 Known Issues (K01–K06)](gate-0-known-issues.md), [Gate 3 Report](gate-3-report.md), [Gate 3 Codex Code Review](../code-review/gate-3-code-review.md)

---

## 1. Tóm tắt hoàn thành & Ranh giới Gate 4

- Gate 4 (`T0`–`T6`) hoàn thiện luồng phân tích khép kín chung:
  **`requirements → plan → SQL → verification → facts → completion → response`**
  trên toàn bộ các đường chạy (`DIRECT`, `MULTI_STEP`, sync/async `Supervisor`, CLI `scripts/test_agent.py`, và HITL approval/resume). SQL chạy thành công không còn mặc định đồng nghĩa `COMPLETED`: hệ thống chỉ trả `COMPLETED / answer` khi mọi `requirement` thiết yếu có bằng chứng hợp lệ đã đối soát; còn thiếu phần thiết yếu giữ `PARTIAL / partial`, thiếu toàn bộ nguồn giữ `PARTIAL / insufficient_data`, thiếu scope giữ `CLARIFICATION_REQUIRED`, filter hợp lệ 0 dòng trả `no_data`, và lỗi an toàn/kỹ thuật giữ `SECURITY_BLOCKED` / `ERROR` / `EXECUTION_FAILED`.
- **Bảo toàn trọn vẹn trần Gate 3 & Guardrails:**
  - Giữ cố định trần backend: **3 task / 5 data SQL dispatch / 120.0 giây active time / tối đa 3 retry mỗi task**.
  - Mọi truy vấn kiểm chứng bổ sung / roll-up dùng chung `execute_budgeted_verification_query` và `aexecute_budgeted_verification_query` trong `AnalysisQueryBudget` của turn.
  - Giữ nguyên `SELECT`-only, AST/RBAC/cost/audit, session isolation, durable execute-once, deadline, quarantine connector, partial checkpoint và chống late worker ghi đè execution mới.
- **Ranh giới phạm vi:** Không triển khai UI/SavedAnalysis của Gate 5, không chạy/mở/tune trên `evals/datasets/self_service_holdout_vi.json` (Gate 6), và không commit/push/tag hay chia commit.

---

## 2. Kiến trúc triển khai theo T0–T5 & Xử lý K01–K06

### 2.1. T0–T1 — Hợp đồng dữ liệu, Planner tách lớp `PlanDraft`, và Missing-Source Detection
- **Schema & Versioning (`src/models/analysis.py`, `src/models/artifacts.py`, `src/models/state.py`, `src/models/api_schemas.py`, `src/frontend/types/api.ts`):**
  - Bổ sung `PlanTaskDraft`, `PlanDraft` (`extra="forbid"`, loại bỏ hoàn toàn runtime artifact, budget, role, owner và source hash khỏi provider schema).
  - Bổ sung `VerificationFinding`, `VerifiedFact`, `ArtifactCoverageLineage`, `RequirementVerdictRecord`, `PremiseCheckResult`, `AnalysisVerification` (`schema_version=1`), `response_type`, `unavailable_reason`, `missing_sources` và `verification` tùy chọn.
  - Frontend chỉ cập nhật tối thiểu hợp đồng type (`src/frontend/types/api.ts`) cho `response_type` và `verification`, không mở phạm vi UI G5.
- **Planner & Intent (`src/agents/analytics/planner.py`, `src/agents/analytics/intent.py`, `src/agents/preflight_gatekeeper.py`, `src/agents/prompts/*.py`):**
  - Backend cấp `plan_{uuid}` / `task_{uuid}`, kiểm tra `requirement_refs` và DAG phụ thuộc `depends_on_indices`, giữ identity khi checkpoint/resume và bảo toàn 2 regression cuối G3.
  - Bổ sung `MISSING_SOURCE_CONCEPTS` và tách đường thiếu nguồn khỏi đoán bảng/cột TPC-H không tồn tại; provider/schema failure trong planner ghi trace và fallback 1 task vẫn bắt buộc đi qua `verification` + `completion` (không mặc định `satisfied`).
  - Tránh gán ngầm `top_n=1` cho câu hỏi so sánh/contribution đa chiều; bounded transient retry khi `llm is None` cho Pre-flight/Supervisor.

### 2.2. T2 — Verification trước thực thi (`src/agents/analytics/verification.py` & `task_executor.py`)
- Xây dựng `verify_sql_pre_execution` dùng AST `sqlglot` + metadata G1, trả `PreExecutionVerificationResult` gồm findings có `code`, `severity`, `requirement_refs`, `proof_level`, `repair_hint` và `column_unit_overrides`:
  - Kiểm tra công thức chỉ số (`net_revenue`, `revenue_with_tax`, `gross_revenue`, `inventory_value`, `late_delivery_rate`, `average_order_value`, `order_count` fanout) — chấp nhận đồng thời `net_revenue` + `total_tax` (trừ khi nhân `(1 + l_tax)`) và CTE AOV 2 tầng theo grain đơn hàng (`GROUP BY o_orderkey` + outer `AVG`).
  - Kiểm tra date role, bounds, cohort parity giữa kỳ baseline/focal, scope filters, `NULLIF` chống chia 0, sample floor (`HAVING`), `GROUP BY` (chỉ kiểm `has_outer_group_by` cho truy vấn đơn không phân nhóm để không reject CTE trung gian), hướng sắp xếp (`WRONG_SORT_DIRECTION`), metric sắp xếp (`WRONG_SORT_METRIC` qua `_resolve_order_by_expression` và `_is_sort_expr_mismatch` gồm cả `ORDER BY <pos>` / alias CTE, `K02`), thiếu `ORDER BY` khi có `top_n` (`MISSING_SORT_ORDER`), `RANKING_ROUNDED_EXPRESSION`, và giới hạn `LIMIT`.
  - Chấp nhận SQL tương đương (`SUM(CASE...)`, `FILTER`, CTE, alias, `NULLIF`, `ROUND` trình bày); SQL phức tạp ngoài mẫu được phân loại `unverifiable` (vẫn cho thực thi, không tự cấp `verified` và không reject nhầm).
  - DDL/DML/PII giữ fail-closed pass-through ở 0 retry tại Control Pipeline; mâu thuẫn chứng minh được gửi làm feedback trong trần `MAX_RETRIES = 3`.

### 2.3. T3 — Post-execution Verification, Precision, Rollup & `VerifiedFact`
- Xây dựng `verify_post_execution_sync` / `verify_post_execution` trong `src/agents/analytics/verification.py` và bảo toàn typing trong `artifact_context.py`:
  - Lưu `VerifiedFact` có `canonical_value`, `display_value`, `numeric_type`, `scale`, `display_scale`, `unit`, `entity_key`, `rank`, `is_tied_rank`, `metric_version`, provenance (`task_id`, `attempt_id`, `artifact_key`, `sql_hash`, `context_hash`, `source_fingerprint`), `verdict`, và `derivation_inputs`.
  - Giữ precision G1 end-to-end (`Decimal` / chuỗi decimal chuẩn): không backfill `verified` cho payload float legacy; tiền `ROUND_HALF_UP` 2 chữ số; tỷ lệ lưu `scale=4` / hiển thị `2` chữ số và kiểm dung sai khi SQL nhân `100.0` trước `ROUND(..., n)`; baseline/mẫu số `0` đánh dấu `is_undefined=True` (`undefined_reason="zero_baseline"` / `"zero_denominator"`) thay vì `0%`.
  - Xử lý ungrouped 1-row toàn `NULL` là `no_data_valid`; phân biệt full result vs preview cắt ngắn (`preview_row_cap`); loại bỏ fallback `data[0]` cho KPI đa dòng trong `ResponseSynthesizer._hydrate_artifacts` (`K01`); kiểm `select_verified_fact` từ chối selector rỗng hoặc trùng; gán hạng hòa chuẩn (`1, 1, 3`) cho cả rate và standard grouped ranking; dùng `_metric_fact_presentation` thống nhất cho chỉ số `count` / `quantity` / `currency`.
  - Chứng minh **Additive Partition Rollup** 4 điều kiện (xử lý đúng `LIMIT 1000` mặc định của Control Pipeline trong `_check_rollup_sql_conditions`) và tái sử dụng `aexecute_budgeted_verification_query` trong ngân sách G3 nếu cần tổng hai kỳ.

### 2.4. T4–T5 — Shared Completion, Bounded Replan, Narrative Validator, RBAC & Entrypoints
- **Shared Completion (`evaluate_completion`, `nodes.py`, `graph.py`):**
  - Mọi requirement nhận verdict `satisfied` / `missing` / `unverifiable` / `contradicted` kèm `evidence_refs` và `fact_refs`; `completion_node` cho phép bounded replan khi thiếu bằng chứng và còn budget.
  - `validate_and_reconcile_narrative` kiểm đối chiếu tổng, delta, %, contribution, thứ hạng (`cao nhất`, `thứ hai`...), nhãn kỳ, đơn vị, giới hạn nguồn, premise check (`PREMISE_CONTRADICTED_BY_DATA`), và `next_checks` (loại finding `stage=="narrative"` đã tự sửa khỏi `contradicted_codes`).
- **Tất cả Entrypoints & RBAC Projection:**
  - Hợp nhất qua `verification` + `completion`: `DIRECT`, `MULTI_STEP`, sync/async `Supervisor` (`_reconcile_supervisor_verification_payload` áp dụng đồng nhất cho mọi agent/adapter không phân biệt mock để ngăn lượt `data_analysis` bỏ qua `analytics_subagent` trả `COMPLETED / answer` thiếu `verification`), CLI `scripts/test_agent.py`, và HITL approval/resume (`src/api/resource_approval.py`).
  - `src/utils/response_projection.py`: projection quyền hiện tại từ chối/strip khi `verification` chứa cột bị cấm trong `metric_or_measure` hoặc key/value của `entity_key`, và strip `verification`/`response_type` khi hạ quyền.
  - `src/utils/session_context.py`: bảo toàn đơn điệu `session_context` qua các turn.

---

## 3. Kết quả kiểm thử tự động & rà soát tĩnh (trên fingerprint `2aa30b97...`)

| Kiểm tra | Lệnh thực thi | Kết quả |
| --- | --- | --- |
| Backend Group `api` | `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all` | **121 passed** (`37.71s`) |
| Backend Group `hitl` | *(cùng lệnh `--group all`)* | **35 passed** (`6.59s`) |
| Backend Group `evals` | *(cùng lệnh `--group all`)* | **95 passed** (`2.54s`) |
| Backend Group `gate1` | *(cùng lệnh `--group all`)* | **305 passed** (`50.51s`) |
| Backend Group `gate2` | *(cùng lệnh `--group all`)* | **53 passed** (`15.75s`) |
| Backend Group `gate3` | *(cùng lệnh `--group all`)* | **47 passed** (`15.99s`) |
| Backend Group `gate4` | *(cùng lệnh `--group all`)* | **38 passed** (`12.59s`) |
| **Tổng Backend Harness** | **`--group all`** | **694 passed, 0 failed** (`Inherited canaries and checkout data/ and outputs/ are unchanged`) |
| Ruff Lint | `.venv\Scripts\python.exe -B -m ruff check .` | **Pass** (`All checks passed!`, exit `0`) |
| Git Diff Hygiene | `git diff --check` | **Pass** (exit `0`) |
| Frontend TypeScript | `src\frontend\node_modules\.bin\tsc.cmd -p src\frontend\tsconfig.json --noEmit --incremental false` | **Pass** (exit `0`) |
| Knowledge Graph Sync | `graphify update .` | **Pass** (`6525` nodes, `20660` edges, `269` communities) |

- Bộ kiểm thử `tests/agents/test_analysis_verification.py` (**38 ca tổng hợp**, gồm `5` ca Vòng 1 `G4-R01`..`G4-R05`, `5` ca Vòng 2 `G4-R2-01`..`G4-R2-05`, `6` ca Vòng 3 `G4-R3-01`..`G4-R3-06`, `4` ca Vòng 4 `G4-R4-01`..`G4-R4-04`, `2` ca Vòng 5 `G4-R5-01`..`G4-R5-02`, `2` ca Vòng 6 `G4-R6-01`..`G4-R6-02` kèm bổ sung negative control `DATE_TRUNC('month', ...)` đổi ngữ nghĩa theo `§11.7`, `3` ca Vòng 7 `G4-R7-01`..`G4-R7-03`, `1` ca Vòng 8 `G4-R8-01` kèm chuẩn hóa fixture §4c cho widening ở tử số khi không khóa ở outer `WHERE`, `1` ca Vòng 9 `G4-R9-01`, và **`1` ca hồi quy Vòng 10 mới cho `G4-R10-01`**) bao phủ đầy đủ: mở rộng CTE (`SELECT`/`VALUES`) + bảo toàn `exp.Subquery`, chứng minh đại số `Decimal`, tách riêng `_unwrap_expr` khỏi `_is_lossless_total_cast` + Global Cast/TryCast Audit (`5c`), chứng minh dương tính toàn bộ conjunct & unit-count ở tử số/mẫu số tỷ lệ + cân đối cohort (`_verify_cohort_only_predicate`, `_verify_rate_numerator`, `_verify_rate_denominator`), đánh giá tổng hợp hiệu dụng phép giao `AND` và phân tách `tautology_always`/`tautology_nonnull`/`widening_disjunct`/`is_null_only` theo SQL 3VL (`_is_tautology_always_expr`, `_is_contradiction_always_expr`, `_verify_conjunctive_scope_filter`, `_validate_conditional_predicate_in_agg`, `_verify_cohort_only_predicate`, `_active_cohort_nonnull_cols`), chứng minh toàn bộ toán hạng & cực tính (`eq`/`in`/`neq`/`not_in`) với parity tuyệt đối có/không cột phụ trợ (`returned_lines`/`total_lines`), khóa `unverifiable` (`OVER ()`/`QUALIFY`/`UNION ALL`/`ROLLUP`/`CUBE`/`GROUPING SETS`/operand động/cast chưa chứng minh/`NULL`/subquery/`VALUES`/`tautology_nonnull` trên cột nullable chưa lọc), đối soát thứ hạng & thực thể đa từ theo span dài nhất không chồng lấn, và parity đồng nhất trên sync/async `Supervisor`.

---

## 4. Bằng chứng đánh giá Live (`outputs/self-service-analytics/gate-4/`)

*(Lưu ý minh bạch phạm vi: Toàn bộ 5 bộ live run dưới đây được thu thập ở mốc trước đợt khắc phục Codex Code Review Vòng 1, tức trên code fingerprint **`5ed281124d2eb344f4f27fca2e4db58b5481a4f493c736845cd6c54af2a7d1f5`** với `data/tpch.duckdb` không đổi `c759f7ca...`, và được bảo toàn nguyên trạng không ghi đè; toàn bộ `review.json` giữ `"quality_status": "pending_review"`, `"scores": null`, `"reviewer": null`.)*

| Run ID | Nhãn / Loại | `capture_status` | `oracle_status` | `integrity` / `cleanup` | Provider Events (Events / Err / FB / Warn) | Ghi chú |
| --- | --- | --- | --- | --- | --- | --- |
| `20261207T092908Z-72ed0cee` | Preflight | `captured` | `passed` | `passed` / `passed` | — | Kiểm tra khởi động server & oracle |
| `20261207T092915Z-19e0a9d6` | `gate-4-quality-1` (Repeat 1) | `captured` | `passed` | `passed` / `passed` | `17 / 2 / 0 / 15` | Đủ 12 ca `DEV-01`..`DEV-12`; `reload_http=200` mọi ca |
| `20261207T093449Z-fdceac4f` | `gate-4-quality-2` (Repeat 2) | `captured` | `passed` | `passed` / `passed` | `14 / 1 / 0 / 13` | Đủ 12 ca `DEV-01`..`DEV-12`; `reload_http=200` mọi ca |
| `20261207T101649Z-9b30e30b` | `gate-4-quality` (Repeat 3) | `captured` | `passed` | `passed` / `passed` | `27 / 4 / 10 / 13` | Đủ 12 ca `DEV-01`..`DEV-12`; `reload_http=200` mọi ca; 0 oracle fail |
| `20261207T102455Z-de4d7f26` | `gate-4-variants` (`VAR-01..05`) | `captured` | `passed` | `passed` / `passed` | `17 / 5 / 2 / 10` | Đủ 5 biến thể `VAR-01`..`VAR-05`; `reload_http=200` mọi ca; 0 oracle fail |

### 4.1. Chi tiết từng ca Development (`DEV-01`..`DEV-12`) trên cả 3 repeats (`19e0a9d6`, `fdceac4f`, `9b30e30b`)
- **`DEV-01` (So sánh Q2/1995 vs Q1/1995, tổng/delta/%/segment contribution & next checks):** `COMPLETED / answer / verified` ở **3/3 repeats**; **PASS** cả hai oracle `quarter_totals` và `segment_contribution` ở **3/3 repeats**.
- **`DEV-02` (Supplier late rate 1995, `>= 100` dòng, `l_receiptdate`):** `COMPLETED / answer / verified` ở **3/3 repeats**; **PASS** oracle chính `supplier_late_rate_receipt_date` (`218` dòng đầy đủ) ở **3/3 repeats**.
- **`DEV-03`, `DEV-04`, `DEV-07`, `DEV-08`, `DEV-09`, `DEV-12`:** Đều `COMPLETED / answer / verified` và **PASS** 100% các oracle tương ứng ở cả **3/3 repeats** (`19e0a9d6`, `fdceac4f`, `9b30e30b`).
- **`DEV-05` (Điều tra mở biến động Tháng 4 vs Tháng 3/1995):**
  - Repeat 1 (`19e0a9d6`): `COMPLETED / answer / verified`; `march_april_totals` **pass**, `segment_contribution` **pass**, `region_contribution` **fail** (`result_values_mismatch`).
  - Repeat 2 (`fdceac4f`): `COMPLETED / answer / verified`; `segment_contribution` **pass**, `march_april_totals` và `region_contribution` `not_assessed` (`result_columns_not_mappable`).
  - Repeat 3 (`9b30e30b`): `COMPLETED / answer / verified`; `segment_contribution` **pass**, `march_april_totals` và `region_contribution` `not_assessed` (`result_columns_not_mappable`).
- **`DEV-10` (Số đơn hàng Tháng 3/1995):**
  - Repeat 1 (`19e0a9d6`): hệ thống nhận diện kết quả lệch scope đơn giản (`5` dòng) và giữ trung thực ở `PARTIAL / partial / partial` thay vì báo sai `COMPLETED`; `mar_1995_order_count` **fail** (`result_values_mismatch`).
  - Repeat 2 (`fdceac4f`) & Repeat 3 (`9b30e30b`): `COMPLETED / answer / verified`, `mar_1995_order_count` **pass** (`1` dòng).
- **`DEV-06` & `DEV-11` (Ambiguity / Clarification):** `CLARIFICATION_REQUIRED / clarify` không dispatch SQL ở **3/3 repeats**.

### 4.2. Chi tiết 5 ca biến thể Gate 4 (`20261207T102455Z-de4d7f26`)
- **`VAR-01` (Truy vấn đơn giản, doanh thu tháng 1/1995):** `COMPLETED / answer / verified` (`1` dòng, `jan_1995_revenue` **pass**).
- **`VAR-02` (Kiểm premise sai hướng giảm tháng 5 vs 4/1995):** `PARTIAL / partial / partial` kèm finding `PREMISE_CONTRADICTED_BY_DATA` (`apr_may_1995_totals` `not_assessed` do `result_columns_not_mappable`).
- **`VAR-03` (Doanh thu April so với chỉ tiêu thiếu nguồn):** `PARTIAL / partial`; oracle `apr_1995_revenue` **pass**. Đây là mixed-source case, không phải follow-up.
- **`VAR-04` (Hiệu quả khuyến mãi thiếu nguồn):** `PARTIAL / partial`; raw observations ghi 2 SQL attempts và không có numeric oracle. Kỳ vọng ban đầu là `insufficient_data`, 0 SQL; giữ nguyên sai lệch này cho narrative review.
- **`VAR-05` (Supplier late rate thấp nhất theo ship date, ngưỡng 50):** `COMPLETED / answer`, oracle `supplier_late_q1_ship_asc5` **pass**, 0 dòng. Đây là case không có nhóm đạt ngưỡng trong dữ liệu nguồn.
- **Lịch sử quota trước khi đổi API key:** Ở key Free Tier ban đầu, Repeat 3 trước đó (`693cfc16`) và `gate-4-variants` (`ae4cc5fb`) từng chạm `429 RESOURCE_EXHAUSTED` (500 RPD), và một lượt `--repeat 3` đầu tiên sau khi đổi key (`058222ef`, pass 11/12 ca `DEV-01..09,11,12`) dừng ở `DEV-10` do burst RPM; sau khi chạy bù Repeat 3 (`9b30e30b`) và `gate-4-variants` (`de4d7f26`) thành công với `capture_status="captured"` và `oracle_status="passed"`, các thư mục lỗi/dở dang cũ đã được dọn khỏi `outputs/self-service-analytics/gate-4/` để giữ sạch 5 bộ artifact hoàn chỉnh trên `5ed28112...`.

---

## 5. Vòng Review Độc lập & Khắc phục (External Codex CR & Carbon Code Reviewer)

- **Carbon Audit Vòng 1 & Vòng 2 (tiền Codex CR):** Vòng 1 `CHANGES_REQUESTED` (`e6fb9b44...`) -> Vòng 2 `APPROVE` trên `5ed28112...`.
- **External Codex Code Review Vòng 1 ([`gate-4-code-review.md`](../code-review/gate-4-code-review.md)):** Verdict `CHANGES_REQUESTED` với **5 P1 (`G4-R01`..`G4-R05`)** và sai lệch SHA-256 cột `src/agents/analytics/nodes.py` tại Mục 6 của báo cáo. Đã khắc phục dứt điểm:
  - **`G4-R01` (`verification.py`):** Thay thế heuristic theo tên cột bằng mở rộng CTE đệ quy (`_collect_cte_info`, `_collect_reachable_ctes`, `_expand_cte_expr`), đánh giá đại số `Decimal` 2 điểm cho các chỉ số `SUM` catalog và kiểm cấu trúc AST cho `order_count` / `average_order_value` / `late_delivery_rate` / `returned_line_rate` (`_verify_and_bind_projected_metrics`); bổ sung `DATE_TRUNC` (`exp.DateTrunc` / `exp.TimestampTrunc`), chặn `OR TRUE` / `OR 1=1` (`TAUTOLOGICAL_PREDICATE`), thiếu khoảng ngày hiệu lực (`MISSING_PERIOD_FILTER`), và `OR` nới rộng filter (`CONTRADICTORY_SCOPE_FILTER`); giữ `allow_authorized_pii=False` ở `task_executor` và `allow_authorized_pii=True` sau thực thi cho Admin.
  - **`G4-R02` (`verification.py`):** Lan truyền `pre_res.proof_level == "unverifiable"` (Window/Qualify/Union/non-catalog) thành `SQL_SEMANTICS_UNVERIFIABLE`, `base_verdict="unverifiable"`, khóa `no_data_valid`, khóa rollup/reconciled facts về `"unverifiable"`, và không cho phép `evaluate_completion` (`ranking`, `sample_floor`, `metric_value`) trả `COMPLETED` (`overall_verdict="unverifiable"`, `PARTIAL`).
  - **`G4-R03` (`verification.py`):** Cứng hóa `_check_rollup_sql_conditions` (cấm `UNION`, `Window`, `Qualify`, `DISTINCT`, `ROLLUP`/`CUBE`/`GROUPING SETS` (`overlapping_grouping_sets`), `len(group_node.expressions) > len(non_measure_cols)`) và phát hiện khóa phân nhóm trùng bằng sentinel `"__NULL__"` để chặn `OVERLAPPING_PARTITION_GROUPS` mà không loại nhầm một nhóm `NULL` đơn lẻ hợp lệ.
  - **`G4-R04` (`verification.py`):** Truyền `column_metric_bindings` từ AST pre-execution vào gán `VerifiedFact.metric_or_measure` và bắt buộc `evaluate_completion` (`metric_value`) đối soát đủ từng `metric_id` trong `req_obj.metric_refs` / `ctx.metrics`.
  - **`G4-R05` (`verification.py`, `nodes.py`, `supervisor.py`, `resource_approval.py`):** Mở rộng `validate_and_reconcile_narrative` kiểm tra cả `direct_answer` lẫn từng phần tử `detailed_insight` trên mọi trạng thái (`COMPLETED`, `PARTIAL`) và mọi độ lớn số (đúng `ROUND_HALF_UP` tiền tệ không dung sai %, kiểm cấp câu gắn thực thể và thứ hạng hạng 1/hạng 2), thêm fail-closed `UNRESOLVED_NARRATIVE_MISMATCH` vào `contradicted_codes`, đồng thời nối qua `nodes.py` (kể cả fallback khi `state["verification"]` rỗng), `supervisor.py` và `resource_approval.py`.
- **Carbon Audit Vòng 3 (trên `3c8296fd...`, strictly read-only):** Đã trả `APPROVE` cho đợt khắc phục Vòng 1 trước khi External Codex CR Vòng 2 mở thêm 5 finding mới.
- **External Codex Code Review Vòng 2 ([`gate-4-code-review.md`](../code-review/gate-4-code-review.md) Mục 6):** Verdict `CHANGES_REQUESTED` trên `3c8296fd...` với **5 P1 mới (`G4-R2-01`..`G4-R2-05`)**. Đã khắc phục tận gốc ở tầng dùng chung (`src/agents/analytics/verification.py`):
  - **`G4-R2-01`:** Bổ sung hỗ trợ `WITH ... AS (VALUES ...)` (kể cả AST `Select(Star, Values)` của DuckDB) trong `_collect_cte_info` & `_expand_cte_expr`; thay nhánh trừ đối xứng bằng `_eval_linear_sum_at_points` đánh giá tổ hợp tuyến tính `SUM` 2 điểm `Decimal` (chặn `SUM(X) - SUM(X)`, giữ hợp lệ `SUM(A) - SUM(A*d)`), thêm `_validate_conditional_predicate_in_agg` chặn arbitrary `CASE`/`FILTER` subsetting và kiểm kết hợp date conjunctions (`>= AND <`), và cứng hóa `_check_predicate_condition_for_rate` chặn `COUNT(CASE ... ELSE 0 END)`, `NOT(...)` và mẫu số `SUM`/`COUNT(DISTINCT)`.
  - **`G4-R2-02`:** Cô lập `_collect_effective_date_coverage` chỉ thu hoạch `If`/`Filter` từ `bound_metric_exprs` (không dùng cột phụ `cnt`), thêm `_find_unnegated_conjunctive` chặn lọt `NOT(period)`/`NOT(filter)` (gắn `WRONG_PERIOD_BOUNDS`/`WRONG_SCOPE_FILTER` thay vì `unverifiable`), và bổ sung `_collect_join_safety_violations` chặn `ON TRUE`/`ON 1=1`/keyless `ON` (`UNBOUNDED_CROSS_JOIN`) cùng sai khóa FK=PK TPC-H (`INVALID_JOIN_KEY`).
  - **`G4-R2-03`:** Sửa `_collect_cte_info` kiểm `Rollup`/`Cube`/`GroupingSets` trên `grp.args` kể cả khi `grp.expressions == []`; thêm `_raw_agg_references_unsafe_cte` chặn gộp `SUM(SUM)` qua CTE `ROLLUP`/`CUBE`; cứng hóa `_check_rollup_sql_conditions` kiểm mọi `exp.Select` con (kể cả CTE/subquery) và gọi `_collect_join_safety_violations`; mở rộng `evaluate_completion` (`breakdown`) kiểm đủ các mã contradiction công thức/join/scope.
  - **`G4-R2-04`:** Chuyển `_mask_non_claim_spans` sang giữ nguyên offset vị trí ký tự, tách câu thành sub-clause, đối soát explicit calendar spans (`_extract_period_spans_in_text`), metric binding cục bộ (`_detect_metric_mentions_in_text`), entity scoping, đơn vị (`%` vs tiền tệ) và dấu âm/dương trong `_fact_accepts_number` & `_find_narrative_violations`.
  - **`G4-R2-05`:** Di chuyển lắp ráp và lọc từng ứng viên `llm_next_checks` + `missing_sources` lên TRƯỚC bước fail-closed kiểm toàn bộ prose + `ver.next_checks` trong `validate_and_reconcile_narrative`, và kiểm lại `ver.next_checks` trực tiếp trong `evaluate_completion` (`contradicted` nếu chứa nhận định định lượng/hạng thiếu căn cứ).
- **Carbon Audit Vòng 4 (trên `77a34b5c...`, strictly read-only):** Đã trả **`APPROVE`** (**`0` Critical / `0` Important / `1` Minor**) cho đợt khắc phục Vòng 2; điểm Minor (`INVALID_JOIN_KEY`/`UNBOUNDED_CROSS_JOIN` trong `metric_contra_codes` của `evaluate_completion`) đã được bổ sung đồng bộ ở lần cập nhật Vòng 3.
- **External Codex Code Review Vòng 3 ([`gate-4-code-review.md`](../code-review/gate-4-code-review.md) Mục 7):** Verdict `CHANGES_REQUESTED` trên `77a34b5c...` với **5 P1 + 1 P2 (`G4-R3-01`..`G4-R3-06`)**. Đã khắc phục triệt để tại tầng kiểm soát dùng chung (`src/agents/analytics/verification.py`):
  - **`G4-R3-01`:** Bổ sung `_strict_null_propagating_payload_cols`, `_is_payload_preserving_not_null_guard`, và `_classify_agg_null_predicate` cho cả điều kiện `IS [NOT] NULL` trong `CASE`/`FILTER` lẫn outer `WHERE` (bác bỏ `IS NULL` trên khóa/payload bắt buộc bằng `WRONG_METRIC_FORMULA`; phân loại lọc `IS NOT NULL` trên cột không thuộc payload như `c_mktsegment` là `unverifiable`; bảo toàn payload-preserving null guard thành `equivalent_match` và nhóm `GROUP BY` `NULL` hợp lệ thành `proven_match`).
  - **`G4-R3-02`:** Viết lại `_collect_active_where_nodes` theo dõi quan hệ `active_aliases` vs `optional_aliases` qua chuỗi `LEFT`/`RIGHT`/`FULL`/`INNER JOIN`: bỏ qua điều kiện nằm trên phía optional (CTE lọc sẵn, `ON`, hoặc `WHERE COALESCE(...)` giữ dòng unmatched), đồng thời vẫn promote alias nếu outer `WHERE` bác bỏ `NULL` thực sự hoặc `INNER JOIN` sau đó ép bằng, và vẫn chuyển `_collect_all_where_nodes_raw` cho kiểm tra khóa join.
  - **`G4-R3-03`:** Thêm `_inspect_select_partition_safety`, `_ast_has_any_grouping_sets`, và `_check_recursive_agg_lineage` truy vết đệ quy CTE nhiều tầng (`r -> r2 -> SUM(rev)`), `SELECT *`, biểu thức bọc `SUM(rev)+0`, inline subquery, và pass-through từ `ROLLUP`/`CUBE`/`GROUPING SETS` để chặn bằng `OVERLAPPING_PARTITION_GROUPS` / `WRONG_METRIC_FORMULA` ngay trên đường scalar/CTE, đồng thời giữ hợp lệ CTE nhóm phẳng nhiều tầng (`equivalent_match` / `COMPLETED`).
  - **`G4-R3-04`:** Tách `_is_metric_alias` để `net_revenue`/`gross_revenue`/`revenue_with_tax` không alias chéo nhau; phân biệt `__any_revenue__` khỏi từng chỉ số trong `_detect_metric_mentions_in_text`; xóa fallback về `base_pool` khi `metric_hits` khác rỗng và ép thu hẹp cả token `%` (ngăn `pct_change = 100%` hợp thức hóa `"Tỷ lệ giao trễ đạt 100.00%"` hay metric không tồn tại tự gán số của metric khác).
  - **`G4-R3-05`:** Bổ sung `_infer_comparison_orientation`, `_strip_hypothetical_or_negated_trend`, `_classify_trend_direction_cues`, và `_token_delta_cue` đối soát chiều câu so sánh (`A so với B` vs `B so với A`) và từ khóa `tăng`/`giảm`/`không đổi` với dấu thực của `orientation * delta` (bỏ qua giả định phủ định hệ thống `không giảm` và `next_check`); đồng thời mở rộng `_detect_period_columns` hỗ trợ tên tháng viết tắt có biên token (`jan`..`dec`) và giới hạn AST fallback chỉ xét biểu thức aggregate.
  - **`G4-R3-06` & Carbon R4 Minor:** Chỉnh `has_tautology` trong `_collect_effective_date_coverage` kiểm `_has_tautological_or` thay vì `AND`-tautology trung tính để `WHERE 1=1 AND <period>` / `WHERE TRUE AND <period>` hợp lệ (`findings == []`), trong khi `WHERE 1=1` đơn lẻ vẫn bị `MISSING_PERIOD_FILTER` và `OR 1=1`/`OR TRUE` vẫn bị `TAUTOLOGICAL_PREDICATE`; bổ sung `INVALID_JOIN_KEY` & `UNBOUNDED_CROSS_JOIN` vào `metric_contra_codes` của `evaluate_completion`.
- **Carbon Audit Vòng 5 (trên fingerprint `6b88409d...`, subagent `09806d94-77ed-43c7-a4e3-e6b1d5a473b0`, strictly read-only):**
  - Reviewer kiểm toán trực tiếp toàn bộ `G4-R3-01`..`G4-R3-06`, Carbon R4 Minor và 6 ca hồi quy `test_codex_g4_r3_01`..`r3_06`, chạy độc lập `.venv\Scripts\python.exe -B -m ruff check .`, `git diff --check`, `--group all` (**680/680 passed**), đối chiếu fingerprint `6b88409dfecdd8f9306acd3d16b461c68f1d7301ed9e02c7c69565e8f3c392f8`, và trả **`APPROVE`** (**`0` Critical / `0` Important / `0` Minor**).
- **Khắc phục triệt để External Codex Code Review Vòng 4 (`G4-R4-01`..`G4-R4-04` tại [`gate-4-code-review.md`](../code-review/gate-4-code-review.md) Mục 8):**
  - `G4-R4-01`: Loại bỏ pass-through mù cho `exp.Nullif` trong `_eval_decimal_ast` (chỉ cho phép `NULLIF(denom, 0)` ở mẫu số phép chia và fallback `0` trong `Coalesce`); thay lấy mẫu 2 điểm trong `_is_payload_preserving_not_null_guard` bằng chứng minh cấu trúc `_strict_null_propagating_cols_qualified` + `_strict_total_nonnull_domain`, đồng thời gỡ `exp.Where` trong `exp.Filter` ở `_extract_sum_payload_nodes` và siết Mục `5b` với `_strict_total_nonnull_domain`.
  - `G4-R4-02`: Bổ sung bộ phân tích 3VL `_col_belongs_to_source` + `_expr_is_null_when_source_null` + `_clause_rejects_null_for_source` để `_collect_active_where_nodes` và nhánh `inner_on_exprs` chỉ promote alias khi chứng minh được mệnh đề từ chối `NULL` nghiêm ngặt (loại `COALESCE`, `IFNULL`, `NULLIF` arg1, `IS DISTINCT FROM`, `OR`, `IN`).
  - `G4-R4-03`: Bổ sung `_RANK_MARKER_PATTERNS`, `_extract_rank_markers_in_text`, `_sentence_has_rank_violation` (tách từng claim window độc lập, kiểm tra entity, chiều cực trị `max`/`min`, thứ hạng chính xác và đồng hạng `is_tied_rank`), ghi nhận `r_bad` vào `ins_bad_indices`, và prefix `hạng {rank}: ` ở `_render_fact_headline_summary`.
  - `G4-R4-04`: Mở rộng `_detect_metric_mentions_in_text` với `MISSING_SOURCE_CONCEPTS`, ngữ cảnh ngân sách/chi phí/chỉ tiêu/ROI/biên (`__ungrounded__`), đầu metric lạ không thuộc catalog/facts, bind động từ `ctx`/`ver` và ưu tiên `__derived_contrib__`; bổ sung `_clause_or_token_asserts_unverified_projection`, chặn unknown acronym, kiểm tra chuyển tiếp `từ X sang Y`, yêu cầu neo cấu trúc dương tính trong `_find_narrative_violations`, và cập nhật `_build_default_next_checks`.
  - Mở rộng `tests/agents/test_analysis_verification.py` thêm **4 ca hồi quy mới (`test_codex_g4_r4_01`..`r4_04`)**, nâng tổng nhóm `gate4` lên **28 passed** và tổng backend harness lên **684/684 passed**.
- **Carbon Audit Vòng 6 (trên fingerprint `d00cb626...`, subagent `09806d94-77ed-43c7-a4e3-e6b1d5a473b0`, strictly read-only):**
  - Reviewer kiểm toán trực tiếp toàn bộ `G4-R4-01`..`G4-R4-04` và `test_codex_g4_r4_01`..`04`, chạy độc lập `.venv\Scripts\python.exe -B -m ruff check .`, `git diff --check`, `--group all` (**684/684 passed**), đối chiếu fingerprint `d00cb626f5dbaef278d7a66835bfb507edc2721957aa8a5f4f7200b478e0fc80` và trả **`APPROVE`** (**`0` Critical / `0` Important / `0` Minor**).
- **Khắc phục triệt để External Codex Code Review Vòng 5 (`G4-R5-01`..`G4-R5-02` tại [`gate-4-code-review.md`](../code-review/gate-4-code-review.md) Mục 9):**
  - `G4-R5-01`: Tách `_unwrap_expr` chỉ còn `(exp.Paren, exp.Alias)`; xây dựng bộ suy diễn miền từ `TPCH_TABLE_SCHEMAS` (`_build_tpch_col_type_specs`, `_TPCH_COL_TYPE_SPECS`, `_parse_target_numeric_bounds`, `_infer_exact_decimal_domain`, `_is_lossless_total_cast`, `_unwrap_lossless_expr`, `_is_safe_rate_count_cast`, `_is_safe_presentation_agg_cast`); cập nhật toàn bộ `_extract_numeric_literal`, `_expand_cte_expr` (bỏ unwrap sớm `Cast`/`TryCast`), `_eval_decimal_ast`, `_strict_total_nonnull_domain`, `_classify_agg_null_predicate`, `_unwrap_metric_projection_shell`, rate/date/filter/join helpers, Mục `5b` và bổ sung Mục `5c` (Global Cast/TryCast Audit) để mọi `TRY_CAST`/narrowing `CAST` (trong `CASE`, `FILTER`, `WHERE`, payload, divisor, CTE) không bao giờ được cấp `verified`, trong khi vẫn giữ hợp lệ widening `CAST(... AS DECIMAL(18, 2))` và `CAST(COUNT(...) AS DOUBLE)`.
  - `G4-R5-02`: Bổ sung `_extract_domain_entities_in_text`, `_window_has_ungrounded_entity_name` (bắt mọi thực thể miền TPC-H vắng mặt, TitleCase/Uppercase lạ hoặc từ không thuộc vốn từ tóm tắt ẩn danh dù đứng trước hay sau rank marker và có hay không có số, đồng thời kiểm trạng thái đồng hạng rõ ràng), bỏ preload tĩnh tên thực thể TPC-H khỏi `known_upper_tokens` trong `_find_narrative_violations`, ép `base_pool = []` cho thực thể miền vắng mặt ngay cả khi không có rank marker, và tách riêng `ins_num_bad_indices` / `ins_rank_bad_indices` trong `validate_and_reconcile_narrative`.
  - Bổ sung **2 ca hồi quy mới (`test_codex_g4_r5_01` & `test_codex_g4_r5_02`)** vào `tests/agents/test_analysis_verification.py`, nâng nhóm `gate4` lên **30 passed** và tổng backend harness lên **686/686 passed**.
- **Carbon Audit Vòng 7 (trên fingerprint `4df73dac...`, subagent `09806d94-77ed-43c7-a4e3-e6b1d5a473b0`, strictly read-only):**
  - Reviewer kiểm toán trực tiếp toàn bộ `G4-R5-01`..`G4-R5-02` và `test_codex_g4_r5_01`..`02`, chạy độc lập `git diff --check`, `ruff check .`, `--group all` (**686/686 passed**, `gate4` 30 passed), đối chiếu fingerprint `4df73dac6d56b1d319cde656d12bead7092f0474bfced16bd21d39e2e4f144ad` và trả **`APPROVE`** (**`0` Critical / `0` Important / `0` Minor**).
- **Khắc phục triệt để External Codex Code Review Vòng 6 (`G4-R6-01`..`G4-R6-02` tại [`gate-4-code-review.md`](../code-review/gate-4-code-review.md) Mục 10):**
  - `G4-R6-01` (`src/agents/analytics/verification.py`): Mở rộng `_is_lossless_total_cast` hỗ trợ `exp.DateTrunc` trên cột `DATE` TPC-H; cập nhật `_check_predicate_condition_for_rate` & `_single_rate_clause_verdict` để mở `exp.Where` trong `exp.Filter`, dùng `_unwrap_lossless_expr` cho toán hạng so sánh `receipt > commit` (`exp.GT`), `commit < receipt` (`exp.LT`) và `returned` (`exp.EQ`) qua `CASE`/`IF`/`FILTER`/`CTE` (trả `"unverifiable"` thay vì `"contradiction"` khi có cast không chứng minh được như `VARCHAR(7)`), và đồng bộ `_unwrap_lossless_expr` trên toàn bộ AST operand sites còn lại (`_collect_cte_info` `group_cols`, `_extract_conditional_branches`, `_extract_sum_payload_nodes`, `_is_count_distinct_orderkey`, `_verify_single_metric_expr`, `_detect_ratio_scale_from_expr`, `_extract_interval_from_predicate`, `_is_tautology_expr`, `_expr_resolves_to_rounded_div`, `_resolve_order_by_expression`, Mục 6 `div_node`).
  - `G4-R6-02` (`src/agents/supervisor.py` & 4 bộ fixture test): Xóa bỏ hoàn toàn `_is_mocked_supervisor_agent`, tham số/nhánh `is_mocked_agent`, và mọi kiểm tra `unittest.mock.NonCallableMock` khỏi `src/agents/supervisor.py` (`0` tham chiếu mock library trong `src/**/*.py`); chuẩn hóa 4 tệp fixture test (`tests/agents/test_analysis_completeness.py`, `tests/agents/test_multi_turn_context.py`, `tests/agents/test_supervisor.py`, `tests/test_phase2_conversations.py`) để dùng hợp đồng `AnalysisIntentDraft`/`QueryArtifact`/narrative grounded đi qua đúng cổng kiểm soát thực tế của `Supervisor`.
  - Bổ sung **2 ca hồi quy mới (`test_codex_g4_r6_01` & `test_codex_g4_r6_02`)** vào `tests/agents/test_analysis_verification.py`, nâng nhóm `gate4` lên **32 passed** và tổng backend harness lên **688/688 passed**.
- **Carbon Audit Vòng 8 (trên fingerprint `8c9fa634...`, subagent `09806d94-77ed-43c7-a4e3-e6b1d5a473b0`, strictly read-only):**
  - Reviewer kiểm toán trực tiếp toàn bộ `G4-R6-01`..`G4-R6-02`, 4 fixture đã chuẩn hóa và `test_codex_g4_r6_01`..`02`, chạy độc lập `git diff --check`, `ruff check .`, `--group all` (**688/688 passed**, `gate4` 32 passed), đối chiếu fingerprint `8c9fa6347d643ce4c4faacfb0bb8cdf1616a3797ac5b93b22c3e909cf6b69324` và trả **`APPROVE`** (**`0` Critical / `0` Important / `0` Minor**).
- **Khắc phục triệt để External Codex Code Review Vòng 7 (`G4-R7-01`..`G4-R7-03` & `§11.7` tại [`gate-4-code-review.md`](../code-review/gate-4-code-review.md) Mục 11):**
  - `G4-R7-01` & `G4-R7-02` (`src/agents/analytics/verification.py`): Bổ sung `_match_ctx_filter_signature` (khớp tập hợp bằng nhau nghiêm ngặt trên `ctx.filters`), `_active_cohort_nonnull_cols`, `_check_cohort_nonnull_expr`, `_single_period_windows_from_ctx`, `_verify_cohort_only_predicate`, `_verify_rate_numerator` và `_verify_rate_denominator` để chứng minh dương tính cả ngữ nghĩa đếm dòng đơn vị (`COUNT(<nonnull>)`/`SUM(1)`/`CASE`/`IF`/`FILTER`/`COALESCE(..., 0)`) lẫn toàn bộ conjunct của cohort ở cả tử số và mẫu số tỷ lệ (cùng kiểm parity `num_win`/`den_win`, `num_filters`/`den_filters`, cột phụ `late_lines`/`total_lines`, `_is_count_distinct_orderkey` có `FILTER`/`CASE`, và `order_count` CTE finer-grain guard), bác bỏ subsetting/weighted SUM/DISTINCT (`AND li.l_returnflag IN ('R')`, `SUM(li.l_quantity) FILTER`, `COUNT(*) FILTER (WHERE li.l_returnflag = 'R')`) với `WRONG_METRIC_FORMULA` / `PARTIAL` trong khi giữ các cột nullable chưa chứng minh như `l_comment` ở `unverifiable`; đồng thời bổ sung fallback dimension column & `rate_fact_by_row_idx` cho xếp hạng rate.
  - `G4-R7-03` (`src/agents/analytics/verification.py`): Bổ sung `_extract_domain_entities_with_spans` & `_resolve_entity_spans_in_text` theo span dài nhất không chồng lấn với biên `\w` chuẩn Unicode (`"REG AIR"` chỉ ra `"reg air"`, không phát sinh `"air"` con; đồng thời hỗ trợ đồng tồn tại `"AIR"` + `"REG AIR"`, `"1-URGENT"`..`"5-LOW"`, `"UNITED STATES"`), không tách token đa từ vào `known_upper_tokens`, blank span đã khớp trước kiểm tra acronym trong `_find_narrative_violations`, và chuẩn hóa tách token Unicode trong `_window_has_ungrounded_entity_name` (sửa lỗi `"Kết"` -> `'K'` + blanked quotes).
  - `§11.7` & Kiểm thử hồi quy Vòng 7 ([`test_analysis_verification.py`](../../../tests/agents/test_analysis_verification.py)): Sửa chú thích `VARCHAR(7)` trong `test_codex_g4_r6_01` + bổ sung negative control `DATE_TRUNC('month', ...)` đổi ngữ nghĩa thực (`50%` -> `0%`), và thêm **3 ca hồi quy mới (`test_codex_g4_r7_01`..`03`)**, nâng `gate4` lên **35 passed** và tổng backend harness lên **691/691 passed**.
- **Carbon Audit Vòng 9 (trên fingerprint `174d1261...`, subagent `09806d94-77ed-43c7-a4e3-e6b1d5a473b0`, strictly read-only):**
  - Reviewer kiểm toán trực tiếp toàn bộ `G4-R7-01`..`G4-R7-03`, `§11.7` và `test_codex_g4_r7_01`..`03`, chạy độc lập `git diff --check`, `ruff check .`, `--group all` (**691/691 passed**, `gate4` 35 passed), đối chiếu fingerprint `174d1261db09a10cf74db5a15c29d9f8085ae042ba97d39f3a62aebf2b30f356` và trả **`APPROVE`** (**`0` Critical / `0` Important / `0` Minor**).
- **Khắc phục triệt để External Codex Code Review Vòng 8 (`G4-R8-01` tại [`gate-4-code-review.md`](../code-review/gate-4-code-review.md) Mục 12):**
  - `G4-R8-01` (`src/agents/analytics/verification.py`): Bổ sung `_canonical_num_str`, `_eval_proven_scalar_const` và `_InListEval` / `_eval_in_list_operands` để kiểm tra **toàn bộ mọi toán hạng** của `exp.In` (cùng `exp.EQ`/`exp.NEQ`/`exp.Or`/`exp.Not`) thay vì dùng comprehension có filter làm rơi operand không phải literal (`Column`, `Upper`, `Lower`, `Trim`, `DPipe`, `Concat`, unproven `Cast`, `Null`, `Subquery`, `Values`, `Unnest`); áp dụng đồng nhất cho `_classify_event_atom` (`returned_line_rate`), `_match_ctx_filter_signature`, `_verify_cohort_only_predicate`, `_verify_conjunctive_scope_filter`, `_extract_non_date_eq_filters` và các caller `ctx.filters` (giữ đúng ngữ nghĩa so sánh chuỗi phân biệt hoa-thường của DuckDB `'R' != 'r'`, `'ASIA' != 'asia'`, chỉ định tuyến các biểu thức hằng lossless được chứng minh tương đương như `UPPER('r')`/`'R'||''`/`CONCAT('R','')`/`CAST('R' AS VARCHAR)`, bác bỏ phản xạ `IN ('R', l_returnflag)` và phần tử ngoài phạm vi `IN ('R', UPPER('n'))` / `IN ('R', 'N'||'')` bằng `WRONG_METRIC_FORMULA` / `CONTRADICTORY_SCOPE_FILTER`, và giữ operand động/chưa giải/cast chưa chứng minh/`NULL`/subquery/`VALUES`/`UNNEST` ở `unverifiable`); đồng thời chỉnh Step B/C của `_verify_and_bind_projected_metrics` để các cột đếm phụ trợ (`returned_lines`, `total_lines`, v.v.) đi qua kiểm chứng tử/mẫu số thay vì che lấp `unverifiable` của cột tỷ lệ trong khi vẫn bác bỏ truy vấn chỉ có cột phụ thiếu phép chia.
  - Bổ sung **1 ca hồi quy tổng hợp Vòng 8 (`test_codex_g4_r8_01_in_list_and_membership_require_total_operand_proof`)** vào `tests/agents/test_analysis_verification.py` với DuckDB `:memory:`, oracle `Decimal` độc lập, `QueryArtifact` `typed-v1`, budget attempt lineage (`require_attempt_lineage=True`) trên 2 kỳ/alias khác nhau (`Aug 1998` `33.3333%`, `Jun 1996` `28.5714%`) qua `CASE`/`IF`/`FILTER` và các ca scope-filter/cohort parity (`c_mktsegment`), nâng `gate4` lên **36 passed** và tổng backend harness lên **692/692 passed**.
- **Carbon Audit Vòng 10 (trên fingerprint `b707164d...`, subagent `09806d94-77ed-43c7-a4e3-e6b1d5a473b0`, strictly read-only):**
  - Reviewer kiểm toán trực tiếp toàn bộ `G4-R8-01` và `test_codex_g4_r8_01`, thực hiện probe đối kháng độc lập (`UNNEST`, `COALESCE`, `'N' || NULL`, `CAST(NULL AS VARCHAR)`, `TRIM(UPPER(' r '))`, aux count không có `Div`, `region.r_name`, numeric `c_nationkey`), chạy độc lập `git diff --check`, `ruff check .`, `--group all` (**692/692 passed**, `gate4` 36 passed), đối chiếu fingerprint `b707164d37df954b495eb1501fc6234edb634df4ae1e192e3d0c54455e7d3e6c` và trả **`APPROVE`** (**`0` Critical / `0` Important / `0` Minor**).
- **Khắc phục triệt để External Codex Code Review Vòng 9 (`G4-R9-01` tại [`gate-4-code-review.md`](../code-review/gate-4-code-review.md) Mục 13):**
  - `G4-R9-01` (`src/agents/analytics/verification.py`): Bổ sung bộ chuẩn hóa & chứng minh cực tính/tập hợp 3VL dùng chung (`_outer_columns_of_expr`, `_split_effective_conjuncts`, `_ColConjunctEval`, `_classify_col_filter_conjunct`, `_effective_value_filters_by_col`), viết lại `_verify_conjunctive_scope_filter`, `_match_ctx_filter_signature`, `_validate_conditional_predicate_in_agg` và `_verify_cohort_only_predicate` theo cùng phương trình tập hợp dương/âm cho `eq`, `in`, `neq`/`<>`, `not_in`, `NOT(NOT ...)`, `NOT(A OR B)`, `NOT(A AND B)`, `NOT(a <> b)`, và nhiều filter cùng cột (`_agg_branches_scope_status` hỗ trợ cả filter đặt ở mọi nhánh `FILTER`/`CASE`/`IF` trên scalar SELECT, kèm repair hint phân biệt cực tính và `_build_totals_verification_sql` hỗ trợ `neq`/`in`/`not_in`); đồng thời xóa rẽ nhánh gán nhầm `contradiction` cho `exp.Subquery`/`exp.Not` trong `_verify_cohort_only_predicate`/`_validate_conditional_predicate_in_agg`/`_single_rate_branch_verdict`, bảo toàn `exp.Subquery` trong `_expand_cte_expr`, dùng `_outer_columns_of_expr` cho payload `Sum`, chỉ cho phép non-empty expression-list `NOT IN` reject `NULL` trên `LEFT JOIN` trong `_clause_rejects_null_for_source`, bổ sung `exp.NEQ`/`exp.Not(exp.In)` ở `_extract_non_date_eq_filters`, và chặn `exp.Window` đồng nhất ở Step B/C (`_verify_single_metric_expr` & Step C) để có hay không các cột đếm phụ trợ (`returned_lines`/`total_lines`) luôn trả đúng một verdict (`match`, `unverifiable`, hay `contradiction`).
  - Bổ sung **1 ca hồi quy tổng hợp Vòng 9 (`test_codex_g4_r9_01_negative_scope_filters_and_unverifiable_cohort_parity`)** vào `tests/agents/test_analysis_verification.py` dùng DuckDB `:memory:` với `SELECT`-backed views, oracle `Decimal` độc lập, `QueryArtifact` `typed-v1`, budget attempt lineage (`require_attempt_lineage=True`) trên 2 kỳ/cohort khác nhau (`Jun 1994` `75.0000%`, `Oct 1997` `66.6667%`) cho cả `returned_line_rate` và `net_revenue` (gồm 7 positive `not_in`/`neq`/De Morgan/double-negation/branch-only, 7 true contradictions, 3 cặp parity `unverifiable` có/không `returned_lines` + parity `l_returnflag = 'N'` + subquery), nâng `gate4` lên **37 passed** và tổng backend harness lên **693/693 passed**.
- **Carbon Audit Vòng 11 (trên fingerprint `60b6b989...`, subagent `09806d94-77ed-43c7-a4e3-e6b1d5a473b0`, strictly read-only):** Đã trả **`APPROVE`** (**`0` Critical / `0` Important / `0` Minor**) cho `G4-R9-01`, trùng khớp xác nhận đóng `G4-R9-01` ở External Codex Review Vòng 10.
- **Khắc phục triệt để External Codex Code Review Vòng 10 (`G4-R10-01` [P2] tại [`gate-4-code-review.md`](../code-review/gate-4-code-review.md) Mục 14):**
  - `G4-R10-01` (`src/agents/analytics/verification.py`):
    1. Bổ sung `_is_contradiction_always_expr` và `_is_tautology_always_expr` và mở rộng `_ColConjunctEval` / `_classify_col_filter_conjunct` để tách rạch ròi theo SQL 3VL: `"tautology_always"` (`OR TRUE` / `OR 1=1` / `TRUE` / `NOT FALSE`, đúng cả khi cột là `NULL`) vs `"tautology_nonnull"` (`x = x`, `x = A OR x <> A`, `x <> A OR x <> B` với `A != B`, `x IN (..., x)`, đúng khi `x IS NOT NULL` và `UNKNOWN` khi `x IS NULL`) vs `"widening_disjunct"` (sửa lỗi trước đây xếp nhầm cross-column `OR` vào `"tautology_nonnull"`) vs `"is_null_only"` (`x IS NULL`).
    2. Cập nhật `_verify_conjunctive_scope_filter` đánh giá toàn bộ tập dòng hiệu dụng của phép giao `AND` (`pos_sets` / `neg_sets`, `_cross_or_implied_by_domain` cho absorption, và `partial_pos_evals`) trước khi kết luận widening: `P AND T` tương đương khi chứng minh được `P` ép `col IS NOT NULL` (`matched`), trong khi `T` đứng riêng, `P OR T`, hoặc widening thực sự vẫn bị chặn cứng (`CONTRADICTORY_SCOPE_FILTER` / `WRONG_SCOPE_FILTER`), và nhánh động/subquery giữ `unverifiable`.
    3. Truyền thống nhất `active_where_nodes` và `nonnull_cols` (từ `_active_cohort_nonnull_cols` theo thực tế mệnh đề `WHERE`) vào `_verify_cohort_only_predicate`, `_validate_conditional_predicate_in_agg`, `_verify_rate_numerator`, `_verify_rate_denominator`, `_verify_single_metric_expr`, `_extract_conditional_branches`, `_extract_sum_payload_nodes`, `_eval_linear_sum_at_points`, `_matches_sum_target`, `_is_count_distinct_orderkey` và Step C kiểm cột phụ trợ trong `_verify_and_bind_projected_metrics`, giúp chứng minh `P => Q` qua outer `WHERE` + numerator/denominator `FILTER`/`CASE`/`IF` trong khi giữ `tautology_nonnull` trên cột nullable chưa lọc ở `unverifiable` (cũng kiểm lại ở Mục `5b` với `unproven_null_filter`) và bảo toàn `OR TRUE` trên cột nullable.
    4. Cập nhật `_collect_effective_date_coverage` và Mục `4` (`TAUTOLOGICAL_PREDICATE`) để chỉ chặn khi `OR TRUE`/`OR 1=1` làm mất khoảng ngày hiệu lực trên yêu cầu có giới hạn kỳ, không chặn nhầm `WHERE <period> AND <scope> AND (<col> = A OR TRUE)`; đồng bộ `_clause_rejects_null_for_source`, `_extract_non_date_eq_filters`, và JOIN ON check (`_is_tautology_always_expr`).
  - **Bổ sung hồi quy & chỉnh fixture kiểm thử ([`test_analysis_verification.py`](../../../tests/agents/test_analysis_verification.py)):**
    - Chỉnh fixture negative ở `test_codex_g4_r8_01` §4c (tách `c.c_mktsegment = UPPER('automobile')` khỏi outer `WHERE` vào mẫu số `COUNT(CASE...)` cho `IN ('AUTOMOBILE', c.c_mktsegment)` vì theo 3VL khi outer `WHERE` đã ép `c = 'AUTOMOBILE'` thì hai điều kiện ghép thực tế trả đúng oracle, đồng thời giữ cả ca mâu thuẫn `c = UPPER('building')` khi giữ outer `WHERE`); giữ nguyên toàn bộ negative expectation của §4c.
    - Thêm **`test_codex_g4_r10_01_conjunctive_tautology_3vl_and_cohort_equivalence`** dùng DuckDB `:memory:` trên dữ liệu mới (`March 1993` / `July 1996`, có cả hàng `c_mktsegment IS NULL` và non-`NULL`), oracle `Decimal` độc lập, `typed-v1` + `require_attempt_lineage=True`: bao phủ positive controls (`P`, `P AND T`, `T AND P`, `P => Q`, 6 dạng tautology trên `WHERE`/`FILTER`/`CASE`/`IF` numerator & denominator và `all_available`), 3VL NULL controls (`tautology_nonnull` rơi hàng NULL giữ `unverifiable`/`PARTIAL`, `OR TRUE` bảo toàn hàng NULL -> `verified`/`COMPLETED`), 12 negative controls (`T` đứng riêng, `P OR T`, date `OR TRUE`, thêm restriction sai, đảo polarity, sai công thức), và parity subquery/dynamic có/không cột phụ trợ (`returned_lines`/`total_lines`), nâng `gate4` lên **38 passed** và tổng harness lên **694/694 passed**.
- **Carbon Audit Vòng 12 (trên fingerprint `2aa30b97...`, subagent `09806d94-77ed-43c7-a4e3-e6b1d5a473b0`, strictly read-only — kiểm toán nội bộ):**
  - Reviewer đọc kiểm toàn bộ vùng code `G4-R10-01`, sửa fixture §4c và `test_codex_g4_r10_01`, chạy độc lập 38 probe DuckDB `:memory:` đối kháng trên tập dữ liệu mới tháng 8/1995 `receipt_date` (27 positive `P AND T`/`T AND P`/`P => Q`, 3 NULL semantics, 6 negative, 2 subquery parity), xác nhận `ruff check src tests scripts` exit `0`, `git diff --check` exit `0`, `--group all` (**694/694 passed**, `gate4` 38 passed) và fingerprint `2aa30b9734482a881e8b9153b8379696c4f1a6a24a1665a9b3e15f8794438980`, kết luận **`INTERNAL_AUDIT_VERDICT: PASS`** (`0` Critical / `0` Important / `0` Minor). Ghi chú giới hạn còn lại: mệnh đề `OR` đa cột không quy về một cột đơn (ví dụ `WHERE c_mktsegment <> 'A' OR r_name = r_name`) giữ bảo thủ `unverifiable` theo ranh giới chứng minh. Trạng thái review ngoài vẫn chờ xác nhận lại từ External Reviewer.

---

## 6. Manifest File Gate 4 (33 tệp cốt lõi) & Ghi chú Rollback

- **Tương thích phiên bản & Rollback:** `AnalysisVerification` (`schema_version=1`) và trường `response_type` / `verification` mang tính mở rộng tương thích ngược; mọi payload legacy hoặc thiếu kiểu số học giữ `is_legacy_untyped=True` (`verdict="unverifiable"`), tuyệt đối không backfill `verified`. RBAC projection (`check_payload_projection_access` & `redact_restricted_payload`) chạy ở cả đường đọc lịch sử/replay.
- **Bàn giao cho Gate 5 (`G5`):** Giao diện `G5` (`SavedAnalysis`, `/overview`, xuất dữ liệu, bảng chứng cứ/trạng thái `partial` / `insufficient_data` / `clarify`) sử dụng trực tiếp hợp đồng `AnalysisVerification`, `VerifiedFact`, `RequirementVerdictRecord`, `response_type`, và `next_checks` đã chuẩn hóa ở `src/models/api_schemas.py` và `src/frontend/types/api.ts`.

<details>
<summary>Bảng SHA-256 33 tệp thuộc phạm vi Gate 4 (candidate hiện tại b6e8c3f5... / Manifest 8f750374...)</summary>

| Tệp | SHA-256 |
| --- | --- |
| `scripts/run_chat_first_backend.py` | `8f5bacf58e6449ae6bb1f0d0bdeabc9c0e53f5ddf67b4fa10167d4353bf8af2d` |
| `scripts/test_agent.py` | `eeb89481c3d910469cb976277705da26451f9bcb0461702b54da9beed2db737f` |
| `src/agents/analytics/artifact_context.py` | `dc6cd21d2946fd96bdd325a6c392fb59c12b04d1adb02c936980645a597ab5f0` |
| `src/agents/analytics/graph.py` | `0be387b09f484b7b9d582478c5280b45c104e57723a09a7e1b0cbf7bde22b761` |
| `src/agents/analytics/intent.py` | `24907e478459b8f21cf77dcc77893e52c7881c481d202769ecb41822f778dbb9` |
| `src/agents/analytics/nodes.py` | `91fb7926d0ffc79e4b78743e23c612aa96bc529e0f8cd42a627556eb7c2aab34` |
| `src/agents/analytics/planner.py` | `87d5831a67ef79d35b1314fcdc47710a4610146661711dbb1782a5935232dd4c` |
| `src/agents/analytics/response_synthesizer.py` | `c961bbb4fb8a3805fdfee6bb35c984663da66ccbcb0c1349cb6bf216650a52ff` |
| `src/agents/analytics/task_executor.py` | `2e1ad04daaa305ea9ef3d7baa5b7509396a241ada7b81bdc9ab15c4ca89e3715` |
| `src/agents/analytics/verification.py` | `e73354c3bc94d664791e7ec583e8ad62515e74a6d0ae9d11f7a5c855a1df06af` |
| `src/agents/preflight_gatekeeper.py` | `676252b66db209d8f88c1c6d3bf29d9f1bb10bf4a1a7e797b640b23c34b4a25c` |
| `src/agents/prompts/analytics_planner_prompt.py` | `f34cd0ecf2a21d665e981a87b4c0a47a7f332cf03c63abd9d4b4da9f1aa16186` |
| `src/agents/prompts/analytics_presentation_prompt.py` | `f1f485975514f289476fb0831270d17408d7b66cbdd66a79d30167acd14b1ed3` |
| `src/agents/prompts/preflight_prompt.py` | `aa8ffe0da88a8388e1d9637c5f64d2af012fc9c459646d03bf2b48e6eb33254e` |
| `src/agents/prompts/sql_generator_prompt.py` | `6742fb84dc4c660faafa03c3923bee0c6b64742b9c88928a854868ba1249843d` |
| `src/agents/supervisor.py` | `f418bb9e14e95d63b432e89bfbe6e338a350e1d2d4a43525b127e4d957ea8850` |
| `src/api/analysis_context.py` | `d73fc2bdebdd9058ede2336aae84aba57fe322e797b735ecef62444d78c5d45a` |
| `src/api/resource_approval.py` | `4818f328ad9b10eedb22a47d1caf6eee71dc094861403e575ce66f85ae2d9a7f` |
| `src/frontend/types/api.ts` | `41900b44789ba2f385dad0f5a5c88891cef8b3259f3cf26b2396eeff12fadcfa` |
| `src/models/analysis.py` | `57f69d65f2124f003d8a73b98d37c2f85e4e3eb27e95e30ce0e3193d8a0bb086` |
| `src/models/api_schemas.py` | `06b351f29ffce0eca2b34af2fd95129b32bc84b4846d9a39b959747981d3eed5` |
| `src/models/artifacts.py` | `d6affc94ed57232949fdd7abde712927e0b6bb76525fe34ab051213f37647e4b` |
| `src/models/state.py` | `6fd51138596559198d11e46e240b622867a6df2ef7b63e032a822bd004ae9a43` |
| `src/utils/response_assembler.py` | `7f7a740c0f52337d1dbe0b155e1aca2fed5106685ed6de31d14538f7ed50da7c` |
| `src/utils/response_projection.py` | `fa709996cfbf41d60962ef3ab7b61a283ccdf3718e6fbc54ce4076491d50c349` |
| `src/utils/session_context.py` | `deee9496403d3843decf4a463fad9a13ad563c11ba8eb5b9845d12984e454f71` |
| `tests/agents/test_analysis_completeness.py` | `08ed76a007b3d96daab73dd161de03d41031374f1ac1cbbb0432c89998964d3b` |
| `tests/agents/test_analysis_verification.py` | `60faaab339998f6e71c91d0e0510726365d612ffc0fcc2373b4dcfdae152c432` |
| `tests/agents/test_multi_turn_context.py` | `42abb33ec784c1f89d0cfc70d592142702bbf9a001637412e800a9cd53c65dbb` |
| `tests/agents/test_supervisor.py` | `bae2684542cc04367dfa4d0c0c1cb96fbafa43ba8f1054d3cbc5b3c50a5afc63` |
| `tests/api/test_analysis_context.py` | `f0acd8f7ed17d6c2bbff34395d4fbc45370373676c30164914bc5227304d4a47` |
| `tests/test_phase2_conversations.py` | `37ff331f9475af07473297f2165e92745b006a39d4684ceb7588b88af6dccb40` |
| `tests/utils/test_numeric_values.py` | `5c08d8e9dcb20619ad66b97cc321977b0c1106c3ea7e45e72f20a6e436e5e6f7` |

</details>


## 7. Remediation sau review vòng 11

Đưa proof date self-equality qua classifier và bằng chứng non-NULL trước interval parser trong cohort rate và conditional aggregate. Outer join giữ proof bảo thủ vì non-NULL theo tên cột chưa phân biệt alias; predicate khác alias không được coi là self-equality. Proof DATE mới chỉ dùng non-NULL đã chứng minh; không suy từ payload khi có nguy cơ alias khác nguồn. Đã bổ sung regression DATE, NULL/alias và kiểm thử artifact thực. Các giới hạn outer join có thể tạo unverifiable; chưa có external approval cho candidate này. Kết quả kiểm thử mới nhất xem kết luận bàn giao của lượt sửa; các số lịch sử ở trên thuộc candidate trước.

Kiểm tra sau sửa: backend harness 697 passed (121 API, 35 HITL, 95 evals, 305 G1, 53 G2, 47 G3, 41 G4); Gate 4 được chạy lại sau thay đổi cuối. Ruff và `git diff --check` pass. Reviewer độc lập phát hiện rủi ro alias, payload và nguồn dẫn xuất; bản sửa đã chuyển các trường hợp thiếu proof sang bảo thủ, cần external review lại candidate cuối.


## 8. Remediation outer join sau review vòng 12

Non-NULL evidence cho outer join xét nguồn bảng TPC-H duy nhất, phía preserved và điều kiện WHERE thực; alias trùng hoặc nguồn dẫn xuất/CTE giữ bảo thủ. WHERE chỉ chứng minh so sánh cột trực tiếp để tránh COALESCE che NULL. Regression DuckDB dùng typed artifact và attempt lineage; reviewer độc lập đã rà NULL/alias/LEFT/RIGHT/FULL. Gate 4: 43 passed; Ruff và diff check pass. Bộ full harness và xác nhận reviewer cuối được báo theo kết quả thực tế; chưa ghi external APPROVE.

Xác minh candidate này: backend harness **699 passed** (121 API, 35 HITL, 95 evals, 305 G1, 53 G2, 47 G3, 43 G4); canary và data/outputs không đổi. Reviewer độc lập xác nhận rủi ro COALESCE đã được xử lý trong phạm vi rà; không thay thế external approval.


## 9. Review độc lập vòng 13 trên candidate cũ `eace22b5...`

Trong lượt review, đã xử lý hai feedback trước khi chốt: (1) positional table-column remapping chưa có binding không được mượn schema/non-NULL proof và hiện giữ accepted/unverifiable; (2) actual WHERE null rejection khôi phục required-column evidence cho đúng optional alias. Thêm hai regression: promotion của optional source và SQL alias-remapping thực trả sai 40% so với oracle 60%, với typed artifact/attempt lineage.

Reviewer mới, không kế thừa lịch sử chat, đã review read-only và kiểm lại source đóng băng `9319ec29e2a8a98296a08349a1c15f172b12970a27bda59fb5ef78666d9693be`: **APPROVE scoped code remediation**, không còn Critical/Important/Minor trong phạm vi. Independent final probes: 6 expected outcomes đúng; 3 focused wrapper tests pass. Coordinator full harness: **701 passed, 0 failed** (121 API, 35 HITL, 95 evals, 305 G1, 53 G2, 47 G3, 45 G4). Ruff/diff check pass, graph updated, canaries/data/outputs không đổi. Manifest 33-file phía trên và Python fingerprint được cập nhật theo candidate cuối.

Approval không mở rộng sang live provider, G5/G6 hoặc mọi dạng source binding. FULL JOIN, self-join/derived sources chưa chứng minh và positional table-column aliases có thể giữ unknown; không cấp confidence giả. Các kết quả kiểm thử và status ở các mục trước là lịch sử của candidate trước.

## 11. Final remediation and Gate 4 acceptance on current candidate

### 11.1. Verdict and scope

**`APPROVE — GATE 4 DEVELOPMENT SCOPE` trên candidate hiện tại.** Reviewer độc lập follow-up approve remediation diff cuối, không còn Critical/Important trong phạm vi. Verdict này áp dụng cho fingerprint bên dưới và development scope đã nêu; không chứng nhận G5/G6, holdout, production, hay mọi dạng SQL/source binding.

- Python fingerprint: `b6e8c3f55ace265966dbaaf502d0f6d85c8ab2943ccd56bf557d0878c73b4135` (`dirty=True`).
- Scoped 33-file manifest SHA-256: `8f7503743d69089218dd41352b2a2e01cae8b205d7a2c28e5ae0306f6a6e2b0d`.
- Warehouse SHA-256: `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` (không đổi).
- Reviewer details: [code review §19](../code-review/gate-4-code-review.md#19-final-follow-up-review--unverifiable-headlines-and-completion-notices).

### 11.2. Follow-up remediation and generality

Follow-up xử lý hai lỗi presentation được phát hiện sau review R10: `_render_fact_headline_summary` chỉ phát biểu tổng/delta/tỷ lệ/contribution/rank như đã đối soát khi fact có `verdict == "verified"`; fact `unverifiable` đi theo nhánh nêu rõ bất định. `nodes.py` gỡ cảnh báo “Kết quả một phần” đã cũ khi trạng thái cuối là `COMPLETED`, nhưng giữ cảnh báo với kết quả `PARTIAL`. Regression bao phủ unknown-only, unknown đứng trước fact đã verified, và stale warning sau completion.

Reviewer kiểm tra nhánh dùng chung, không thấy hardcode DEV/test ID, ngày, giá trị, alias hay ngoại lệ OR. Một ghi chú P3 không chặn ở helper gợi ý next checks: dimension đã chọn có thể được gợi ý lặp do so sánh tên qualified/unqualified; không làm sai số liệu hoặc nâng unverifiable thành verified, có thể xử lý riêng.

### 11.3. Local validation

| Kiểm tra trên candidate cuối | Kết quả |
| --- | ---: |
| `scripts/run_chat_first_backend.py --group gate4` | **57 passed, 0 failed** |
| `scripts/run_chat_first_backend.py --group all` | **713 passed, 0 failed** (api 121, hitl 35, evals 95, gate1 305, gate2 53, gate3 47, gate4 57) |
| `ruff check .` | Pass |
| `git diff --check` | Pass |
| `graphify update .` | Pass; graph refreshed (6,586 nodes) |

Wrapper xác nhận canaries, checkout `data/` và `outputs/` không đổi. Không đọc/tune holdout; không thay dữ liệu warehouse.

### 11.4. Live development smoke and repeat-coverage boundary

Final-candidate smoke run `20261210T164923Z-d43926b5` (`gate-4-final-smoke`) chạy DEV-01 và DEV-05, dùng dataset development và warehouse hiện hành: **2/2 captured**, HTTP 200, **0 provider errors**, 0 fallback, 4 advisory warnings. Cả hai kết thúc `COMPLETED`, không có stale partial notice. DEV-01 có contribution numeric verdict `pass`; kỳ comparison `not_assessed` do result-column mapping. DEV-05 có segment contribution `pass`; một số total/region check `not_assessed` do mapping. Independent oracle values trong artifact khớp số hiển thị sau rounding. `review.json` vẫn `pending_review`; runner không tự chấm narrative.

Độ phủ lặp tối thiểu 3 lần cho cả DEV-01..DEV-12 đã được tích lũy ở candidate ngay trước đó (`4a7793b4...`). Candidate cuối **không** được chạy lại đủ 12 case; chỉ chạy smoke hai demo bắt buộc để hạn chế provider usage. Các run trước có rate-limit/retry và một số provider connection failures; chúng được ghi nhận trong artifact, không dùng làm bằng chứng lỗi logic. Vì vậy approval bao gồm local harness đầy đủ và live smoke hai demo trên fingerprint cuối, không khẳng định repeat-3 live coverage trên fingerprint cuối.

### 11.5. Remaining boundaries

- Narrative rubric của full development set chưa được ghi thành score trong runner artifact; trạng thái `pending_review` được giữ trung thực.
- Một số phép đo không được numeric evaluator map cột (`not_assessed`); independent oracle khớp trên hai demo smoke, nhưng đây không phải tuyên bố evaluator tự chấm mọi output.
- Tên CTE chưa được bind, self-join/FULL JOIN tổng quát và source-derived expressions ngoài proof rules có thể tiếp tục `accepted/unverifiable`; chúng không được nâng thành verified.
- Approval không bao gồm holdout/G6, G5 UI/export, production provider reliability hoặc mọi biến thể SQL/natural-language chưa kiểm chứng.

## 10. Re-review độc lập vòng 14 — G4-R10-01 trên candidate `4a7793b4...`

### 10.1. Verdict và định danh

**`APPROVE scoped G4-R10-01 remediation`; không còn blocker trong phạm vi review.** Reviewer độc lập read-only kiểm tra source hiện tại và regression liên quan; reviewer không chạy lại test/probe. Candidate review đúng fingerprint hiện tại:

- Ngày: 2026-12-10; base/HEAD: `82573df39bda285f69027b8fe76e79da55f70290` (các thay đổi đang ở working tree).
- Python fingerprint: `4a7793b429afe24a6a9a23588d01cc358c12ab18e54245a8619ba23509c2b67a` (`dirty=True`).
- SHA-256 `verification.py`: `14751581944e63995740165b19812761a4d067eeff01463a017a3309ed3e915d`.
- SHA-256 regression file: `43e4cd43113b4734bff68b008a72fc7a68af77456645e2bad0a9aa4c3fee3da8`.
- Scoped 33-file manifest: `7e9633dcae91580fe6dcfb21f41bb3e8acccc831584a50ef79c769914d96e19a`.

### 10.2. Tính tổng quát và ranh giới proof

- Scope được đánh giá trên toàn bộ conjunction hiệu lực; tautology phụ thuộc non-NULL chỉ giữ proof khi predicate yêu cầu đã chứng minh miền non-NULL. Hoán vị conjunct không đổi kết quả proof.
- Predicate sai/UNKNOWN vô điều kiện vẫn là contradiction. Tautology đứng riêng hoặc `P OR T` mở rộng scope vẫn bị phát hiện; restriction chưa mô hình hóa làm mất verified thay vì hard-block thiếu căn cứ.
- Cùng nguyên tắc được áp dụng cho WHERE và cohort numerator/denominator. Reviewer xác nhận đường dynamic/subquery còn `unverifiable`, không nâng thành verified; điều kiện JOIN trên nhánh INNER được đưa vào active scope, và repeated key ở LEFT JOIN không tạo verified fact.
- Regression dùng dữ liệu DuckDB mới có NULL/non-NULL, alias/giá trị/kỳ khác nhau, oracle Decimal độc lập, typed-v1 artifacts và matching attempt lineage; bao phủ WHERE permutations và numerator FILTER/CASE/IF, denominator FILTER/CASE cùng negative controls. Không thấy runtime hardcode theo test ID, giá trị, ngày hoặc alias, cũng không có blanket OR exemption.

### 10.3. Validation trên candidate hiện tại

| Kiểm tra | Kết quả |
| --- | ---: |
| `pytest ...::test_codex_g4_r10_01_conjunctive_tautology_3vl_and_cohort_equivalence` | 1 passed |
| `scripts/run_chat_first_backend.py --group gate4` | **55 passed, 0 failed** (`20.50s`); inherited canaries và checkout `data/`, `outputs/` unchanged |
| `ruff check src tests scripts` | Pass |
| `git diff --check` | Pass |
| `graphify update .` | Pass; 6,583 nodes rebuilt |

### 10.4. Giới hạn

Không chạy full `--group all` trên candidate này, không gọi Gemini/provider và không đọc/tune holdout. Denominator `IF` không có probe riêng trong ma trận R10; nhánh đó dùng chung `_verify_cohort_only_predicate` với denominator CASE/FILTER. CTE date alias chưa bind được vẫn accepted/unverifiable; self-join/FULL JOIN tổng quát chưa được chứng nhận. Approval này chỉ áp dụng cho code remediation đã review; không xác nhận lại live-provider, G5 hoặc G6.
