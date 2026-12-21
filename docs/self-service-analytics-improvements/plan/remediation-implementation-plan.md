# Implementation plan — sửa các phát hiện sau Gate 0 trong G1–G4

**Trạng thái:** SUPERSEDED — không dùng để proceed. Remediation hẹp [Gate 0, mục 15](gate-0-implementation-plan.md#15-implementation-plan-sửa-context-và-clarification-trong-g0) đã triển khai và người dùng chốt G0 ngày 04/12/2026. Các lỗi còn lại được ghi trong [backlog bàn giao](../reports/gate-0-known-issues.md); tiếp tục từng gate G1–G6 theo thứ tự và review/proceed riêng, không khôi phục plan remediation này.  
**Cập nhật:** 04/12/2026.  
**Quyết định cũ đã bị thay thế:** tích hợp remediation vào G1 → G2 → G3 → G4. Người dùng đã sửa lại phạm vi thành G0 context/clarification. Nội dung bên dưới giữ làm lịch sử thiết kế, không là yêu cầu triển khai hiện tại.  
**Nguồn chuẩn:** [plan tổng](../../plans/self-service-analytics-generalization.md) và bốn gate plan liên kết bên dưới.  
**Báo cáo kết quả:** [agent-remediation-report.docx](../reports/agent-remediation-report.docx), chỉ ghi bằng chứng và kết quả thực tế; không thay đặc tả triển khai Markdown.

## 1. Phạm vi và thứ tự

Tài liệu này là phần triển khai bổ sung của G1–G4, cung cấp thứ tự công việc và mapping từng lỗi. Các đặc tả gate hiện có tiếp tục áp dụng đầy đủ; không thêm gate hoặc một kiến trúc remediation riêng.

| Gate | Implementation plan chi tiết | Phần bổ sung cần thực hiện |
| --- | --- | --- |
| G1 | [gate-1-implementation-plan.md](gate-1-implementation-plan.md) | Hiệu chuẩn evaluator; date role, unit/precision, intent/context/requirements |
| G2 | [gate-2-implementation-plan.md](gate-2-implementation-plan.md) | Context trước Preflight; checkpoint lifecycle; clarification và comparison policy |
| G3 | [gate-3-implementation-plan.md](gate-3-implementation-plan.md) | Budget/reservation/deadline/resume thực sự có hiệu lực |
| G4 | [gate-4-implementation-plan.md](gate-4-implementation-plan.md) | Premise, full evidence, completeness và narrative trên mọi entrypoint |

Trình tự: hoàn tất đầu vào G0 → G1-T0 evaluator → các bước G1 còn lại → G2 → G3 → G4. Không bật vòng query/replan bổ sung của G4 trước khi G3 được nghiệm thu. G5/G6 giữ phạm vi trong plan tổng; live holdout nghiệm thu ở G6.

G0 code đã được APPROVE; narrative review của sáu development case vẫn pending theo report. Lập kế hoạch không tự hoàn tất hạng mục này. Khi bắt đầu triển khai, kiểm report/đầu vào gate, ghi HEAD/diff thực tế và giữ nguyên các thay đổi G0/build output đã có.

## 2. Vấn đề và bằng chứng đầu vào

| Phát hiện | Bằng chứng đã có | Điều cần chứng minh sau sửa |
| --- | --- | --- |
| DEV-01 | After run: segment contribution pass; quarter totals not_assessed. SQL có Q1/Q2 của năm segment, response thiếu tổng/delta/% và next checks | Requirements đủ; có evidence tổng/đóng góp hoặc partial rõ; một hoặc nhiều SQL đều hợp lệ |
| DEV-02 | SQL và detailed insight có order date; top supplier 76/103; scorer chỉ đọc final_answer, thiếu alias và unit mapping | Disclosure/mapping đúng; full count/membership/rank được đối soát trên cùng cohort, precision đúng |
| DEV-04 | API chỉ truyền clarification_context khi lượt trước chờ clarification; Preflight return trước graph invocation | Context hợp lệ của completed turn đến Preflight và SQL sau reload/restart |
| DEV-05 | Metric/kỳ đã có nhưng Preflight yêu cầu chọn dimension; 0 SQL | Baseline có điều kiện, Planner chọn dimension và kiểm premise trong budget |
| DEV-06 | Fresh chat thiếu kỳ hỏi làm rõ đúng kỳ vọng | Cùng câu trong chain kế thừa kỳ đã chốt; fresh/ambiguous context hỏi đúng phần thiếu |

Không sửa DEV-03; giữ làm regression câu đơn giản. `not_assessed` của evaluator không tự chứng minh SQL hoặc số liệu agent sai. Khớp supplier đầu bảng không chứng minh toàn bảng pass.

Nguồn: [Gate 0 report](../reports/gate-0-report.md), các observation được report dẫn chiếu. Mốc code đã đọc: `src/api/routes/query.py:172–183`; `src/agents/supervisor.py:819–820, 862–914, 950–1008`; `src/api/main.py:98–115`; `evals/self_service_runner.py:80–87, 1766–1793, 1842–1853`. Tìm lại bằng graphify trước sửa vì line có thể thay đổi.

## 3. G1-T0 — hiệu chuẩn evaluator trước khi đo cải thiện

### Công việc

1. Thêm projection các phần narrative hiển thị: `final_answer`, direct answer, detailed insight và callout liên quan. Không lấy SQL, raw rows, câu hỏi người dùng hoặc chỉ riêng backend context làm bằng chứng user đã được công khai date role. Nếu disclosure mâu thuẫn hoặc chưa chứng minh được thì `needs_review`.
2. Mở rộng schema oracle vừa đủ để khai báo ratio/percent và precision hiển thị. Map aliases theo ý nghĩa cột, phát hiện ambiguity. Không suy unit từ ngưỡng giá trị hoặc thêm if theo DEV ID.
3. Chuẩn hóa Decimal theo unit/precision khai báo; giữ exact numerator/denominator để kiểm count/rank. `73.79%` là giá trị hiển thị đã round, không được coi là ratio exact sáu chữ số. So sánh giá trị hiển thị và kiểm thứ tự gốc là hai phép kiểm riêng.
4. Phân biệt full artifact, preview gửi model và UI view qua lineage/row count/limit. DEV-02 full artifact có 214 dòng; không tin câu narrative nói thiếu 204 dòng như bằng chứng full result bị truncate.
5. Khi cần rescore, tạo output mới ghi input run ID, code/scorer/schema/dataset hash và projection áp dụng. Giữ raw/summary cũ; baseline và candidate cùng scorer đã freeze. Metadata development đổi phải có version/hash mới; không tuning bằng live holdout.

### File và kiểm chứng

- File: `evals/self_service_runner.py`, schema/metadata oracle development và `tests/evals/test_self_service_runner.py`, `tests/evals/test_self_service_dataset.py`.
- Check: disclosure trong insight; disclosure xung đột; tên cột nằm trong SQL; alias đúng/ambiguous/không map; ratio-percent tương đương; sai unit/count; top supplier đúng nhưng dòng sau sai; ranking đảo dù rate hiển thị bằng nhau; full result khác preview.
- Nếu hỗ trợ projection totals từ shape khác, projection phải có metadata và proof của aggregate/coverage; không đoán theo case. Thiếu proof vẫn `not_assessed` và ghi lý do.
- Hoàn tất khi fixture đúng/sai phân loại đúng, lỗi mapping không bị bỏ khỏi báo cáo, và rescore có provenance. Báo cáo calibration tách thay đổi verdict do scorer khỏi thay đổi chất lượng agent.

## 4. G1 — semantic metadata, requirements và numeric transport

| Bước | Sửa ở đâu | Công việc và đầu ra |
| --- | --- | --- |
| G1-T1/T2 | `schema_context.py`, `schema_retriever.py`, `tools/metadata_tools.py` | Reuse registry, bổ sung formula/grain/additivity/unit/date role/defaults/JOIN/limitations/version; không tự gán currency |
| G1-T3 | `models/analysis.py`, `analytics/intent.py`, models artifacts/state | Draft nhỏ từ LLM; backend tạo AnalysisContext/AnalysisRequirement, ID/hash/provenance; set/leave/clear rõ |
| G1-T4 | Source identity theo gate plan | Source/snapshot/metric version được backend cấp và revalidate; không tin client hoặc cache stale |
| G1-T5 | `numeric_values.py`, connector và consumer/persistence bị ảnh hưởng | Decimal exact qua checkpoint/pending/Message/SQLRun; legacy/chart projection dùng bản sao |
| G1-T6 | Test và report G1 | Metadata/resolver/numeric round-trip + provider schema smoke + review code |

Metadata phân biệt canonical unit và display unit; date role mặc định phải có nguồn. Requirements có thể mô tả comparison, contribution, numerator/denominator, limitations và next checks. Số task không phải acceptance criterion; G4 mới liên kết requirement với fact và cấp verdict.

Kiểm chứng theo ma trận G1: đổi supplier/ship mode, customer/supplier geography, JOIN/count distinct, mẫu số 0 undefined, expression an toàn chưa chứng minh grain, Decimal lớn/scale/null/DOUBLE/VARCHAR và source/WAL/reconnect/version. Không nâng float legacy thành exact fact.

**Bàn giao:** registry/context/requirements/unit/numeric schema dùng chung, test và report đạt G1; không xây context hoặc numeric contract thứ hai ở gate sau.

## 5. G2 — sửa memory/context trước Preflight

### 5.1. Xác minh đường lưu và khôi phục

1. Trace `session_id → thread_id`, Message persisted và checkpoint qua reload/restart bằng storage tạm. Chứng minh riêng storage persistence, graph restore, scope tới Preflight và scope trong SQL. Không kết luận SQLite bị hỏng chỉ từ DEV-04.
2. Giữ `Message.metadata_json` làm business context bền vững theo turn; `AsyncSqliteSaver` giữ execution state và resume. Dùng schema G1, không thêm memory database/global last-context.
3. Điều tra `discard_interrupted_checkpoint`: hiện chỉ xóa graph thread khi còn interrupt. Mọi sửa phải giữ execute-once, pending binding và completed context trong Message. Graph state/messages cũng chịu quyền/source hiện tại, không đưa PII hoặc scope đã bị từ chối trở lại prompt.

### 5.2. Load → merge → bind → propagate

1. Thêm `reference_turn_id` optional theo G2. Loader `src/api/analysis_context.py` chỉ đọc reference cùng owner/conversation, kiểm schema/source/version/quyền. Explicit reference sai không fallback.
2. Dùng head selection đã mô tả ở G2 §2.1: follow-up hợp lệ supersede ancestor cho implicit choice; nhiều head phù hợp hỏi chọn; ERROR/cancelled không supersede head tốt. Câu độc lập tự đủ scope tạo context mới.
3. Load reference metadata đã qua policy trước missing-information decision. Tier 1 kiểm câu hỏi gốc; structured Preflight hiện có nhận context và tạo draft; backend resolve scope/merge. Không gọi LLM thêm chỉ để đọc scope và không dùng mock detection/skip_clarification làm production bypass.
4. `set` ghi đè, `leave` kế thừa, `clear` xóa đúng field. Giữ metric/kỳ/date role tương thích cho “vẫn kỳ đó”; đổi KPI/dimension thì bỏ sort/sample/field không tương thích.
5. Bind original question/context/requirements/hash trước dispatch bằng transaction ngắn; requested reference và resolved reference lưu riêng. Replay không chọn lại lịch sử; provider/schema lỗi trả lỗi kỹ thuật, không giả ALLOWED hoặc gọi là user mơ hồ.
6. Propagate qua sync/async Supervisor, DIRECT/MULTI_STEP, Planner, SQL Generator, synthesis và approval. ContextVar chỉ là bridge scoped theo request, reset trong `finally`; reload đọc persisted metadata.

File: API context loader, `routes/query.py`, `conversation_turns.py`, supervisor/preflight/prompt, graph/adapter/caller, API/state models, response assembler, resource approval/pending. Frontend request/retry giữ đúng question/turn/reference UUID server cấp; không tự gắn turn cuối cho mọi câu.

### 5.3. Acceptance

- January → reload → MACHINERY → February → bỏ segment; restart giữa các lượt: SQL và dữ liệu dùng đúng scope, không chỉ JSON context đúng.
- Hai head khác nghĩa, explicit ancestor, independent new question, legacy context, account/session khác, role/source/version đổi.
- Completed → pending/rejected/expired/cancelled → follow-up: context hợp lệ còn dùng được; approval và SQL không replay; state cũ không hồi sinh quyền đã mất.
- Clarification lưu pending intent/phần đã biết; lời đáp ngắn bổ sung phần thiếu. Câu cùng session đã có kỳ không hỏi lại kỳ vô điều kiện.

## 6. G2 — DEV-05/06: baseline và clarification có điều kiện

Missing dimension và missing baseline là hai quyết định độc lập. Với metric/kỳ đã rõ, Planner chọn chiều điều tra từ metadata. Comparison scope được resolve trước và lưu cùng context:

1. Baseline explicit của câu hiện tại được ưu tiên; nếu kế thừa thì chỉ giữ baseline explicit cũ còn tương thích.
2. Nếu mục tiêu cần so sánh và baseline vẫn thiếu, chỉ derive previous-period khi grain/calendar, biên kỳ và semantics metric phù hợp. Giữ cùng date role/tập nền/filter trừ khi user nói khác.
3. Đổi focal period tính lại derived baseline; baseline explicit mâu thuẫn thì hỏi đúng phần đó. Lưu policy version/calendar/grain/provenance và hiển thị giả định trong nội dung chính.
4. Khoảng tùy ý không có grain, lịch tài chính chưa có metadata, snapshot thiếu lịch sử hoặc coverage chưa đủ: clarification có mục tiêu hoặc limitation. Không chọn kỳ khác để tạo giảm; MIN/MAX và query 0 dòng không chứng minh kỳ đầy đủ.
5. G2 chuẩn hóa scope; G4 kiểm premise bằng dữ liệu trước khi diễn giải và phân rã contribution. G3 giới hạn mọi query bổ sung.

DEV-06 fresh chat không có kỳ/context: hỏi kỳ và chưa dispatch. Cùng câu trong chain có context rõ: kế thừa metric/kỳ tương thích. Nhiều context hợp lệ: hỏi chọn. Câu tự đủ scope độc lập: resolve fresh, không mang filter cũ.

Kiểm bằng tháng/quý/năm, năm nhuận, thay focal period, explicit baseline khác default, snapshot, kỳ tùy ý và nguồn thiếu coverage. Kiểm giả định trên response chính, persisted reload và approval.

## 7. G3 — budget/deadline/resume trước vòng bổ sung bằng chứng

| Bước | File/điểm sửa | Bằng chứng hoàn tất |
| --- | --- | --- |
| G3-T1 | `models/analysis.py`, `analytics/query_budget.py` | Backend cấp budget identity; 3 task/5 SQL/120 active seconds/3 retry per task |
| G3-T2 | Executor/probe/verifier/control dispatch | Reserve trước dispatch; kiểm lại tại warehouse; primary/retry/probe/verification dùng chung counter |
| G3-T3 | `llm_service.py`, connector, config | Remaining timeout tới provider/retry/backoff và warehouse; interrupt/join/quarantine có evidence |
| G3-T4 | Pending/resource approval, query/SQLRun | Durable reservation/CAS, replay/concurrent approve execute-once, binding context/source/role/SQL |
| G3-T5/T6 | Trace/response assembler, tests/report | Active/wait time giữ qua resume/restart, late callback không dispatch sau terminal |

Trần không phải số phải dùng hết. SQL editor có execution scope riêng. Waiting approval không tính active time; restart không tự cấp thêm 120 giây. Không phục hồi được budget thì dừng an toàn với reason. Remote cancellation chưa xác nhận phải ghi unknown; connector chưa sạch không được tái sử dụng.

Kiểm SQL thứ sáu/task thứ tư/retry thứ tư, deadline trước dispatch, parse/semantic failures trước dispatch, double approve/crash/restart/replay, source/role/SQL/context stale, timeout/quarantine. Hết budget giữ phần có căn cứ và phần thiếu; không báo completed giả. Không cấp budget con cho G4.

## 8. G4 — đủ mục tiêu, premise và full evidence

### 8.1. DEV-01: requirement → evidence → completion

1. Router/Planner nhận original question và requirements G1/G2. LLM chỉ tạo draft goal/hypothesis/task/expected evidence; backend gắn IDs/context/budget. Một task/SQL có thể phủ nhiều requirement.
2. Trước SQL, verifier dùng AST/metadata kiểm metric/grain/JOIN/date/filter/ranking/sample. SQL tương đương CASE/FILTER/CTE/alias phải có đường xử lý; không so template. Mâu thuẫn chứng minh được dùng feedback/retry trong G3; chưa chứng minh được giữ unverifiable.
3. Sau SQL, map evidence bằng lineage/scope/source/attempt. Chỉ derive tổng từ complete partitions không chồng lắp, đúng grain, kể cả nhóm null, bằng số canonical chưa round. Preview/top-N hoặc các số đã round không đủ proof để gắn exact total.
4. Đối soát totals/delta/% và tổng contribution theo precision khai báo; baseline 0 làm % undefined. Thiếu bằng chứng thì aggregate/probe bổ sung qua G3 hoặc PARTIAL ghi requirement missing/unverifiable. Không bắt mọi câu có một SQL tổng riêng.
5. Backend render số/rank từ facts; next checks có phần trả lời phù hợp dữ liệu và giới hạn. Narrative định tính được chấm rubric; contribution không tự chứng minh nhân quả, LLM không tự cấp verified.

### 8.2. DEV-02/05 và các đường thực thi

- DEV-02: kiểm full membership/count/denominator/minimum sample/exact rank cùng cohort; ratio/percent theo unit và precision G1. Display rounding không tạo tie giả; top supplier khớp chưa đủ full-table PASS.
- Truncation: dùng full artifact, model preview và UI lineage; narrative không được báo full result mất hàng chỉ vì preview ngắn.
- DEV-05: Planner nhận baseline policy G2, chọn dimension có dữ liệu trong budget. Query kiểm premise trước; không giảm thì chỉnh kết luận, thiếu coverage/baseline thì ghi limitation. Sau đó mới phân rã khi đủ bằng chứng.
- DIRECT hiện có thể bỏ Evidence Analyzer. Verification/completion phải nối mọi DIRECT/MULTI_STEP/CLI/approval-resume; không chỉ thêm node sau Evidence Analyzer. Persist canonical context/requirements/verification trước legacy projection.

File: `analytics/verification.py`, graph/nodes/planner/task_executor/evidence_analyzer/response_synthesizer/artifact_context; supervisor, response assembler, resource approval, models và prompts tương ứng.

### 8.3. Acceptance

Một SQL đủ nhiều mục tiêu và nhiều SQL cho cùng mục tiêu; paraphrase/reorder requirements; totals/contribution không khớp; baseline 0; sai scope/metric/sample/rank; thiếu next checks; provider fallback; budget exhausted; missing source/no-data/partial. FULL API và CLI/resume phải có assertion lineage/coverage/status, không chỉ unit verifier.

## 9. Kiểm chứng, review và bàn giao

### 9.1. Môi trường và cách đo

- Ghi HEAD/diff, code/scorer/dataset/source/model/settings hashes. App/checkpoints/pending/trace storage tạm và warehouse copy read-only; bảo vệ canary và raw artifacts. Không seed/test trên dữ liệu người dùng.
- Đăng ký test mới vào wrapper G0, kiểm CLI thực trước khi chạy. Chạy test phù hợp mỗi thay đổi, Ruff và `git diff --check`; sau sửa code chạy `graphify update .`.
- Baseline/candidate cùng scorer/model/config/source. Append development variants có hash mới, giữ expected gốc; ghi cả provider error, timeout và clarification không cần thiết. G6 mới đánh giá holdout live, không tuning bằng holdout.

```powershell
# Lệnh dự kiến khi triển khai, không phải kết quả đã chạy
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\ruff.exe check .
git diff --check
.venv\Scripts\python.exe -B -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --preflight
# Live/repeat/group cụ thể theo plan gate, sau khi đầu vào và scope được xác nhận
graphify update .
```

### 9.2. Review code bắt buộc

1. Sau từng gate và diff cuối, gọi subagent `gpt-6.1-sol` / `xhigh`, read-only; cung cấp requirements/plan, baseline HEAD, toàn bộ diff kể cả file mới, fingerprint và test/live evidence. Không cho reviewer sửa code hoặc gọi reviewer khác.
2. Fingerprint = SHA-256 của danh sách path có thứ tự, mỗi path UTF-8 + NUL + file bytes + NUL. Ghi rõ danh sách input và include evaluator/backend/frontend plumbing đã sửa.
3. Xử lý findings hợp lệ, kiểm tra bị ảnh hưởng rồi cùng reviewer review lại. Chỉ đóng gate khi không còn Critical/Important và có APPROVE cho fingerprint code cuối. Thay code sau APPROVE cần review mới.
4. Verdict plan, code và human narrative ghi riêng. PLAN_APPROVE không chứng minh code đúng; G0 review không thay review G1–G4.

### 9.3. Báo cáo và rollback

Báo cáo Word chỉ ghi từng bước đã làm: bằng chứng gốc/root cause; file/hàm/diff; thay đổi hành vi; lệnh/kết quả/run IDs; lỗi provider/integrity/cleanup; finding/cách xử lý/review rounds/fingerprint; giới hạn và bàn giao. Mục chưa làm ghi chưa triển khai, không điền PASS từ plan. Reports Markdown từng gate giữ quy ước repo và liên kết vào báo cáo chung.

Payload mới optional/versioned; rollback phải kiểm reader/serializer/pending compatibility. Không rewrite lịch sử hoặc backfill verified; pending version không hiểu phải kết thúc an toàn. Giữ workspace/stash/warehouse/volume và dùng candidate storage riêng.

## 10. Checklist sẵn sàng và hoàn tất

- [x] Người dùng chốt tích hợp vào G1–G4 hiện có.
- [x] Kế hoạch triển khai, file, acceptance và dependencies nằm trong Markdown; Word là báo cáo.
- [x] Subagent `gpt-6.1-sol` / `xhigh` review lại plan tổng, G1–G4 và implementation plan Markdown, trả `PLAN_APPROVE`, không còn finding. Verdict này chỉ đánh giá kế hoạch.
- [ ] Người dùng chấp nhận phiên bản kế hoạch hiện tại và yêu cầu triển khai.
- [ ] Đầu vào G0 được nghiệm thu, gồm narrative review còn pending.
- [ ] G1 evaluator/semantic/numeric → G2 context/clarification → G3 budget → G4 verification/completeness đã triển khai và đạt DoD riêng.
- [ ] Source/storage/canary được bảo vệ, test/Ruff và live evidence tương ứng đạt; lỗi và giới hạn còn lại được ghi trung thực.
- [ ] Code review APPROVE đúng fingerprint cuối; narrative review theo gate có kết quả; không dùng số DEV pass làm bằng chứng tổng quát duy nhất.

Không còn câu hỏi về cách tổ chức phạm vi. Giai đoạn hiện tại là hoàn thiện kế hoạch theo yêu cầu; chưa có code remediation được triển khai hoặc nghiệm thu.
