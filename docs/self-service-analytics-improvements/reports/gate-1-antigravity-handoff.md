# Bàn giao Gate 1 để tiếp tục trực tiếp trên Antigravity

**Ngày bàn giao:** 05/12/2026, múi giờ Asia/Bangkok.  
**Workspace:** `D:\Text2SQL-AI-Agent` — Windows / PowerShell.  
**Branch hiện tại:** `codex/chat-first-baseline`.  
**HEAD kiểm tra khi bàn giao:** `82573df39bda285f69027b8fe76e79da55f70290`.  
**Trạng thái sản phẩm:** Gate 1 **IN_PROGRESS**, chưa có final review/sign-off toàn G1. Chưa bắt đầu triển khai các gate tiếp theo trong luồng này.

## 1. Quyết định chuyển giao và tài liệu cần đọc

Người dùng chuyển toàn bộ công việc code tiếp theo sang Antigravity. Antigravity trực tiếp khảo sát, sửa code, kiểm thử và cập nhật báo cáo; không cần gọi Codex làm điều phối hay chờ Codex giao từng việc. Model triển khai đã chọn là **Gemini 4 Neon High** (`gemini-4-neon-high`); xác minh còn khả dụng trong phiên mới và báo rõ nếu phải thay đổi.

Goal điều phối trong Codex đã được người dùng clear. Điều đó không đóng Gate 1 và không xóa code đang có.

Đọc theo thứ tự:

1. `AGENTS.md`.
2. File bàn giao này.
3. `docs/self-service-analytics-improvements/plan/gate-1-implementation-plan.md` — phạm vi G1, T0–T6, acceptance và checklist.
4. `docs/self-service-analytics-improvements/reports/gate-1-report.md` — evidence, review findings, hashes và hạn chế.
5. `docs/plans/self-service-analytics-generalization.md` — yêu cầu tổng và ranh giới các gate.
6. `docs/self-service-analytics-improvements/reports/gate-0-report.md` và `gate-0-known-issues.md` cùng thư mục — baseline G0 và lỗi bàn giao.

**Nguồn trạng thái:** worktree hiện tại + report/plan G1 + file này. Plan tổng và tài liệu G0 vẫn có câu lịch sử “G1–G6 chưa triển khai”; không dùng câu đó để làm lại G1 từ đầu. Hai plan `remediation-implementation-plan.md` và `analysis-correctness-implementation-plan.md` đã SUPERSEDED, không mở luồng triển khai song song.

G0 là **CLOSED_ACCEPTED_WITH_KNOWN_ISSUES**, được người dùng chấp nhận ngày 04/12/2026. Narrative của sáu ca development vẫn pending human review, bàn giao tới nghiệm thu chất lượng; không tự đổi thành PASS. Không mở lại runtime G0 chỉ để làm xanh ca mẫu.

## 2. Đã làm đến đâu

Các số test dưới đây là bằng chứng được ghi trong report phiên trước, không phải test chạy lại ngày bàn giao. Suite có file trùng nhau; không cộng các số thành tổng coverage.

| Task | Đã thực hiện | Trạng thái còn lại |
| --- | --- | --- |
| **T0 — evaluator** | Unit/precision bằng Decimal theo metadata; giữ numerator/denominator và ranking chưa làm tròn; alias ambiguity; disclosure vai trò ngày trên nội dung hiển thị và phạm vi áp dụng; full artifact vs preview/coverage; intended top-K LIMIT; rescore ghi output mới. Scoped runner gần nhất **65 passed in 1.01s**, Ruff/diff-check pass. | **Chưa xong.** Finding rescore chưa xử lý: SQL hoặc cài đặt oracle đổi nhưng giữ cùng `oracle_id` không được dùng kết quả oracle cũ như còn hợp lệ. Chưa chạy development preflight/rescore trên artifacts thật; chưa chạy lại full eval group sau sửa mới nhất. |
| **T1 — semantic registry** | Mở rộng metric/date/dimension/JOIN metadata; validator formula dependencies, required columns và từng cặp JOIN key/predicate; phân biệt role/alias/cardinality. | Review độc lập **APPROVED scoped T1/T2**, 0 actionable findings; suite chung **65 passed in 0.46s**, Ruff/diff-check pass. Chưa phải nghiệm thu toàn G1. |
| **T2 — retrieval/render** | Metadata tools/render/retriever dùng chung registry; trả metadata ngữ nghĩa và ambiguity; bỏ coverage ngày hardcoded; giữ đường JOIN theo role. | Cùng approval/evidence T1/T2. Không cần dựng lại registry. |
| **T3 — draft/context/resolver** | Có `AnalysisIntentDraft`, backend context/requirements và pure deterministic resolver. Set/leave/clear, AST-safe expressions, RBAC kế thừa, date/snapshot/baseline, filters/sort/top/sample và provenance. Review **APPROVED T3-only**, 0 findings; lúc review T3 suite **25 passed in 0.36s**. | **Provider structured-output smoke chưa chạy**, chưa chứng minh provider compatibility. `ResolverCatalog` được tiêm vào; chưa có evidence tích hợp live API/Preflight — phần đó thuộc G2. T4 sau đó mở rộng source/version fields và test trên cùng các file. |
| **T4 — source identity/version** | Fingerprint DuckDB gồm DB+WAL; canonical path/file identity binding, generation/stat cache, kiểm ổn định tại cache hit/sau hash, deep-copy identity. Borrowed/unverifiable connections fail-closed về độ tin cậy snapshot. Resolver có generic source/metric-version invalidation. Sửa **4 P2** qua các vòng review; **APPROVED scoped T4**, 0 findings; **60 passed in 13.23s**, Ruff/diff-check pass. | **Chỉ hoàn thành một phần. Approval-resume invalidation chưa triển khai/kiểm chứng** do permission denial. Không ghi T4 DONE. |
| **T5 — canonical numeric transport** | `typed-v1`, Decimal exact string + type/precision/scale; int/DOUBLE/VARCHAR tách đúng; metadata truyền qua models/consumers/persistence; chart nhận bản sao số không mutate canonical. Sửa 3 P2 về provenance đồng nguồn, precision inference và kết quả rỗng `[]`. | Review lần 3 **APPROVE T5-only**, 0 findings. Focused AGY **14 passed in 1.38s**, Codex rerun **14 passed in 1.72s**. Backend **97 passed in 5.60s** và ChartView **2 passed** là bằng chứng lịch sử. Cần kiểm tương tác sau các thay đổi T4/tiếp theo. |
| **T6 — regression/smoke/review/report** | Plan và report đã có, cập nhật tiến độ. Có các review scoped. | **Chưa xong.** Chưa kiểm chứng toàn phạm vi G1 trên snapshot cuối, chưa final review G1 với baseline G0, chưa sign-off G1. |

Reviewer trước đây là **gpt-6.1-sol / xhigh, read-only**. Approval T1/T2, T3, T4 hoặc T5 chỉ áp cho phạm vi/snapshot đã review; không gộp thành final approval toàn G1.

## 3. Bản đồ file và worktree

Trước source search/read phải tuân thủ Graphify và quyền truy cập hiện tại. Danh sách dưới đây là nơi định vị từ các công việc đã ghi nhận:

- **T0:** `evals/self_service_runner.py`, `evals/datasets/self_service_development_vi.json`, `tests/evals/test_self_service_runner.py`, `tests/evals/test_self_service_dataset.py`.
- **T1/T2:** `src/utils/schema_context.py`, `src/agents/tools/metadata_tools.py`, `src/agents/schema_retriever.py`; test ở `tests/utils/test_schema_context.py`, `tests/test_metadata_tools.py`, `tests/agents/test_schema_retriever.py`, `tests/test_grounding_profiling.py`.
- **T3/T4 resolver:** `src/models/analysis.py`, `src/agents/analytics/intent.py`, `tests/agents/test_analysis_intent.py`.
- **T4 connector:** `src/utils/db_connector.py`, `tests/utils/test_db_connector.py`.
- **T5 helper/assembler:** `src/utils/numeric_values.py`, `src/utils/response_assembler.py`, `tests/utils/test_numeric_values.py`, `tests/test_response_assembler.py`.
- **T5 propagation/persistence đã ghi nhận:** `src/models/{artifacts,state,api_schemas,sql_schemas}.py`, `src/database/{models,session}.py`, `src/agents/analytics/{semantic_validator,artifact_context,response_synthesizer,task_executor}.py`, `src/agents/control_pipeline/nodes.py`, `src/api/{conversation_turns,resource_approval}.py`, `src/api/routes/sql_runs.py`.
- **T5 chart compatibility:** `src/frontend/types/api.ts`, `src/frontend/components/workspace/views/ChartView.tsx` và `ChartView.test.tsx`.
- **Wrapper kiểm chứng:** `scripts/run_chat_first_backend.py`. Khảo sát cách cô lập và group thực tế trước khi gọi; không giả định wrapper chỉ đọc development.

### Worktree chưa commit

HEAD không chứa toàn bộ công việc G0/G1. `git status` có nhiều modified/untracked và chưa có commit G1 riêng. Không thể coi mọi diff so với HEAD là G1; có cả baseline remediation G0 và artifact cũ.

Untracked quan trọng gồm `docs/plans/`, `docs/self-service-analytics-improvements/`, evaluator/datasets, `src/models/analysis.py`, `src/agents/analytics/intent.py`, `src/utils/numeric_values.py`, các test mới và helper G0. Có cả `.vite/` và `src/frontend/.next-phase6-clean/`. `graphify-out/graph.json` đang dirty.

Giữ nguyên mọi thay đổi/artifact. Không reset/clean/checkout đè, không xóa untracked/build output/stash/storage để tạo baseline sạch, không stage/commit tất cả chỉ để chụp trạng thái. Khi review, phân biệt thay đổi G0 và G1.

## 4. Blocker thực tế

### 4.1. AGY headless thiếu command permission

`agy models` xác nhận `gemini-4-neon-high` có sẵn. Nhưng AGY CLI headless tự từ chối tool cần quyền `command` vì không thể hiện prompt xin quyền. CLI báo `--mode auto` không khả dụng trên Windows hiện tại; thử `--sandbox` cũng không chạy được command.

Đây là lỗi thực thi/quyền của đường gọi AGY headless trong phiên Codex, **không phải provider smoke đã chạy và schema bị provider từ chối**. Chưa có provider request trong lần thử đó.

Trong Antigravity trực tiếp, dùng cơ chế duyệt command của phiên hiện tại; không cần gọi thêm AGY CLI từ bên trong Antigravity. Không dùng `--dangerously-skip-permissions` để bỏ qua quyền hàng loạt. Lượt bàn giao không đổi settings/quyền AGY.

### 4.2. Những permission denial trước đó

Phiên cũ đã gặp:

- T0: patch finding rescore bị từ chối.
- T3: Graphify query provider/schema trả về node bị hạn chế.
- T4: Graphify `explain` trên `PendingApproval` bị từ chối, kèm chỉ dẫn không dùng lệnh/công cụ khác vào cùng target; approval-resume invalidation chưa được khảo sát/sửa.
- Caller liên quan cần quyền riêng gồm `src/api/resource_approval.py`, `src/agents/analytics/pending_store.py`, `src/api/routes/query.py`, `src/agents/analytics/task_executor.py` và phần approval/resume của control pipeline.
- Preflight/rescore/full eval group và full Graphify update chưa chạy lại vì có thể đọc storage/holdout bị bảo vệ.

Report ghi nhận một lượt khảo sát trước đã đọc một số caller sau denial nhưng không sửa/chạy test chúng. Không dùng sự cố đó làm quyền tiếp tục truy cập.

Trong môi trường Antigravity mới, xác minh quyền của thao tác cụ thể và dừng nếu vẫn bị từ chối; nêu file/lệnh và lý do để người dùng duyệt. Việc chuyển công cụ không tự động hủy denial hoặc cho phép né nó. Lịch sử denial cũng không chứng minh code không thể sửa trong phiên được cấp quyền phù hợp.

### 4.3. Storage và holdout

Phiên cũ đã tránh đọc/ghi/chạy `evals/datasets/self_service_holdout_vi.json`, `data/tpch.duckdb` và nội dung dưới `outputs/`. Không chạy live holdout để tuning; không sửa oracle SQL/câu hỏi/expected answer để hợp thức hóa kết quả.

G1 vẫn cần preflight/rescore và regression theo plan. Nếu cần warehouse/artifacts baseline, yêu cầu quyền cho thao tác read-only cụ thể và dùng candidate app storage/copy cô lập được phép; không ghi đè raw run, warehouse hoặc kết quả G0. Giữ source/canary integrity. Các lệnh ví dụ trong plan không phải batch được phép bỏ qua giới hạn.

Full `--group evals` lịch sử đạt 79 test nhưng có đọc/validate holdout. Đó không phải evidence suite cuối G1 và không chứng minh gọi full group là an toàn.

### 4.4. Graphify có thể stale

Graph có 5244 nodes ở lần query bàn giao. Query metadata scoped đã chạy được trong lượt này; chỉ dùng để định vị. Query bị cắt theo budget và graph chưa được cập nhật sau tất cả thay đổi G1.

Theo `AGENTS.md`, chạy `graphify query "<câu hỏi cụ thể>"` trước source search/read; dùng path/explain phù hợp và chỉ đọc source đã định vị. Query bị từ chối thì không né bằng raw search/traversal khác vào cùng target.

Sau code change, phải xử lý yêu cầu `graphify update .`. Phiên cũ chưa xác minh được cơ chế exclude an toàn cho holdout/warehouse/outputs nên chưa chạy lại. Kiểm help/config phiên bản thực và quyền trước update; không tự giả định cờ exclude hoặc full-scan khi chưa giải quyết phạm vi.

## 5. Công việc tiếp theo và acceptance

### 5.1. Chốt baseline phiên mới

Đọc tài liệu mục 1, kiểm branch/HEAD/status/hashes/diff. Dùng Graphify scoped để định vị source được phép đọc. Tách G0 khỏi G1 khi review diff và lập checklist acceptance từng bullet G1. Không chép trạng thái task thành DONE hoặc viết lại registry/resolver/numeric helpers đã có.

### 5.2. T0 — rescore theo provenance tổng quát

Cùng `oracle_id` nhưng SQL hoặc cài đặt chấm điểm thay đổi thì oracle result đã lưu có thể sai. Ràng buộc reuse với fingerprint nội dung và các input ảnh hưởng phép chấm; từ chối hoặc tính lại nếu không chứng minh được tương thích. Không chỉ đối chiếu tên ID.

Acceptance:

- Thay SQL dưới cùng ID không tạo PASS từ oracle result cũ.
- Thay settings ngữ nghĩa/chấm điểm không reuse âm thầm.
- Metadata đổi nhưng thực sự tương thích phải có chính sách rõ; không vô hiệu hóa rescore tùy tiện.
- Test fixture độc lập, nhiều ID và biến thể SQL/settings; không branch theo DEV ID.
- Output rescore mới có scorer/schema/dataset provenance, input run ID và mapping thay đổi; raw artifact/summary G0 giữ nguyên.
- Preflight/rescore dữ liệu thật chỉ chạy khi quyền đã rõ; nếu chưa được phép thì vẫn incomplete.

### 5.3. T3 — structured-output smoke trên provider thật

Xác định provider/model từ cấu hình app mà không in secrets. Gọi structured output với `AnalysisIntentDraft` và input tổng hợp không nhạy cảm; schema chỉ chứa ý định/scope, không quyền/budget/source hash/backend IDs. Xác nhận provider chấp nhận schema và parse được kết quả; mock/schema generation đơn thuần không chứng minh compatibility.

Nếu cần sửa schema, giữ contract set/leave/clear, provenance và resolver; chạy regression chịu tác động. Rà cách dựng `ResolverCatalog` từ metadata chung khi cần, tránh registry thứ hai định nghĩa khác. Tích hợp hỏi tiếp/API/Preflight đầy đủ vẫn thuộc G2.

### 5.4. T4 — approval-resume invalidation

Chỉ khảo sát/sửa caller sau khi quyền target cụ thể đã được giải quyết.

- Kiểm source identity/snapshot/generation/trust và metric versions tại resume trước dispatch warehouse mới.
- Context/approval cũ không tiếp tục chạy khi nguồn/metric đổi; thiếu provenance hoặc snapshot không ổn định phải fail-closed.
- Giữ replay/idempotency/owner/RBAC/audit và session isolation; không có đường warehouse né deterministic control pipeline.
- Test nguồn/metric không đổi, từng kiểu thay đổi, reconnect, legacy thiếu metadata và resume/replay; dùng storage/database fixture cô lập.
- Kiểm tương thích numeric T5 qua approve/reload và kết quả rỗng, không mất precision.

### 5.5. T6 — kiểm chứng toàn G1 và final review

Rà hết acceptance plan G1: 11 metric nền, grain/date/unit/version/limitation, customer/supplier geography, composite JOIN partsupp, distinct orders/AOV, denominator 0, safe expressions và resolver semantics.

Kiểm Decimal exact xuyên connector → artifact/state → checkpoint/Message/pending/SQLRun → response/reload. DOUBLE/int/VARCHAR/null đúng loại, chart/legacy projection là bản sao.

Chạy focused tests phù hợp rồi regression G0/G1 trong storage cô lập; kiểm wrapper/groups/conftest trước. Chạy Ruff/diff-check, xử lý Graphify update theo quyền; ghi command, exit code, thời điểm và snapshot.

Final review phải xét toàn G1 và baseline G0, không chỉ vài file vừa sửa. Yêu cầu review gốc là reviewer độc lập read-only `gpt-6.1-sol/xhigh`. Nếu Antigravity không có reviewer đó, ghi rõ còn thiếu hoặc đề xuất reviewer thay thế cho người dùng quyết định; không giả lập approval hoặc bắt buộc quay lại Codex để code.

Sửa findings, rerun phần chịu tác động và review lại fingerprint cuối; code đổi sau approval cần review tương ứng. Cập nhật plan/checklist/report. Chỉ chốt G1 khi acceptance có evidence và final review hoàn tất; không chuyển sang G2 để né phần còn thiếu.

## 6. Quy tắc tổng quát và ranh giới

- Người dùng nhấn mạnh: sửa mọi trường hợp thuộc contract, không fix cứng một case. Không branch theo DEV ID, câu hỏi mẫu, supplier, kỳ cụ thể hoặc expected answer.
- Reuse registry/Pydantic/stdlib Decimal; không tạo builder/framework mới chỉ để đổi metric/dimension/filter/sort.
- SELECT-only bằng AST; PII/RBAC fail-closed; cost/HITL/audit tất định; retry tối đa 3; state/file trung gian gắn thread/session.
- Natural DATE TPC-H, không `date_dim`. Net revenue `SUM(l_extendedprice*(1-l_discount))`; inventory `SUM(ps_availqty*ps_supplycost)`. `gross_revenue` legacy vẫn là giá niêm yết; doanh thu sau thuế có ID riêng.
- Không tự khẳng định đủ kỳ dữ liệu hoặc gắn USD; inventory snapshot không thành lịch sử tồn kho.
- Pure resolver không cấp `verified`/`satisfied` khi chưa có evidence gate sau.
- G1 gồm semantic metadata, draft/context/requirements, pure resolver/source identity, numeric transport/evaluator calibration. Context integration đầy đủ G2, budget G3, verification/completion G4 và projection/UI tổng thể G5 vẫn ở gate tương ứng.
- Dùng skill phù hợp, đặc biệt graphify/ponytail/requesting-code-review. Tiếp tục các chỉnh sửa thường lệ đã được cho phép; chỉ yêu cầu thao tác/quyền thực sự thiếu.

## 7. Xác minh ngay trong lượt bàn giao

Ngày 05/12/2026, Codex đọc tài liệu liên quan, kiểm branch/HEAD/`git status`, trạng thái goal và SHA-256 của 16 file dưới đây. **16/16 hash khớp report** (không phân biệt hoa/thường).

Không chạy lại test ứng dụng, không gọi provider, không sửa source/config trong lượt này. Hash trùng chứng minh file khớp snapshot đã ghi; không chứng minh test coverage hoặc approval toàn G1. Hash docs ở report T5 là hash lịch sử review-time, không phải hash tài liệu hiện tại.

| File | SHA-256 khi bàn giao |
| --- | --- |
| `src/utils/schema_context.py` | `CD38D7F8AAEFD93FCC8DD396FE5594CDA0D116F94D93A136A6B5DA3582CCB4E4` |
| `src/agents/tools/metadata_tools.py` | `9725A9E1185A84FA8C4532742E7FCCE987FFAD52399BED1BD4465C93CDB75076` |
| `src/agents/schema_retriever.py` | `EA200306F3F4679FFBE9BF2B464F1758A7E0B973C43ABF159C4417542863FA72` |
| `tests/utils/test_schema_context.py` | `DC77E1B596DA197FDE3FE9AE31295797507490ED8E9F22B195BE90D7764BC095` |
| `tests/test_metadata_tools.py` | `BB252BA8B5902D9573E66BDA81C5ED29E67B12A1657A9E3E14893B2E58965C9D` |
| `tests/agents/test_schema_retriever.py` | `BC3DC6125174DAA86D0E9A5AC7748933B4B0426E72F4FD454E36568BFF771CF6` |
| `tests/test_grounding_profiling.py` | `9C69B21EC2EBD1BB5AD204C16B8BCECFA223876180B8332FFA0973835946FCEE` |
| `src/utils/db_connector.py` | `69C1F64AB63188D462D51910CF245FF662D195EC5656B296FE672B747F9FC4F4` |
| `src/models/analysis.py` | `EB6902D2B0A3B3CA8F11BC6BF00521DCB4D16D07309803D559299889E1BC32B8` |
| `src/agents/analytics/intent.py` | `B6231D27240E761460A6F3E05CFAFBE9DEE610CC5233B4CC47CB33CB9327AA77` |
| `tests/utils/test_db_connector.py` | `7F81E909BBDBCCA5716E719BDE3E1AC14D2363E7AEAE51DD0371BD34EADDAD09` |
| `tests/agents/test_analysis_intent.py` | `9809A60A1FF9FBE7BB592EDC29C4667B1198C8E5283DCC3CD1B1F147478D1D73` |
| `src/utils/response_assembler.py` | `0214CF726230326B564C1B211AB7C38F828512FA6E92F57341E65B8D9DCE505E` |
| `src/utils/numeric_values.py` | `4FD44691822C254B25844390384D53E668FA1FC6F9C8194A71C6521A9A52A78D` |
| `tests/test_response_assembler.py` | `DDACBAF38BDF801E39D61D74A9158E0F3B62A3B7B8BA15FA59EDBC96DC71A519` |
| `tests/utils/test_numeric_values.py` | `DDC21AD34AB5A67A6835E1D5FAF8FFDC9AB28561387B7E2EF1EE8C3225FE7799` |

## 8. Prompt dán vào phiên Antigravity mới

Mở workspace `D:\Text2SQL-AI-Agent`, chọn Gemini 4 Neon High rồi dán:

~~~text
Tiếp tục triển khai Gate 1 của repo D:\Text2SQL-AI-Agent trực tiếp trong Antigravity. Bạn chịu trách nhiệm code, test và báo cáo từ đây; không cần gọi Codex điều phối.

Đọc AGENTS.md và docs/self-service-analytics-improvements/reports/gate-1-antigravity-handoff.md trước, sau đó đọc các plan/report được dẫn trong file. Đối chiếu worktree hiện tại; giữ mọi thay đổi/artifact chưa commit và baseline G0.

G1 đang IN_PROGRESS: T1/T2, pure resolver T3, source-identity slice T4 và T5 đã có code cùng approval scoped; chưa sign-off toàn G1. Cần hoàn tất finding rescore SQL/oracle provenance T0, structured-output smoke T3 trên provider thật, approval-resume invalidation T4 và regression/final review T6. Kiểm lại acceptance đầy đủ, không coi danh sách này là chứng cứ các mục khác đã xong.

Dùng Graphify trước source search/read, chỉ đọc target được phép. Nếu permission denied, nêu thao tác và xin quyền hẹp; không né bằng công cụ khác. Lỗi AGY headless ở phiên cũ không yêu cầu gọi thêm CLI trong phiên này. Không chạy live holdout để tuning; kiểm chứng dùng storage cô lập, quyền đọc warehouse/artifacts cũ phải rõ ràng.

Mọi sửa đổi phải tổng quát theo metric/scope/dimension và invariant; không hardcode DEV ID, câu hỏi, supplier, kỳ hoặc expected answer. Giữ SELECT-only, AST/RBAC/cost/HITL/audit, session isolation và MAX_RETRIES=3. Không kéo triển khai G2–G5 vào G1.

Bắt đầu bằng khảo sát ngắn các gap/quyền hiện có rồi thực hiện hạng mục còn mở có thể làm. Sau mỗi sửa đổi, chạy kiểm chứng phù hợp, kiểm diff/fingerprint, cập nhật plan/report. Hoàn thành regression toàn G1 và review độc lập trên fingerprint cuối theo yêu cầu trong handoff; chỉ ghi DONE/PASS khi có evidence. Báo đúng hạng mục còn blocked thay vì tự cấp approval.
~~~

