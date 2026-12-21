# Implementation plan — Chia local commit cho Gate 1–3

**Ngày:** 07/12/2026  
**Trạng thái:** `READY_FOR_REVIEW` — chỉ lập kế hoạch, chưa stage/commit/tag.  
**Branch hiện tại:** `codex/chat-first-baseline`  
**HEAD đầu vào:** `82573df39bda285f69027b8fe76e79da55f70290`  
**Python fingerprint đã APPROVE Gate 3:** `5b2de5303406cbcd36838fa562997586ad292acd6ff11f99c8b80e44e71c771b`

## 1. Mục tiêu và phạm vi

Đưa thay đổi đã hoàn thiện lên lịch sử Git local bằng các commit nhỏ, có mục đích rõ ràng và truy được gate sở hữu. Ba gate trong yêu cầu được hiểu là **G1, G2 và G3**. Working tree còn chứa nền G0 chưa commit; cần ghi nhận riêng nền đó trước G1 để lịch sử không gán nhầm evaluator hoặc remediation G0 cho gate sau.

Giữ nguyên hành vi của snapshot đã duyệt. Công việc là tổ chức lịch sử, không triển khai tính năng mới, không refactor để phục vụ cách chia commit và không push remote. Dự kiến **18 commit logic**: G0 có 3 commit nền, G1 có 5, G2 có 4, G3 có 6. Có thể điều chỉnh ranh giới trong cùng gate khi kiểm tra dependency thực tế; ưu tiên một commit hoạt động được hơn việc đạt đúng số commit.

Nguồn phân loại:

- [Plan tổng](../../plans/self-service-analytics-generalization.md).
- Các implementation plan [G0](gate-0-implementation-plan.md), [G1](gate-1-implementation-plan.md), [G2](gate-2-implementation-plan.md), [G3](gate-3-implementation-plan.md).
- Các report [G0](../reports/gate-0-report.md), [G1](../reports/gate-1-report.md), [G2](../reports/gate-2-report.md), [G3](../reports/gate-3-report.md).
- [Review Gate 3, phần 6 — APPROVE](../code-review/gate-3-code-review.md).

## 2. Hiện trạng đã kiểm tra

| Hạng mục | Kết quả |
| --- | --- |
| Lịch sử G0–G3 mới | Chưa có commit mới sau HEAD đầu vào; thay đổi đang dồn trong working tree |
| Index | Không có thay đổi staged tại thời điểm lập plan |
| Tracked files thay đổi | 76 file; chưa tính source/test/docs mới chưa tracked |
| Git tags | Chưa có tag local |
| Hooks | Không cấu hình `core.hooksPath`; `.git/hooks` chỉ có file `.sample` |
| Line endings | `core.autocrlf=true`; working tree đang có cả LF và CRLF |
| Snapshot source | Fingerprint Python hiện tại khớp snapshot Gate 3 đã APPROVE |
| Kiểm chứng trước đó | 656 backend tests passed; Ruff/diff-check pass; canaries, `data/`, `outputs/` được bảo toàn |

Các file dùng chung như `analysis.py`, `supervisor.py`, `task_executor.py`, `resource_approval.py`, `db_connector.py`, `session_context.py` và test tương ứng chứa thay đổi của nhiều gate. Không thể phân loại chính xác chỉ bằng tên file rồi stage nguyên file.

Đây sẽ là **lịch sử được tổ chức lại theo trách nhiệm từ snapshot cuối**, không phải khôi phục chính xác từng snapshot lịch sử G0/G1/G2 chỉ từ hash trong report. Không sửa hash hoặc kết luận lịch sử để giả vờ các commit mới là snapshot cũ đã duyệt. Các snapshot trung gian cần được kiểm tra riêng.

## 3. Quy ước nhãn commit và Git tag

### 3.1. Nhãn trên từng commit

Mỗi subject dùng dạng:

```text
[G1][01] feat(semantics): centralize metric and dimension metadata
[G2][03] feat(api): persist and revalidate turn scope
[G3][05] fix(execution): preserve partial results across late workers
```

Body ghi ngắn gọn thay đổi, phạm vi, kiểm chứng và các trailer:

```text
Gate: G3
Commit-ID: G3-05
Plan: docs/self-service-analytics-improvements/plan/gate-3-implementation-plan.md
Validation: isolated gate3 regression; partial/reload/late-worker checks
```

Mỗi commit có một gate sở hữu. Nếu có dependency hoặc tài liệu liên quan gate khác, ghi `Related-Gates:` trong body thay vì dán nhãn nhiều gate khiến khó trace.

### 3.2. Annotated Git tag tại mốc kết thúc gate

| Tag local dự kiến | Commit được gắn |
| --- | --- |
| `self-service/gate-0-baseline` | Commit cuối của nhóm G0; ghi rõ baseline accepted with known issues |
| `self-service/gate-1` | Commit cuối G1 sau khi snapshot G1 đã kiểm chứng |
| `self-service/gate-2` | Commit cuối G2 sau khi snapshot G2 đã kiểm chứng |
| `self-service/gate-3` | Commit cuối G3, tree cuối đối chiếu snapshot đã APPROVE |

Nhãn `[Gx]` giúp nhận diện **mọi commit nhỏ**; Git tag đánh dấu **mốc hoàn thiện của gate**. Dùng annotated tag, không ghi đè tag đã tồn tại. Annotation chứa gate, trạng thái, base, cách kiểm chứng và fingerprint tại mốc tương ứng. Không lấy fingerprint G3 để gắn cho tree G1/G2.

## 4. Chuỗi commit dự kiến

Các đường dẫn dưới đây là nhóm trách nhiệm; file dùng chung chỉ stage đúng hunk của bước đó. Code, contract và test cần thiết để code chạy phải đi cùng commit.

### 4.1. Nền G0 — 3 commit

| ID | Subject dự kiến | Nội dung |
| --- | --- | --- |
| G0-01 | `[G0][01] test(baseline): isolate backend storage and connection lifecycle` | Phần harness nền trong `scripts/run_chat_first_backend.py`, fixture cô lập, sửa lifecycle/readiness/shutdown connector và API của G0; test tương ứng. Chưa đăng ký các test đòi code G1–G3. |
| G0-02 | `[G0][02] feat(evals): add isolated self-service baseline and oracles` | Phần G0 của `evals/self_service_runner.py`, development/holdout datasets, dataset/runner tests, capture/integrity/cleanup; `docs/demo-questions.txt` được xác nhận là hai câu demo G0. Holdout chỉ đưa vào Git nguyên trạng, không chạy live hoặc chỉnh nội dung. |
| G0-03 | `[G0][03] feat(context): preserve baseline clarification and resolution` | Remediation G0 §15: `turn_resolution.py`, `comparison_period.py`, các hunk history/clarification/propagation ban đầu trong API, Supervisor, Preflight và analytics; regression baseline, plan/report/known issues G0 và plan tổng. Kết thúc bằng tag G0. |

### 4.2. Gate 1 — 5 commit

| ID | Subject dự kiến | Nội dung |
| --- | --- | --- |
| G1-01 | `[G1][01] feat(semantics): centralize catalog and metadata retrieval` | `schema_context.py`, metadata tools, schema retriever; metric/date/dimension/JOIN metadata, formula dependency, alias ambiguity và test. |
| G1-02 | `[G1][02] feat(intent): add typed analysis contracts and pure resolver` | Phần G1 của `models/analysis.py`, `analytics/intent.py`, prompt/structured draft adapters, RBAC/date/grain/join-path resolution; provider smoke script và tests. |
| G1-03 | `[G1][03] feat(data): preserve canonical numeric values end to end` | `numeric_values.py`, connector numeric output, artifact/API schemas, assembler/persistence, frontend API types và `ChartView` cùng test; chỉ các hunk `typed-v1`. |
| G1-04 | `[G1][04] fix(provenance): invalidate stale sources and approvals` | Source identity/version, DB+WAL/generation binding, fail-closed control/resume/hydration, read projection RBAC và source invalidation tests. Chưa đưa durable budget G3 vào. |
| G1-05 | `[G1][05] test(evals): calibrate semantic scoring and record gate evidence` | Delta evaluator G1, rescore/recompute/oracle validation, đăng ký test G1, plan/report và toàn bộ review/sign-off G1. Đồng bộ graph của mốc G1 trong snapshot kiểm chứng; gắn tag G1. |

### 4.3. Gate 2 — 4 commit

| ID | Subject dự kiến | Nội dung |
| --- | --- | --- |
| G2-01 | `[G2][01] feat(context): load durable scope and business reference clock` | Phần G2 của analysis/API contracts, `api/analysis_context.py`, reference turn loader, eligible heads, legacy/source/RBAC checks, settings ngày/thời gian và `.env.example`; test tương ứng. |
| G2-02 | `[G2][02] feat(agent): resolve and propagate multi-turn intent` | Structured Preflight, pending draft, scope merge/override/clear, canonical scope propagation qua Supervisor/analytics/CLI; bỏ bypass `skip_clarification`, gồm caller trong `evals/benchmark_runner.py`; tests. |
| G2-03 | `[G2][03] feat(api): bind persist and revalidate conversation scope` | Request fingerprint/CAS trước dispatch, metadata persistence, pending/resume/replay, disclosure và projection ở ask/approve/conversation; regression API/context. |
| G2-04 | `[G2][04] feat(web): preserve turn references across retry and reload` | Frontend request/retry/reference/null, session/account isolation, translations và tests; phần append DEV-07..12 của dataset, evaluator support, harness registration, plan/report/review G2. Đồng bộ graph và gắn tag G2. |

### 4.4. Gate 3 — 6 commit

| ID | Subject dự kiến | Nội dung |
| --- | --- | --- |
| G3-01 | `[G3][01] feat(budget): add shared execution limits and attempt lifecycle` | Phần budget của `models/analysis.py`, `query_budget.py`, state schemas; clock, reservation/dispatch, retry/task caps, binding và pure transition tests. |
| G3-02 | `[G3][02] feat(runtime): enforce provider deadlines and warehouse cleanup` | Timeout per-call LLM, sync/async deadline adapters, cancellation diagnostics, warehouse owned cursor/interrupt/join/quarantine, EXPLAIN timeout/settings; tests local worker và SDK params. |
| G3-03 | `[G3][03] feat(agent): enforce budgets across tasks retries and probes` | DIRECT/MULTI_STEP, Supervisor/CLI/self-correction/control adapters, task/probe/verification accounting, backend planner identity, unique task IDs/dependency mapping và retry checks; regression task cap và generation. |
| G3-04 | `[G3][04] feat(approval): persist budget reservations and execute-once decisions` | Pending-store durable CAS/dispatch marker, snapshot budget, recovery/replay, independent SQLRun budgets và database migration; API/approval/SQLRun tests. |
| G3-05 | `[G3][05] fix(execution): preserve partial results across late workers` | Progress theo execution, active owner/detach/rejected late checkpoints, timeout projection, approval PARTIAL continuation, trace/metadata; regression G3-CR-03/04/05 và các kiểm tra liên quan. |
| G3-06 | `[G3][06] docs(verification): record approved gate and repository graph` | Đăng ký harness cuối, plan/report/review G3, tài liệu bàn giao chung, cập nhật graph cuối và bản plan chia commit này; kiểm chứng tree cuối, gắn tag G3. |

Các bản sửa qua nhiều vòng review được đưa vào commit chức năng tương ứng, không tái tạo chuỗi commit lỗi rồi sửa chỉ để mô phỏng lịch sử phát triển.

## 5. Quy tắc xử lý file và tài liệu

- **Source/test nhiều gate:** tách hunk và phần contract theo dependency. Với file mới chứa cả G1/G2/G3 như `models/analysis.py`, tạo phiên bản staged theo từng mốc; không stage toàn bộ file vào G1.
- **Harness:** chỉ đăng ký nhóm và node test đã có trong staged tree. Bổ sung registration cùng commit thêm test, không stage registry cuối ở G0.
- **Tài liệu:** plan/report/review của gate nào đi cùng nhóm gate đó. Giữ các review `NEEDS CHANGES` làm lịch sử, cùng kết luận mới nhất. File Word chung `agent-remediation-report.docx` là artifact nhiều gate, giữ nguyên binary và đưa vào G3-06 với `Related-Gates: G0, G1, G2`.
- **Plan G4–G6 và remediation chung:** nếu đưa vào series này, ghi rõ là tài liệu kế hoạch ở G3-06; không mô tả chúng là code đã triển khai hoặc gate đã nghiệm thu. Không stage đệ quy cả thư mục docs mà chưa kiểm inventory.
- **Graph:** `graphify-out/graph.json` đã tracked dù thư mục nằm trong `.gitignore`; tiếp tục quản lý file này. Đồng bộ từ snapshot của từng mốc gate, không chèn graph của tree G3 vào commit G1/G2. Whole-file rewrite của graph là hành vi dự kiến.
- **Giữ ngoài commit:** `.vite/`, `src/frontend/.next-phase6-clean/`, `.env`, database/checkpoint/audit runtime và `outputs/` đang ignored. Không dùng force-add cho artifact runtime và không xóa file để làm sạch status.

## 6. Quy trình thực thi

### T0 — Chụp và bảo toàn đầu vào

1. Kiểm tra lại branch, HEAD, status, staged changes, tags, hooks và fingerprint. Nếu có thay đổi mới từ người dùng, cập nhật inventory trước khi stage; không tự ghi đè.
2. Lưu manifest của tracked changes và source/test/docs mới được chọn vào thư mục tạm ngoài checkout, kèm hash và bản sao/patch đủ khôi phục. Không dựa vào `git diff` đơn thuần để backup file untracked.
3. Ghi rõ các file ngoài phạm vi cần giữ nguyên. Không dùng `reset --hard`, `clean`, stash-all hoặc checkout ghi đè working tree.

### T1 — Lập bản đồ hunk và dependency

1. Tạo inventory hunk: path, symbol/hành vi, gate sở hữu, commit-ID dự kiến và dependency bắt buộc.
2. Đọc graph trước source search; dùng plan/report để phân biệt remediation G0 với context G2, provenance G1 với budget G3.
3. Chốt dependency closure cho từng commit: imports, Pydantic fields, caller, schema/migration và tests cùng tương thích.
4. Nếu hai phần không thể tách sạch, gộp trong cùng gate hoặc đưa contract tối thiểu vào commit dependency đúng trách nhiệm. Không tạo stub tạm hoặc chỉnh behavior chỉ để ép commit trung gian pass.

### T2 — Stage và kiểm snapshot của từng commit

1. Stage theo path/hunk hoặc patch vào index (`git add -p`, `git apply --cached`). Với file mới nhiều gate, tạo staged blob theo mốc từ bản sao tạm. Không stage toàn bộ working tree.
2. Kiểm `git diff --cached --stat`, `git diff --cached`, `git diff --cached --check`; xác nhận subject, gate và test phù hợp.
3. Xuất staged tree (`git write-tree` và `git archive`) vào workspace tạm rồi kiểm tra imports/lint/test tại đó. Working tree chính vẫn chứa cả các gate chưa commit nên không được dùng kết quả test trên nó làm bằng chứng snapshot trung gian đã pass.
4. Dùng Python venv hiện có và storage cô lập. Khi kiểm frontend, môi trường tạm phải có dependencies tương ứng; không vô tình chạy test của frontend trong working tree cuối.
5. Chỉ commit khi snapshot trong index đã đủ dependency và các check cần thiết pass. Dùng body file UTF-8 cho commit message nhiều dòng.
6. Sau commit, kiểm `git show --stat`, danh sách file, gate label và phần diff còn lại. Giữ nguyên mọi thay đổi chưa thuộc commit đó.

### T3 — Chốt từng gate

1. Chạy regression tích lũy của gate trên snapshot đã tách; số test trung gian phụ thuộc test được stage tại mốc đó, không mặc định bằng số test cuối G3.
2. Đồng bộ graph từ đúng snapshot. Nếu có hook mới xuất hiện, kiểm lại tác động trước khi commit; không để hook stage code hoặc graph của gate tương lai.
3. Áp dụng `requesting-code-review` cho ranh giới gate trước khi gắn tag: reviewer read-only, ngữ cảnh cụ thể, base/head hoặc staged tree tương ứng; prompt phải kèm quy tắc graphify của repository.
4. Tạo annotated tag của gate sau khi đã kiểm chứng. G0 giữ nguyên mức `CLOSED_ACCEPTED_WITH_KNOWN_ISSUES`, không nâng quality/narrative thành PASS.

### T4 — Kiểm chứng tree cuối và bàn giao

1. Đối chiếu toàn bộ source/test/dataset/frontend đã chọn với manifest đầu vào: nội dung cuối phải bằng snapshot đã duyệt; không thiếu file untracked cần thiết và không lẫn build cache.
2. Kiểm fingerprint Python raw của working tree chính vẫn là `5b2de530…`. Vì `core.autocrlf=true`, kiểm thêm canonical Git blob để phân biệt khác biệt newline của workspace tạm với thay đổi code; không format, renormalize hoặc sửa cấu hình EOL toàn repo trong tác vụ này. Nếu provenance fingerprint thay đổi, phải điều tra và ghi nhận, không tự sửa các hash lịch sử trong report.
3. Chạy kiểm chứng cuối theo mục 7. Xác nhận tag G3 trỏ đúng tip của series.
4. Bàn giao bảng `commit-ID → SHA → gate → nội dung → validation`, danh sách tag, số commit thực tế và các file giữ ngoài scope. Không push remote.

## 7. Ma trận kiểm chứng

| Mốc | Kiểm chứng chính |
| --- | --- |
| Mỗi commit | Diff staged đúng scope, imports/schema/caller đủ, lint và test trực tiếp tương ứng trên staged snapshot |
| G0 | API/HITL/evals baseline và isolation/canary theo surface đã stage; không tune holdout |
| G1 | Gate1 + evaluator/numeric/provenance regressions; ChartView tests khi phần frontend numeric đã có |
| G2 | Gate2 + API/context/approval/reload; frontend request/retry/reference tests, type-check |
| G3 | Gate3 budget/deadline/worker/HITL/SQLRun/partial tests; toàn bộ harness tích lũy |
| Tree cuối | Backend harness `--group all`, Ruff, diff-check, frontend tests/type-check/build và canonical source comparison |

Các lệnh cuối dự kiến:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
git diff --cached --check
npm --prefix src/frontend test
npm --prefix src/frontend run type-check
npm --prefix src/frontend run build
```

Backend cuối hiện có mốc đối chiếu **656 passed** trên fingerprint đã duyệt. Không cần gọi lại provider chỉ để chia Git history khi canonical code không đổi; đối chiếu live evidence và fingerprint đã có. Graph được cập nhật trong workspace snapshot thích hợp rồi đưa đúng output vào index.

## 8. Tiêu chí hoàn thành

- [ ] Tất cả thay đổi G0 nền và G1–G3 được phân loại; mỗi commit có nhãn gate và mục đích rõ.
- [ ] Các snapshot tại tag G0/G1/G2/G3 có dependency đầy đủ và kiểm chứng tương ứng.
- [ ] Bốn annotated tag tồn tại local, không ghi đè tag trước đó.
- [ ] Tree code cuối giữ nguyên snapshot đã APPROVE, đủ file mới và đủ các regression đã bổ sung.
- [ ] Backend/frontend/lint cuối pass; `data/`, `outputs/` và các file ngoài scope được giữ nguyên.
- [ ] Các file runtime/build không lọt vào commit; không phát sinh thay đổi code ngoài nhiệm vụ tổ chức lịch sử.
- [ ] Có bảng SHA/tag bàn giao; không push remote.

Sau khi hoàn tất plan này, lịch sử local thể hiện riêng từng gate và từng nhóm chức năng. Việc bắt đầu stage/commit/tag thuộc bước thực thi tiếp theo; lượt lập plan hiện tại chỉ tạo tài liệu này.
