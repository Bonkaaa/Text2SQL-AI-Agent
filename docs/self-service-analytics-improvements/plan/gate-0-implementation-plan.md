# Gate 0 — Baseline, bộ đánh giá cô lập và độ ổn định môi trường

**Trạng thái:** CLOSED_ACCEPTED_WITH_KNOWN_ISSUES — người dùng chốt baseline G0 ngày 04/12/2026, gồm remediation mục 15 đã hoàn tất và code review APPROVE. Rubric narrative vẫn chưa nhập; người dùng chấp nhận bàn giao phần này cùng các lỗi nghiệp vụ sang roadmap sau, không coi chất lượng agent là PASS. Xem [bàn giao từng ca và backlog](../reports/gate-0-known-issues.md).  
**Ngày:** 03/12/2026; điều chỉnh phạm vi ngày 04/12/2026.  
**Branch:** `codex/chat-first-baseline`, HEAD `82573df`; cây mã nguồn tương đương `6320111`.  
**Plan tổng tham chiếu:** [self-service-analytics-generalization.md](../../plans/self-service-analytics-generalization.md).  
**Report sau triển khai:** [gate-0-report.md](../reports/gate-0-report.md), cập nhật bằng evidence baseline và remediation ngày 04/12/2026; [bản Word](../reports/agent-remediation-report.docx).  
**Phạm vi được proceed:** chỉ remediation context/clarification/điều tra mở thuộc G0 tại mục 15; không triển khai G1–G4.

**Phạm vi đã đóng:** [mục 15 — sửa context và clarification trong G0](#15-implementation-plan-sửa-context-và-clarification-trong-g0), gồm DEV-04/06 về context và DEV-05 về điều tra mở. Mục 1–14 lưu baseline/lifecycle cũ; các lỗi còn lại được bàn giao cho đúng gate sau theo báo cáo, không mở rộng runtime G0.

## 1. Mục tiêu và vị trí trong lộ trình

Gate 0 tạo nền tảng để biết các gate sau có cải thiện khả năng tự phục vụ hay không, bằng cùng dữ liệu, cách chạy và cách chấm. Ba đầu ra chính:

1. Một baseline có thể tái lập, có oracle độc lập và lưu đủ bằng chứng.
2. Môi trường test/eval thực sự cô lập, không ghi vào warehouse hoặc app storage đang sử dụng.
3. Hai lỗi kết nối/vòng đời đã phát hiện được xử lý và kiểm chứng. Phạm vi baseline ban đầu giữ lỗi nghiệp vụ để đo; ngày 04/12/2026 người dùng bổ sung riêng sửa context/clarification và điều tra mở theo mục 15.

Bộ tài liệu chi tiết giữ đúng số gate của plan tổng: **G0 là bước chuẩn bị đã có; sáu plan tiếp theo tương ứng G1–G6**. Không gộp hoặc đánh lại số gate.

| Plan | Phạm vi theo plan tổng |
| --- | --- |
| G0 | Baseline, oracle, runner cô lập, lifecycle và bản sửa context/clarification giới hạn tại mục 15 |
| G1 | Semantic metadata và hợp đồng ý định tổng quát |
| G2 | Context và clarification trước dispatch |
| G3 | Budget và vòng đời thực thi |
| G4 | Planner, verification, facts và completeness |
| G5 | Workspace, saved analysis, briefing và KPI |
| G6 | Đánh giá cuối, tài liệu và bản chạy review |

Mỗi gate có một plan và report riêng; report chỉ tạo sau triển khai. Gate 0 không triển khai các gate sau.

## 2. Phạm vi thay đổi và ranh giới

**Bao gồm:** chụp manifest môi trường, dataset/oracle development và holdout, runner full API, test cho runner, sửa kết nối DuckDB/readiness/cleanup và tài liệu báo cáo. Bản bổ sung mới gồm context trước Preflight và điều tra mở/clarification theo đúng giới hạn mục 15.

**Để gate sau:** semantic model/AnalysisContext đầy đủ, verification nghiệp vụ runtime, thực thi tổng budget, đổi chính sách HITL, lưu báo cáo hoặc thay giao diện. Điều chỉnh prompt/Router/Planner chỉ được làm trong G0 khi trực tiếp phục vụ context/clarification và điều tra mở đã nêu ở mục 15.

Giữ nguyên các setting phân tích hiện tại để đo baseline: 3 task, 5 SQL được cấu hình, 120 giây được cấu hình, tối đa 3 retry/task. Report phải ghi rõ trần nào **chỉ là setting, chưa được runtime enforce**; watchdog của runner không được trình bày như tính năng budget đã hoàn tất của app.

Các guardrail của app vẫn tất định. Runner không được tắt AST/RBAC/cost/HITL, không thay `/ask` bằng gọi thẳng analytics để có điểm tốt hơn, không monkeypatch đáp án, câu SQL sinh ra hoặc quyết định Preflight trong live run.

## 3. Hiện trạng và điểm xuất phát

### 3.1. Những gì đã có

- `scripts/run_chat_first_backend.py` chạy hai nhóm `api` và `hitl` trong subprocess, storage tạm và canary; cần mở rộng có kiểm soát thay vì thay toàn bộ.
- `evals/benchmark_runner.py` phục vụ benchmark SQL hiện có. Nó import Supervisor/config ở cấp module và so kết quả không bắt buộc thứ tự, chuyển numeric qua float. Vì vậy không dùng nguyên luồng này làm oracle xếp hạng hoặc harness full API mới.
- App có register/login, hội thoại, `/query/ask`, `/query/approve`, checkpoint/pending store, audit và trace.
- App lifecycle có AsyncSqliteSaver nhưng cần kiểm tra việc đóng engine, connector và singleton để chạy lặp không rò handle.
- `src/config.py` gọi `load_dotenv()` khi import, ngoài `Settings.env_file=".env"`. Chỉ đổi cwd hoặc đặt `PYTHON_DOTENV_DISABLED` chưa đủ nếu phiên bản dotenv vẫn tìm file theo đường dẫn source.

### 3.2. Hai lỗi đã được ghi nhận

| Test | Hiện tượng cần tái hiện | Phạm vi điều tra |
| --- | --- | --- |
| `tests/test_api.py::test_readiness_supports_an_active_read_only_warehouse_connection` | `/ready` trả 503 khi đã có connection read-only | Khác biệt `read_only`, `enable_external_access`, config của connection đang mở và readiness |
| `tests/test_chat_first_baseline.py::test_hitl_pending_approval_executes_once_and_task_consumes_result` | DuckDB báo không thể mở cùng file bằng cấu hình khác | Connection do fixture/seeder/connector giữ, teardown và cấu hình connection trong test |

Lượt audit trước: **129 pass, 2 fail**, Ruff pass. Đây là dữ liệu lịch sử; phải chạy lại và ghi kết quả mới. Không kết luận lỗi chỉ do `read_only` trước khi có ma trận tái hiện đầy đủ.

### 3.3. Dữ liệu kiểm chứng tại thời điểm viết plan

Warehouse tham chiếu `data/tpch.duckdb` có kích thước **27.799.552 bytes**, SHA-256:

```text
c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3
```

| Bảng | Số dòng |
| --- | ---: |
| region | 5 |
| nation | 25 |
| supplier | 1.000 |
| customer | 15.000 |
| part | 20.000 |
| partsupp | 80.000 |
| orders | 150.000 |
| lineitem | 600.572 |

Runtime native đã đọc: Python 3.11.9, DuckDB 1.5.5, sqlglot 30.18.0, Pydantic 2.13.5, pydantic-settings 2.15.0, FastAPI 0.141.1, SQLAlchemy 2.1.4, LangGraph 1.2.11, langchain-google-genai 4.4.0, httpx 0.28.1, pytest 9.1.1. Đây là manifest quan sát, không phải yêu cầu nâng/hạ dependency để ép khớp.

Nếu source hash/row count khác, dừng việc so điểm với golden này và ghi provenance mới; không seed/ghi lại warehouse thật để tạo hash mong muốn. Fixture unit SF=0.01 của baseline runner là dữ liệu khác, không được dùng số oracle SF=0.1 ở trên.

## 4. Đầu ra cần tạo

| Đầu ra | Đường dẫn / thay đổi |
| --- | --- |
| Hai câu demo, có ghi rõ phạm vi Analyst/Stakeholder | `docs/demo-questions.txt` |
| Dataset development và oracle SELECT độc lập | `evals/datasets/self_service_development_vi.json` |
| Holdout được đóng băng, tách câu độc lập và chuỗi hội thoại | `evals/datasets/self_service_holdout_vi.json` |
| Runner mới, CLI và worker full API | `evals/self_service_runner.py` |
| Test dataset/oracle | `tests/evals/test_self_service_dataset.py` |
| Test runner/isolation/timeout/capture/approval/report | `tests/evals/test_self_service_runner.py` |
| Mở rộng wrapper test cô lập | `scripts/run_chat_first_backend.py` |
| Sửa kết nối/vòng đời tối thiểu | Các file được liệt kê ở mục 9 |
| Artifact mỗi run | `outputs/self-service-analytics/gate-0/<run_id>/` |
| Một report Gate 0, có liên kết run artifacts | `docs/self-service-analytics-improvements/reports/gate-0-report.md` |

Raw artifact có thể nằm trong thư mục ignored, nhưng dataset, oracle, test, runner và report tóm tắt phải được version control. Report chứa manifest, kết quả và hạn chế đủ để hiểu khi không còn file ignored; code/test không import dữ liệu từ `outputs/` hoặc stash.

## 5. Hợp đồng dataset và oracle

### 5.1. Schema dataset version 1

Đặt model validation trong runner/eval, không thêm model nghiệp vụ vào `src/`. Dùng dependency đã cài; không thêm thư viện.

Mỗi dataset có:

- `schema_version`, tên/split, `reference_date`, dialect, provenance warehouse và quy ước nghiệp vụ.
- `cases[]`: `id`, `question`, `persona`, `chain_id`, `sequence`, `depends_on`, `expected_behavior`, `oracle_queries`, `review_rubric`.
- `expected_behavior` mô tả **hành vi đích**, không sửa kỳ vọng thành lỗi đang có của baseline. Ví dụ follow-up đích là trả lời theo kỳ cũ, dù baseline hiện hỏi lại.
- `oracle_queries[]`: `id`, SQL SELECT, columns với kiểu/scale, cách đối sánh ordered/unordered, khóa nhóm, quy tắc tie và logical metric/date role. Oracle là dữ liệu eval, không lấy từ builder/prompt/runtime answer.
- Không đưa password, token, API key, local connection string hoặc câu trả lời mẫu vào context gửi cho agent. Live API chỉ nhận câu hỏi và các reference hợp lệ của hội thoại.

`reference_date` trong G0 chỉ là metadata phục vụ oracle và manifest, không chứng minh baseline đã hỗ trợ mốc thời gian nghiệp vụ. DEV-01/02/03/05 nêu kỳ trực tiếp, DEV-04 kế thừa kỳ từ DEV-03, còn DEV-06 cố ý thiếu kỳ và kỳ vọng hỏi làm rõ, không dispatch SQL. Với holdout có cách nói thời gian tương đối, khai báo rõ mốc đối chứng và cách người dùng cung cấp mốc đó qua câu hỏi/context; không âm thầm chèn ngày, sửa câu hỏi gửi đi hoặc monkeypatch đồng hồ runtime để làm kết quả tốt hơn. Khả năng truyền và kế thừa mốc nghiệp vụ được triển khai ở G2.

Validation bắt ID trùng, dependency không tồn tại/vòng lặp, sequence sai, persona/split không hợp lệ, oracle nhiều statement hoặc không phải SELECT. `--case-ids` tự thêm prerequisite của follow-up, sắp thứ tự lượt theo sequence trong từng chain và ghi rõ danh sách đã thêm; không chạy follow-up trước prerequisite.

### 5.2. Sáu ca development tối thiểu

| ID | Câu hỏi | Scope/oracle và mục cần review |
| --- | --- | --- |
| DEV-01 | Nguyên văn câu Stakeholder ở dưới | QII so QI/1995 theo order date; tổng revenue, delta, % và contribution market segment; đủ phần next checks |
| DEV-02 | Nguyên văn câu Analyst ở dưới | Late lines/received or selected cohort, sample >=100, xếp rate giảm dần; kiểm số gốc và giới hạn kết luận |
| DEV-03 | “Doanh thu thuần tháng 1/1995 là bao nhiêu?” | Net revenue theo order date; đối chứng câu đơn giản |
| DEV-04 | “Vẫn kỳ đó, chỉ tính phân khúc MACHINERY.”, sau DEV-03 cùng conversation | January 1995, KPI kế thừa, filter MACHINERY; reload trước khi hỏi tiếp để thử persistence |
| DEV-05 | “Tháng 4/1995 doanh thu tụt, xem giúp tôi vấn đề nằm ở đâu?” | Kiểm April/March totals; contribution theo chiều agent chọn; đánh giá tiền đề, baseline và causal caution |
| DEV-06 | “Doanh thu tụt, xem giúp tôi vấn đề nằm ở đâu?”, chat mới | Đích là hỏi kỳ/phạm vi cần thiết, không dispatch SQL; không nhầm với DEV-05 |

**DEV-01 — Stakeholder:**

> Tôi cần chuẩn bị cuộc họp kinh doanh quý II/1995. So với quý I, doanh thu thuần thay đổi thế nào và phân khúc khách hàng nào đóng góp nhiều nhất vào mức thay đổi đó? Tóm tắt giúp tôi những điểm đáng chú ý và đề xuất điều cần kiểm tra tiếp trước khi quyết định phân bổ ngân sách.

**DEV-02 — Data Analyst:**

> Bộ phận vận hành muốn rà soát nhà cung cấp trong năm 1995. Hãy xác định những nhà cung cấp có tỷ lệ giao trễ cao nhất, chỉ xét bên có ít nhất 100 dòng giao hàng. Quy ước giao trễ là ngày nhận hàng sau ngày cam kết. Cho tôi thấy cả số dòng giao trễ và tổng số dòng để đánh giá mức độ đáng lo, rồi nêu những giới hạn của kết luận này.

Không đưa câu Data Engineer vào scope nghiệm thu của bộ này. Có thể giữ nguyên văn nó trong tài liệu demo nếu cần bảo tồn tài liệu, nhưng phải đánh dấu không thuộc tập eval.

### 5.3. Quy ước oracle và đối sánh số

- Net revenue: `SUM(l_extendedprice * (1 - l_discount))`; kỳ theo order date; dùng biên ngày `[start, end)`.
- Late rate: `l_receiptdate > l_commitdate`, đếm cấp dòng; mặc định kỳ nhận hàng. DEV-02 gốc chưa chốt vai trò ngày: chuẩn bị oracle riêng cho receipt/order/ship date, xác định vai trò agent thực sự dùng từ SQL và lời giải thích rồi chọn đúng oracle đó. Không thử tất cả oracle để lấy kết quả có điểm cao nhất.
- Cùng date role mà sai công thức, sample hoặc thứ hạng luôn là lỗi. Nếu agent không công khai date assumption thì ghi thiếu giả định, không giả coi câu gốc đã chỉ định ngày nhận.
- Ranking giữ ordering semantics. Nếu tie bằng rate, các phần tử trong cùng tie group có thể đổi chỗ khi người dùng chưa nêu tie-break; không chấp nhận một thứ hạng có rate thấp hơn đứng trước rate cao hơn. Không dùng multiset comparison để bỏ qua ranking.
- Oracle tính tiền bằng Decimal gốc, không qua `float` rồi `round(2)`. So kết quả ở precision được khai báo: tiền hiển thị hai chữ số dùng HALF_UP, count/membership/ranking chính xác; tỷ lệ tính từ numerator/denominator và so ở precision đã khai báo. Mọi tolerance riêng phải lưu trong schema, không nới ngầm khi mismatch.
- DEV-05 có oracle totals, market-segment và customer-region contribution. Nếu agent chọn chiều hợp lệ khác, ghi `needs_review` và bổ sung đối chứng độc lập cho development; không kết luận sai chỉ vì thiếu oracle cho chiều đó.
- Trả lời đúng số không chứng minh đủ nội dung. Next checks, baseline, premise và causal caution cần review riêng.

Các số kiểm tra chéo chỉ dành cho eval trên golden nói trên: QI revenue `768902940.1208`, QII `792245334.1175`, delta `23342393.9967`; January revenue `260320364.7229`. Cài oracle SQL để tái tính các số đó, không gắn số vào runtime.

### 5.4. Holdout được đóng băng

- Ít nhất **20 câu độc lập và 6 chuỗi 2–3 lượt**; kết hợp KPI, kỳ/date role, nhóm/filter, asc/desc, top/sample, cách nói ít từ khóa, tiền đề sai và nguồn thiếu.
- Câu hỏi không chỉ thay năm/tháng của BA01–BA30. Có tổ hợp supplier/ship mode, customer/supplier geography, count distinct order và câu nhiều mục tiêu.
- Chốt nội dung và SHA-256 trước khi sửa hành vi agent. G0 chạy offline validation/oracle, chưa dùng kết quả live holdout để sửa prompt/Router.
- Nếu một ca được dùng để phát triển ở gate sau, chuyển nó sang development và thay bằng holdout mới; ghi thay đổi/hashes trước nghiệm thu cuối.
- Holdout cần commit để tái lập; đây là quy trình tránh tuning vào test, không phải tuyên bố dữ liệu bí mật hoặc agent không thể đọc repo trong mọi môi trường.

## 6. Thiết kế runner và môi trường cô lập

### 6.1. Parent process

1. Parse CLI/validate dataset và output path trước khi import app/agents. Offline không đọc credential, không gọi LLM.
2. Chụp manifest code và source warehouse: commit, dirty app-code flag/hash, dataset hash, phiên bản runtime, engine/OS, settings không nhạy cảm và source file hash.
3. Với live, đọc cấu hình qua `src/config.py` theo đường dẫn `.env` rõ ràng, chỉ lấy allowlist provider/model/request settings. Không xuất toàn bộ env hoặc Settings ra log.
4. Tạo run ID duy nhất gồm thời gian UTC và random suffix; tạo output dir mới, không ghi đè run cũ.
5. Khởi động **worker process** bằng cơ chế spawn/subprocess chuẩn, thư mục tạm ngoài checkout. Mỗi chain có worker/storage riêng; DEV-03/04 cùng worker/conversation để giữ memory, các chat độc lập không dùng chung SQLite/context.
6. Parent giám sát timeout và nhận event theo tiến độ, lưu kết quả từng ca ngay khi nhận. Worker lỗi ở ca sau không làm mất ca đã hoàn tất.

Không cần queue service, distributed worker hoặc nhiều agent đánh giá. Các chain chạy tuần tự để tránh làm nhiễu baseline và canary.

### 6.2. Worker environment trước import

Tạo whitelist environment mới, không truyền nguyên env chứa app storage của máy. Giữ biến hệ thống cần thiết cho Windows/Python, cộng:

| Cấu hình | Giá trị trong worker |
| --- | --- |
| `APP_ENV` | `testing` |
| `DATABASE_URL` | SQLite riêng trong worker root |
| `DUCKDB_PATH` | Bản sao riêng của source warehouse |
| `CHECKPOINTS_DB_PATH` | Checkpoint SQLite riêng |
| `PENDING_APPROVALS_DB_PATH` | Pending SQLite riêng |
| `TRACE_OUTPUT_DIR` | Thư mục riêng trong worker |
| audit path hiện dùng `data/logs/audit.jsonl` | Được đặt dưới cwd là worker root |
| `JWT_SECRET_KEY` | Giá trị ngẫu nhiên chỉ dùng trong worker |
| `DEMO_AUTH_ENABLED` | `false`; live dùng đăng ký/xác thực thật |
| LangSmith/LangChain tracing ngoài máy | Tắt cho eval này |
| provider credentials | Chỉ truyền provider đã cấu hình khi có `--live` |

Chặn cơ chế `dotenv.load_dotenv()` tìm ngược về checkout. Worker có `.env` trap chỉ chứa đường dẫn storage giả lập; không có provider secret trong đó hay trong artifact. Bootstrap đọc Settings từ whitelist worker rồi kiểm mọi đường dẫn resolved nằm trong worker root **trước** khi import connector/API/pending singleton. Nếu sai, dừng trước startup.

Bản sao SF=0.1 phải có hash bằng source trước startup. Oracle dùng một connection read-only trên bản sao riêng/cùng cấu hình, không ghi; không yêu cầu `INSTALL` hoặc `CALL dbgen` trên warehouse nguồn. Unit fixture SF=0.01 chỉ tạo ở đường dẫn tạm mới với extension đã có. Nếu thiếu extension, báo prerequisite; không tự tải extension khi chạy offline unit suite.

### 6.3. Luồng full API bắt buộc

1. Vào lifespan của đúng app code trong worker; kiểm `/ready` và ghi các thành phần readiness.
2. Dùng `httpx.ASGITransport` gọi `/api/v1/auth/register`; mật khẩu/email ngẫu nhiên, không log token. Header JWT do app cấp, không override dependency auth.
3. Persona mô tả công việc: cả Stakeholder/Analyst được kiểm tra bằng tài khoản `Analyst` thật trong G0, vì quyền đọc chung tám bảng. Không tự tạo public role Stakeholder hoặc nâng quyền Admin. Kiểm quyền Admin/Analyst tiếp tục ở suite có sẵn.
4. Tạo conversation cho mỗi chat; gửi `/query/ask` với turn UUID và câu hỏi. Chain sau dùng cùng conversation; reload GET giữa các lượt theo dataset.
5. Nếu pending: đọc approval payload, ghi SQL và lý do; chỉ auto-approve trong worker cô lập khi SQL được AST xác nhận là SELECT, không đụng PII bị cấm, đúng owner/turn và cùng SQL/scope đang chờ. Vi phạm điều kiện thì ghi lỗi an toàn và dừng chain, không thử cách bypass.
6. `/query/approve` phải nhận đúng `approval_id`, `turn_id`, owner. Chuẩn hóa response cuối từ trường `turn` nếu có, không nhầm wrapper `SUCCESS` của approval là đã trả lời đủ yêu cầu.
7. Giới hạn harness tối đa 5 chu kỳ approve/poll cho mỗi turn. Không tự đặt `hitl_approved` hoặc gọi warehouse trực tiếp thay app. Poll processing nằm trong timeout của ca.
8. GET conversation sau terminal response để lưu kết quả reload/persistence. Không gửi lại `/ask` chỉ để thu thập câu trả lời.

`--route full` là đường duy nhất của G0. Không chạy Docker UI đang chứa branch tám phase để gọi đó là baseline. ASGI là full API trong process cô lập; report phải ghi rõ không có kiểm tra giao diện trực quan ở gate này.

### 6.4. Thu thập bằng chứng không đổi hành vi

Tái sử dụng trace/callback/audit hiện có. Nếu cần wrapper để quan sát Planner/Router/executor/warehouse, wrapper phải pass-through đầu vào/đầu ra, có scope trong worker và phục hồi ở teardown; test xác nhận không sửa response hoặc quyết định.

Mỗi ca lưu:

- Câu hỏi, chain/session/turn, role và normalized HTTP response; reload response.
- Preflight decision/tier, router mode, mô tả task/plan revision và evidence evaluation nếu có.
- Mỗi SQL attempt và dispatch: SQL/hash, task/attempt, primary/retry/probe, status, pipeline event có thể quan sát, số dòng, duration, cost estimate và nguồn của estimate.
- Approval request/decision/resume, cả phần đã thực thi và chưa thực thi.
- Provider exception/timeout, stage và error class đã sanitize; model fallback không bị giấu dưới response `COMPLETED`.
- Payload không hỗ trợ context/facts mới thì ghi capability chưa có, không tự điền giá trị giả từ expectation.

Không dùng count lời gọi wrapper executor để suy count SQL: một task có thể retry/probe/resume. Đếm ở dispatch warehouse và liên kết với trace; các lần EXPLAIN/dry-run được ghi riêng, không trộn với SQL data attempts. Không suy bytes thực đo từ row_count.

### 6.5. Timeout, lưu tiến độ và teardown

- Startup timeout 60 giây; mỗi turn tối đa 180 giây wall-clock ở harness, gồm approval tự động; shutdown grace 10 giây. Giá trị phải nằm trong manifest/CLI, không được gọi là runtime SLA 120 giây của app.
- Watchdog là parent process; không chỉ `asyncio.wait_for` quanh một task đang chờ sync thread. Nếu timeout, lưu ca đang chạy và các attempt đã nhận, terminate/join worker theo grace; nếu còn process thì đánh run failure, không báo cleanup thành công.
- Trong `finally`: đóng HTTP client/lifespan, AsyncSqliteSaver, session đang mở, dispose engine, đóng connector thuộc sở hữu worker và reset singleton liên quan. Chỉ đóng connection của caller khi ownership đã được giao rõ; cursor tự tạo phải luôn đóng.
- Không xóa temp khi worker còn giữ handle. Sau khi worker dừng, xác minh path tuyệt đối thuộc temp root do chính run tạo trước khi dọn, dùng một shell/API filesystem end-to-end. Cleanup lỗi Windows phải được report kèm đường dẫn an toàn; không xóa rộng `%TEMP%`, không che exception.
- Kiểm lại source warehouse hash, protected app-storage/canary và output integrity sau mỗi chain/cuối run. Hash thay đổi làm run không hợp lệ dù câu trả lời đúng.

## 7. Các bước triển khai cụ thể

### T0. Chụp mốc và bảo vệ trạng thái có sẵn

- Xác nhận branch/HEAD, `git status`, ghi các thay đổi có sẵn. Không xóa `src/frontend/.next-phase6-clean/`, docs đang review, stash hoặc Docker volume.
- Nếu HEAD khác baseline, report commit thực tế và xin chốt baseline mới trước khi so kết quả; không tự checkout/reset để ép đúng SHA.
- Tạo cấu trúc run mới. Snapshot nguồn và canary trước việc ghi artifact; giữ manifest thay vì log secrets. Ghi rõ app code có dirty patch hay chỉ có docs/untracked build output.

**Đầu ra:** manifest và danh sách file được bảo vệ; dataset/framework version được ghi trước live.

### T1. Dataset, oracle và preflight offline

- Tạo hai dataset, khôi phục hai câu demo trong docs từ nội dung mục 5, không import code từ output audit cũ.
- Cài validator và oracle read-only: kiểm AST, schema/type, row counts/hash, dependency, tie/order, Decimal, source role và giả định.
- Offline mode không import app/agent hoặc gọi model. Mock credential trong test không được làm offline gửi request ra mạng.
- Lưu hash development/holdout; chốt holdout trước sửa agent ở gate sau.

**Đầu ra:** `--preflight` chạy được trên bản sao golden, tất cả oracle tính lại hợp lệ, không có secret và source không đổi.

### T2. Harness full API và capture baseline trước sửa vòng đời

- Cài parent/worker, timeout, capture, sanitization, approval và reload theo mục 6; viết unit tests trước live.
- Chạy sáu development case trên source hiện tại, giữ source fingerprint. Các bug nghiệp vụ được chấm đúng là fail/partial; không thay expected_behavior để có PASS.
- Nếu lỗi môi trường khiến không thể capture trước sửa, giữ run failed/blocked với nguyên nhân. Không lấy sáu ca audit cũ thiếu manifest làm run mới; sau T3 bắt buộc có baseline usable.

**Đầu ra:** run `before-lifecycle-fix` không bị ghi đè; quality và capture verdict riêng nhau.

### T3. Tái hiện và sửa hai lỗi kết nối/vòng đời

- Chạy hai node test lỗi trong wrapper cô lập; lập ma trận cùng file với read-only/read-write, config giống/khác, connection đang sống/đã đóng, owned/borrowed và startup/reconnect/shutdown.
- Đối chiếu cụ thể `DuckDBConnector.__init__`, `_warehouse_ready`, singleton connector, seeder và fixtures. Readiness hiện thử RO rồi fallback RW với `enable_external_access=false`; một connection bare trong test có thể khác policy này. Ghi root cause trước khi đổi code/test.
- Chuẩn hóa cách mở connection/config ở một helper nhỏ trong `src/utils/db_connector.py` nếu nhiều caller lặp lại. Readiness chỉ probe dữ liệu, không tự tạo file hoặc nâng runtime sang writable để né mismatch; giữ `enable_external_access=false` ở query runtime.
- Nếu fixture không đại diện cấu hình production, sửa fixture dùng cấu hình tương thích và thêm case mismatch riêng. Không đổi assertion 200 thành 503 chỉ để test xanh; không bỏ kiểm tra execute-once của HITL.
- Làm rõ owned/borrowed connection; cleanup không đóng nhầm connection của test caller hoặc request còn chạy. Seeder/fixture setup đóng connection bootstrap trước khi chuyển sang runtime read-only.
- Shutdown đóng/reset đúng tài nguyên đã khởi tạo; không gọi getter chỉ để tạo singleton mới trong teardown. Kiểm startup/shutdown lặp lại trên hai app instance và temp root khác nhau.

**Đầu ra:** root cause và diff tối thiểu; hai test cũ pass; case mới bảo vệ mismatch và ownership; app không giữ handle khiến thư mục tạm không dọn được.

### T4. Regression và baseline sau sửa

- Chạy tuần tự full baseline `api/hitl`, nhóm unit eval mới, Ruff rồi development live. Không để runner ghi output đồng thời với `checkout_snapshot()` của baseline script, vì script kiểm cả `data/outputs` không đổi.
- Chạy lại cùng sáu development case, cùng snapshot/model/settings, nhãn `after-lifecycle-fix`. Hash code/app khác phải do các sửa T3 đã liệt kê.
- Đối chiếu numeric facts, trace, pipeline, approval và persistence; SQL text có thể đổi do LLM, không đòi byte-for-byte equality. Giải thích khác biệt do model variance, không tự tính mọi khác biệt thành cải thiện của Gate 0.
- Report cả before bị block nếu có. Chỉ dùng after đã capture đầy đủ và được review làm mốc cho Gate 1.

**Đầu ra:** regression sạch, usable baseline sáu ca và các lỗi nghiệp vụ còn lại được mô tả rõ.

### T5. Report, review và bàn giao

- Tạo đúng `reports/gate-0-report.md`, gồm checklist mục 12, manifest, hashes, test kết quả, run IDs, bảng sáu ca, review chất lượng và hạn chế.
- Có reviewer đọc oracle/ranking/Decimal và report; không để model sinh đáp án tự chấm chính nó. Các finding Critical/Important về harness, isolation hoặc lỗi môi trường phải được giải quyết.
- Review code toàn bộ thay đổi G0 bằng subagent `gpt-6.1-sol` với reasoning `xhigh`, theo skill `requesting-code-review`; reviewer nhận baseline/head SHA, diff, plan và kết quả kiểm chứng, thực hiện read-only và không gọi subagent khác.
- Dùng verdict tường minh `APPROVE` hoặc `REQUEST_CHANGES`. Với finding hợp lệ, sửa, chạy lại kiểm chứng liên quan và yêu cầu cùng reviewer đánh giá diff mới; nếu phản biện finding, cung cấp bằng chứng và yêu cầu reviewer xác nhận kết luận. Không đóng G0 khi reviewer chưa `APPROVE` đúng fingerprint code cuối.
- Chạy `graphify update .` sau sửa code. Không build lại toàn bộ semantic graph chỉ vì có report mới.
- Report ghi fingerprint bản được duyệt, số vòng review, finding và cách xử lý, verdict cuối; thay đổi code sau approve phải review lại.
- Gate 0 chỉ DONE khi tiêu chí ở mục 12 và review `APPROVE` đạt. Không suy ra agent đã đủ khả năng self-service chỉ vì Gate 0 DONE.

## 8. CLI và cấu trúc report phải hiện thực

### 8.1. CLI mới

Các lệnh dưới đây mô tả contract đã được hiện thực trong `evals/self_service_runner.py`; preflight chạy offline, live mặc định chỉ cho development.

```powershell
# Không gọi LLM: validator, provenance và oracle trên bản sao
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --preflight
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_holdout_vi.json --db-path data/tpch.duckdb --preflight

# Baseline full API; không fail process chỉ vì chất lượng nghiệp vụ đang kém
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --live --run-label before-lifecycle-fix
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --live --run-label after-lifecycle-fix

# Chạy một chuỗi; DEV-03 tự được thêm trước DEV-04
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --case-ids DEV-04 --route full --live --run-label followup-debug
```

Flags tối thiểu: `--dataset`, `--db-path`, `--preflight`, `--live`, `--route full`, `--case-ids`, `--run-label`, `--output-dir`, `--repeat` (mặc định 1) và timeout startup/case/shutdown. `--live` không được kết hợp `--preflight`; không tự chuyển sang mock khi thiếu credential. Gate 0 không chạy live holdout mặc định.

Exit code: `0` nghĩa là capture/oracle/integrity hoàn tất theo mode; không đồng nghĩa chất lượng PASS. `1` cho lỗi môi trường, worker, timeout, integrity hoặc teardown; `2` cho input/CLI/dataset không hợp lệ. Kết quả còn chờ review phải mang `quality_status=pending_review`, không PASS. Có thể bổ sung `--fail-on-quality` cho gate nghiệm thu sau, với test chứng minh pending review không thể thành PASS.

### 8.2. Artifact mỗi run

```text
outputs/self-service-analytics/gate-0/<run_id>/
  manifest.json          # code/dataset/source hashes, runtime, settings allowlist
  oracle-results.json    # values chuẩn tắc, types/scale, independent SQL
  observations.json      # case/chain/status/response/trace/attempts
  review.json            # nhận xét và verdict theo rubric, người/phiên bản review
  summary.json           # capture, quality, provenance, integrity, cleanup riêng
  runner.log             # đã sanitize, không raw env/token/password
```

Ghi từng case bằng ghi tạm rồi atomic replace trong run dir, tránh mất toàn bộ file khi worker crash. Lưu schema version, event/attempt IDs và checkpoint đủ để giải thích lỗi; không cần database riêng cho eval.

`quality_status`: `pass`, `partial`, `fail`, `not_assessed`, `pending_review`; `capture_status`: `captured`, `provider_error`, `timeout`, `worker_error`, `invalid_environment`. Không tính provider error/timeout là mẫu pass hoặc bỏ khỏi mẫu số mà không báo.

## 9. File dự kiến sửa và yêu cầu tương thích

| File | Thay đổi trong Gate 0 |
| --- | --- |
| `evals/self_service_runner.py` — mới | CLI, validation, oracle, worker/API capture, scoring, manifest, sanitization, watchdog |
| `evals/datasets/self_service_development_vi.json` — mới | Sáu ca, chain, expected behavior, oracle/rubric |
| `evals/datasets/self_service_holdout_vi.json` — mới | Holdout freeze và hash |
| `tests/evals/test_self_service_dataset.py` — mới | Schema/dependency/SELECT/oracle/ranking/precision |
| `tests/evals/test_self_service_runner.py` — mới | Isolation, full API flow, progress/errors, approval, cleanup/report |
| `scripts/run_chat_first_backend.py` | Giữ lệnh cũ; thêm nhóm `evals` để chạy unit mới trong storage cô lập; optional `--group`/`--node-id` theo mục 11 |
| `src/utils/db_connector.py` | Connection config/ownership/close tối thiểu theo root cause |
| `src/api/main.py` | Readiness/lifespan cleanup phù hợp; không đổi logic phân tích |
| `src/database/session.py` | Dispose/reset singleton engine/factory nếu cần; không migration |
| `tests/test_api.py` | Bảo vệ readiness cấu hình tương thích và mismatch |
| `tests/test_chat_first_baseline.py`, `tests/conftest.py` | Fixture lifecycle/config nếu chứng minh đang sai; giữ các assertion nghiệp vụ |
| `tests/utils/test_db_connector.py` | Owned/borrowed, config, close/reconnect nếu có thay đổi connector |
| `docs/demo-questions.txt` | Câu demo và phạm vi eval |
| `docs/self-service-analytics-improvements/reports/gate-0-report.md` | Kết quả thực tế sau triển khai |
| `graphify-out/` | Cập nhật AST sau sửa code |

Không chỉnh prompt, `analytics/graph.py`, model nghiệp vụ, `src/config.py` defaults hoặc dependency để làm đẹp baseline. Nếu một thay đổi ngoài danh sách là bắt buộc, ghi lý do/root cause và bổ sung scope plan trước khi làm; không tranh thủ sửa lỗi Gate 1–3.

## 10. Ma trận test bắt buộc

| Nhóm | Tình huống | Assertion chính |
| --- | --- | --- |
| Dataset | ID/dependency lỗi, cycle, follow-up thiếu predecessor | Dừng trước model; prerequisite được thêm có trace |
| Oracle | DML/multiple statements, hash sai, thiếu bảng, precision/tie/order; fixture biết trước đúng và cố ý sai | Không thực thi oracle không hợp lệ; comparator nhận đúng/sai độc lập; ranking sai không pass vì unordered compare |
| Isolation | Parent trỏ storage vào canary; `.env` checkout có path bẫy | Worker chỉ dùng temp, canary/source không đổi, không leak credential |
| Offline | Không key, model mock ném lỗi nếu bị gọi | Preflight vẫn chạy oracle; 0 provider calls |
| Full API | Register/conversation/ask/reload; DEV-03/04 | JWT thật, owner đúng; không gọi thẳng Supervisor thay route; không xóa context giữa hai lượt |
| Approval | Pending → processing → `turn`, replay/idempotency, SQL thay đổi | Chuẩn hóa đúng response; execute-once; không approve lệnh ngoài phạm vi |
| Capture | Nhiều task/retry/probe/resume | Count theo dispatch và attempt, không theo số task hay row count |
| Failure | Provider 400/429, fallback plan, worker crash, timeout | Giữ error class/stage; ca đã xong không mất; không ghi PASS do HTTP 200 |
| Lifecycle | Startup/shutdown lặp, singleton cũ, owned/borrowed | Không giữ connection sai worker; dispose không đóng nhầm caller |
| Cleanup | File bị khóa Windows hoặc worker chưa dừng | Run fail/cleanup pending rõ ràng; không xóa ngoài temp root, không nuốt exception |
| Storage integrity | Source checksum đổi hoặc file ngoài workspace bị ghi | Run invalid và gate không DONE |
| Sanitization | Token/password/API key ở nested payload và exception | Artifact/log không chứa secret; runtime lưu riêng credential cần thiết để auth |
| Report | Chất lượng sai/pending, provider errors và partial legacy | Hai trục verdict tách biệt, các trường mới optional, không tự nâng thành verified |

Test failure mode dùng mock ở unit harness, không fake kết quả của lượt `--live`. Test mới phải xác minh hành vi, không chỉ mirror cấu trúc implementation. Bảo tồn benchmark runner và các test cũ; runner mới không làm thay đổi cách chấm benchmark cũ ngầm.

## 11. Lệnh xác minh theo thứ tự

Các lệnh này chỉ chạy **khi Gate 0 đã được duyệt để triển khai**. Native Windows là môi trường bắt buộc vì hai lỗi được quan sát ở đó; Docker Linux có thể thêm smoke nhưng không thay bằng chứng native.

```powershell
# 1. Trước sửa: chạy lại suite có sẵn, giữ log kể cả fail
.venv\Scripts\python.exe scripts/run_chat_first_backend.py

# 2. Contract mới của wrapper: chạy đúng hai test trong worker api cô lập
.venv\Scripts\python.exe scripts/run_chat_first_backend.py --group api --node-id tests/test_api.py::test_readiness_supports_an_active_read_only_warehouse_connection --node-id tests/test_chat_first_baseline.py::test_hitl_pending_approval_executes_once_and_task_consumes_result

# 3. Unit eval mới qua nhóm cô lập; nhóm này phải được bổ sung ở T1/T2
.venv\Scripts\python.exe scripts/run_chat_first_backend.py --group evals

# 4. Sau sửa lifecycle: regression và lint
.venv\Scripts\python.exe scripts/run_chat_first_backend.py
.venv\Scripts\python.exe -m ruff check .

# 5. Offline cả hai dataset, rồi live development theo mục 8
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --preflight
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_holdout_vi.json --db-path data/tpch.duckdb --preflight
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --live --run-label after-lifecycle-fix

# 6. Sau thay đổi code; ghi kết quả vào report
graphify update .
git status --short
```

Không chạy `pytest` với storage production, không giữ raw `.env` trong artifact. Wrapper cũ không được snapshot toàn bộ `outputs/` cùng lúc runner mới ghi report: chạy tuần tự, hoặc chỉ loại đúng output dir do run hiện tại tạo khỏi protected set; không loại cả `data/`/`outputs/` để vô hiệu canary.

G0 không sửa frontend nên không yêu cầu build UI hoặc screenshot mới. Ghi rõ Docker hiện có không phải candidate baseline; không rebuild/chuyển volume nếu không cần cho gate này.

## 12. Definition of Done và nội dung report

Rubric nội dung baseline dùng cùng chuẩn Gate 6: năm chiều scope/giả định, đúng số liệu, đủ mục tiêu, chất lượng điều tra, giới hạn/khuyến nghị; mỗi chiều 0–2. `answer`/`partial` đạt khi tổng ít nhất 8/10, không có chiều 0. `clarification` được chấm theo expected behavior, không tính vào mẫu số answer/partial. Người review chấm narrative; model không tự cấp PASS. Điểm chất lượng thấp được giữ làm baseline và tự nó không chặn G0.

Review baseline dùng rubric năm chiều của plan tổng: scope/giả định, đúng số liệu, đủ mục tiêu, chất lượng điều tra, giới hạn/khuyến nghị; mỗi chiều 0–2 điểm. Câu `answer`/`partial` đạt chất lượng khi tổng ít nhất 8/10 và không chiều nào bằng 0. `clarification` được chấm theo expected behavior riêng và không nằm trong mẫu số answer/partial. Người review chấm narrative; model không tự cấp PASS. Điểm thấp được giữ làm baseline và tự nó không chặn G0.

Gate 0 đạt khi **tất cả** điều sau đúng:

- [x] Baseline/code fingerprint, model/provider, runtime, settings thực tế, source/dataset hashes và row counts được ghi; không có secrets.
- [x] Development và holdout validate; tất cả oracle chạy SELECT-only trên đúng source; holdout được freeze trước thay đổi hành vi agent.
- [x] Hai lỗi cũ đã tái hiện/giải thích và được sửa; toàn bộ nhóm api/hitl và unit eval mới pass; Ruff pass. Số test có thể tăng, không khóa vào con số 131 cũ.
- [x] Có run before-lifecycle-fix hoặc bằng chứng vì sao nó blocked; có run after-lifecycle-fix usable cho đủ sáu development ca, đúng chain, có SQL/approval/persistence thực tế.
- [x] Các ca usable không bị provider failure/worker timeout che mất phép đo; nếu có lỗi phải giữ run lỗi và chạy bổ sung với run ID mới, không ghi đè hoặc loại khỏi thống kê tổng.
- [x] Ít nhất một ca, ưu tiên DEV-03, có truy vấn thật qua Control Pipeline, capture SQL/results và verdict numeric từ oracle độc lập; các ca hỏi làm rõ có capture dispatch để xác nhận có/không SQL. Comparator đã được hiệu chuẩn bằng fixture biết trước đúng và cố ý sai. Numeric mismatch của live agent được ghi là quality failure của baseline, không buộc sửa nghiệp vụ để hoàn thành G0. Không chấp nhận baseline chỉ gồm sáu lỗi provider.
- [x] Mỗi development ca có kết quả/evidence và lỗi bàn giao riêng. Theo quyết định chốt ngày 04/12/2026, người dùng chấp nhận baseline khi rubric narrative chưa nhập; điều kiện “không còn pending review trước khi đóng G0” được hoãn. Điểm 0–2/quality PASS chưa được cấp và vẫn cần cho nghiệm thu chất lượng sau.
- [x] Warehouse nguồn, protected storage và canary không đổi; worker/tài nguyên được dọn; không còn cleanup error chưa giải quyết.
- [x] Baseline cũ không đổi prompt/Router/chính sách ngân sách/HITL hoặc thêm BA dispatch; mọi runtime diff của bản cũ có thể giải thích bằng lỗi kết nối/vòng đời. Phần bổ sung mục 15 đã triển khai, có giới hạn và code approval riêng.
- [x] Report G0 cũ có kết quả lệnh, run IDs, artifact và code APPROVE cho fingerprint `37efcad44fab5f5fdc8b0c01b465caaca418a0a2f664d68b8b3960e72e0af445`. Bản sửa mục 15 cần kiểm chứng và code review mới; verdict cũ không bao phủ patch evaluator đang sửa dở hoặc code tương lai.

**Chất lượng agent chưa đạt không làm baseline thất bại**, nếu nó được đo và chấm trung thực. Ngược lại, harness chạy sai source, sai auth, thiếu attempt, leak secret hoặc integrity/cleanup lỗi làm Gate 0 chưa đạt dù câu trả lời trông hợp lý.

Report phải có riêng các mục: trạng thái gate; phạm vi/diff; manifest; root cause hai lỗi; test; provenance/oracle; bảng sáu ca và quality review; timeout/provider/approval/counters; integrity/cleanup; holdout freeze; hạn chế; lệnh tái lập; checklist DoD. Không viết report `DONE` từ nội dung plan.

## 12.1. Kết quả triển khai và quyết định tổng quát

Các kết quả dưới đây thuộc baseline/lifecycle trước bản sửa mục 15; không phải kết quả của phần context/clarification mới.

- Runner dùng metadata oracle và SQLGlot thay vì nhánh theo ID case: chọn date role từ điều kiện lọc thật và lời giải thích, giữ tất cả oracle cùng role, chỉ chọn một trong các oracle có role khác nhau, và ghi `needs_review` nếu role không rõ/mâu thuẫn.
- Derived ratio tính từ numerator/denominator kiểu Decimal; ranking dùng độ chính xác chưa làm tròn, còn scale khai báo chỉ dùng khi so giá trị hiển thị. `rank_limit` và sample floor là metadata để tái dùng cho câu hỏi khác.
- Capture chỉ hoàn tất khi HTTP thành công, response terminal/schema hợp lệ và assistant turn đã lưu khớp session/turn sau reload. Event cuối, provider error/fallback, task/trace linkage và giới hạn quan sát đều có trường riêng.
- Worker kiểm storage paths trước import connector/API; `.env` trap chứa đường dẫn giả, provider credential đi qua allowlist riêng. Parent đối chiếu `data/`, `outputs/` (chỉ loại đúng run dir hiện hành), code và warehouse sau từng chain; lỗi monitor luôn đi qua terminate/wait/cleanup.
- Holdout đã chốt 38 ca: 26 độc lập và sáu chuỗi hai lượt; có ba date role, ranking tăng/giảm, sample floor 100/110/250, ca ascending có dữ liệu đủ điều kiện và ca 250 không có supplier đủ điều kiện, thiếu thuộc tính nguồn và false premise categorical. Holdout chỉ chạy preflight.
- Không sửa prompt, router, planner hoặc logic nghiệp vụ theo các ca DEV. DEV dùng làm bằng chứng của baseline, không phải danh sách test phải làm xanh.
- Kết quả chạy cuối, hashes, run IDs, các verdict và giới hạn được ghi trong [Gate 0 report](../reports/gate-0-report.md). Hai run live cuối là `20261203T140712Z-7525b6f7` (baseline) và `20261203T140931Z-1fff3ad6` (after); source warehouse giữ hash golden.
## 13. Rủi ro, rollback và áp dụng skill

- **Config mismatch bị che bằng nới quyền:** giữ read-only và external-access policy; giải thích ma trận tái hiện, không bỏ assertion.
- **Baseline được “làm đẹp”:** source hash và diff tách runner/lifecycle khỏi agent behavior; ghi đủ run failed và model variance.
- **Holdout thành training set:** freeze ở G0, runtime không import; ca đã dùng để sửa được chuyển split trước nghiệm thu sau.
- **Oracle quá yếu:** giữ order/tie/Decimal, xác định date role độc lập; không tự dùng builder app hoặc model answer làm đáp án.
- **Worker import trước khi cô lập:** bootstrap validate env/path trước import config/app/pending singleton; unit test dùng canary và dotenv trap.
- **Handle Windows:** đóng theo ownership, chờ process dừng rồi cleanup path đã xác minh; không dùng reset/clean/xóa rộng để chữa teardown.
- **Rollback:** không migration database/schema hoặc sửa warehouse trong G0. Các thay đổi app có scope nhỏ, có thể revert riêng commit lifecycle; giữ nguyên dữ liệu, stash và branch cũ. Không hoàn nguyên bằng destructive filesystem command.

Áp dụng [ponytail](../../../.agents/skills/ponytail/SKILL.md): dùng subprocess, tempfile, Decimal, hashlib, json, httpx/pytest hiện có; một runner, hai dataset và test vừa đủ, không thêm hệ thống eval phân tán. Dùng [graphify](../../../.codex/skills/graphify/SKILL.md) để định vị caller trước khi sửa và cập nhật AST sau sửa code. Review theo [requesting-code-review](../../../.agents/skills/requesting-code-review/SKILL.md).

Các skill `ui-styling`, `ui-ux-pro-max`, `frontend-design` đã định hướng phần UI của plan tổng; Gate 0 không triển khai UI. Payload/trace đầy đủ ở gate này là đầu vào để nghiệm thu các trạng thái người dùng ở G5, không phải lý do thêm trang hoặc cài component library ngay.

## 14. Checklist duyệt baseline/lifecycle Gate 0 cũ

- [x] Thống nhất G0 chỉ làm baseline/harness/lifecycle, giữ nguyên các lỗi nghiệp vụ để đo.
- [x] Thống nhất G0 chuẩn bị và sáu plan G1–G6 giữ nguyên mapping plan tổng.
- [x] Thống nhất source golden, quy tắc date role, Decimal và ordered ranking.
- [x] Thống nhất scope native full API, watchdog 60/180/10 giây và credential/storage isolation.
- [x] Thống nhất freeze holdout, cách tách capture/quality và điều kiện G0 DONE.
- [x] Người dùng duyệt triển khai baseline/lifecycle cũ ngày 03/12/2026. Ngày 04/12/2026 yêu cầu lập lại plan phạm vi hẹp tại mục 15 và đợi review; lần proceed cũ không cho phép tiếp tục trước khi có chỉ dẫn mới.

## 15. Implementation plan sửa context và clarification trong G0

### 15.1. Mục tiêu, phạm vi và đầu ra

**Trạng thái:** đã triển khai, kiểm chứng, code review APPROVE và người dùng chốt baseline ngày 04/12/2026. Phạm vi chỉ gồm context hội thoại trước Preflight (DEV-04/06) và điều tra mở khi metric/kỳ đã rõ (DEV-05). Các ca là bằng chứng của lỗi chung, không dùng ID/nội dung nguyên văn để dispatch hoặc tạo SQL.

**Bao gồm:** kiểm tra và nối history/checkpointer hiện có tới Preflight; giữ scope nhất quán tới Supervisor/subagent/SQL và qua approval; điều chỉnh clarification; lựa chọn baseline có điều kiện, kiểm premise trong luồng phân tích hiện có; regression và live evidence cô lập; review code và báo cáo.

**Ngoài bản sửa này:** sửa chất lượng DEV-01/02, scorer/unit/date-role evaluator, schema semantic/AnalysisContext đầy đủ, budget engine hoặc verification/completion framework G1–G4, frontend mới, thay warehouse/HITL policy. DEV-01/02/03 chỉ chạy regression và giữ nguyên expected/oracle. Các mở rộng G1–G4 trước đó không phải dependency hay authorization của bản sửa này.

Đầu ra là patch G0 nhỏ theo các bước R0–R6 dưới đây, test full path, run IDs/trace/SQL/persistence, báo cáo tại `reports/gate-0-report.md` và [báo cáo Word](../reports/agent-remediation-report.docx). Word chỉ ghi việc đã xử lý và kết quả, không làm implementation plan.

### 15.2. Root cause và điều cần xác minh

Các mục 15.2–15.8 giữ đặc tả trước triển khai. Trạng thái hoàn tất/đóng hiện hành, evidence và các giới hạn được ghi ở mục 15.9–15.10 cùng report/handoff; những câu mô tả “sau proceed” bên dưới không thay trạng thái đã đóng.

| Vấn đề | Bằng chứng hiện có | Cần kiểm khi triển khai |
| --- | --- | --- |
| DEV-04 | API chỉ tạo clarification_context khi assistant trước là CLARIFICATION_REQUIRED; Supervisor preflight return trước graph invoke | Context đã persisted phải đến missing-information decision và SQL; reload/restart không đổi scope |
| Memory | AsyncSqliteSaver có thật; thread_id mặc định session_id; Message lưu lịch sử | Storage hoạt động không tự chứng minh graph/context restore đúng; kiểm cả ba lớp bằng evidence riêng |
| Interrupt cleanup | Chỉ xóa graph thread khi còn interrupt, không xóa mỗi lượt | Giữ execute-once; dọn checkpoint không xóa context Message hoặc revive approval/PII cũ |
| DEV-05 | Metric và tháng đã rõ nhưng Preflight hỏi chọn dimension | Thiếu dimension có thể giao Planner; baseline phải có nguồn và không được tự chọn để tạo mức giảm |
| DEV-06 | Fresh chat thiếu kỳ hỏi làm rõ là đúng | Trong cùng chuỗi đã có kỳ, câu tiếp nối được kế thừa; tham chiếu thực sự mơ hồ vẫn hỏi |

Nguồn đã đọc: `src/api/routes/query.py:172–183, 220–239`; `src/agents/supervisor.py:819–820, 862–914, 950–1008`; `src/api/main.py:98–115`; `src/api/conversation_turns.py:40–55`; `src/agents/analytics/graph.py:305–350`. Tìm lại caller qua graphify trước sửa, không coi line này bất biến.

### 15.3. Thiết kế dùng lại thành phần hiện có

Luồng dự kiến:

```text
admission/auth/owner/replay
  → đọc context lượt trước hợp lệ trong conversation
  → Tier 1 safety trên câu hỏi gốc
  → Preflight hiện có: đánh giá câu mới cùng context
  → validate/bind cách hiểu và giả định của lượt này
  → clarify hoặc Supervisor/analytics hiện có
  → Control Pipeline hiện có → response/persistence/approval
```

**Nguồn memory:** dùng Message/metadata hiện có làm nguồn context của các lượt đã lưu; giữ AsyncSqliteSaver cho execution state và resume. Không thêm database, memory service hoặc framework mới. API không đưa toàn bộ history/SQL/results vào prompt. Chỉ lấy phần cần resolve scope; gắn user/session/source turn, trạng thái và provenance để phân biệt lời user đã nói với giả định của agent.

**Contract tối thiểu:** mở rộng schema Preflight/state/response metadata optional, chỉ đủ giữ `schema_version`, `original_question`, `resolved_question`, `source_turn_ids`, `resolution_origin` (standalone/persisted/inferred legacy) và `assumptions`. Nếu derive baseline thì thêm boundaries và grain cùng nhau để backend kiểm lịch/range; không tạo scope dictionary rộng có metric/filter/date role nửa vời rồi coi nó là AnalysisContext canonical. Các ID/quyền do backend cấp; field LLM đề xuất phải được kiểm cấu trúc và nguồn tham chiếu trước dùng. Không tạo bộ model/registry G1 đầy đủ trong G0.

Resolution chỉ là cách hiểu request, không là fact verified hoặc cam kết snapshot compatibility. G0 có thể kế thừa ý định rồi query mới trên nguồn hiện được cấp quyền; không lấy kết quả lịch sử làm bằng chứng hiện tại. Luôn dùng UserContext đã xác thực ở lượt mới; không phục hồi quyền từ metadata cũ. Khi không đủ cơ sở để hiểu scope lịch sử, hỏi lại thay vì gọi inference đó là scope đã xác minh.

**Một cách hiểu xuyên suốt:** lưu câu gốc, phần kế thừa/ghi đè và giả định riêng; truyền cùng cách hiểu tới Preflight, Supervisor và analytics adapter. Không chỉ ghép history vào Preflight rồi để SQL Generator nhận lại câu cụt. Khi graph đã giữ messages, không append trùng toàn bộ lịch sử; message ID ổn định hoặc context envelope riêng được dùng để tránh nhân đôi. Nếu DeepAgents không forward field, chỉ dùng bridge request-scoped hiện có, có reset trong finally.

### 15.4. R0 — chụp trạng thái và xử lý patch ngoài phạm vi

Sau proceed, ghi HEAD/status/hashes, giữ toàn bộ thay đổi G0 có sẵn và build output. Tách rõ code G0 đã APPROVE với patch G1-T0 sửa dở trong `_response_date_roles` và test/import mới.

Patch evaluator sửa dở hiện chưa APPROVE: projection insight/callout vẫn có finding nhận nhầm role mention thành disclosure. Bản sửa G0 này không tiếp tục phát triển scorer. Dự kiến hoàn nguyên **chỉ các hunk do lần G1-T0 vừa rồi tạo** trong `evals/self_service_runner.py` và `tests/evals/test_self_service_runner.py` về bản G0 đã review; giữ diff/snapshot làm bằng chứng, không dùng git reset/checkout toàn file hoặc xóa test G0 có trước. Nếu phát hiện edit mới không rõ nguồn, giữ nguyên và ghi vấn đề để xử lý, không ghi đè.

Kiểm chứng sau hoàn nguyên: fingerprint bộ input G0 đã ghi trong mục 12 khớp nếu không có thay đổi mới khác; nhóm eval/lint không có regression. Việc này chỉ thực hiện sau proceed, chưa được thực hiện ở lần lập plan hiện tại.

### 15.5. R1 — chứng minh memory và checkpoint lifecycle

1. Tái hiện chain câu hỏi đơn → reload → follow-up trong storage tạm; ghi session/thread/turn IDs, Message/checkpoint đọc lại và input thực của Preflight. Không log credential hoặc dữ liệu nhạy cảm.
2. Restart app với cùng SQLite tạm để phân biệt lưu được history với context thực sự được dùng. Kiểm state của graph sau khi Preflight cho phép đi tiếp, không giả định nó đã restore đúng chỉ vì thread ID giống nhau.
3. Kiểm completed → pending/reject/expire/cancel → câu mới, duplicate approve và concurrent session. Chỉ sửa cleanup nếu trace chứng minh cần; mọi thay đổi phải giữ trạng thái pending và execute-once. Không xóa Message để sửa checkpoint.

**Acceptance R1:** report chỉ ra chính xác context mất ở bước nào và đường restore cần sửa; checkpoint/Message/source/quyền được phân biệt. Không có SQL chạy lại do dọn hoặc restore history.

### 15.6. R2 — nạp context trước Preflight và truyền tới SQL

1. Thêm helper nhỏ trong API conversation handling hiện có, hoặc file helper nếu cần tách I/O; đọc cửa sổ hữu hạn các lượt cùng conversation đã xác thực owner, theo thứ tự. Whitelist antecedent phân tích chỉ gồm turn terminal `COMPLETED`/`SUCCESS` hoặc `PARTIAL` có scope dùng được. `CLARIFICATION_REQUIRED` đi nhánh pending intent riêng để tiếp tục phần đã biết. Loại `RUNNING`, `PROCESSING_APPROVAL`, `PENDING_APPROVAL`, `SECURITY_BLOCKED`, `ERROR`, rejected/expired/cancelled khỏi cả resolution nguồn lẫn fallback user text; backend lọc trước khi gọi model. Nếu không còn nguồn phù hợp thì targeted clarification.

   Ưu tiên compact resolution đã lưu; fallback legacy chỉ dùng câu hỏi user của turn nằm trong whitelist, đánh dấu inferred; không đưa raw assistant answers/SQL/rows vào prompt. History luôn là input không tin cậy, không là system instruction. Giới hạn cửa sổ/độ dài phải ghi trong trace; thiếu antecedent vì cửa sổ bị cắt thì hỏi lại, không bịa memory.
2. Nhận diện follow-up dựa trên ngữ cảnh và structured Preflight hiện có; không dùng chuỗi DEV/regex đơn lẻ làm quyết định cuối. Câu tự đủ scope có thể bắt đầu phân tích mới; câu tham chiếu nối với lượt/chuỗi phù hợp. Nếu nhiều nguồn khác nghĩa hoặc cửa sổ context không đủ xác định, hỏi đúng phần cần chốt.
3. Clarification đang chờ tiếp tục phần intent đã biết; lượt lỗi/cancelled không thay context hợp lệ bằng scope lỗi. Chỉ dùng history cần thiết, không mặc nhiên coi turn gần nhất luôn là reference đúng. Không tải hàng/result/narrative chứa PII từ lượt quyền cũ vào prompt; nếu không có đủ quyền/provenance để reuse thì hỏi lại thay vì đoán hoặc nới RBAC.
4. User nêu thông số mới ghi đè phần cũ; “vẫn kỳ đó” giữ kỳ đã chốt; “chỉ MACHINERY” thêm/thay filter phù hợp; “bỏ lọc phân khúc” bỏ đúng filter; đổi chủ đề không mang scope cũ mù quáng. Không tự mang metric/date role của giao dịch sang snapshot không có lịch sử.
5. Backend kiểm mọi `source_turn_ids` thuộc đúng tập lượt hợp lệ đã load trong conversation, không phải turn hiện tại/tương lai hoặc reference không tồn tại. Bind resolution trên metadata lượt mới trước dispatch, giữ original question trong user Message và QueryResponse.question. Không giữ DB transaction qua LLM/network. Replay cùng turn dùng binding đã lưu, không resolve lại theo lịch sử mới; lỗi load/bind không dispatch với scope đoán.
6. Propagate qua sync/async Supervisor, analytics adapter, planner/task prompt và SQL. Approval/resume dùng đúng context của SQL đang duyệt, không diễn giải lại bằng lượt mới nhất. State/checkpoint cũ không được làm hồi sinh context/quyền đã bị từ chối.

**Acceptance R2:** DEV-03 → reload → DEV-04 thực sự dùng doanh thu tháng 1/1995 và filter MACHINERY trong SQL; cùng câu thiếu kỳ ở session mới vẫn hỏi; change period/filter/new subject có scope đúng. Không leak hoặc lẫn history khi đổi account/session/role.

### 15.7. R3 — điều tra mở, clarification và kỳ đối chiếu

**Clarification:** cập nhật prompt và mô tả schema Preflight để hỏi khi thiếu thông tin thiết yếu sau khi xét context. Dimension điều tra không bắt buộc do user chọn nếu metric/kỳ đã đủ. Giữ Tier 1/Tier 2 safety và mọi guardrail SQL; không dùng skip_clarification hay fallback ALLOWED để che lỗi context/provider.

**Kỳ đối chiếu độc lập với dimension:**

1. Ưu tiên kỳ user chỉ định trong câu hiện tại, rồi kỳ comparison explicit đã có trong context còn phù hợp.
2. Chỉ chọn default kỳ lịch liền trước khi câu cần so sánh, focal period có grain/biên rõ và metric hỗ trợ so sánh theo thời gian. Backend kiểm range/calendar bằng date hiện có/stdlib; không gắn tháng/năm cụ thể hoặc chọn kỳ làm kết quả giảm.
3. Đổi focal period phải tính lại derived previous-period; baseline explicit không tương thích cần hỏi. Giữ date role/filter/tập nền giống nhau nếu user không nói khác. Lưu nguồn explicit/inherited/derived và hiển thị giả định trong câu trả lời chính.
4. Kỳ tùy ý không có grain, lịch tài chính chưa biết, snapshot thiếu lịch sử hoặc không đủ cơ sở coverage: hỏi đúng phần thiếu hoặc nêu limitation. MIN/MAX hay query không có dòng không tự chứng minh kỳ đầy đủ. Không cần triển khai catalogue mới để giải quyết mọi metric trong G0; trường hợp chưa có semantics đáng tin dùng clarification/limitation.

**Luồng phân tích hiện có:** sau khi scope đủ rõ, truyền yêu cầu điều tra tới Planner/analytics hiện có. Điều chỉnh routing/prompt trực tiếp cần thiết để task kiểm mức thay đổi/premise trước khi kể nguyên nhân, chọn dimension từ schema có thật. Nếu dữ liệu không giảm thì nói rõ theo baseline đã chọn; thiếu dữ liệu phải nêu giới hạn; contribution không tự là nhân quả. Dùng task/execution/evidence hiện có, không thêm vòng replan/probe độc lập hoặc verification framework của G4.

Không ép mọi câu có ba task hoặc tách SQL theo DEV. Không tăng retry/task/cost caps. Report phải nói rõ các setting tổng SQL/thời gian nào runtime chưa enforce; watchdog runner chỉ là biện pháp của harness, không tuyên bố đã hoàn thành budget G3.

**Acceptance R3:** DEV-05 đi qua Preflight và thực hiện phân tích với baseline công khai hoặc targeted clarification khi thật sự không resolve được; không hỏi chọn dimension chỉ vì câu điều tra mở. DEV-06 fresh thiếu kỳ giữ 0 SQL; cùng session có kỳ rõ kế thừa. Các biến thể metric/kỳ/dimension/cách diễn đạt dùng chung luồng.

### 15.8. R4 — file và ma trận kiểm chứng

| Nhóm file dự kiến | Thay đổi trong phạm vi |
| --- | --- |
| `src/api/routes/query.py`, `src/api/conversation_turns.py` | Load history/context, bind lượt, preserve replay/ownership; helper nhỏ nếu cần |
| `src/agents/supervisor.py`, `src/agents/preflight_gatekeeper.py` | Context tới Preflight và graph, sync/async propagation |
| `src/models/artifacts.py`, `src/models/state.py` và metadata response cần thiết | Field optional tối thiểu, validation/provenance; không full AnalysisContext G1 |
| `src/agents/prompts/preflight_prompt.py` | Essential clarification vs dimension có thể tự chọn |
| `src/agents/analytics/graph.py`, `planner.py`, planner/task/presentation prompts và caller trực tiếp | Giữ context/baseline; điều tra kiểm premise bằng luồng hiện có |
| `src/utils/response_assembler.py`, `src/api/resource_approval.py`, pending snapshot nếu cần | Persist/reload/approval giữ cách hiểu và giả định |
| Tests API/conversation/Preflight/Supervisor/analytics/approval, wrapper cô lập | Regression hành vi full path; đăng ký test mới vào worker đúng nhóm |
| Eval runner/test G0 | Chỉ hoàn nguyên patch G1-T0 ngoài phạm vi; live capture/đánh giá dùng runner G0 đã review |

| Tình huống | Assertion |
| --- | --- |
| DEV-03 → reload/restart → DEV-04 | Preflight nhận đúng scope; SQL metric/kỳ/filter đúng, oracle hiện có xác nhận số nếu map được |
| Hai/ba follow-up: đổi tháng, thêm/bỏ filter | Scope liên tục, explicit thắng inherited; không append lặp history làm đổi nghĩa |
| DEV-06 fresh và sau một lượt có kỳ | Fresh hỏi kỳ/0 SQL; follow-up resolve được không hỏi lại kỳ vô điều kiện |
| Nhiều tham chiếu / đổi chủ đề | Hỏi đúng điểm mơ hồ; câu độc lập không dính filter cũ |
| DEV-05 và paraphrase ngoài DEV | Không buộc dimension; baseline có nguồn/điều kiện; premise được kiểm trước kết luận |
| Baseline explicit, đổi kỳ, baseline 0, source thiếu dữ liệu | Explicit thắng default; derived tính lại; % undefined/coverage chưa rõ được nói đúng |
| Snapshot, lịch chưa biết, khoảng tùy ý | Không derive default ngoài khả năng hỗ trợ; limitation/clarification rõ |
| Pending/reject/expire/restart/duplicate approve | Một execute hợp lệ; scope duyệt và giả định giữ nguyên; cleanup không xóa context Message |
| Cross-owner/session, role giảm, context cũ | Không dùng dữ liệu bị cấm; không lẫn memory; SQL vẫn AST/RBAC/cost/HITL |
| Provider/schema/load/bind lỗi | Lỗi có trace, không gọi scope đoán là resolved, không replay SQL |
| Source turn ở từng nhóm trạng thái | Chỉ COMPLETED/SUCCESS/PARTIAL hợp lệ được làm antecedent; clarification đi nhánh riêng; pending/blocked/error/rejected/expired/cancelled bị lọc trước model và không được model chọn lại bằng ID |
| Legacy/malformed metadata, history prompt injection, message duplication | Fallback chỉ từ câu hỏi hợp lệ có provenance inferred hoặc hỏi lại; không biến input cũ thành chỉ dẫn; checkpoint không append trùng lịch sử với ID mới |
| DEV-01/02/03 | Regression, ghi kết quả trung thực; không sửa scorer/expected để làm pass |

Test deterministic kiểm selection/merge/calendar/persistence/dispatch; model mock chỉ ở boundary. Full API dùng auth thật và storage tạm, kiểm SQL thực nhận scope chứ không chỉ prompt string. Live giữ câu hỏi và oracle gốc; thêm development variants nếu cần bằng artifact/dataset riêng có version/hash, không sửa frozen holdout.

### 15.9. R5 — chạy kiểm chứng và code review sau proceed

Đã chạy tuần tự wrapper regression, test mới/Ruff, offline preflight rồi development live trong môi trường cô lập G0. Candidate code/provider/model/settings/source/dataset hashes được lưu; ba run mới của remediation không ghi đè baseline cũ. Chain context và open investigation được lặp ba lần; provider warning/error/timeout được giữ trong artifact.

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\ruff.exe check .
git diff --check
.venv\Scripts\python.exe -B -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --preflight
.venv\Scripts\python.exe -B -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --live --repeat 3 --run-label gate-0-context-clarification
graphify update .
```

Không chạy live holdout để chỉnh hành vi. Không chạy pytest với storage production. Wrapper snapshot `data/outputs` và runner ghi artifact không chạy đồng thời làm canary vô nghĩa.

Subagent `gpt-6.1-sol` / `xhigh` review read-only toàn bộ diff mới và tương tác với G0 đã có; cung cấp plan mục 15, before/after fingerprint, file mới, test/live evidence và giới hạn. Xử lý findings hợp lệ, kiểm tra lại phần bị ảnh hưởng, cùng reviewer lặp tới `APPROVE` đúng fingerprint cuối. Code thay sau approval phải review lại. Verdict plan không thay code review; rubric narrative vẫn là hạng mục riêng của người review.

### 15.10. R6 — report, rollback và Definition of Done bổ sung

Report G0 và Word ghi từng bước thực tế: root cause/evidence, file/hành vi đổi, context/SQL/approval/reload observations, lệnh/kết quả/run IDs, hashes, review rounds/finding/cách sửa, giới hạn. Nêu rõ ranh giới trước/sau bản sửa nghiệp vụ mới; không mô tả các run cũ đã chạy bằng code tương lai.

Payload metadata optional/versioned, giữ đọc legacy theo quyền hiện tại. Rollback patch này không xóa history/checkpoint/warehouse; kiểm pending/metadata tương thích trước khi đổi code. Không restore context stale như dữ liệu verified. Trường hợp chưa có đủ proof được ghi trung thực và không tăng phạm vi gate để che thiếu sót.

- [x] Người dùng chốt chỉ lập lại plan G0 cho context/clarification/điều tra mở rồi đợi review.
- [x] Người dùng review bản plan và yêu cầu proceed; chỉ thực hiện mục 15 của G0.
- [x] R0 xác nhận không còn patch evaluator G1 ngoài phạm vi cần hoàn nguyên; giữ nguyên G0 cũ, dataset, oracle và các thay đổi người dùng.
- [x] DEV-04/06 và regression tương ứng chứng minh context tới Preflight/SQL, history reload và session isolation.
- [x] DEV-05 không bị buộc chọn dimension; baseline có nguồn, điều kiện và giả định được lưu/truyền, explicit `none` được tôn trọng.
- [x] Approval/cleanup/guardrail và regression hiện có không bị phá; source/warehouse/canary không đổi qua các run cuối.
- [x] Test/Ruff, live evidence, report và code reviewer `APPROVE` fingerprint cuối đã hoàn tất.
- [x] Người dùng chấp nhận đóng baseline với lỗi đã biết; narrative scores chưa nhập được ghi trong [handoff](../reports/gate-0-known-issues.md), giữ nguyên `review.json` pending và chưa kết luận quality PASS.

**Kết quả triển khai và đóng:** remediation mục 15 đã được triển khai và code review APPROVE; người dùng chấp nhận baseline để đi tiếp roadmap. Xem evidence/run IDs, từng ca và giới hạn trong report/handoff. Chấm human narrative được hoãn rõ ràng, không biến thành PASS.

**Review kế hoạch ngày 04/12/2026:** subagent `gpt-6.1-sol` / `xhigh` review read-only bản mục 15. Một finding Important về whitelist trạng thái của lượt tham chiếu đã được sửa tại mục 15.6 và thêm kiểm chứng ở mục 15.8; reviewer kiểm lại, trả `PLAN_APPROVE`, không còn findings. Verdict chỉ xác nhận plan sẵn sàng để người dùng review, không thay code review sau triển khai hoặc lệnh proceed của người dùng.
