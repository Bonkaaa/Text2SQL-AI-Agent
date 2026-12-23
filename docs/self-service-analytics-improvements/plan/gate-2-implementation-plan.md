# G2 — Context và clarification trước khi dispatch

**Trạng thái:** `APPROVED_BY_CODEX — TECHNICAL G2 RE-REVIEW, 16/12/2026`; [external sign-off cuối](../reports/gate-2-codex-final-review.md) đã xác minh remediation R01–R10 trên candidate runtime `9ab0996b…` / Python `6c640e70…`. Các mô tả trạng thái/runs cũ bên dưới là lịch sử; approval không thay G6 quality acceptance.
**Ngày:** 03/12/2026; bổ sung remediation ngày 04/12/2026; hoàn tất triển khai & khắc phục G2-R01..G2-R09 ngày 06/12/2026.  
**Nguồn chuẩn:** [plan tổng](../../plans/self-service-analytics-generalization.md), đúng mục G2; giữ nguyên số gate.  
**Điều kiện đầu vào:** G1 đã đạt `APPROVED_BY_CODEX` (toàn bộ `G1-R01`..`G1-R07` đã đóng tại [gate-1-codex-approval.md](../reports/gate-1-codex-approval.md)).  
**Report sau triển khai:** [gate-2-report.md](../reports/gate-2-report.md).

**Bàn giao sau G0:** G0 đã được chấp nhận với lỗi đã biết; plan remediation G1–G4 cũ vẫn SUPERSEDED. G2 dùng contract G1 để tiếp nối bản sửa context G0. Theo [handoff](../reports/gate-0-known-issues.md), giữ DEV-03/04/06 làm regression, DEV-05 không bị buộc chọn dimension; bổ sung K02/K03/K06 để sort/ngưỡng/date role/provenance được giữ qua follow-up, override, reload và approval. Kỳ user nêu, kỳ kế thừa và kỳ suy ra cần phân biệt rõ. G2 vẫn chưa triển khai và cần G1 nghiệm thu.

G0 là bước chuẩn bị riêng; sáu plan tiếp theo là G1–G6. Baseline khảo sát là `codex/chat-first-baseline` / `82573df`; khi triển khai ghi HEAD thực tế sau gate trước, không checkout/reset để ép về SHA cũ. Không triển khai ứng dụng khi mới được giao viết plan.

## 1. Mục tiêu và ranh giới

G2 chi tiết đúng G2 của plan tổng: nạp scope đã lưu trước Preflight, merge lượt hỏi mới, giữ ngữ cảnh sau reload. Dùng metadata/resolver/precision G1, không viết lại chúng. Không triển khai budget G3, verification G4, SavedAnalysis hay UI scope bar G5.

G1 phải bàn giao AnalysisIntentDraft/AnalysisContext/AnalysisRequirement, numeric encoding và source/version. Context chỉ mô tả scope; không tự gọi kết quả là verified. Đọc legacy và context luôn chịu quyền hiện tại: tích hợp policy/projection tối thiểu cho context, conversation và ask/approval replay mà G2 chạm tới; G5 sẽ hợp nhất/bổ sung toàn bộ history/SQL-run/export. Không công bố candidate đã an toàn mọi đường persisted-read trước G5.

## 2. Chọn, merge và kiểm context

### 2.1. Chọn nguồn tham chiếu

`AskQueryRequest` thêm `reference_turn_id: UUID | None`; không thêm client `analysis_context`, rows, source hash hay quyền. Phạm vi G2 chỉ tham chiếu turn trong **cùng conversation, cùng owner**; tham chiếu SavedAnalysis và xuyên conversation để gate sau.

Thứ tự xử lý:

1. Admission/owner lock và kiểm replay/busy như hiện có, trước model call hoặc SQL.
2. Nếu có explicit reference: tìm đúng assistant turn đã persisted trong conversation đó; xác thực owner/quyền/trạng thái/schema/source/version. Reference không tồn tại hoặc không thuộc conversation trả lỗi thống nhất, không lộ dữ liệu hay chạy SQL; không fallback sang một turn khác.
3. Nếu không có reference và câu hỏi cần kế thừa: chỉ tự chọn khi có **một candidate tương thích duy nhất**. Không tự quét toàn bộ lịch sử vào LLM hoặc mặc nhiên lấy turn mới nhất nếu có nhiều candidate khác nghĩa.
4. Nếu câu trước đang yêu cầu clarification, giữ pending intent/scope đã biết và câu hỏi làm rõ; câu trả lời mới bổ sung phần thiếu. Đây là state clarification, chưa phải kết quả đã xác minh.
5. Câu mới tự đủ phạm vi và không yêu cầu kế thừa có thể tạo context độc lập. Không bắt người dùng chọn lịch sử chỉ vì chat có nhiều kết quả cũ.
6. Reference mơ hồ/không thể reuse trả lý do và hỏi đúng phần cần chốt; chưa dispatch SQL. Không dùng context bị từ chối làm “gợi ý” cho prompt sau.

Candidate tự động là **head còn hợp lệ của một chuỗi tham chiếu**, không phải mọi assistant turn trong lịch sử. Khi một lượt follow-up đã hoàn tất và kế thừa một context, context cha vẫn đọc được nhưng bị supersede cho lựa chọn tự động của chuỗi đó. Chuỗi January → MACHINERY → February vì vậy chỉ có head February; explicit reference tới ancestor vẫn được phép sau revalidation. Hai head độc lập cùng phù hợp vẫn cần clarification; một nhánh lỗi/cancelled không supersede head hợp lệ trước đó. Không gộp hai chuỗi chỉ vì metric hoặc ngày giống nhau.

Frontend composer tự do mặc định **không gắn reference**; backend dùng draft để biết câu mới cần kế thừa hay tự đủ scope và áp quy tắc head ở trên. Không suy “follow-up” bằng regex frontend hoặc auto-gắn turn gần nhất cho mọi câu. Khi thao tác người dùng có reference cụ thể, chỉ gửi turn UUID do server cấp và được gắn với lựa chọn đó; tuyệt đối không dùng `Message.id` fallback của lịch sử legacy làm `reference_turn_id`. Retry giữ nguyên cả reference lẫn trạng thái không có reference. G2 không cần thêm selector UI hoặc continuation service; thao tác chọn scope đầy đủ ở G5 sẽ dùng cùng API này. Câu mới độc lập không có reference phải resolve được dù lịch sử có context stale/không dùng được; không bắt nó sửa tham chiếu mà người dùng không yêu cầu.

Chỉ nhận context của lượt answer/partial đã chốt scope; `ERROR`, security blocked, cancelled/expired hoặc turn đang chạy không thành nguồn scope hoàn tất. Với partial, chỉ reuse phần scope hợp lệ, không reuse số liệu cũ làm bằng chứng mới. Clarification có nhánh draft riêng để tiếp tục, không bị trộn với candidate answer.

### 2.2. Bảng merge bắt buộc

| Tin nhắn mới | Kế thừa | Ghi đè / xóa / hỏi lại |
| --- | --- | --- |
| “Vẫn kỳ đó, chỉ MACHINERY” | Metric, kỳ, date role tương thích | Thay filter segment; không tự thêm group-by segment |
| “Đổi sang tháng 2/1995” | Metric/nhóm/filter tương thích | Thay kỳ; nếu baseline cũ là derived previous-period thì tính lại; baseline explicit không rõ cần hỏi |
| “Bỏ bộ lọc phân khúc” | Metric/kỳ/nhóm và filter khác | Xóa riêng filter segment, không giữ điều kiện cũ trong SQL context |
| “Theo phương thức vận chuyển thay vì nhà cung cấp” | Metric/kỳ/filter tương thích | Đổi dimension, kiểm grain/JOIN; bỏ sort/key chỉ còn hợp với supplier |
| “Tính số đơn thay vì doanh thu” | Kỳ và filter cùng tập dữ liệu nếu còn hợp lệ | Đổi metric/unit, rà lại date role/sort/sample; không giữ HAVING theo số dòng nếu người dùng muốn số đơn |
| “Tồn kho ở thời điểm đó” sau revenue tháng 1 | Không tự gán order date vào partsupp | Nêu nguồn chỉ có snapshot; hỏi có muốn xem snapshot hiện có, không bịa lịch sử tồn kho |
| “So với tháng trước” | Metric và kỳ hiện tại đã resolve | Tạo baseline kỳ trước theo biên lịch tương ứng; giữ filter giống nhau nếu không nêu khác |
| “Top 5 cao nhất” rồi “cho thấp nhất” | Metric/kỳ/nhóm/filter | Đổi chiều sort, giữ top 5 nếu phù hợp; không biến top N thành filter membership cũ |
| “Bắt đầu phân tích khác: …” | Không tự mang filter/ranking từ chủ đề cũ | Resolve câu mới; nếu thiếu thông tin thiết yếu thì hỏi lại |

Mọi field có provenance `explicit`, `inherited`, `catalog_default` hoặc `derived`, kèm nguồn turn/default tương ứng. Default date role, baseline liền trước và nghĩa AOV đã lọc phải xuất hiện trong assumptions cho người dùng; không đặt vào trace rồi giấu khỏi câu trả lời.

### 2.3. Kỳ và ngày tham chiếu nghiệp vụ

- Thêm setting trong `src/config.py`: `analytics_reference_date: date | None`, mặc định `None`, và `analytics_timezone: str`, mặc định `UTC`. Khi reference date là None lấy ngày hiện tại trong timezone cấu hình, không lấy timezone máy chạy. Validate timezone khi load Settings; UTC dùng stdlib, timezone khác phải có dữ liệu ZoneInfo khả dụng và lỗi cấu hình phải được báo rõ, không âm thầm fallback. Không thêm dependency chỉ để chạy default UTC.
- Backend chốt ngày tham chiếu một lần cho mỗi turn; persist timezone/reference date cùng context, truyền cùng mốc qua subagent/pending. Khi hỏi “tháng này” ở turn mới, resolve theo mốc mới và ghi rõ; “vẫn kỳ đó” giữ khoảng ngày đã resolve của reference.
- Runner Gate 0 mở rộng allowlist cho setting reference-date/timezone; lấy mốc từ dataset và ghi manifest trước worker startup. Câu hỏi giữ nguyên. Các ca live so sánh cùng cấu hình; không monkeypatch clock hoặc chèn mốc vào question ngầm.
- Dùng range `[start, end_exclusive)`, kiểm start < end, calendar month/quarter/year và năm nhuận. “Toàn bộ lịch sử” là phạm vi explicit hợp lệ; đếm entity snapshot không cần kỳ giao dịch.
- Giao trễ mặc định receipt date; revenue mặc định order date. User nêu ship/order/receipt date hợp lệ thì ghi đè và giữ role đó qua follow-up; không đổi về mặc định sau reload.
- Kỳ tương đối ngoài coverage TPC-H vẫn mang nghĩa kỳ thực mà người dùng hỏi. Không ánh xạ năm hiện tại về 1995; không suy no-data trước khi có bằng chứng, không coi MIN/MAX đủ chứng minh completeness.

#### 2.3.1. Kỳ đối chiếu cho điều tra mở

Đây là quy tắc chung, độc lập với việc thiếu dimension. Thứ tự ưu tiên: baseline explicit của câu hiện tại; baseline explicit kế thừa còn tương thích; baseline derived theo policy khi mục tiêu cần so sánh và baseline chưa có. Đổi focal period phải tính lại derived previous-period; baseline explicit mâu thuẫn hoặc không rõ cần hỏi đúng phần đó.

Chỉ derive previous-period cho kỳ lịch có grain rõ, biên kỳ xác định và metric hỗ trợ phép so sánh tương ứng. Dùng cùng date role/tập nền/filter nếu người dùng không yêu cầu khác; lưu policy version, calendar/grain, provenance và lý do vào context, công khai trước phần kết luận. Với tháng lịch hợp lệ, tháng trước là ví dụ của policy này; không gắn March/1995 vào runtime.

Khoảng ngày tùy ý không có grain, lịch tài chính chưa có metadata, snapshot metric không có lịch sử hoặc coverage chưa đủ không được nhận default như đã xác minh. Dùng clarification có mục tiêu hoặc limitation tùy khả năng phân tích còn lại; SQL 0 dòng và MIN/MAX không chứng minh coverage đầy đủ. Không chọn nguồn/kỳ khác để tạo ra một mức giảm. G2 resolve scope/assumption; G4 kiểm tiền đề và quyết định phần nào có bằng chứng.

### 2.4. Kiểm source và version trước reuse

Dùng identity/fingerprint/cache do G1 bàn giao; G2 chỉ tích hợp revalidation vào loader/resume, không xây một registry/fingerprint thứ hai.

Backend cấp logical `source_id`, source generation/fingerprint và metric catalog versions. Không trả connection string hoặc đường dẫn vật lý trong public context.

- Với DuckDB file hiện tại: fingerprint gồm nội dung file ổn định và trạng thái WAL nếu có; cache theo connector generation và file identity/size/mtime, invalidate khi reconnect/thay nguồn/thay file. Không hash lại toàn bộ file ở mọi node hoặc truy vấn dữ liệu để tạo fingerprint.
- Nếu file/WAL đang thay đổi hoặc không thể lấy fingerprint nhất quán, không gắn nhãn snapshot đáng tin cậy; từ chối reuse scope cũ phụ thuộc snapshot, báo source chưa ổn định. Không tự bỏ WAL khỏi nhận diện nguồn.
- Kiểm source/metric version trước reuse và trước approval resume; thay đổi làm context/approval cũ không hợp lệ cho lần chạy mới. Nếu câu mới tự đủ scope, có thể resolve context mới, nhưng phải nói rõ bỏ tham chiếu cũ; explicit reference không bị âm thầm thay.
- Fingerprint này nhận diện nguồn để tránh reuse nhầm; không tuyên bố isolation giao dịch xuyên turn hoặc kỳ dữ liệu đầy đủ. Không sửa warehouse, không seed lại để khớp hash.
- Dữ liệu persisted cũ vẫn có thể xem nếu qua projection quyền hiện tại, dù source hiện tại đã thay đổi; không được reuse nó như context hiện hành hoặc bằng chứng của lượt mới.

## 3. Preflight và truyền ý định xuyên agent

### 3.0. Memory và checkpoint lifecycle

SQLite history và `AsyncSqliteSaver` đã tồn tại. Root cause DEV-04 được xác nhận là preflight có thể return trước graph invocation, trong khi API chỉ truyền ngữ cảnh đặc biệt cho lượt trước `CLARIFICATION_REQUIRED`. Không suy từ đó rằng checkpoint bị mất hoặc cơ chế restore của graph đã đúng hoàn toàn.

T0/T1 phải trace `session_id → thread_id`, kiểm message/checkpoint đọc lại sau restart, và đối chiếu scope thực tới Preflight/SQL. Dùng `Message.metadata_json` làm nguồn business context bền vững; checkpointer giữ execution state và approval/resume. Không tạo thêm memory database hoặc global last-context.

`discard_interrupted_checkpoint` hiện xóa cả graph thread khi còn pending interrupt. Giữ execute-once và cơ chế phục hồi; mọi sửa cleanup phải được chứng minh bằng test completed → pending/rejected/expired/cancelled → câu tiếp theo. Xóa checkpoint không được xóa Message/context hợp lệ hoặc tạo replay SQL. Kiểm state/messages từ graph cũng tuân thủ quyền và source hiện tại; không để checkpoint cũ đưa scope/PII đã bị từ chối trở lại prompt. Nếu cần invalidation, rehydrate tối thiểu từ metadata đã xác thực và giữ binding pending trong durable store.

### 3.1. Thứ tự xử lý chung

```text
auth/owner + replay check
  → load explicit reference hợp lệ hoặc metadata của eligible heads
  → safety Tier 1 trên câu hỏi gốc
  → Tier 2: safety + intent draft trong cùng một structured call
  → backend chọn implicit reference nếu cần, resolve/merge và kiểm phần thiếu
  → bind context/reference vào active turn trước dispatch
  → clarify / metadata response / dispatch analytics
  → persist canonical response + context
  → project quyền và định dạng cho client
```

Tái sử dụng `InputPreflightEvaluation` bằng trường draft optional để đọc fixture cũ. Không tạo thêm LLM call chỉ để đọc lại scope. `PreflightDecision` giữ contract vận hành; resolver có quyền buộc clarification khi LLM nói ALLOWED nhưng period/metric/reference thiết yếu chưa hợp lệ.

Không đòi segment, geography hoặc dimension cho mọi câu. Điều tra có metric/kỳ rõ được chọn chiều ở Planner sau đó; metadata và greeting không cần scope SQL. Nguồn thiếu target/promotion hoặc timestamp lịch sử phải được mô tả là giới hạn dữ liệu, không xếp là tấn công chỉ vì không có trong TPC-H. G4 mới phân giải đầy đủ phần làm được/thiếu theo requirement.

### 3.2. Lỗi provider hoặc draft không hợp lệ

Không dùng fallback `ALLOWED` hiện tại như bằng chứng đã biết scope. Với provider error/schema invalid, ghi error class/stage không chứa secrets; không tự gán ngày, metric hoặc verified context. G2 chọn **không dispatch SQL nếu không tạo được draft hợp lệ**: trả `ERROR` có thể retry cho lỗi kỹ thuật, hoặc clarification khi thông tin người dùng thực sự thiếu. Không gọi lỗi provider là người dùng hỏi mơ hồ.

Tier 1 safety vẫn chạy trên câu hỏi gốc; context persisted là dữ liệu, không là system instruction. Không cho văn bản “bỏ qua chính sách” trong context vượt guardrail. Không dùng `skip_clarification` làm đường public bypass resolver; caller nội bộ chỉ bỏ model call nếu có context backend đã validate cho đúng owner/session/turn. CLI không có lịch sử được resolve fresh; không tin source/quyền do CLI payload tự đặt.

Không duy trì một nhánh production bỏ qua các luật mới chỉ vì phát hiện object mock trong test. Fixture/adapter legacy có thể thiếu draft để đọc dữ liệu cũ, nhưng một lượt dispatch mới vẫn phải có context hợp lệ; cập nhật test doubles để cấp draft/context hoặc kiểm đúng nhánh lỗi, không thêm bypass dành riêng cho test.

### 3.3. Không làm mất mục tiêu qua Supervisor/subagent

- Bổ sung `original_question`, `analysis_context` và `requirements` optional vào state/input thực sự cần dùng. `question` legacy còn đọc được; task description chỉ là phần bổ sung.
- Truyền qua sync/async supervisor, analytics adapter, router DIRECT/MULTI_STEP, planner, task executor, SQL Generator, synthesizer và response assembler. Update prompt tại caller thực tế cần consume, không sao chép toàn bộ prompt branch tám phase.
- Adapter ưu tiên context đã bind bởi backend, không tìm “câu hỏi cuối” trong AI message rồi thay original question. Nếu DeepAgents không tự truyền các field, dùng request-scoped ContextVar hiện có làm cầu nối, bind/reset trong `finally`; không tạo global last-context.
- ContextVar/cache phải keyed hoặc bound đúng user/session/turn; `save_session_analytics` không làm nguồn context bền vững. Reload luôn đọc Message persisted. Test hai coroutine khác session và hai turn tuần tự cùng session.
- Context và requirement hash bất biến trong một turn. Retry SQL không tạo lại intent từ đầu; thay scope phải là turn mới. Trace ghi resolved scope/nguồn defaults, không lộ dữ liệu bị bảo vệ.

## 4. Persistence, replay và approval binding

- Lưu `analysis_context`, schema version, requirements và trusted provenance ở payload canonical trong `Message.metadata_json`; tận dụng bảng hiện có, không tạo bảng context hoặc migration warehouse. Chỉ thêm nullable/default app field nếu thực sự không thể dùng JSON và ghi lý do trong report.
- Clarification lưu pending intent, missing fields và original question; follow-up ngắn được merge vào đó. Answer/partial lưu context đã resolve; ERROR không cập nhật “last valid context” của session.
- Idempotency key vẫn là conversation/turn. Request fingerprint gồm **question + reference_turn_id do client yêu cầu**, chuẩn hóa omitted/null về null; cùng turn nhưng đổi reference trả 409 trước model/SQL. Lưu riêng `requested_reference_turn_id` (có thể null) và `resolved_reference_turn_id` do backend chọn; không dùng resolved reference thay cho null trong request fingerprint. Replay dùng binding đã persisted và không chọn lại theo lịch sử mới.
- Admission đầu tiên chỉ kiểm/ghi requested fingerprint và active turn; explicit reference được revalidate, còn implicit reference mới được chọn sau draft từ eligible heads. Resolve xong, dùng một transaction ngắn kiểm lại owner/active turn/reference/source/version rồi lưu binding/context hash **trước dispatch**. Không giữ SQLite transaction/lock qua LLM/network call; admission RUNNING/single-active-turn và compare-and-set khi bind ngăn lượt khác thay state. Nếu binding/persist thất bại hoặc active turn đã đổi thì không dispatch SQL.
- Frontend retry cùng lượt dùng lại cả question/turnId/reference. Nếu người dùng đổi scope/reference thì tạo turn mới. Không reselect reference trong retry chỉ vì response cũ vừa về.
- Pending approval snapshot lưu original question, context/requirements/hash, source/snapshot/metric versions và canonical numeric metadata. Resume dùng đúng snapshot, không suy scope lại từ message cuối.
- Revalidate owner/current role/source/version/context hash tại approval và trước dispatch; mismatch làm approval cũ không còn hiệu lực, không execute rồi mới báo stale. Không tái sử dụng approval cho SQL khác. Giữ execute-once và status handling cũ; budget/reservation nâng cấp ở G3.
- Terminal response sau approval và sau reload phải giữ cùng context/assumptions; cancellation/expiry không biến thành context hoàn tất. Test lỗi persist không trả về thành công giả.

## 5. Trình tự triển khai và file

| Bước | Thay đổi | Kiểm chứng |
| --- | --- | --- |
| T0 | Kiểm report G1, schema numeric/source và baseline G0 | Không giả định G1 đã xong từ việc có plan |
| T1 | Thêm reference_turn_id vào API; loader đọc Message theo owner/conversation | Cross-owner/cross-chat/legacy/stale không reuse; explicit invalid không fallback |
| T2 | Load eligible heads, bổ sung draft vào structured Preflight hiện có | Không thêm model call chỉ để load scope; provider lỗi không giả ALLOWED |
| T3 | Resolve sau draft, bind bằng transaction ngắn trước dispatch | Requested null khác resolved reference; không giữ DB lock qua LLM |
| T4 | Truyền original question/context/requirements qua mọi adapter | DIRECT/MULTI_STEP/sync/async/CLI không mất mục tiêu |
| T5 | Persist, pending/resume/replay và read projection các đường G2 chạm | Idempotency/execute-once, role/source/version stale không execute |
| T6 | Frontend request/retry/reload; thông báo clarification/restricted | Giữ reference/null, không dùng legacy message ID; account/session isolation |
| T7 | Development live và report | Chain đúng SQL/số liệu/scope; chưa claim completeness G4 |

File: `src/api/analysis_context.py` (mới), `src/api/routes/query.py`, `src/api/conversation_turns.py`, `src/agents/preflight_gatekeeper.py`, `src/agents/prompts/preflight_prompt.py`, `src/agents/supervisor.py`, `src/agents/analytics/graph.py`, `nodes.py`, SQL/planner/synthesis caller cần propagation; `src/models/api_schemas.py`, `src/models/analysis.py`, `src/models/state.py`, `src/utils/response_assembler.py`, `src/api/resource_approval.py`, pending store và `src/utils/session_context.py` nếu bridge cần thiết. Dùng helper policy hiện có hoặc tạo phần dùng chung tối thiểu `src/utils/response_projection.py`; consolidation toàn app thuộc G5.

Frontend: `hooks/useWorkspace.ts`, `types/api.ts`, `lib/api-client.ts`, locale vi/en cho thông báo. Không thêm selector/dashboard/component library. `src/config.py`/`.env.example` và allowlist runner nhận business reference date/timezone, không hardcode năm demo.

## 6. Test và development live

| Tình huống | Assertion |
| --- | --- |
| January net revenue → reload → MACHINERY → February → bỏ segment | Metric/kỳ/filter đúng từng lượt, SQL thực sự dùng scope; không chỉ JSON context đúng |
| Nhiều lượt trong cùng chain / hai head độc lập | Ancestor không thành ambiguity giả; hai head khác nghĩa hỏi chọn |
| Thay metric/group/date role/sort/sample | Xóa phần không tương thích; field explicit thắng inherited; set+clear lỗi |
| Thiếu kỳ fresh chat / bổ sung kỳ cho clarification | 0 SQL trước đủ scope; câu trả lời ngắn tiếp tục đúng draft |
| Điều tra theo kỳ lịch / kỳ tùy ý / lịch tài chính / snapshot | Previous-period chỉ derive khi policy đủ điều kiện; explicit baseline thắng, kỳ mới tính lại derived baseline; thiếu dimension không buộc hỏi; không giả coverage |
| Completed → restart → follow-up / interrupted thread cleanup | Context hợp lệ tồn tại qua Message; scope thực tới Preflight và SQL, không replay truy vấn hoặc hồi sinh quyền cũ |
| Metadata/greeting/all-history/snapshot | Không ép kỳ giao dịch không cần thiết; không bịa tồn kho lịch sử |
| Clock leap year/timezone/source-WAL/catalog version | Đúng biên lịch, không map hiện tại về TPC-H; stale không reuse |
| Replay/ref changed/concurrent turn/persist failure | Same request không chạy hai lần; ref đổi 409; bind lỗi không SQL |
| Pending/resume role/source/SQL/context đổi | Approval cũ vô hiệu; hợp lệ giữ context và execute-once |
| Two sessions/account switch/legacy protected payload | Không lẫn context; không trả narrative/metadata bị bảo vệ |
| Provider invalid draft/timeout/fallback | Trace đúng lỗi kỹ thuật, không dispatch và không đổ cho người dùng mơ hồ |

Mở rộng `tests/test_phase2_conversations.py`, preflight/response/approval tests; thêm `tests/api/test_analysis_context.py`. Frontend mở rộng `useWorkspace-multiturn.test.ts` và test retry/account switch. Dùng JWT/account thật và storage cô lập cho integration.

Giữ sáu ca G0, append development chain/biến thể với hash mới; không sửa expected_behavior gốc, không live tuning holdout. Một run đủ bộ và ba lần chain January/reload/MACHINERY cùng model/source. Capture cả provider lỗi/timeout, trace, SQL, normalized scope và reload; lỗi ranking/next checks bàn giao G4, không đổi rubric cho đẹp.

## 7. Lệnh và Definition of Done

Đăng ký test vào wrapper cô lập G0; lệnh triển khai dự kiến:

```powershell
.venv\Scripts\python.exe scripts/run_chat_first_backend.py
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --live --repeat 3 --case-ids DEV-04 --run-label gate-2-followup
npm --prefix src/frontend run type-check
npm --prefix src/frontend run test
npm --prefix src/frontend run build
graphify update .
```

- [x] Context được kiểm quyền/source/version và load trước missing-information decision; lịch sử/head/pending/artifacts vượt quyền hoặc lệch nguồn không đi vào Tier 2 LLM hints hay analytics graph resume (`G2-R02`, `G2-R03`, `G2-R10`). (Xem [gate-2-report.md](../reports/gate-2-report.md))
- [x] Draft chung structured call, resolver binding trước dispatch; không bypass bằng skip_clarification/mock detection; chặn kỳ tự bịa trên mọi câu fresh/follow-up không có từ chỉ thời gian, và lượng từ thực thể/số dòng (`"tất cả khách hàng"`, `"toàn bộ sản phẩm"`, `"không giới hạn"`, `"all available..."`) không kích hoạt `all_available`/`relative`/`range` (`G2-R04` Vòng 1 & Vòng 2).
- [x] Follow-up sau reload đúng KPI/kỳ/filter cả SQL và dữ liệu trên `app_source_sha256: 3821bf16577c63eb52a7aaa7136a9f58997a7db469cd351f14285bc7be7735ff`: full live `20261206T153615Z-81c9ec55` (`12/12` cases captured, `oracle_status="passed"`, `provider_errors_total=0`, `DEV-06 CLARIFICATION_REQUIRED / 0 SQL`, `DEV-07..10` `1762->389->372->1923`, `DEV-11->12` `0 SQL -> 1158/1134/1132`), 3/3 repeats `DEV-03 -> DEV-04` (`20261206T154147Z-84144715`, `20261206T154255Z-1c5d51ed`, `20261206T154359Z-261fc2b5`: `260320364.72 -> 50873949.85`, `provider_errors_total=0`), và live probe `t3-r04-round2-live-probe-verified.json` (`"Doanh thu theo phân khúc cho tất cả khách hàng."` -> `CLARIFICATION_REQUIRED`, `period=null`, `has_context=false`).
- [x] Merge/clear tích lũy đa bước (`G2-R06`), canonical alias override (`G2-R07`), catalog-driven snapshot (`G2-R08`), giữ clock pending qua biên lịch (`G2-R09`), provenance và assumptions.
- [x] CLI/DIRECT/MULTI_STEP/resume giữ original question và requirements; không global last-context.
- [x] Replay/pending/canonical numeric còn tương thích G1; role giảm redact cả `ApprovalResponse` outer envelope (`G2-R01`), prior snapshot artifacts (`G2-R02`), `analysis_context` & `_pending_clarification` trên đọc/replay/`continue_approval` (`G2-R10`), và SSE persisted trace trên đường G2 chạm; frontend dùng monotonic account/request generations chặn race đổi tài khoản (`G2-R05`). (Projection toàn app thuộc G5)
- [x] Backend `--group all` (`609 passed`: `api` 121, `hitl` 35, `evals` 95, `gate1` 305, `gate2` 53), Ruff (`All checks passed!`), `git diff --check`, frontend `tsc --noEmit`, targeted 7-file Vitest (`55/55`), Codex Probes A/B/E (Vòng 1), `next build` (`12/12`), `graphify update .` (`5,876 nodes`), và review độc lập Vòng 4 (`NO_BLOCKERS_APPROVED` trên `app_source_sha256: 3821bf16577c63eb52a7aaa7136a9f58997a7db469cd351f14285bc7be7735ff`) đều pass.

## 8. Report, rollback và bàn giao

Report ghi mapping G2, selected/requested/resolved references, merge matrix, clock/source/version, endpoint projection đã chạm, commands/results, ba live runs và gaps G3/G4/G5. JSON optional/version, giữ legacy đọc được khi quyền cho phép; không backfill verified. Rollback không xóa Message/warehouse, dùng app storage riêng và kiểm compatibility.

Ponytail giữ loader I/O tách pure resolver, reuse Message/ContextVar; graphify cho caller map; UI skills giữ component/token/copy/accessibility hiện có, retry không mất input và error có bước khắc phục. Review độc lập theo requesting-code-review.

## 9. Bàn giao remediation sau G0

Theo lựa chọn ngày 04/12/2026, các bước sửa DEV-04/05/06 và disclosure DEV-02 nằm trong [implementation plan sửa lỗi, mục 5–6](remediation-implementation-plan.md) và T0–T7 của gate này. Scope merge, head selection và idempotency ở các mục trên là thuật toán duy nhất; không thêm nhánh theo DEV ID. G2 chưa bật vòng query/replan bổ sung của G4 khi budget G3 chưa có hiệu lực. [File Word](../reports/agent-remediation-report.docx) chỉ ghi kết quả thực tế.

Report phải phân biệt storage checkpoint, graph restoration, scope restoration và SQL semantics bằng bằng chứng riêng. Trước khi đóng G2, subagent `gpt-6.1-sol` / `xhigh` review read-only và `APPROVE` fingerprint code cuối; lỗi nghiệp vụ thuộc G4 được ghi thành handoff, không tự gọi chúng đã sửa chỉ vì context đúng.
