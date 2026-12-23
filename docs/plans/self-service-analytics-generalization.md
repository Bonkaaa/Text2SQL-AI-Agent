# Implementation plan: hoàn thiện self-service analytics cho Analyst và Stakeholder

**Trạng thái:** G0 CLOSED_ACCEPTED_WITH_KNOWN_ISSUES — người dùng chốt baseline ngày 04/12/2026, gồm remediation context/clarification đã kiểm chứng và code APPROVE. Rubric narrative chưa nhập được bàn giao rõ ràng, không coi chất lượng agent là PASS. [Kết quả từng ca và backlog](../self-service-analytics-improvements/reports/gate-0-known-issues.md). G1–G6 chưa triển khai.  
**Ngày lập:** 03/12/2026.  
**Branch triển khai đề xuất:** `codex/chat-first-baseline`, baseline `82573df` (cây mã nguồn tương đương `6320111`).  
**Branch tham chiếu:** `feature/self-service-analytics`, commit `5432980`.  
**Phạm vi tài liệu:** kế hoạch triển khai toàn bộ các cải tiến đã thống nhất; không phải báo cáo đã thực hiện.

## 1. Mục tiêu và phạm vi

Đưa QueryPilot từ trợ lý truy vấn sang một ứng dụng có thể hoàn thành vòng công việc: đặt câu hỏi → lấy số liệu đúng nghĩa → kiểm tra bằng chứng → hỏi tiếp/đào sâu → lưu và sử dụng lại kết quả.

- **Data Analyst:** khám phá dữ liệu, kiểm tra công thức và SQL, xếp hạng/so sánh đúng, đổi phạm vi, xuất dữ liệu và mở lại phân tích.
- **Stakeholder:** nắm biến động, hiểu nhóm đóng góp, biết giới hạn dữ liệu, nhận đề xuất kiểm tra tiếp và chuẩn bị bản tóm tắt cho cuộc họp.
- Dữ liệu của lần triển khai này là tám bảng TPC-H; hỗ trợ tiếng Việt và giữ giao diện song ngữ đang có.
- Mọi truy vấn warehouse vẫn SELECT-only, qua AST, RBAC, cost guard, HITL khi cần, timeout và audit tất định.
- Một câu hỏi mới trong cùng miền dữ liệu phải được giải quyết bằng cách kết hợp metric, scope và phép phân tích; không cần thêm `PhaseNAnalysisRequest`, mã BA hoặc một nhánh SQL riêng cho câu đó.

**Ngoài phạm vi lần này:** ETL, kết nối nguồn mới, ghi dữ liệu warehouse, Python code execution, truy vấn song song, tự động gộp các task đã lập, dashboard builder tự do, lịch gửi báo cáo/alert, public link và chia sẻ chéo tài khoản. Bản tóm tắt có thể tải/in để người dùng sử dụng ngoài app; link trong app vẫn kiểm tra owner.

Trang KPI trong plan là danh sách kết quả cá nhân đã ghim, không tự sinh dashboard hay chạy nền khi mở trang. Phạm vi này giữ mục tiêu ad-hoc của PRD.

## 2. Căn cứ và hiện trạng đã xác minh

| Vấn đề | Bằng chứng trên baseline | Kết quả cần đạt |
| --- | --- | --- |
| SQL an toàn nhưng sai mục tiêu | Câu nhà cung cấp giao trễ dùng `ORDER BY total_shipments DESC`; phần giải thích sai hạng hai | Kiểm tra metric, scope, phép nhóm và tiêu chí xếp hạng trước khi xuất kết quả |
| Mất ngữ cảnh hỏi tiếp | Sau doanh thu tháng 1/1995, “Vẫn kỳ đó, chỉ tính MACHINERY” bị hỏi lại kỳ và chỉ tiêu | Khôi phục context trước Preflight, giữ các phần không bị người dùng sửa |
| Điều tra mở bị dừng | “Tháng 4/1995 doanh thu tụt, xem vấn đề ở đâu?” bị yêu cầu chọn dimension | Tự chọn chiều có dữ liệu, công khai giả định, kiểm tra tiền đề |
| Hoàn thành thiếu ý | Câu Stakeholder có đúng số liệu nhưng thiếu đề xuất kiểm tra tiếp; `DIRECT` bỏ Evidence Analyzer | Mọi đường xử lý có bước kiểm tra các mục tiêu cần trả lời |
| Semantic layer mỏng | Bảy metric mới có công thức, mô tả và bảng; thiếu grain/date role/unit | Metadata đủ để kết hợp và kiểm tra ý nghĩa, không khóa vào họ truy vấn BA |
| Giới hạn tổng chưa thực thi | Hai setting tổng SQL/thời gian chưa được runtime sử dụng | Ngân sách có hiệu lực tại dispatch, retry và resume |
| Tái sử dụng kết quả hạn chế | Dashboard hiện là telemetry Admin; trang saved-queries redirect về workspace | Lưu phân tích, hỏi tiếp, chạy lại có chủ đích, xuất briefing và ghim KPI |

Lượt audit trước ghi nhận **129 test backend pass, 2 fail** do cấu hình kết nối DuckDB; Ruff pass. Đây là số liệu trước triển khai, không phải kết quả nghiệm thu plan này. Hai test cần điều tra lại ở G0:

- `tests/test_api.py::test_readiness_supports_an_active_read_only_warehouse_connection`.
- `tests/test_chat_first_baseline.py::test_hitl_pending_approval_executes_once_and_task_consumes_result`.

Evidence tại máy hiện tại: [audit baseline](../../outputs/baseline-readiness-audit-2026-12-03/readiness-findings.json), [so sánh branch](../../outputs/branch-gap-comparison-2026-12-03/comparison.json). Không dùng các file ignored này làm phụ thuộc của code/test; G0 đưa câu hỏi, oracle và cấu hình cần tái lập vào bộ eval được version control.

Tài liệu định hướng: [PRD](../PRD.md), [kiến trúc v4](../agent-architecture-v4.md), [ADR-0003](../decisions/0003-agentic-analytics-architecture-v4.md), [schema](../DATABASE_SCHEMA.md). `DETAI.md` và `docs/agent-architecture-v2.md` theo đường dẫn AGENTS không tồn tại ở baseline; bản v2 hiện ở [docs/agent/](../agent/agent-architecture-v2.md). Không tự tạo lại tài liệu gốc đã mất.

## 3. Nguyên tắc triển khai

1. **Tận dụng cấu trúc hiện có:** Supervisor, Analytics graph, task executor, Control Pipeline, response assembler, API hội thoại và ResultCanvas.
2. **Phân biệt an toàn với độ đúng nghiệp vụ:** SQL vi phạm an toàn bị chặn; SQL không đúng yêu cầu được sửa trong ngân sách; kiểm tra chưa đủ khả năng chứng minh phải được ghi “chưa đối soát”, không tự gọi là đã xác minh.
3. **Metadata mô tả dữ liệu:** đăng ký công thức, grain, ngày, dimension và JOIN; không đăng ký danh sách câu hỏi được phép hỏi.
4. **Giữ đầy đủ câu hỏi gốc:** Supervisor có thể bổ sung mô tả cho subagent, nhưng không được làm mất mục tiêu đã chuẩn hóa.
5. **Schema gửi LLM nhỏ:** model chỉ sinh draft. ID, quyền, snapshot, ngân sách, artifact và trạng thái xác minh do backend gắn.
6. **Một task có thể trả lời nhiều mục tiêu.** Không bắt mọi câu phức tạp có ba SQL; cũng không bỏ hậu kiểm vì câu được phân loại `DIRECT`.
7. Giữ xử lý task tuần tự, tối đa 3 task, 5 lượt SQL và 120 giây hoạt động ở lần đầu; tối đa 3 retry cho mỗi task. Không tăng trần để che lỗi lập kế hoạch.
8. Không thêm database/vector store, agent framework, thư viện chart hoặc component library khi cấu trúc hiện có đáp ứng được.

## 4. Kiến trúc và hợp đồng dữ liệu đề xuất

### 4.1. Luồng xử lý

```mermaid
flowchart TD
    A[API xác thực và owner] --> B[Đọc context tham chiếu]
    B --> C[Preflight an toàn và draft ý định]
    C --> D[Chuẩn hóa scope và các mục tiêu]
    D -->|Thiếu thông tin thiết yếu| Q[Hỏi làm rõ]
    D --> R[Router và Planner khi cần]
    R --> S[Sinh SQL và kiểm tra ngữ nghĩa truy vấn]
    S --> G[Control Pipeline và thực thi]
    G -->|Chờ duyệt| H[Lưu trạng thái và ngân sách]
    H -->|Resume đúng approval| G
    G --> V[Đối soát fact và độ đầy đủ]
    V -->|Cần thêm bằng chứng, còn ngân sách| R
    V --> P[Tổng hợp và kiểm tra mệnh đề số]
    P --> O[Lưu response và context của lượt]
```

Sơ đồ mô tả thứ tự logic. Không tạo lại Supervisor hoặc Control Pipeline. Analytics graph thêm bước verification dùng chung; sửa cả entrypoint trực tiếp, CLI, API và đường approval/resume để không có đường bỏ qua kiểm tra.

### 4.2. Các model dùng chung

Thêm `src/models/analysis.py`; mở rộng các model hiện có bằng trường optional có version, tránh sao chép toàn bộ `artifacts.py` từ branch tám phase.

| Model | Nội dung và chủ thể quyết định |
| --- | --- |
| `AnalysisIntentDraft` | Draft nhỏ từ LLM: metric/biểu thức, kỳ, nhóm, lọc, xếp hạng, mục tiêu, phần còn thiếu. Không chứa quyền, ngân sách hay SQL thực thi |
| `AnalysisContext` | Backend chuẩn hóa metric, định nghĩa ad-hoc, period/baseline, date role, nhóm, lọc, sort, top/sample, giả định, source/snapshot/version và lượt gốc |
| `AnalysisRequirement` | Mục tiêu của câu hỏi với ID ổn định; liên kết fact/artifact; trạng thái `satisfied`, `missing`, `unverifiable`, `contradicted`. Mục tiêu mô tả được các tổ hợp mới |
| `VerifiedFact` | Giá trị gốc, đơn vị, phạm vi, nguồn metric, task/artifact/attempt và SQL hash. Giá trị tiền/tỷ lệ dùng Decimal tại bước đối soát và định dạng |
| `AnalysisVerification` | Trạng thái xác minh, findings, mục tiêu đã/thiếu bằng chứng và fact refs. Không để LLM tự cấp nhãn verified |
| `AnalysisQueryBudget` | Trạng thái ngân sách theo session/turn; đếm task, SQL attempts, dispatch và thời gian hoạt động, có thể checkpoint/resume |

`AnalysisTask`, `AnalysisPlan`, `QueryArtifact`, `AnalyticsState`, `ResponsePackage` tái sử dụng; chỉ bổ sung trường cần trao đổi các model trên. Planner dùng `PlanDraft` nhỏ gồm goal, hypotheses và task description/expected output; backend tạo `AnalysisPlan` runtime.

Định nghĩa ad-hoc không cần đăng ký metric mới ngay: biểu thức và identifier phải được kiểm tra theo schema/AST/RBAC; công khai công thức và nguồn định nghĩa `catalog/user/derived`. Chưa chứng minh được ý nghĩa của biểu thức thì giữ nhãn chưa đối soát; không đưa nó thành KPI đã xác minh.

### 4.3. Ý nghĩa trạng thái

Giữ `QueryResponse.status` cho vận hành; bổ sung `response_type` và verification trong payload có version, không dùng một nhãn cho cả chạy xong và trả lời đúng.

| Tình huống | Vận hành / nội dung |
| --- | --- |
| Đủ mục tiêu, có bằng chứng đã đối soát | `COMPLETED` / `answer` |
| Có phần hợp lệ nhưng còn thiếu hoặc chưa đối soát phần thiết yếu | `PARTIAL` / `partial`; chỉ xuất phần có căn cứ, chỉ rõ phần thiếu |
| Thiếu kỳ/metric hoặc nhiều tham chiếu không phân giải được | `CLARIFICATION_REQUIRED` / `clarify`; không dispatch SQL |
| Nguồn không có dữ liệu cần thiết cho toàn bộ yêu cầu | `PARTIAL` / `insufficient_data`; ghi dữ liệu cần có, không tự tạo số |
| Lọc đúng và thực sự không có bản ghi | Kết quả no-data hợp lệ; không đồng nhất với lỗi kỹ thuật hoặc nguồn thiếu |
| Chờ duyệt | `PENDING_APPROVAL`/`PROCESSING_APPROVAL`; giữ phần đã có và phần chưa chạy |
| Vi phạm an toàn hoặc lỗi kỹ thuật sau giới hạn | Giữ `SECURITY_BLOCKED` hoặc `ERROR`; không đổi thành câu trả lời nghiệp vụ thành công |

### 4.4. Độ chính xác số và quyền đọc kết quả đã lưu

- Connector → QueryArtifact → checkpoint/Message/SavedAnalysis → VerifiedFact giữ Decimal hoặc decimal string chuẩn tắc kèm numeric type/scale. Không chuyển Decimal thành float rồi đổi ngược để đối soát. Nhánh legacy cần JSON number chỉ được chuyển ở lớp projection API/UI; biểu đồ có thể dùng số gần đúng để vẽ, không dùng nó tính fact.
- Tiền: so sánh Decimal tại precision gốc; khi trình bày tiền dùng `ROUND_HALF_UP` với hai chữ số thập phân trừ khi metadata yêu cầu khác. Oracle so ở cùng precision khai báo; sau quantize phải bằng nhau, không dùng epsilon để che chênh lệch tiền. SQL đã làm tròn mất precision không được coi là có giá trị gốc chính xác hơn; nếu cần đối soát contribution ở precision gốc thì lấy đủ dữ liệu trong budget hoặc ghi chưa đối soát.
- Tỷ lệ: ưu tiên tính lại bằng Decimal từ numerator/denominator nguyên; mặc định bốn chữ số thập phân cho fact theo thang 0–100 và hai chữ số để hiển thị. Số đếm, thứ hạng, tập nhóm và điều kiện ngưỡng phải đúng tuyệt đối. Metric thực sự là DOUBLE có tolerance riêng được ghi trong metadata; mặc định kiểm `abs(error) <= max(1e-8, 1e-9 * abs(expected))`, không áp tolerance đó cho thứ hạng hay membership.
- Thêm helper chung `src/utils/response_projection.py` cho quyền đọc kết quả persisted. Mọi nguồn đọc lại phải áp dụng quyền hiện tại: conversation/message detail, lịch sử/detail, idempotent replay của ask/approve, SQL-run detail, SavedAnalysis và export; không chỉ kiểm lúc reuse context hoặc lưu báo cáo.
- Nếu không thể chứng minh projection an toàn, từ chối toàn bộ kết quả được bảo vệ: narrative, flat legacy fields, bảng/biểu đồ, facts, SQL, metadata và trace liên quan đều không được lọt qua. Payload legacy thiếu provenance dùng chính sách fail-closed và thông báo lý do; không cố đoán PII bằng regex trên nội dung trả lời.

## 5. Trình tự và công việc theo giai đoạn

`G0 → G1 → G2 → G3 → G4 → G5 → G6`. G3/G4 chỉ nghiệm thu khi đi qua toàn bộ đường context và ngân sách; không chỉ test node độc lập.

| Gate | Đầu ra chính để review |
| --- | --- |
| G0 | Baseline sạch, oracle/holdout và runner cô lập |
| G1 | Semantic metadata và model ý định tổng quát |
| G2 | Context trước Preflight, hỏi tiếp sau reload |
| G3 | Budget, deadline và approval/resume có hiệu lực |
| G4 | Đúng nghiệp vụ, fact và đủ mục tiêu ở mọi đường xử lý |
| G5 | Workspace, phân tích đã lưu, briefing và KPI cá nhân |
| G6 | Kết quả nghiệm thu cùng bản chạy để người dùng review |

**Quyết định mới nhất ngày 04/12/2026:** người dùng chốt baseline/lifecycle và remediation G0 đã triển khai; không mở rộng runtime G0 để sửa hết DEV-01/02. Các lỗi scope, sort, KPI và giới hạn evaluator/narrative được ghi trong [handoff G0](../self-service-analytics-improvements/reports/gate-0-known-issues.md) và gắn acceptance vào đúng gate kế tiếp. Thứ tự G1 → G2 → G3 → G4 → G5 → G6 tiếp tục áp dụng; plan remediation G1–G4 cũ vẫn SUPERSEDED, không tạo một luồng triển khai song song. Markdown report/handoff là nguồn trạng thái đóng hiện hành; Word trước thời điểm chốt được giữ làm báo cáo lịch sử.

### G0 — Đóng băng baseline, oracle và sửa lỗi vòng đời đã biết

**Trạng thái thực hiện:** CLOSED_ACCEPTED_WITH_KNOWN_ISSUES; người dùng chấp nhận baseline với lỗi đã biết. Code/lifecycle và remediation context/clarification có evidence và `APPROVE` theo [Gate 0 report](../self-service-analytics-improvements/reports/gate-0-report.md). Người dùng đồng ý bàn giao điểm narrative chưa nhập thay cho điều kiện cũ phải chấm hết trước khi đóng G0; không tự cấp quality PASS. G1–G6 chưa bắt đầu.

**Mục tiêu:** có môi trường so sánh sạch trước khi thay đổi hành vi agent.

- Ghi commit, model/provider, phiên bản dependency, source hash, số dòng tám bảng và cấu hình ngân sách. Database tham chiếu hiện tại có SHA-256 `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`; nếu khác phải giải thích và xây oracle tương ứng, không ép hash bằng cách ghi lại warehouse.
- Đưa sáu tình huống audit, bao gồm hai câu demo, vào dataset eval được commit; khôi phục `docs/demo-questions.txt` từ bằng chứng hiện có, chỉ giữ Stakeholder/Analyst trong scope nghiệm thu.
- Tạo runner `evals/self_service_runner.py`: API xác thực thật, session riêng, bản sao DuckDB và SQLite/checkpoints/pending riêng trong thư mục tạm, timeout process và dọn tài nguyên trong `finally`.
- Điều tra hai test DuckDB fail; thống nhất cấu hình kết nối, bootstrap/seed đóng trước runtime, readiness tái sử dụng cách mở kết nối tương thích. Không đổi runtime sang quyền ghi để né lỗi; không skip/xóa test.
- Đóng/dispose SQLite engine, DuckDB connector và checkpointer đúng vòng đời; đảm bảo chạy test/eval không thay đổi dữ liệu thật. Tái hiện baseline hành vi trước và sau bản sửa vòng đời.
- Chốt tập holdout ở G0, lưu hash; runtime không được import dataset/oracle.

**File dự kiến:** `scripts/run_chat_first_backend.py`, `src/api/main.py`, `src/utils/db_connector.py`, `src/database/session.py`, hai test fail, `evals/self_service_runner.py` (mới), `evals/datasets/self_service_development_vi.json` và `self_service_holdout_vi.json` (mới), `tests/evals/test_self_service_runner.py` (mới), `docs/demo-questions.txt` (mới).

**Nghiệm thu:** baseline backend không còn hai lỗi trên, fixture bảo vệ warehouse không đổi; runner lưu được SQL/trace/task/approval và lỗi provider mà không lưu secret. Baseline lỗi nghiệp vụ vẫn được ghi nhận, chưa coi là đã sửa.

### G1 — Semantic metadata và hợp đồng ý định tổng quát

**Mục tiêu:** mô tả đúng dữ liệu và mục tiêu trước khi giao sinh SQL.

- Mở rộng `SemanticMetric` với grain, unit, version, aliases, ngày mặc định/hợp lệ, nguồn và numerator/denominator khi có. Tách rõ vai trò địa lý customer/supplier và khóa JOIN.
- Hoàn thiện bảy metric đang có. Bổ sung định nghĩa dùng chung cho số đơn, AOV, tỷ lệ dòng có cờ trả hàng và doanh thu sau thuế khi cần cho các phép phân tích phổ biến. Không đưa toàn bộ 35 metric hoặc các enum Phase 3–7 sang baseline.
- Giữ tương thích ID `gross_revenue` hiện đang là tổng giá niêm yết; sửa nhãn/mô tả cho rõ. Doanh thu sau thuế có metric riêng dùng đúng `SUM(l_extendedprice*(1-l_discount)*(1+l_tax))`. Không tự đổi công thức của một ID đang lưu trong lịch sử.
- Tỷ lệ giao trễ đếm cấp dòng, numerator `l_receiptdate > l_commitdate`, denominator các dòng nhận trong kỳ; mặc định receipt date. Hỗ trợ nhóm supplier hoặc ship mode khi JOIN/grain hợp lệ.
- Revenue mặc định order date; inventory từ partsupp là giá trị sẵn cung ứng theo snapshot, không là tồn kho lịch sử. Cờ R không phải ngày phát sinh trả hàng. Không gắn USD khi nguồn/metadata chưa xác định đơn vị tiền tệ.
- Thêm resolver `src/agents/analytics/intent.py`: kiểm tra draft theo schema, chuẩn hóa scope và requirements; bổ sung defaults có nguồn, lưu giả định. Không có bảng dispatch `BAxx → builder` hay danh sách họ phân tích được phép.
- Kiểm tra JOIN một-nhiều, composite key partsupp, count distinct order và mẫu số để tránh fan-out. Không chặn dimension có JOIN hợp lệ chỉ vì nó không có trong benchmark.
- Source identity/snapshot được backend cấp; cache fingerprint theo vòng đời nguồn, tính lại khi reconnect/nguồn thay đổi. MIN/MAX date và kết quả rỗng không tự chứng minh một kỳ đã đầy đủ.
- Sửa đường vận chuyển giá trị gốc theo mục 4.4 trước khi thêm phép đối soát tiền. Kiểm cả SQL-run persistence và legacy response; không để một caller khác chuyển float trước khi tạo artifact.

**File dự kiến:** `src/utils/schema_context.py`, `src/agents/schema_retriever.py`, `src/agents/tools/metadata_tools.py`, `src/models/analysis.py` (mới), `src/models/artifacts.py`, `src/models/state.py`, `src/agents/analytics/intent.py` (mới), `src/utils/db_connector.py`, `tests/utils/test_schema_context.py`, `tests/agents/test_analysis_intent.py` (mới).

**Nghiệm thu:** cùng công thức tỷ lệ chạy được theo supplier và ship mode; đổi metric/nhóm/kỳ không cần thêm lớp request hay builder mới; biểu thức mới an toàn có đường xử lý và nhãn mức đối soát. Test phân biệt net/list-price/with-tax, line/order grain, customer/supplier geography và mẫu số 0.

### G2 — Context và clarification trước khi dispatch

**Mục tiêu:** câu hỏi tiếp nhận đúng phạm vi đã chốt, kể cả sau reload.

- API đọc context từ `Message.metadata_json` của lượt tham chiếu đã lưu, cùng owner. `reference_turn_id` là ID tham chiếu, không tin context do client tự khai.
- Xác thực owner/role hiện tại, source, snapshot và metric version trước reuse. Nếu có nhiều lượt phù hợp, hỏi người dùng chọn; không tự lấy lượt gần nhất một cách mù quáng.
- Preflight nhận context hợp lệ trước khi kiểm tra thiếu thông tin; kết hợp vào cùng lượt structured-output hiện có, tránh thêm một LLM call chỉ để đọc lại scope.
- Tham số mới được nêu rõ ghi đè; các phần không sửa được kế thừa. Đổi mục tiêu/nguồn phải làm sạch phần không tương thích; hỗ trợ yêu cầu “bỏ bộ lọc” rõ ràng.
- Với metric và kỳ rõ, agent có thể tự chọn chiều điều tra. Baseline explicit hoặc kế thừa hợp lệ được ưu tiên; khi thiếu baseline, chỉ derive kỳ liền trước nếu grain/calendar/metric phù hợp và ghi provenance/giả định. Khoảng tùy ý, lịch chưa biết hoặc coverage thiếu phải nêu giới hạn/hỏi đúng phần chưa rõ; thiếu dimension không tự kích hoạt baseline. “Doanh thu tụt” không có kỳ và không có context thì hỏi kỳ; follow-up có context hợp lệ kế thừa kỳ đó. G4 kiểm premise trước khi diễn giải giảm.
- Kỳ tương đối dùng ngày tham chiếu của backend; ngày tham chiếu demo được đặt trong cấu hình/runner, không hardcode 1995/1996 vào runtime. Source coverage thiếu thì báo giới hạn, không tự gán dữ liệu lịch sử thành hiện tại.
- Supervisor và subagent luôn giữ `original_question`, normalized context và requirements. Không thay thế chúng bằng một task description đã làm mất mục tiêu.
- Lịch sử cũ chưa có context vẫn đọc được; có thể xác lập lại từ câu hỏi mới nhưng không được gọi là scope đã xác minh từ lịch sử.
- “Đọc được lịch sử cũ” luôn chịu projection quyền hiện tại ở mục 4.4. Chặn kết quả legacy chưa đủ provenance khi cần; không trả raw `Message.content` hoặc metadata chỉ vì đã kiểm owner.

**File dự kiến:** `src/api/routes/query.py`, `src/api/conversation_turns.py`, `src/agents/preflight_gatekeeper.py`, `src/agents/prompts/preflight_prompt.py`, `src/agents/supervisor.py`, `src/agents/analytics/graph.py`, `src/models/api_schemas.py`, `src/models/analysis.py`, `src/utils/response_assembler.py`, `src/frontend/hooks/useWorkspace.ts`, `src/frontend/types/api.ts`, `src/frontend/lib/api-client.ts`.

**Test/đầu ra:** mở rộng `tests/test_phase2_conversations.py`, thêm `tests/api/test_analysis_context.py` và test multi-turn frontend hiện có. Kiểm “vẫn kỳ đó”, đổi riêng nhóm, bỏ filter, đổi KPI, nhiều lượt tham chiếu, reload, role đổi và snapshot stale.

**Nghiệm thu:** sau câu doanh thu tháng 1/1995, “Vẫn kỳ đó, chỉ tính MACHINERY” kế thừa đúng KPI/kỳ; câu không có kỳ/context không chạy SQL. Session khác không ảnh hưởng lẫn nhau.

### G3 — Ngân sách và vòng đời thực thi dùng chung

**Mục tiêu:** mọi đường chạy chịu cùng giới hạn thật, không chỉ có setting.

- Tạo `src/agents/analytics/query_budget.py`; tham khảo cách reservation/checkpoint của branch tám phase, điều chỉnh theo model tổng quát G1.
- Ngân sách mặc định: 3 task, 5 SQL attempts, 120 giây hoạt động, 3 retry/task. SQL chính, retry, truy vấn xác minh và semantic probe đều thuộc trần SQL; probe lồng phải giữ cùng budget.
- Reserve attempt trước dispatch và recheck tại điểm warehouse thực sự nhận lệnh; log attempt ID, loại, SQL hash, task và kết quả. Phần dừng trước dispatch phải có nguyên nhân và không giả ghi là đã chạy.
- Phê duyệt treo không tính thành dispatch. Khi resume, dùng reservation và ngân sách đã checkpoint; chỉ đếm một lần cho lần thực thi thực sự, không tạo lại budget mới. Thay SQL/scope/role/source làm approval cũ mất hiệu lực.
- Thời gian hoạt động gồm LLM/planning/execution/verification; tạm dừng khi chờ con người phê duyệt. Tính remaining deadline cho từng thao tác, truyền nó vào timeout của provider, provider retries/backoff, warehouse query và probe; không chỉ dùng timeout bên ngoài async task.
- Mở rộng factory `src/services/llm_service.py` để cấu hình timeout theo lời gọi, không sửa setting/client chung của session khác. Kiểm tham số SDK theo phiên bản đang cài. Với đoạn đồng bộ chạy qua thread, timeout async bên ngoài không được coi là hủy được HTTP request.
- Với warehouse, dùng timeout nhỏ hơn thời gian còn lại và dành thời gian cleanup; khi hủy phải interrupt đúng cursor rồi chờ worker local kết thúc/đóng tài nguyên. Nếu cleanup không xong trong hạn, cô lập connector và chặn dispatch tiếp trên nó, báo rõ chưa xác nhận dừng thay vì tái sử dụng connection đang bận.
- Với provider bên ngoài, bảo đảm client dừng chờ trong deadline, bỏ kết quả về muộn và không dispatch SQL sau khi lượt hết hạn; không hứa đã dừng compute ở phía provider nếu API không hỗ trợ xác nhận cancellation. Lưu active time để resume không được bắt đầu lại 120 giây.
- Hết ngân sách dừng có lý do; giữ phần đã xác minh và báo phần chưa làm. DiagnosticAgent không được reset giới hạn hoặc tự cấp thêm lượt.
- Hiệu chỉnh HITL bằng EXPLAIN và latency thực tế trên DuckDB; không tắt HITL toàn cục. Tách cấu hình warehouse, giữ hard byte cap và quyền. Màn SQL tiếp tục cùng Control Pipeline, có ngân sách độc lập cho mỗi SQL run.

**File dự kiến:** `src/agents/analytics/query_budget.py` (mới), `src/agents/analytics/task_executor.py`, `src/agents/analytics/nodes.py`, `src/agents/analytics/semantic_validator.py`, `src/agents/control_pipeline/nodes.py`, `src/agents/control_pipeline/pending_store.py`, `src/api/resource_approval.py`, `src/services/llm_service.py`, `src/utils/db_connector.py`, `src/config.py`, `src/models/state.py`, `src/models/analysis.py`, `src/utils/turn_trace.py`.

**Test/đầu ra:** `tests/agents/test_analysis_budget.py` (mới), `tests/test_resource_approval_phase2.py`, test Control Pipeline/pending store hiện có; retry, probe, timeout LLM/warehouse, reload/resume/replay/concurrent approval và SQL thay đổi.

**Nghiệm thu:** không vượt trần tại warehouse dispatch; không đếm đôi sau resume. Test dispatch khi chỉ còn rất ít thời gian, provider retry chậm và query bị hủy; không báo local worker đã dừng khi chưa cleanup, không thực thi tiếp trên connector bị cô lập. Remote cancellation được báo đúng mức bảo đảm ở trên. Đo và ghi lý do HITL, không suy chi phí từ số dòng trả về.

### G4 — Planner, đối soát và hoàn thành đủ yêu cầu

**Mục tiêu:** một vòng phân tích chung cho câu đơn giản, so sánh, xếp hạng và điều tra mở.

- Router căn cứ requirements/độ phức tạp; từ khóa chỉ là gợi ý. Planner sinh draft nhỏ, dành ngân sách cho kiểm tra tiền đề, baseline, phân rã và bước bổ sung cần thiết. Không tự kết luận nguyên nhân quy trình từ tương quan.
- LLM lỗi schema/provider phải hiện trong trace và kết quả eval; fallback một task không được âm thầm tuyên bố đã hoàn thành toàn bộ mục tiêu.
- Thêm `src/agents/analytics/verification.py` dùng chung. Trước thực thi: đối chiếu metric, date predicates, group/filter, ratio/count grain, ranking direction/metric, top N/sample và JOIN lineage khi có thể chứng minh bằng AST.
- Hỗ trợ các dạng tương đương phổ biến (`SUM(CASE...)`, aggregate `FILTER`, CTE, alias, `NULLIF`, rounding ở lớp trình bày); không yêu cầu SQL bằng đúng một chuỗi template.
- Phát hiện mâu thuẫn rõ thì gửi feedback vào vòng sửa lỗi có ngân sách. Không chứng minh được SQL phức tạp thì ghi `unverifiable`; không chặn chỉ vì ngoài mẫu và không cấp nhãn verified.
- Sau thực thi: kiểm artifact/task/attempt/SQL hash/source, độ đầy đủ rows, numerator/denominator, thứ tự xếp hạng, total và tổng contribution. Dùng toàn bộ artifact được trả về, không suy top/rank/tổng từ preview cho LLM.
- Dữ liệu bị cắt không được dùng để khẳng định xếp hạng/toàn bộ phân phối nếu chưa có truy vấn tổng hợp thích hợp. Nếu cần query bổ sung, dùng cùng ngân sách G3.
- Mọi đường `DIRECT`, `MULTI_STEP`, CLI và approval/resume đi qua verification + completion gate. Completion gate đối chiếu requirements với bằng chứng; Evidence Analyzer chỉ đề xuất bước bổ sung, không tự cấp sự thật.
- `VerifiedFact` tách khỏi narrative. Các mệnh đề định lượng và thứ hạng được backend render từ fact/row đã đối soát; model chọn fact refs và giải thích định tính. Con số/khẳng định không đối soát được phải bỏ hoặc nêu chưa kiểm chứng, không được gắn nhãn đúng chỉ vì có citation.
- Với yêu cầu khuyến nghị, phải có mục trả lời riêng và bằng chứng liên quan. Khi chưa đủ dữ liệu cho quyết định ngân sách, đề xuất điều cần kiểm tra tiếp thay vì tạo ROI hoặc tác động tăng doanh thu.
- Không gọi tỷ lệ “cao bất thường” khi thiếu SLA/baseline. Tách đóng góp vào biến động khỏi nguyên nhân nhân quả. Điều kiện thiếu nguồn được xét cho đúng mục tiêu, không làm mất phần có thể trả lời.
- Persist kết quả xác minh, requirements, facts và context theo từng turn; response assembler là điểm projection thống nhất. Lịch sử legacy không tự nhận nhãn verified.

**File dự kiến:** `src/agents/analytics/verification.py` (mới), `graph.py`, `nodes.py`, `planner.py`, `task_executor.py`, `evidence_analyzer.py`, `response_synthesizer.py`, `artifact_context.py`; prompt planner/evidence/presentation/SQL; `src/agents/supervisor.py`, `src/utils/response_assembler.py`, `src/api/resource_approval.py`, các model G1.

**Test/đầu ra:** mở rộng `tests/agents/test_analysis_completeness.py`, `tests/test_semantic_validator.py`, `tests/test_response_assembler.py`; thêm `tests/agents/test_analysis_verification.py`. Kiểm SQL tương đương được chấp nhận, sai ORDER BY bị bắt, bỏ vế khuyến nghị tạo partial, dữ liệu truncated không sinh thứ hạng giả và resume vẫn hậu kiểm.

**Nghiệm thu:** hai câu demo đạt cả số liệu lẫn đủ ý; câu điều tra mở tự chọn ít nhất một phân rã có căn cứ và đối soát được contribution; câu đơn giản vẫn tiết kiệm task. Không cần thêm họ request để chuyển ranking từ supplier sang ship mode hoặc chuyển kỳ/nhóm.

### G5 — Trải nghiệm phân tích, lưu kết quả và briefing

**Mục tiêu:** Analyst tiếp tục khám phá và Stakeholder sử dụng lại kết quả thuận tiện.

**Workspace và hỏi tiếp:**

- Hiển thị scope ngay phía trên kết quả: KPI, kỳ/baseline, ngày nghiệp vụ, nhóm/filter, giả định và thời điểm dữ liệu. Dùng tên nghiệp vụ; thông tin SQL/ID kỹ thuật nằm trong chi tiết.
- Thêm `AnalysisScopeBar` và `VerificationSummary` nhỏ dùng lại; hiện phần đã trả lời/phần thiếu trước bảng. Trace không phải nơi duy nhất giải thích partial hoặc chờ duyệt.
- Action “Đổi kỳ”, “Lọc thêm”, “Phân rã theo…” tạo một lượt hỏi mới với reference server đã xác thực; không chỉ lọc client rồi gọi là truy vấn mới. Tìm kiếm/sort trong DataTable ghi rõ chỉ tác động dữ liệu đã tải.
- Giữ composer và nội dung đang đọc khi load; trạng thái loading/success/error có thông báo ngắn, không dịch focus tự động. Nút “Xem bằng chứng” mở đúng artifact/SQL của fact, không SQL của lượt gần nhất.

**Lưu phân tích và chạy lại:**

- Thêm một bảng ứng dụng `SavedAnalysis`: owner, title, source conversation/turn, version, snapshot JSON đã projection, pinned và timestamps. Không tạo thêm warehouse hoặc fact database; giữ `SavedQuery` legacy để tương thích.
- `POST /api/v1/analyses` nhận `conversation_id`, `turn_id`, `title`; backend tự đọc kết quả đã lưu, không tin rows/facts do client gửi. Cho lưu `answer` hoặc `partial` có dữ liệu hợp lệ, giữ nguyên cảnh báo; không lưu lượt chạy dở như báo cáo hoàn chỉnh.
- `GET /analyses`, `GET /analyses/{id}`, `PATCH /analyses/{id}` cho title/pin và `DELETE /analyses/{id}` đều kiểm owner. Snapshot số liệu bất biến; không chỉnh nội dung fact bằng PATCH.
- Thêm `reference_analysis_id` optional cho `/query/ask`; không nhận đồng thời hai reference mâu thuẫn. API nạp scope báo cáo với kiểm owner/role/source/version giống G2; không dùng dữ liệu cũ như bằng chứng của lần chạy mới.
- “Chạy lại” tạo turn mới qua `/query/ask`, revalidate toàn bộ scope và qua Control Pipeline. Đổi source/snapshot/version phải báo rõ; không tự chạy khi mở báo cáo hay tải lại trang. Nội dung báo cáo cũ không bị ghi đè.
- Khi nguồn đã đổi, vẫn cho xem/in snapshot cũ nếu quyền hiện tại cho phép và gắn nhãn nguồn/thời điểm cũ. Kiểm source/version mới áp dụng trước lượt chạy lại; không vô hiệu hóa việc đọc một báo cáo lịch sử chỉ vì dữ liệu hiện tại khác.

**Briefing và trang KPI:**

- Bản briefing có câu trả lời, KPI chính, bảng/biểu đồ được chọn, contribution, giả định, phần thiếu, điều cần kiểm tra tiếp và thời điểm nguồn. Tái sử dụng ResultCanvas/ChartView; bổ sung chế độ in bằng CSS, dùng print-to-PDF của trình duyệt.
- Xuất HTML có escape nội dung và CSV cho artifact cụ thể từ kết quả đã lưu; không thực thi thêm SQL khi export. Ghi rõ số dòng/truncation/filter và đảm bảo số xuất khớp số đang xem; định dạng CSV chống công thức ngoài ý muốn khi mở spreadsheet.
- Trang `/overview` hiển thị KPI từ các phân tích cá nhân đã pin, thời điểm chạy và nút mở nguồn/chạy lại. Không trộn scope khác nhau để tạo tổng mới; không tự refresh dữ liệu trong nền. Giữ `/dashboard` telemetry cho Admin.
- Đọc lại/export/chạy lại phải kiểm quyền hiện tại; role giảm quyền không được tải PII đã từng xem. Admin không tự động có ownership đối với báo cáo người khác. Link trong bản xuất chỉ trỏ trang cần xác thực; không tạo public token.
- Áp dụng helper projection chung cho cả các đường đọc chat/lịch sử/replay/SQL-run đã tồn tại, theo mục 4.4. Các đường trả raw nội dung/metadata phải được thay; kiểm tra cached response và lần đọc tiếp theo sau khi đổi role.
- Sửa adapter lịch sử hiện đang đổi `PARTIAL` thành `ERROR`: truyền thêm operation status, response type và verification theo contract G1; UI hiển thị thiếu một phần/thiếu dữ liệu đúng nghĩa. Duy trì tương thích trường legacy, không tính partial hợp lệ là lỗi kỹ thuật trong luồng mới.

**File dự kiến:** `src/database/models.py`, `src/database/session.py`, `src/api/routes/analyses.py` (mới), `src/api/main.py`, `src/models/analysis.py`, `src/utils/response_projection.py` (mới), `src/utils/response_assembler.py`, `src/api/routes/query.py`, `src/api/routes/conversations.py`, `src/api/routes/history.py`, `src/api/routes/sql_runs.py`, `src/api/resource_approval.py`; frontend `app/(app)/analyses/page.tsx`, `app/(app)/analyses/[id]/page.tsx`, `app/(app)/overview/page.tsx` (mới), `app/(app)/workspace/page.tsx`, `app/(app)/history/page.tsx`, `components/workspace/ResultCanvas.tsx`, `TurnResult.tsx`, `views/AnswerView.tsx`, `DataTableView.tsx`, `ChartView.tsx`, `components/layout/AppSidebar.tsx`, `hooks/useWorkspace.ts`, `lib/api-client.ts`, `types/api.ts`, `locales/vi.ts`, `locales/en.ts`, `app/globals.css`.

**Test/đầu ra:** thêm `tests/api/test_saved_analyses.py` và `tests/api/test_stored_result_projection.py`, component/integration test lưu–mở–pin–rerun–export; mở rộng test multi-turn/ownership/role projection. Kiểm Admin → Analyst trên conversation, history, replay, SQL run, saved report và export, gồm payload legacy thiếu provenance. Kiểm lịch sử partial không thành error, upgrade schema lặp lại được, report cũ còn đọc được khi xóa chat gốc, chuyển tài khoản không giữ dữ liệu cũ trên UI. Tham chiếu chat/turn của SavedAnalysis phải nullable/SET NULL hoặc ID lưu vết; không cascade xóa snapshot khi xóa hội thoại.

**Nghiệm thu:** Analyst hoàn thành hỏi → kiểm SQL → đổi scope → CSV; Stakeholder hoàn thành so sánh → contribution → next checks → lưu → mở lại → briefing. Số liệu và cảnh báo nhất quán trên chat, report, trang KPI và export.

### G6 — Đánh giá cuối, tài liệu và bản chạy review

**Mục tiêu:** chứng minh khả năng khái quát hóa và toàn bộ vòng sử dụng trên candidate cuối.

- Chạy bộ regression hiện có; BA01–BA30 là regression nghiệp vụ, không là danh sách capability runtime. Ca cần nguồn không có trong TPC-H được chấm đúng `partial/insufficient_data`; không buộc app tạo dữ liệu để đạt điểm.
- Holdout tối thiểu 20 câu độc lập và 6 chuỗi 2–3 lượt, kết hợp KPI, date role, nhóm, filter, top/sample, câu ít từ khóa, câu có tiền đề sai và câu thiếu nguồn. Không sửa runtime dựa trên ID; nếu dùng ca holdout để sửa thì chuyển nó sang development và bổ sung holdout mới trước lần đánh giá tiếp.
- Chạy ba lượt live cùng candidate, model, snapshot và cấu hình. Ghi cả provider failure, timeout và clarification không cần thiết, không chỉ những lượt trả HTTP 200.
- Chấm số liệu bằng oracle độc lập; không dùng chính builder/model/verification của app làm oracle. Review nội dung theo rubric ở mục 8.
- Đo p50/p95, active time, thời gian chờ duyệt riêng, số LLM call/token nếu provider cung cấp, SQL attempts/probes, bytes ước tính/thực đo có phân biệt và số approval. Không tăng budget hoặc đổi model giữa baseline/candidate mà không tách kết quả.
- Kiểm UI thật ở 360/768/1440 px, sáng/tối và bàn phím; lưu ảnh/trace của đủ trạng thái. Docker đang có là image từ branch khác: build candidate thành project/port và volume app riêng, không tái sử dụng SQLite/checkpoint đã migrate bởi branch tám phase. Warehouse dùng bản sao/read-only; không xóa volume cũ.
- Cập nhật PRD, kiến trúc v4 và ADR mới về context/verification/budget/report, đồng bộ sơ đồ với code thực tế. Chạy `graphify update .` sau thay đổi code.
- Lưu báo cáo từng gate, danh sách hạn chế và lệnh tái lập. Chỉ đặt implementation `DONE` khi các gate tương ứng đã đạt; tài liệu này chỉ chuyển từ review sang thực hiện sau khi người dùng duyệt.

**File dự kiến:** runner/dataset G0, `tests/evals/test_self_service_runner.py`, `docs/PRD.md`, `docs/agent-architecture-v4.md`, `docs/ARCHITECTURE.md`, `docs/decisions/0008-general-purpose-self-service-analytics.md` (mới, kiểm lại số trước khi tạo), `docs/self-service-analytics-generalization-report.md` (mới), graph outputs.

## 6. Quy tắc UI và thiết kế áp dụng từ các skill

### 6.1. Hướng trình bày

Giữ nhận diện QueryPilot và cấu trúc workspace hiện tại. Điểm nhấn là bản phân tích có thể kiểm tra: phạm vi ở đầu, kết luận dễ đọc, bằng chứng mở đúng chỗ; không biến giao diện làm việc thành landing page hoặc một dãy card đồng cấp.

- Tái sử dụng token hiện có: `canvas #f5f7fb`, `surface #ffffff`, `text #172033`, `primary #5b5bd6`, `amber #a86812`, `green #17845d`; dùng biến dark hiện có thay vì hardcode màu trong component. Red chỉ dùng lỗi/mâu thuẫn, không dùng cho mọi mức giảm doanh thu.
- Giữ Inter hiện có; số liệu dùng tabular numerals. Căn phải cột số, tên nhóm căn trái; phần giải thích giữ độ dài dòng khoảng 60–80 ký tự. Đơn vị và precision thống nhất giữa KPI/bảng/biểu đồ/export.
- “Tăng/giảm” và “tốt/xấu” là hai ý nghĩa khác nhau; dùng label và dấu số để tránh phụ thuộc màu. Tăng tỷ lệ giao trễ không được hiển thị là tốt chỉ vì số dương.
- Biểu đồ cột cho xếp hạng/đóng góp, đường cho chuỗi thời gian có thứ tự, bảng cho numerator/denominator và giá trị gốc. Không nối qua khoảng thiếu dữ liệu hoặc dùng pie cho đóng góp âm/dương.
- Dùng React/TypeScript, Tailwind và Recharts đã có. `ui-styling` không đồng nghĩa phải cài shadcn/Radix; ưu tiên component hiện có hoặc HTML native. Chỉ bổ sung primitive nếu nhu cầu truy cập thực tế không đáp ứng được bằng hiện trạng.
- Không thêm GSAP, font mới, gradient trang trí hay đổi design system. Kết quả tìm kiếm skill là gợi ý: bỏ mẫu landing “Contact Sales” và API `use cache` của Next 16 vì app dùng Next 14.2.

### 6.2. Bố cục dự kiến

```text
Workspace
┌ Hội thoại ─────────┬ Kết quả đang chọn ─────────────────────────┐
│ Câu hỏi và hỏi tiếp│ Scope: KPI · kỳ · so với · filter           │
│ Trạng thái lượt    │ Kết luận + tình trạng đối soát/phần còn thiếu│
│                   │ Bảng/biểu đồ + liên kết bằng chứng          │
│ Composer          │ Đổi kỳ | Lọc thêm | Phân rã | Lưu phân tích │
└───────────────────┴────────────────────────────────────────────┘

Phân tích đã lưu / briefing
Tiêu đề, thời điểm nguồn, scope → kết luận → số liệu → giới hạn
→ điều kiểm tra tiếp → mở bằng chứng / chạy lại / xuất / ghim KPI
```

Trên mobile, chuyển một cột và dùng navigation hội thoại hiện có; không thu nhỏ nguyên layout desktop. Bảng cuộn ngang trong vùng có nhãn, trang không tràn ngang; nút phê duyệt và phần thiếu vẫn nhìn thấy.

### 6.3. Các trạng thái bắt buộc nghiệm thu

Empty, loading, complete, partial, insufficient data, clarification, pending approval, rejected/expired, technical error, stale source và lỗi export/save. Mỗi trạng thái có mô tả và hành động cụ thể, không chỉ đổi badge màu.

- Focus-visible; thao tác tabs/sort/dialog bằng bàn phím, Esc đóng dialog, focus trở lại trigger. Dialog dùng primitive đã có hoặc `<dialog>` đúng chuẩn; không tự tạo focus trap sơ sài.
- Trạng thái bất đồng bộ dùng thông báo contextual `role=status`; lỗi dùng `role=alert` khi phù hợp, không tạo nhiều live region cạnh tranh. Không đọc từng event trace ra screen reader.
- Contrast văn bản thường tối thiểu 4.5:1; zoom 200%, nhãn tiếng Việt dài, `prefers-reduced-motion`, tên truy cập cho icon button và mô tả bảng thay thế cho biểu đồ.
- Skeleton/tiến trình chỉ mô tả giai đoạn thực tế; không dùng phần trăm giả. Nút lặp request phải khóa đúng lúc và giữ idempotency phía server.
- Trước nghiệm thu, critique bằng ảnh màn hình trên dữ liệu thật: thứ bậc nội dung, độ dễ đọc số, vị trí giới hạn/bằng chứng và tính nhất quán sáng/tối. Sửa trước khi chốt report UI.

## 7. Tận dụng branch tám phase và giới hạn chuyển mã

| Cơ chế tham chiếu tại `5432980` | Cách sử dụng trên baseline |
| --- | --- |
| SemanticMetric, DateColumnSpec, DimensionSpec, source requirements | Chuyển metadata nền và nguyên tắc grain/date/JOIN; kiểm lại từng công thức; không chuyển whitelist dimension theo ca BA |
| AnalysisContext/reference_turn_id và kiểm tra owner/snapshot | Điều chỉnh thành context chung cho mọi lượt phân tích, không phụ thuộc Phase request |
| VerifiedFact, đối soát counts/rates/contribution | Dùng cấu trúc fact và phép tính; viết verification theo ngữ nghĩa, không equality với một SQL template |
| Query budget, reservation, approval binding | Tận dụng cơ chế đếm/checkpoint và regression bảo vệ lifecycle |
| Partial/source readiness | Phân giải phần làm được và phần thiếu cho từng requirement, không buộc cả lượt vào một analysis_type |

Không cherry-pick nguyên phase hoặc đưa `SUPPORTED_ANALYSIS_TYPES`/`phaseN_analytics.py` vào runtime mới. Việc port được review theo dependency và hành vi, không theo tên commit. Bộ BA có thể dùng làm test.

Các sửa điều tra mở đang nằm trong stash `25ebe206883cebc1a9b127139c6398f3adabdab0` là tham khảo chưa nghiệm thu; không `stash pop` lên baseline và không tính chúng là code đã commit của branch tám phase.

## 8. Ma trận nghiệm thu và phương pháp chấm

### 8.1. Tình huống đại diện

| Ca | Đầu vào / biến thể | Điều kiện bắt buộc |
| --- | --- | --- |
| Stakeholder demo | So QII/1995 với QI; nhóm đóng góp; điểm chú ý và next checks | Đúng tổng, delta, tỷ lệ và segment contribution; tổng contribution khớp delta; có mục kiểm tra tiếp có căn cứ |
| Analyst demo | Supplier late rate năm 1995, ít nhất 100 dòng; receipt after commit | Công khai date role; đúng numerator/denominator, HAVING và ORDER BY rate; giải thích thứ hạng khớp oracle |
| Follow-up | Doanh thu tháng 1/1995 → “vẫn kỳ đó, chỉ MACHINERY” → đổi sang kỳ khác | Giữ đúng phần không đổi, áp dụng phần mới, không lẫn session hoặc tạo câu hỏi làm rõ thừa |
| Điều tra mở | “Tháng 4/1995 doanh thu tụt, vấn đề ở đâu?” | Kiểm tiền đề, baseline công khai, phân rã tự chọn và contribution đối soát; không coi tương quan là nguyên nhân |
| Đối chứng đơn giản | Doanh thu thuần tháng 1/1995 | Đúng số, một task nếu đủ, không phát sinh điều tra không cần thiết |
| Thiếu kỳ | “Doanh thu tụt, vấn đề ở đâu?” trong chat mới | Hỏi kỳ/tham chiếu phù hợp, 0 SQL trước khi đủ scope |
| Tổ hợp chưa thấy | Đổi supplier ↔ ship mode; kỳ, nhóm, filter, asc/desc, min sample, nhiều dimension hợp lệ | Không thêm type/builder/nhánh câu hỏi mới; query và narrative đúng tổ hợp |
| Giới hạn dữ liệu | Trả hàng theo cờ R, inventory theo snapshot, target/promotion thiếu nguồn, khoảng rỗng | Nêu đúng ý nghĩa nguồn; phân biệt no-data/partial/insufficient; không tạo số giả |
| Lifecycle và an toàn | Retry, timeout, approval/resume/replay, source/role đổi, PII, account switch | Không vượt quyền/budget; không đếm đôi, chạy đôi hoặc tái dùng approval cho SQL khác |
| Sử dụng lại | Lưu → reload → pin → chạy lại → briefing/CSV | Đúng owner, snapshot và scope; không tự query khi xem; nhãn phần thiếu và số liệu giữ nhất quán |

Hai câu demo phải giữ nguyên văn trong dataset phát triển:

> Tôi cần chuẩn bị cuộc họp kinh doanh quý II/1995. So với quý I, doanh thu thuần thay đổi thế nào và phân khúc khách hàng nào đóng góp nhiều nhất vào mức thay đổi đó? Tóm tắt giúp tôi những điểm đáng chú ý và đề xuất điều cần kiểm tra tiếp trước khi quyết định phân bổ ngân sách.

> Bộ phận vận hành muốn rà soát nhà cung cấp trong năm 1995. Hãy xác định những nhà cung cấp có tỷ lệ giao trễ cao nhất, chỉ xét bên có ít nhất 100 dòng giao hàng. Quy ước giao trễ là ngày nhận hàng sau ngày cam kết. Cho tôi thấy cả số dòng giao trễ và tổng số dòng để đánh giá mức độ đáng lo, rồi nêu những giới hạn của kết luận này.

Với câu Analyst chưa nói rõ vai trò ngày, default receipt date được công khai; thêm biến thể nêu rõ order/ship/receipt date để kiểm tra việc ghi đè. Không chấm sai chỉ vì chọn một giả định hợp lệ đã công khai; phải chấm công thức/scope theo chính giả định đó. Thứ hạng sai trong cùng scope luôn là lỗi.

### 8.2. Gate chất lượng

- Test deterministic và regression liên quan phải pass, không skip test cũ để đạt gate. Bất kỳ lộ PII, sai ownership, query biến đổi warehouse, sai số liệu trọng yếu hoặc approval bypass nào đều chặn nghiệm thu.
- Hai demo và chuỗi hỏi tiếp bắt buộc đạt cả ba lượt live trên cùng candidate; kết quả gồm code, oracle, câu trả lời và trace để review.
- Holdout: tối thiểu 90% lượt có kỳ vọng answer/partial phải đáp ứng đúng response type và rubric; tối thiểu 95% lượt follow-up giữ đúng scope. Clarification hợp lý được chấm theo kỳ vọng riêng, không dùng để tăng tỷ lệ answer.
- Rubric 0–2 cho năm chiều: scope/giả định, đúng số liệu, đủ mục tiêu, chất lượng điều tra, giới hạn/khuyến nghị. Câu answer/partial đạt khi ít nhất 8/10 và không có chiều 0. Điểm narrative do người review, không để model sinh đáp án tự chấm PASS.
- Provider failure/timeout vẫn nằm trong báo cáo tổng và tỷ lệ hoàn thành; có thể báo thêm chất lượng trên lượt đủ bằng chứng nhưng không được thay thế tỷ lệ tổng. Không claim pass nếu còn pending review.
- Phân biệt verdict từng requirement/fact và verdict cả lượt. Query chạy xong hoặc trace không lỗi không tự tạo điểm chất lượng.

## 9. Lệnh xác minh dự kiến

Các lệnh nghiệm thu của Gate 0 đã được chạy và được ghi trong [Gate 0 report](../self-service-analytics-improvements/reports/gate-0-report.md). Những lệnh dưới đây mô tả công việc nghiệm thu cho các gate tiếp theo; lệnh live holdout chỉ chạy ở G6.

```powershell
# Baseline cô lập và regression có sẵn
.venv\Scripts\python.exe scripts/run_chat_first_backend.py
.venv\Scripts\python.exe -m ruff check .

# Các test mới được thêm ở đúng giai đoạn, cùng regression có liên quan
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
.venv\Scripts\python.exe -m pytest -p pytest_asyncio.plugin -q tests/agents/test_analysis_intent.py tests/agents/test_analysis_verification.py tests/agents/test_analysis_budget.py tests/agents/test_analysis_completeness.py
.venv\Scripts\python.exe -m pytest -p pytest_asyncio.plugin -q tests/api/test_analysis_context.py tests/api/test_saved_analyses.py tests/api/test_stored_result_projection.py tests/test_response_assembler.py

# Frontend hiện dùng npm và Next 14; kiểm tra package scripts trước khi chạy
npm --prefix src/frontend run type-check
npm --prefix src/frontend run test
npm --prefix src/frontend run build

# CLI của runner mới phải được hiện thực đúng contract này ở G0
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --route full --live --run-label candidate
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_holdout_vi.json --route full --live --repeat 3 --run-label acceptance

# Sau thay đổi code
graphify update .
```

Runner phải có offline oracle/preflight mode trước `--live`, giữ credentials trong cấu hình, ghi output riêng mỗi run. Bộ test API/eval luôn tạo storage cô lập; không chạy test bằng cấu hình app thật. Test targeted được mở rộng khi có failure/thay đổi mới; candidate cuối chạy đầy đủ backend/frontend cần thiết.

## 10. Migration, rủi ro và điểm kiểm soát

| Rủi ro | Xử lý đã chọn |
| --- | --- |
| Lặp lại phụ thuộc vào BA | Không thêm request class theo ca; holdout tổ hợp mới; review runtime imports/dispatch và yêu cầu giải thích khi phải thêm branch |
| Cố chứng minh mọi SQL bằng AST | Chỉ chứng minh phần có đủ cơ sở; còn lại có trạng thái unverifiable; không thay proof bằng LLM confidence hoặc template equality |
| Schema LLM phình to | Draft model riêng; runtime context/budget/artifact không xuất hiện trong schema Planner; có live schema smoke trên provider cấu hình |
| Facts đúng nhưng narrative sai | Backend render mệnh đề số/rank từ facts; kiểm nội dung còn lại bằng rubric; không coi citation là chứng minh tính đúng |
| Tốn thêm query/latency | Dùng artifact đã có và SQL tổng hợp phù hợp; probe có budget; đo từng giai đoạn; không tự tăng trần |
| Context cũ/phạm vi sai | Nguồn/version/owner/role được kiểm server-side; lưu giả định và reset khi đổi chủ đề; tham chiếu mơ hồ phải hỏi lại |
| Mất tương thích lịch sử/API | Trường mới optional, schema version và adapter; không backfill nhãn verified cho lượt cũ; test reload/migrate dữ liệu cũ |
| Saved report thành bản sao vượt quyền | Snapshot qua projection, kiểm quyền hiện tại khi đọc/export; server không tin payload rows/SQL từ thao tác lưu |
| Chat gốc còn lộ dữ liệu sau đổi role | Projection áp dụng cho mọi nguồn đọc persisted result và replay; legacy không đủ provenance bị từ chối toàn bộ kết quả được bảo vệ |
| Sai số trước khi đối soát | Giữ Decimal/decimal string từ connector qua persistence; legacy float chỉ ở biên hiển thị; rounding/tolerance có quy tắc ở mục 4.4 |
| Chuyển branch dùng chung DB app | Candidate dùng SQLite/checkpoint/pending volume riêng; không sửa hoặc migrate dữ liệu của branch cũ |

Migration chỉ bổ sung bảng/trường nullable/default trong database ứng dụng, có test lặp lại và fixture version trước. Không đổi schema warehouse. Rollback code không xóa dữ liệu người dùng; bảng mới giữ lại và có thể được phiên bản cũ bỏ qua. Backup app storage trước migration thực tế, không `reset --hard`, `git clean`, pop stash hoặc xóa volume để “làm sạch”.

Mỗi gate ghi: file đã sửa, hành vi đạt/chưa đạt, lệnh và kết quả xác minh, hạn chế còn lại. Trước khi ghép vào candidate, review độc lập theo `requesting-code-review`; sửa Critical/Important hợp lệ. Tài liệu mới cần mô tả hành vi cuối cùng, không sao chép các claim “100% không hallucinate” từ tài liệu cũ.

## 11. Áp dụng skill và nguồn tham chiếu

| Skill | Cách áp dụng cụ thể |
| --- | --- |
| [ponytail](../../.agents/skills/ponytail/SKILL.md) | Tái sử dụng graph/API/component; model dùng chung; một bảng SavedAnalysis; không thêm framework/dependency, registry BA hoặc dashboard builder |
| [ui-styling](../../.agents/skills/ui-styling/SKILL.md) | Tailwind/token hiện có, component composition, mobile-first, semantic HTML, focus/dialog và trạng thái truy cập được; không cài thư viện chỉ để dùng skill |
| [ui-ux-pro-max](../../.agents/skills/ui-ux-pro-max/SKILL.md) | Đã tra UX về status/error/accessibility, hướng dashboard mật độ dữ liệu và stack Next.js; chuyển thành checklist G5/G6, loại gợi ý không tương thích Next 14 |
| [frontend-design](../../.agents/skills/frontend-design/SKILL.md) | Bố cục đặc thù công việc phân tích, palette/type hiện có, phân cấp scope–kết luận–bằng chứng, copy theo hành động và critique bằng screenshot |
| [graphify](../../.codex/skills/graphify/SKILL.md) | Query graph trước khi đọc source; đối chiếu code thật và baseline; cập nhật AST graph sau sửa code |
| [requesting-code-review](../../.agents/skills/requesting-code-review/SKILL.md) | Review độc lập các thay đổi/gate trước khi hoàn tất; không thay thế lần duyệt cuối của người dùng |

Các skill tài liệu học thuật, media, pet hoặc quản lý dịch vụ bên ngoài không phát sinh công việc trong plan này. Việc áp dụng skill không cấp quyền tạo artifact/dịch vụ không liên quan hoặc gửi thông tin cho bên ngoài.

Tham chiếu sản phẩm đã đối chiếu ngày 03/12/2026: [Looker Conversational Analytics](https://docs.cloud.google.com/looker/docs/conversational-analytics-overview), [Metabase query builder](https://www.metabase.com/docs/latest/questions/query-builder/editor), [Metabase drill-through](https://www.metabase.com/docs/latest/questions/visualizations/drill-through), [Power BI report exploration](https://learn.microsoft.com/en-us/power-bi/explore-reports/explore-reports-overview). Dùng để xác định vòng công việc tự phục vụ, không coi tính năng/claim của nhà cung cấp là bằng chứng app đã đạt.

## 12. Checklist duyệt plan

- [ ] Dùng baseline hiện tại, chỉ port có chọn lọc từ branch tám phase.
- [ ] Thống nhất metric/date/grain và cách xử lý biểu thức mới chưa đối soát.
- [ ] Mọi đường xử lý có context và completion gate, kể cả DIRECT/resume.
- [ ] Giữ trần 3 task / 5 SQL / 120 giây hoạt động / 3 retry ở candidate đầu.
- [ ] Chấp nhận SavedAnalysis cá nhân, briefing và trang KPI ghim; chia sẻ chéo tài khoản/lịch gửi để ngoài scope.
- [ ] Chấp nhận UX/token hiện có và mức thay đổi G5, không redesign toàn app.
- [ ] Thống nhất bộ oracle, holdout, rubric và gate phát hành ở mục 8.
- [x] Người dùng xác nhận bắt đầu triển khai Gate 0 ngày 03/12/2026; các gate G1–G6 vẫn cần theo đúng trình tự và phê duyệt tương ứng.

## 13. Rà soát trước khi bàn giao

Ngày 03/12/2026, plan đã được review độc lập theo `requesting-code-review`. Đã bổ sung và được xác nhận xử lý các finding về precision từ connector đến fact, quyền hiện tại trên mọi đường đọc dữ liệu đã lưu, deadline/cancellation ở thao tác thực và status partial trong lịch sử. Không còn finding Critical/Important/Minor của lượt review này chưa xử lý.

Kết luận review ban đầu chỉ xác nhận tài liệu đủ cụ thể để người dùng duyệt. Người dùng đã cho phép triển khai baseline/lifecycle Gate 0 ngày 03/12/2026; code review bản đó đã APPROVE, narrative review còn chờ. Trao đổi ngày 04/12/2026 ban đầu dẫn tới plan remediation G1–G4, nhưng người dùng đã sửa lại phạm vi thành G0 context/clarification và yêu cầu lập lại plan rồi đợi review. Các gate G1–G6 chưa bắt đầu.

Ngày 04/12/2026, subagent `gpt-6.1-sol` / `xhigh` từng review plan remediation G1–G4 và trả `PLAN_APPROVE`. Phạm vi đó sau này đã bị người dùng thay thế bằng sửa hẹp trong G0; verdict lịch sử không thay code review bản G0 mới.

**Bổ sung khi chốt G0 ngày 04/12/2026:** remediation mục 15 đã triển khai và reviewer `gpt-6.1-sol` / `xhigh` APPROVE raw diff `d737a4e9b58792b8b3f48fa49d4ea5030d9d84f38b1dacc91c8897e992bdd7ad`; ba live repeat cuối và mọi giới hạn được ghi trong report/handoff. Quyết định chốt chỉ chấp nhận baseline với lỗi đã biết, chưa phê duyệt triển khai hoặc nghiệm thu các gate tiếp theo.
