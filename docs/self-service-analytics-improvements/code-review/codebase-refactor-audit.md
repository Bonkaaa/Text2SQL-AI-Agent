# Codebase refactor audit sau Gate 4

**Ngày:** 11/12/2026. **Phạm vi:** audit cấu trúc và khả năng bảo trì, tập trung analytics verification và các caller. Đây là đề xuất refactor, không phải vòng nghiệm thu correctness mới và không thay đổi approval Gate 4.

## 1. Kết luận

Nên refactor trước khi tiếp tục mở rộng verifier. Điểm cần xử lý là nhiều trách nhiệm và trạng thái ngầm nằm chung trong các hàm lớn, cùng việc lắp lại quy trình finalization ở nhiều entrypoint. Chia file chỉ có ích khi ranh giới dữ liệu và chiều phụ thuộc cũng rõ.

Ưu tiên: **verification → test organization → shared finalization → intent/task executor**. Eval runner và frontend làm sau. Không cần rewrite cả hệ thống, framework rule engine, plugin registry hay thêm dependency.

Audit sử dụng Graphify hiện có, thống kê AST các Python source được graph định vị, rà các source hotspot và tìm caller thực trong src/tests/scripts/evals. Không đọc/tune holdout, không chạy live provider hoặc frontend, không chạy lại test vì chỉ tạo tài liệu. Số liệu dưới đây là physical lines và độ dài AST, không phải complexity score hay bằng chứng code sai. Các source nhỏ không được review từng dòng; không tuyên bố đã audit correctness toàn repo.

## 2. Hiện trạng đo được

| File | Tổng dòng | Hàm lớn đáng chú ý |
| --- | ---: | --- |
| `src/agents/analytics/verification.py` | 12.408 | post-execution 2.087; pre-execution 804; completion 766 |
| `tests/agents/test_analysis_verification.py` | 8.417 | Một test 670 dòng; regression R10 519 dòng |
| `evals/self_service_runner.py` | 4.239 | `_worker_run` 391; rescore 188 |
| `src/agents/analytics/intent.py` | 3.500 | `resolve_analysis_intent` 1.085 |
| `src/agents/supervisor.py` | 2.870 | sync implementation 437; async implementation 504 |
| `src/api/analysis_context.py` | 1.346 | `resolve_turn_scope` 394 |
| `src/agents/analytics/task_executor.py` | 1.324 | `aexecute_analysis_task` 1.050 |
| `src/api/resource_approval.py` | 1.320 | `continue_approval` 809 |
| `src/frontend/hooks/useWorkspace.ts` | 768 | Một hook quản lý nhiều vòng đời bất đồng bộ |

Verifier có **157 hàm top-level**, tổng **204 function definitions** khi tính cả hàm lồng bên trong. Vì vậy mốc “5k dòng” trong trao đổi trước không còn phản ánh kích thước hiện tại.

## 3. Các hạng mục ưu tiên

### R01 — Tách trách nhiệm verification thành module có chiều phụ thuộc rõ

**Ưu tiên cao; lợi ích lớn; rủi ro vừa nếu chỉ di chuyển nguyên logic.**

`verification.py` hiện chứa cả SQL proof, kiểm artifact/lineage, tính fact/rollup, đánh giá requirement, tạo headline và kiểm narrative. Những phần này có caller khác nhau và cần thay đổi vì các lý do khác nhau.

Bằng chứng: `verify_sql_pre_execution` tại dòng 5545; `verify_post_execution_sync` tại 7607; `evaluate_completion` tại 9840; `_render_fact_headline_summary` tại 10613; `validate_and_reconcile_narrative` tại 12139. Narrative phụ thuộc một số helper như `_add_month`, `_is_metric_alias`, `_is_approx_equal_double`, nên không thể cắt nguyên phần cuối file mà bỏ qua dependency.

Đề xuất giữ **`verification.py` làm facade public**, re-export bảy symbol hiện nằm trong `__all__`. Đặt implementation trong một package nội bộ có tên khác, ví dụ `verification_core/`, để tránh tạo đồng thời file và package cùng tên `verification`.

| Module dự kiến | Trách nhiệm |
| --- | --- |
| `common.py` | Coercion/formatting và result types thực sự dùng chung; không chứa quyết định scope |
| `sql_structure.py` | CTE/source/alias binding, cast/domain, join và bằng chứng non-NULL |
| `scope_proof.py` | Predicate, SQL 3VL, scope và date coverage dùng chung |
| `metric_proof.py` | Công thức aggregate, numerator/denominator, conditional metrics |
| `pre_execution.py` | Điều phối các proof và tạo pre-execution result |
| `period_mapping.py` | Binding cột kỳ, precision, wide/long result mapping |
| `post_execution.py` | Artifact verification, fact extraction, reconciliation và wrapper sync/async |
| `completion.py` | Requirement verdict và completion status |
| `narrative.py` | Claim binding, headline, narrative validation/repair, next-check presentation |

Đây là ranh giới đích, không phải yêu cầu tạo cả chín module trong một patch. Bắt đầu từ narrative và completion; sau đó di chuyển các nhóm proof theo dependency thực. Những nhóm còn import vòng cần được điều chỉnh ranh giới, không chữa bằng import ngược vào facade.

Chiều mong muốn: structure/common → scope proof → metric proof → pre-execution → post-execution; completion và narrative tiêu thụ models/facts. Facade không được trở thành nơi module nội bộ import helper trở lại. Không gom mọi helper chưa biết đặt đâu vào `common.py`.

### R02 — Chia post-execution thành các bước và thay tuple dài bằng record có tên

**Ưu tiên cao; lợi ích lớn nhất bên trong verifier; rủi ro cao hơn R01.**

`verify_post_execution_sync` dài 2.087 dòng. Nested `_process_single_artifact` tại dòng 7687 dài 1.315 dòng, đọc/ghi các collection của outer scope; `_next_fact_id` dùng `nonlocal fact_counter`. Hàm vừa đọc SQL, kiểm lineage, phân loại shape, tính số liệu, tạo fact, vừa thu thập đầu vào reconciliation.

Các collection `rollup_candidates` tại dòng 7682 và `breakdown_sums` tại 7684 chứa positional tuples dài. Khai báo rollup còn liệt kê tám thành phần, trong khi nhánh unpack tại dòng 9012 dùng chín, gồm `cand_base_verdict`. Đây là lý do cụ thể để dùng record có tên, không phải thêm abstraction theo cảm tính.

Đề xuất:

1. Tách chuẩn hóa artifact/SQL metadata và kiểm lineage thành các helper trả kết quả rõ ràng.
2. Tách các họ extraction đang có: rate/count, scalar/ranking, period totals, grouped contributions.
3. Để per-artifact processing trả một record gồm facts, findings, lineage và reconciliation candidates; outer coordinator merge theo thứ tự hiện tại.
4. Tách cross-artifact reconciliation, premise và final assembly.
5. Dùng một vài `dataclass` nội bộ cho candidate/result. Không biến thành hierarchy hoặc mutable global verification session.

Có 24 call sites dựng `VerifiedFact(...)` trong hàm này. Có thể gom phần provenance lặp bằng một helper nhỏ; giữ `verdict`, `proof_method`, precision và `derivation_inputs` tường minh tại caller. Tuyệt đối không đặt default `verified` trong helper chỉ để giảm số dòng.

### R03 — Thu gọn lắp ráp finalization đang lặp ở nhiều entrypoint

**Ưu tiên cao sau khi R01 ổn định; lợi ích giảm lệch hành vi giữa đường chạy.**

Các đường `nodes.py` verification/completion/presentation, `_reconcile_supervisor_verification_payload` (`supervisor.py:1418`), `turn_response` (`resource_approval.py:111`, verification bắt đầu khoảng 247), và continuation fallback (`resource_approval.py:1193`) đều có phần dựng/coerce verification, reconcile narrative, gọi completion và cập nhật package/status.

Chúng đã dùng cùng core verifier; phần còn lặp là **thứ tự gọi, coercion và đồng bộ output**. Cần giữ các policy khác nhau: snapshot/source, attempt-lineage requirement, terminal error, approval pending, và thời điểm `finalize_next_checks`.

Đề xuất một helper finalization nội bộ với input đã typed, nhận các policy đang cần dưới dạng tham số tường minh; trả package/status/verification đã thống nhất. Entry adapter chịu trách nhiệm đọc snapshot và output dict. Chỉ gom những đoạn có ngữ nghĩa giống nhau; analytics graph vẫn giữ các node trung gian cần cho replan, không gộp tất cả thành một bước finalization sớm.

### R04 — Chia test verifier theo hành vi và cập nhật test runner cùng lúc

**Ưu tiên cao, làm cùng R01; rủi ro thấp đến vừa.**

File test 8.417 dòng trộn planner, SQL proof, provenance, narrative, completion, Supervisor/CLI, approval và projection. Nhiều test được đặt tên theo vòng review, khiến việc tìm test theo hành vi khó hơn. Ví dụ test R10 tại 5862 dài 519 dòng; test rounded-period tại 6635 dài 670 dòng.

Đề xuất thư mục `tests/agents/verification/` chia theo `pre_execution`, `scope_and_nulls`, `post_execution`, `period_mapping`, `narrative`, `completion` và `entrypoints`. Giữ finding ID cũ trong comment/docstring để truy vết. Chia assertion theo hành vi; parameterize những biến thể chỉ khác dữ liệu/SQL. Các integration test cần chứng minh cả flow vẫn giữ integration scope.

Chỉ gom fixture lặp thực sự: in-memory DuckDB, typed artifact builder và completed-attempt lineage. Không tạo một fixture khổng lồ với hàng chục flag. Oracle vẫn độc lập với implementation.

**Điểm dễ bỏ sót:** `scripts/run_chat_first_backend.py:65` hiện chỉ định chính xác file `tests/agents/test_analysis_verification.py`. Khi di chuyển test phải cập nhật group `gate4`, so sánh node IDs/test matrix trước-sau và xác nhận không mất coverage. Test parameterization có thể đổi số collected tests; không dùng việc giữ một tổng số cũ làm tiêu chí duy nhất.

### R05 — Gom cơ chế predicate chung sau khi đã tách module, giữ policy riêng

**Ưu tiên vừa; lợi ích ngăn copy-fix giữa SUM và rate; rủi ro cao.**

`_validate_conditional_predicate_in_agg` (`verification.py:1739`) và `_verify_cohort_only_predicate` (`2501`) đều tách conjunct, phân loại tautology/non-NULL, gom date/non-date clauses và xử lý unknown. `_active_scope_predicate_status` (`6692`) và date-coverage helpers tiếp tục tiêu thụ cùng proof primitives.

Các hàm không tương đương hoàn toàn: SUM còn có payload NULL semantics; denominator/cohort cần chứng minh đúng population và trả scope signature. Không thay toàn bộ bằng một hàm nhiều mode/boolean flags.

Chỉ extract cơ chế thực sự giống nhau: chuẩn hóa predicate, phân nhóm conjunct và record proof evidence. SUM/rate/WHERE adapter giữ quyết định riêng. Trạng thái `proven_match / unverifiable / proven_contradiction`, polarity, SQL NULL, source alias và outer-join preservation phải được giữ nguyên. Không dùng một boolean để thay proof level.

### R06 — Tách sync/async transport khỏi phần pure verification dùng chung

**Ưu tiên vừa; lợi ích vừa; rủi ro vừa.**

Fallback sync tại `verification.py:9213` và async tại `9762` lặp điều kiện budget, dispatch totals query và dựng `QueryArtifact`. Async wrapper chạy pure sync verification trước, rồi chạy lại với combined artifacts khi có kết quả query bổ sung.

Gom decision “có cần query totals hay không”, SQL request và mapping output → artifact. Giữ adapter sync/async gọi đúng budgeted execution API. Chưa có profiling thì không coi chạy lại pure pass là performance bug, và không thêm cache xuyên turn/source. Việc giảm dòng không được làm thay đổi SQL reservation/commit, deadline, cancel hoặc dispatch count.

## 4. Các hotspot ngoài verification

| Hạng mục | Bằng chứng | Đề xuất và thứ tự |
| --- | --- | --- |
| Intent resolution | `intent.py:2227`, một hàm 1.085 dòng | Sau verifier: tách source/inheritance, metric binding, period/baseline, filter/sort và requirement assembly. Tái dùng các helper đã có; giữ một coordinator, không tạo resolver framework. |
| Task execution | `task_executor.py:247`, 1.050 dòng | Tách resume hydration, một attempt SQL generation/validation/dispatch, và outcome→artifact. Outer loop tiếp tục sở hữu retry/budget/attempt lifecycle để dễ thấy giới hạn. |
| Supervisor | `supervisor.py:1833` và `2347` | Hai implementation sync/async dài và cùng có preflight/finalization. Extract pure prepare/normalize/finalize; chưa xóa sync path vì CLI/tests còn caller. Không dùng `nest_asyncio` rộng hơn để ép hai đường thành một. |
| Approval API | `resource_approval.py:512`, 809 dòng | Sau shared finalization: tách hydrate/validate snapshot, resume dispatch và response assembly. Claim/lease/consume approval vẫn ở orchestration boundary để giữ execute-once và ownership. |
| Turn scope | `analysis_context.py:927`, 394 dòng | Tách chuyển đổi message/snapshot khỏi quyết định scope; tận dụng `merge_clarification_drafts` và intent resolver hiện có thay vì thêm resolver thứ ba. |
| Eval runner | `self_service_runner.py`, 4.239 dòng | Tách dataset/contracts, worker isolation, oracle comparison/scoring và run/rescore orchestration. Giữ CLI `python -m evals.self_service_runner` và artifact schema. **Không dùng chung proof/oracle code với production verifier** vì sẽ mất khả năng phát hiện sai lệch độc lập. |
| Frontend workspace | `useWorkspace.ts:63`, 768 dòng | Ưu tiên sau backend: tách pure merge/stale-approval logic và trace-stream lifecycle; hook chính giữ UI orchestration. Bảo toàn account generation, abort, revision và retired approval guards. Chưa có lý do thay state library. |

Không chọn `schema_context.py` hay `models/analysis.py` chỉ vì dài: cần phân biệt khai báo catalog/schema với một hàm điều khiển dài. Catalog lớn nhưng tập trung một trách nhiệm có thể dễ quản lý hơn nhiều module nhỏ.

## 5. Thứ tự triển khai đề nghị

1. **Đợt A — di chuyển có kiểm soát:** test organization + narrative/completion/common extraction; facade public giữ nguyên. Thay đổi import/test runner đi cùng patch. Rà cả test import private helpers và monkeypatch target trước khi di chuyển: re-export một tên không đảm bảo patch còn tác động đúng global của hàm đã chuyển.
2. **Đợt B — ranh giới proof:** move source/cast/NULL, scope/date và metric proof theo dependency thực, chưa gộp algorithm. Sau đó tách artifact processing/reconciliation và thay tuple bằng dataclass. Chia thành patch nhỏ có thể review riêng.
3. **Đợt C — giảm logic lặp:** shared finalization và query transport mapping; gom predicate mechanics sau khi có parity rõ ở WHERE/SUM/numerator/denominator.
4. **Đợt D — phần còn lại:** intent, task executor, approval; eval runner và frontend là các task riêng.

Không nên làm A–D trong một diff. Mục tiêu của đợt A là giảm diện tích phải đọc và giữ nguyên hành vi; đợt B/C mới giảm trạng thái ngầm và logic lặp. Không đặt quota “mỗi file dưới 500 dòng” hay hứa giảm một tỷ lệ LOC chưa đo.

## 6. Điều kiện kiểm chứng khi thực hiện

- Refactor giữ kết quả `is_accepted`, proof level, finding codes, fact values/verdict/provenance, requirement verdict, completion và narrative hiện tại trên regression đã có. Không đổi expected để hợp thức hóa behavior drift.
- Có cả positive, negative, unknown và NULL controls; giữ data/alias/date variations, typed-v1 artifact và matching completed attempts. Cả direct/multi-step, sync/async, approval/resume và legacy-untyped đều cần coverage phù hợp phần vừa sửa.
- Chạy targeted Gate 4 sau mỗi patch; full backend harness và Ruff/diff check khi chốt một đợt. Không lặp full suite sau mỗi lần move nhỏ nếu không có lỗi hay thay đổi mới cần xác minh. Live provider chưa cần cho việc di chuyển code thuần; chỉ cân nhắc nếu thay prompt/provider schema hoặc đường integration chưa có coverage.
- Cập nhật Graphify sau sửa code. Fingerprint và scoped manifest phải ghi lại theo file mới; approval cũ không tự áp dụng cho fingerprint sau refactor. Giữ artifact live lịch sử gắn với candidate đã tạo ra chúng.
- Rà side effects/import cycles và patch targets, không chỉ chạy formatter/import smoke. Không bỏ security, lineage, budget hoặc unknown guards để giảm complexity.

## 7. Tóm tắt theo ponytail-audit

- `shrink:` Bỏ closure artifact-processing khổng lồ và tuple positional dài; thay bằng bước extraction/reconciliation với result record. `verification.py:7607`.
- `reuse:` Gom coercion/finalization thực sự lặp; tái dùng verifier/completion/narrative hiện có qua helper nhỏ, giữ policy tại caller. `supervisor.py:1418`, `resource_approval.py:247` và `1193`.
- `reuse:` Gom budget-check/request/output mapping ở totals fallback sync/async; giữ hai transport adapter. `verification.py:9213`, `9762`.
- `shrink:` Chia multi-case tests và fixture lặp theo hành vi, cập nhật group Gate 4. `test_analysis_verification.py`, `run_chat_first_backend.py:65`.

**net: -0 lines, -0 deps confirmed.** Đây là audit chưa thực hiện patch; chưa đo được số dòng có thể xóa an toàn. Việc move module chủ yếu cải thiện ranh giới, có thể thêm một ít dòng import/dataclass; không quy đổi số dòng được di chuyển thành số dòng tiết kiệm.
