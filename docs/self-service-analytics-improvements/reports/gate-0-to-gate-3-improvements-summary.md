# Tổng kết cải tiến agent từ Gate 0 đến Gate 3

Ngày tổng hợp: 07/12/2026 (Asia/Bangkok).

Báo cáo tổng hợp các thay đổi đã triển khai, các bản sửa sau review và bằng chứng kiểm chứng của G0, G1, G2, G3 trong lộ trình phân tích dữ liệu tự phục vụ (self-service analytics). Nội dung dựa trên báo cáo triển khai, tài liệu review và artifacts đã lưu; các kết quả kiểm thử dưới đây là kết quả lịch sử của từng snapshot, không phải các lệnh được chạy lại khi viết báo cáo này. Phần triển khai từ G4 trở đi nằm ngoài phạm vi tổng kết.

## 1. Tổng quan theo gate

| Gate | Trọng tâm cải tiến | Kết quả chính | Trạng thái có bằng chứng trong tài liệu |
| --- | --- | --- | --- |
| G0 | Baseline, bộ đánh giá cô lập, oracle và vòng đời kết nối; bổ sung sửa context/clarification | Có môi trường đo qua API thật, bảo vệ dữ liệu gốc; follow-up nhận lại kỳ và bộ lọc; điều tra mở không bắt người dùng chọn chiều phân tích | `CLOSED_ACCEPTED_WITH_KNOWN_ISSUES`, người dùng chấp nhận baseline ngày 04/12/2026; code review `APPROVE`, narrative còn chờ chấm |
| G1 | Tầng ngữ nghĩa, hợp đồng ý định, định danh nguồn và độ chính xác số | Registry 11 metric; backend chuẩn hóa scope và phụ thuộc RBAC/JOIN; vô hiệu hóa kết quả/approval khi nguồn đổi; giữ số `Decimal` xuyên suốt | `APPROVED_BY_CODEX`, sign-off ngày 05/12/2026 |
| G2 | Ngữ cảnh nhiều lượt, hỏi làm rõ, thời gian nghiệp vụ và ràng buộc trước dispatch | Khôi phục scope từ dữ liệu đã lưu; kế thừa/ghi đè/xóa rõ ràng; bảo vệ replay/resume và cô lập tài khoản | Report cuối ghi `READY_FOR_EXTERNAL_REVIEW`; review nội bộ vòng 4 không còn blocker, report ghi đã xử lý `G2-R01` đến `G2-R10` |
| G3 | Ngân sách dùng chung, deadline, retry/probe, approval và hủy thực thi | Áp trần thực tại điểm dispatch; giữ ngân sách qua HITL; xử lý timeout, kết quả muộn, connector bị treo và kết quả từng phần | Review ngoài lần 3 ngày 07/12/2026 kết luận `APPROVE` trên fingerprint `5b2de530…` |

Trạng thái review cần đọc cùng phiên bản mã: [report G3](gate-3-report.md) còn giữ nhãn `READY_FOR_EXTERNAL_REVIEW` ở đầu, nhưng [mục 6 của code review G3](../code-review/gate-3-code-review.md#6-review-lần-3--approve-gate-3) đã chốt `APPROVE`, thay thế hai lượt `CHANGES_REQUESTED` trước. Với G2, tài liệu review ngoài được lưu vẫn là kết luận trên snapshot cũ; báo cáo remediation cuối và kết quả review nội bộ được ghi riêng, không tự diễn giải thành một sign-off ngoài mới.

## 2. Gate 0: Xây nền đánh giá và sửa vòng đời, context ban đầu

Nguồn chính: [report G0](gate-0-report.md), [backlog khi đóng G0](gate-0-known-issues.md), [plan G0 và remediation mục 15](../plan/gate-0-implementation-plan.md).

### 2.1. Các cải tiến đã triển khai

| Nhóm | Thay đổi | Tác dụng |
| --- | --- | --- |
| Baseline có thể truy vết | Ghi commit, fingerprint mã nguồn, model/provider, dependency, cấu hình thực tế, hash warehouse/dataset và số dòng tám bảng TPC-H | Xác định được code và dữ liệu tạo ra mỗi kết quả; so sánh trước/sau có căn cứ |
| Dataset và oracle độc lập | Tạo sáu ca development ban đầu và đóng băng holdout 38 ca; oracle là truy vấn `SELECT` chạy trên bản sao DuckDB chỉ đọc | Đối chiếu kết quả bằng dữ liệu tham chiếu; hỗ trợ kỳ/ngày, tỷ lệ, xếp hạng, ngưỡng mẫu và chuỗi hội thoại |
| Harness qua API thật | `evals/self_service_runner.py` chạy full API có xác thực, conversation riêng, SQLite/checkpoint/pending/trace riêng và bản sao warehouse trong thư mục tạm | Kiểm tra được cả persistence, reload, approval và hành vi agent trong điều kiện cô lập |
| Capture và toàn vẹn | Lưu SQL dispatch/result, cost probe, approval, provider event, response/reload; kiểm hash và canary trước/sau; dừng worker, dọn tài nguyên, báo cleanup failure khi cần | Phân biệt lỗi agent, lỗi provider và lỗi harness; tránh tác động dữ liệu đang dùng |
| Vòng đời DuckDB/SQLite | Thống nhất cấu hình kết nối chỉ đọc; bỏ fallback mở ghi của readiness; chỉ đóng connection do connector sở hữu; reset connector và dispose async DB engine khi shutdown; test HITL dùng lại connector tương thích | Sửa readiness trả 503 sai và lỗi mở cùng file DuckDB bằng cấu hình không tương thích |
| Context trước Preflight | Đọc lịch sử terminal có giới hạn, đúng owner/conversation; lưu `_resolution` có phiên bản, câu gốc/câu đã phân giải, source turn, mode, giả định và kỳ so sánh | Follow-up dùng được scope của lượt đã hoàn tất trước khi Preflight quyết định hỏi lại |
| Clarification và điều tra mở | Câu hỏi tự đủ thông tin được xử lý độc lập khi còn clarification cũ; Planner có thể chọn chiều điều tra; chỉ suy kỳ liền trước khi kỳ lịch và metric phù hợp | Giảm việc hỏi lại thông tin đã có và việc buộc người dùng chọn dimension trước khi phân tích |
| Truyền scope đến thực thi | Bind resolution trước dispatch; truyền qua Supervisor sync/async, analytics adapter, approval snapshot/resume và response metadata | Kỳ, bộ lọc và giả định đi đến SQL, đồng thời còn đọc được sau reload |

G0 dùng lại hai cơ chế sẵn có: các dòng `Message` lưu hội thoại và SQLite LangGraph checkpointer lưu trạng thái thực thi/interrupt. Mỗi lượt chạy có graph thread riêng; checkpoint không được dùng thay cho hợp đồng phạm vi nghiệp vụ. Context bị cắt hoặc thiếu không được coi là nguồn đầy đủ; nội dung câu trả lời cũ, SQL và các dòng kết quả không được đưa nguyên vào Preflight.

Kỳ so sánh kế thừa chịu quyết định của lượt hiện tại: `previous_period` chỉ được dùng khi còn phù hợp, đổi kỳ chính thì tính lại cặp kỳ, `none` loại bỏ so sánh. Giả định được lưu và công khai trong phản hồi.

### 2.2. Kết quả kiểm chứng

| Kiểm chứng trên bản remediation cuối G0 | Kết quả đã ghi nhận |
| --- | --- |
| Regression context/Preflight/approval/adapter | 45 passed |
| Harness backend | API 121, HITL 31, evals 53 passed; adapter node riêng 1 passed |
| Ruff, diff check, cập nhật graph | Đạt |
| Ba lượt live đủ sáu ca, reload | Capture đủ; reload HTTP 200; oracle execution, integrity, cleanup đều passed; 0 provider errors/fallbacks |
| Chất lượng narrative | Cả sáu ca vẫn `pending_review` |

Ba run cuối: `20261204T131727Z-592b8876`, `20261204T132121Z-6eb80fe4`, `20261204T132456Z-95242db2`. Có thể kiểm tra trực tiếp [summary run thứ ba](../../../outputs/self-service-analytics/gate-0/20261204T132456Z-95242db2/summary.json).

Các hành vi được chứng minh trong ba run này:

- `DEV-03` trả doanh thu thuần tháng 1/1995 khoảng 260,32 triệu; numeric oracle pass 3/3.
- `DEV-04` kế thừa kỳ từ `DEV-03`, thêm `MACHINERY`, trả khoảng 50,87 triệu; numeric oracle pass 3/3, có source turn persisted và reload thành công.
- `DEV-05` đi tiếp vào điều tra, công khai tháng 3 làm baseline cho tháng 4; các oracle totals/breakdown còn `not_assessed`.
- `DEV-06` trong chat mới hỏi kỳ và không dispatch SQL, đúng 3/3 lượt.

### 2.3. Giới hạn và phần bàn giao

G0 được đóng ở mức baseline có lỗi đã biết. Các lỗi còn ghi nhận gồm KPI nhãn Q2 lấy số Q1, xếp hạng theo số dòng thay vì tỷ lệ, vai trò ngày không nhất quán, KPI không khớp lời giải thích, evaluator chưa ánh xạ hết kết quả và phân tích chưa được chấm đủ mục tiêu. Việc giảm số SQL/approval giữa hai run ban đầu chưa đủ để kết luận agent cải thiện chất lượng vì còn biến thiên giữa các lần gọi model.

Backlog K01 đến K06 chia việc cho các gate sau: metadata/precision ở G1, scope/provenance ở G2, ngân sách ở G3, đối soát và độ đầy đủ ở G4, nhất quán hiển thị/lưu/xuất ở G5, nghiệm thu chất lượng ở G6.

## 3. Gate 1: Chuẩn hóa ngữ nghĩa, ý định, nguồn và số liệu

Nguồn chính: [report G1](gate-1-report.md), [sign-off Codex G1](gate-1-codex-approval.md), [plan G1](../plan/gate-1-implementation-plan.md).

### 3.1. Registry ngữ nghĩa dùng chung

G1 mở rộng registry để metadata tool, schema retriever và bộ phân giải ý định cùng dùng một nguồn chuẩn. Metric có công thức, alias, phiên bản, bảng/cột phụ thuộc, mức chi tiết dữ liệu (grain), đơn vị/precision, cách tổng hợp, vai trò ngày và giới hạn diễn giải. Tỷ lệ/trung bình có tử số, mẫu số và quy tắc khi mẫu số bằng 0. Dimension/JOIN có cột, vai trò, khóa và cardinality.

| Metric nền | Ngữ nghĩa được giữ hoặc bổ sung |
| --- | --- |
| `net_revenue` | `SUM(l_extendedprice * (1 - l_discount))`; mặc định order date |
| `gross_revenue` | Giữ công thức legacy `SUM(l_extendedprice)`; nhãn là giá trị theo giá niêm yết |
| `total_discount` | `SUM(l_extendedprice * l_discount)` |
| `total_tax` | `SUM(l_extendedprice * (1 - l_discount) * l_tax)`; không suy diễn chính sách VAT |
| `inventory_value` | `SUM(ps_availqty * ps_supplycost)`; snapshot sẵn cung ứng, không có chuỗi tồn kho lịch sử |
| `gross_profit` | Proxy doanh thu thuần trừ supply cost nhân quantity; giới hạn do supply cost là snapshot |
| `late_delivery_rate` | Tỷ lệ cấp dòng với `l_receiptdate > l_commitdate`; mặc định receipt date, không gọi là tỷ lệ đơn trễ |
| `order_count` | Đếm đơn; dùng distinct order key khi JOIN lineitem |
| `average_order_value` | Doanh thu thuần chia số đơn distinct trong cùng tập lọc |
| `returned_line_rate` | Tỷ lệ dòng có cờ `R`; không coi là sự kiện trả hàng phát sinh trong kỳ |
| `revenue_with_tax` | `SUM(l_extendedprice * (1 - l_discount) * (1 + l_tax))`; ID riêng cho doanh thu sau thuế |

Các thay đổi liên quan:

- Tách customer geography khỏi supplier geography; chọn đúng đường JOIN theo vai trò.
- Kiểm đủ khóa ghép khi JOIN `lineitem` với `partsupp`, tránh nhân bản dữ liệu sai grain; giữ các JOIN một-nhiều có cách tổng hợp hợp lệ.
- Bỏ suy bảng từ tiền tố tên role, dùng declared `join_path` và cấu trúc đồ thị/cardinality. Metric ad-hoc được gắn đúng anchor/pivot, chặn đường vòng và chasm trap.
- Bỏ giả định hardcode về date coverage, USD và VAT. Tiếp tục dùng cột `DATE` tự nhiên của TPC-H.
- Registry mô tả dữ liệu để kết hợp truy vấn; runtime không dùng danh sách case hoặc mã BA/Phase làm bảng dispatch.

### 3.2. Hợp đồng ý định và bộ phân giải backend

G1 thêm `AnalysisIntentDraft`, `AnalysisContext`, `AnalysisRequirement`, `ResolverCatalog` và pure resolver `resolve_analysis_intent`. LLM đề xuất metric/biểu thức, kỳ, baseline, date role, nhóm, lọc, sort, top-N, sample floor và các mục tiêu; backend chuẩn hóa, kiểm schema/AST, phụ thuộc và quyền.

Bộ phân giải hỗ trợ metric catalog và biểu thức ad-hoc hợp lệ, lưu nguồn định nghĩa/giả định, phân biệt reset/kế thừa/patch. RBAC áp dụng cả công thức, date role, dimension, bảng trung gian và khóa JOIN cần dùng. Đổi metric phải kiểm lại sort/sample floor kế thừa; `metric_refs` trong requirements được chuẩn hóa về metric thuộc scope, từ chối tham chiếu rỗng, bịa hoặc ngoài phạm vi.

Đây là nền hợp đồng của G1. Việc tích hợp đầy đủ vào API/Preflight và chọn context liên lượt được thực hiện ở G2.

### 3.3. Định danh nguồn và vận chuyển số chính xác

| Nhóm | Cải tiến |
| --- | --- |
| Định danh nguồn | Backend cấp `SourceIdentity`; theo dõi nguồn DuckDB, WAL/generation và metric version; kiểm thay đổi trước khi tái sử dụng hoặc tiếp tục thực thi |
| Approval và resume | Giữ identity đã được kiểm tại thời điểm capture; kiểm lại trước lưu pending và trước execute, gồm native LangGraph `interrupt`/resume; thiếu hoặc hỏng provenance thì fail-closed |
| Lan truyền invalidation | Áp dụng qua API approval, `SQLRun`, task hydration, executor và analytics graph; dừng nhánh evidence khi đã invalidated |
| Canonical numeric `typed-v1` | Giữ `Decimal` cùng kiểu/precision qua cursor, artifact, checkpoint, API, persistence và approval resume; có guard chống downgrade |
| Biểu đồ | Chuyển số cho chart trên bản sao, không sửa dữ liệu canonical; xử lý cả `ChartArtifact`, metadata rỗng và chuỗi trắng |
| Bộ chấm điểm | Hiệu chuẩn date-role disclosure, alias, đơn vị, ratio/percent và rank từ giá trị chưa làm tròn; báo rõ kết quả không map được |
| Rescore có provenance | Chấm lại từ raw artifacts mà không sửa bản gốc; kiểm SQL/spec/alias binding, từ chối xóa hoặc đổi ánh xạ alias không tương thích |

Riêng xếp hạng số lớn, G1 bỏ phép đổi dấu làm tròn theo `Decimal` context mặc định, dùng `copy_negate()` và precision đủ rộng khi đổi đơn vị/tính tỷ lệ. Regression bao phủ cả `DECIMAL(38,0)`, `DECIMAL(38,4)`, số âm, tỷ lệ, asc/desc và tie-break.

### 3.4. Các bản sửa sau review

| Finding | Phần đã khắc phục |
| --- | --- |
| `G1-R01` | Native HITL resume bắt buộc kiểm captured source; snapshot hỏng không được bỏ qua provenance |
| `G1-R02` | Pending giữ nguồn đã được kiểm; phát hiện drift trước lưu/execute, ngắt analytics khi invalidated |
| `G1-R03` và các vòng bổ sung | RBAC cho metric/date/JOIN; declared dimension path; ad-hoc anchor/pivot; không đoán bảng từ tên role |
| `G1-R04` | Kiểm tương thích sort/sample floor sau khi thay metric |
| `G1-R05` | Xếp hạng `Decimal` precision cao không mất phân biệt khi đổi dấu/đổi đơn vị/chia tỷ lệ |
| `G1-R06` | Rescore phát hiện alias bị xóa, chuyển cột hoặc đổi unit/scale |
| `G1-R07` | Chuẩn hóa và kiểm `AnalysisRequirement.metric_refs` |

### 3.5. Kết quả kiểm chứng và giới hạn

| Kiểm chứng của G1 | Kết quả đã ghi nhận |
| --- | --- |
| Harness trên snapshot triển khai cuối | API 121, HITL 34, evals 95, gate1 301 passed |
| Intent resolver | 80 passed; sign-off kiểm lại 211 assertions phụ thuộc date role |
| Frontend ChartView | 4 passed |
| Gemini structured-output smoke | 4/4 passed |
| Development preflight và rescore ba run G0 | Đạt; `raw_artifacts_modified=false` |
| Review ngoài cuối ngày 05/12 | `APPROVE`, không còn actionable finding trong phạm vi review; 38/38 hash source/test/dataset và 4/4 hash evidence khớp |

G1 xác lập nghĩa dữ liệu và bảo toàn số gốc. Việc cấp nhãn fact đã đối soát, kiểm đủ yêu cầu và gắn KPI vào bằng chứng vẫn thuộc các gate tiếp theo.

## 4. Gate 2: Giữ đúng scope qua hội thoại, clarification và reload

Nguồn chính: [report G2](gate-2-report.md), [review ngoài trên snapshot G2 cũ](gate-2-codex-review.md), [plan G2](../plan/gate-2-implementation-plan.md).

### 4.1. Context bền vững và binding trước dispatch

| Nhóm | Cải tiến đã triển khai |
| --- | --- |
| Tham chiếu rõ ràng | API thêm `reference_turn_id`; context đọc từ `Message.metadata_json` của đúng conversation và owner, không nhận scope tự khai từ client |
| Chọn lượt nền | Phân biệt explicit reference, pending clarification, câu tự đủ thông tin và các chain head hợp lệ; nhiều head tương thích thì hỏi chọn, không mặc định lấy lượt gần nhất |
| Lịch sử cũ | Gắn `_legacy_unverified` cho lượt thiếu canonical context; lượt lỗi/hủy/hết hạn/invalidated không thành head kế thừa |
| Preflight | Tier 1 kiểm câu gốc; context đã kiểm quyền/nguồn đi vào cùng structured Tier 2 call, có ranh giới dữ liệu không tin cậy; lỗi provider/schema dừng `ERROR`, 0 SQL |
| Binding và idempotency | Tách requested reference với resolved reference; lưu context/hash bằng transaction ngắn và compare-and-swap trước dispatch; đổi câu/reference với cùng turn ID trả 409 |
| Truyền scope xuyên luồng | Immutable `TurnScopeBinding` mang câu gốc, context, requirements và clock qua sync/async Supervisor, CLI, DIRECT/MULTI_STEP, planner/executor/synthesizer; reset trong `finally` |
| Khôi phục HITL | Snapshot giữ context/hash, câu gốc, requirements, clock, nguồn và numeric metadata; kiểm lại quyền, AST, SQL hash, nguồn và artifacts cũ trước tiếp tục |
| Frontend | Composer mặc định reference `null`; retry giữ nguyên UUID hoặc `null`; không thay bằng legacy message ID; thông báo clarification/restricted phù hợp |

Checkpoint thực thi vẫn cô lập theo `{session_id}:{turn_id}`. Context nghiệp vụ được khôi phục từ metadata của lượt terminal hợp lệ, nên lỗi checkpoint của lượt mới không tự làm mất scope bền vững trước đó.

### 4.2. Quy tắc kế thừa, ghi đè và hỏi làm rõ

- Filter mới ghi đè theo cột canonical, kể cả khi dùng alias khác; đặt filter không tự biến thành `GROUP BY`.
- Lệnh clear được tích lũy qua nhiều lượt clarification; chỉ bỏ lệnh clear cũ khi patch thực sự đặt lại trường/cột tương ứng. `set` và `clear` xung đột trong cùng lượt phải hỏi lại.
- Đổi metric hoặc dimension làm sạch sort, tie-breaker và sample floor không còn tương thích; giữ top-N khi vẫn hợp lệ.
- Đổi kỳ chính tính lại baseline được suy từ kỳ liền trước; baseline explicit mâu thuẫn cần làm rõ. `reset` mở phân tích độc lập.
- Snapshot/entity metric được nhận dạng từ catalog thay cho hardcode tên metric; không áp kỳ tồn kho lịch sử khi nguồn chỉ có snapshot.
- Câu fresh thiếu kỳ dừng trước SQL. Các từ chỉ lượng khách hàng như "tất cả khách hàng" không được dùng làm bằng chứng cho "toàn bộ thời gian".
- Bỏ bypass `skip_clarification` khỏi Supervisor và caller liên quan.

G2 bổ sung `analytics_reference_date` và `analytics_timezone`, validate cấu hình timezone, chốt clock một lần mỗi turn rồi persist. Ngày tương đối dùng clock đó, không ánh xạ về năm demo. Nếu trả lời clarification chỉ bổ sung metric, kỳ tương đối đang chờ giữ clock cũ; khi người dùng nêu kỳ mới thì dùng clock mới. Các giả định được công khai cả ở câu trả lời chính, `response_package.direct_answer` và continuation `PARTIAL`.

### 4.3. Các bản sửa bảo mật và tính đúng sau review

| Findings | Phần đã khắc phục trong report remediation cuối |
| --- | --- |
| `G2-R01`, `G2-R02`, `G2-R10` | Kiểm quyền hiện tại trên cả envelope ngoài của approval replay, context, artifacts và plan tasks được khôi phục; xử lý đúng kết quả từ chối của resolver; redact dữ liệu/narrative/SQL/clarification khi mất quyền |
| `G2-R03` | Lọc context không đủ quyền hoặc nguồn đã cũ trước khi gửi tới Tier 2 LLM |
| `G2-R04` | Chặn kỳ do model tự điền khi câu fresh không có dấu hiệu thời gian; siết lượng từ tiếng Việt/Anh và kiểm cả fresh/inherited draft |
| `G2-R05` | Request generation tăng đơn điệu theo account/session; response cũ và token đổi giữa request không được cập nhật workspace của tài khoản mới |
| `G2-R06`, `G2-R07` | Giữ lệnh clear qua chuỗi clarification; canonicalize alias trước khi override filter |
| `G2-R08`, `G2-R09` | Nhận dạng snapshot từ metadata; giữ đúng clock của pending relative scope qua biên tháng/quý |

Projection theo quyền hiện tại được áp dụng trên các đường G2 chạm: `/ask`, `/approve`, conversation read và replay. Việc hợp nhất toàn bộ history, SQL-run và export của ứng dụng được bàn giao sang G5.

### 4.4. Kết quả kiểm chứng

| Kiểm chứng trên fingerprint cuối G2 `3821bf16…` | Kết quả đã ghi nhận |
| --- | --- |
| Harness backend | API 121, HITL 35, evals 95, gate1 305, gate2 53 passed; report tổng hợp 609 lượt test qua các nhóm |
| Regression remediation tập trung | 32/32 và 116/116 passed trên các nhóm liên quan |
| Frontend mục tiêu | 55/55 tests trong 7 file passed; TypeScript check đạt |
| Production build | 12/12 pages built |
| Ruff, diff check, graph update | Đạt |
| Review nội bộ vòng 4 | 0 Critical, 0 Important, 0 Minor; report giữ `READY_FOR_EXTERNAL_REVIEW` |

Full live run cuối `20261206T153615Z-81c9ec55` capture đủ 12 ca, 0 provider errors/fallbacks, oracle execution/integrity/cleanup passed. [Summary của run](../../../outputs/self-service-analytics/gate-2/20261206T153615Z-81c9ec55/summary.json) vẫn giữ `quality_status=pending_review`.

| Chuỗi/hành vi | Bằng chứng live đã ghi nhận |
| --- | --- |
| Kế thừa kỳ rồi thêm filter, `DEV-03 → DEV-04` | Doanh thu `260320364.72 → 50873949.85`, đúng source turn; ba repeat cuối đều numeric pass |
| Thêm filter, đổi quý, bỏ filter, `DEV-07 → DEV-10` | Count `1762 → 389 → 372 → 1923`, bốn oracle pass và SQL phản ánh từng patch |
| Clarification rồi bổ sung kỳ, `DEV-11 → DEV-12` | Lượt đầu 0 SQL; lượt sau merge Q1/1995 và hoàn tất, oracle pass |
| Fresh thiếu kỳ, `DEV-06` | `CLARIFICATION_REQUIRED`, 0 SQL, không cấp analysis context giả |
| Lượng từ không chỉ thời gian | Probe "Doanh thu theo phân khúc cho tất cả khách hàng." vẫn hỏi kỳ, `period=null` |

Các run remediation trước có lỗi quota Gemini được giữ nguyên để truy vết. Kết quả full live và ba repeat cuối trên fingerprint mới là bằng chứng cho bản sửa sau cùng. Frontend full suite từng có 39 failure trùng baseline HEAD; bộ mục tiêu 55/55 và build đạt không chứng minh toàn bộ suite frontend đã xanh.

## 5. Gate 3: Áp ngân sách thực và kiểm soát vòng đời mọi đường chạy

Nguồn chính: [report G3](gate-3-report.md), [code review G3, gồm kết luận lần 3](../code-review/gate-3-code-review.md), [plan G3](../plan/gate-3-implementation-plan.md).

### 5.1. Ngân sách dùng chung thay cho giới hạn chỉ nằm trong settings

G3 thêm `AnalysisQueryBudget` và transition engine trong `query_budget.py`, ràng buộc ngân sách với execution, session, owner, role và turn/SQL run. Các trần backend không được nới theo câu hỏi benchmark:

| Tài nguyên | Trần/cách tính |
| --- | --- |
| Task phân tích | Tối đa 3 task |
| Data SQL dispatch | Tối đa 5; SQL chính, retry thực sự dispatch, semantic/diagnostic probe và verification dùng chung bộ đếm |
| Thời gian hoạt động | Tối đa 120 giây, gồm Preflight/LLM/planning/execution/validation/synthesis; loại trừ chờ người dùng duyệt |
| Sinh SQL và retry | Một lượt sinh ban đầu, tối đa 3 retry mỗi task; đếm trước generator dù SQL lỗi trước dispatch |
| EXPLAIN probe | Có bộ đếm riêng, tối đa 16, cùng chịu deadline còn lại |

Các entrypoint chat API, Supervisor sync/async, CLI, analytics DIRECT/MULTI_STEP, self-correction độc lập và control-pipeline runnable đều nhận budget đang hoạt động hoặc được cấp budget standalone có giới hạn. Manual SQL editor có budget riêng cho mỗi `SQLRun` và dùng cùng Control Pipeline. API verification bàn giao cho G4 bắt buộc dùng budget của turn, kiểm đúng session/owner/role.

### 5.2. Reservation, dispatch và phê duyệt bền vững

| Nhóm | Cải tiến |
| --- | --- |
| Đếm đúng thời điểm | Reserve slot trước thực thi; `commit_sql_dispatch` tăng đúng một lần tại điểm warehouse sắp nhận SQL; reject/invalidate/cancel giải phóng reservation và giữ audit |
| Chặn retry vô hạn | Task key dùng `plan_id:task_id`; gọi lại cùng task vẫn tính retry dù caller truyền `is_retry=False`; lỗi RBAC/AST/safety policy dừng ngay |
| Identity do backend cấp | Mỗi plan mới nhận UUID backend; chuẩn hóa task ID trùng/không hợp lệ và remap dependency; resume giữ identity đã cấp |
| Clock | Dùng `time.monotonic()` trong process; pause khi chờ HITL, resume phần còn lại, không cấp lại 120 giây |
| Restart và legacy | Active segment của process cũ không được suy lại từ monotonic timestamp; fail-closed `recovery_budget_unavailable`; snapshot/run thiếu budget version bị chặn `LEGACY_BUDGET_UNVERIFIED` |
| Execute-once | CAS/lease trên pending và SQLRun dispatch record chặn double approve, replay và dispatch cạnh tranh |
| Binding trước resume/dispatch | Kiểm lại SQL hash, context hash, role/policy, owner, source và artifacts cũ; thay binding làm approval cũ mất hiệu lực |
| Persistence | Lưu budget/dispatch record ở pending, metadata lượt chat và SQLRun để reload vẫn thấy ngân sách và lý do dừng |

### 5.3. Deadline, hủy thực thi và cô lập connector

- Model factory tính timeout và provider retry cap theo từng call, lấy thời gian còn lại của budget; cache key chứa timeout/retry. Không sửa `Settings` hoặc client dùng chung của session khác.
- Cả Supervisor đồng bộ và bất đồng bộ có deadline wrapper. Kết quả về sau deadline hoặc sau terminal state bị bỏ; không tiếp tục dispatch SQL từ kết quả muộn.
- Telemetry tách việc client ngừng chờ, worker local đã dừng hay còn detached, và trạng thái remote compute. Với LLM từ xa, ghi `remote_cancellation_unknown` khi chưa xác nhận hủy compute phía provider.
- DuckDB chạy trên cursor/worker do execution sở hữu; timeout gọi interrupt đúng cursor và chờ cleanup grace. Worker không dừng kịp khiến connector bị quarantine với `CLEANUP_INCOMPLETE_QUARANTINED`.
- Connector bị quarantine chặn các session tiếp theo. Việc reconnect chỉ phục hồi sau khi mở connection mới đáng tin và probe đủ tám bảng TPC-H.
- Cost Guard lấy estimate và latency từ DuckDB `EXPLAIN (FORMAT JSON)`, ghi rõ nguồn/đơn vị và công thức ước lượng; lỗi/timeout EXPLAIN dừng an toàn. Đây là ước lượng từ plan scan, không phải số byte đo thực tế hoặc suy từ số dòng kết quả trả về.

### 5.4. Giữ kết quả từng phần và chặn worker cũ ghi đè

Khi hết SQL budget hoặc active time giữa phân tích nhiều bước, hệ thống giữ `QueryArtifact(status="SUCCESS")` đã có, trả `PARTIAL`, công khai phần chưa làm và `budget_terminal_reason`. `EvidenceAnalyzer`/`ResponseSynthesizer` truyền tiếp `BudgetExhaustedError` để xử lý đúng trạng thái, thay vì nuốt lỗi thành fallback chung.

Progress store chuyển sang khóa `(session_id, execution_id)`, theo dõi execution đang hoạt động và các execution đã đóng/bị thay thế. Worker detached kết thúc muộn không được ghi đè tiến độ của execution mới trong cùng session; bằng chứng hợp lệ trước timeout vẫn đọc được theo execution cũ. HITL continuation timeout ở task sau cũng giữ kết quả task trước, persist turn thành `PARTIAL` và bảo toàn context head hợp lệ.

Trace/metadata lưu execution/attempt ID, loại attempt, số dispatch, active/waiting time, trạng thái cleanup/cancellation và terminal reason; thông tin còn đọc được sau reload theo projection quyền hiện tại.

### 5.5. Các bản sửa sau review và kết quả kiểm chứng

| Finding ngoài | Phần đã khắc phục |
| --- | --- |
| `G3-CR-01` | Sync Preflight/Supervisor có deadline và loại kết quả muộn |
| `G3-CR-02` | Task key gồm plan ID; chặn reset retry; backend cấp UUID cho MULTI_STEP, chuẩn hóa ID/dependency và giữ đúng resume |
| `G3-CR-03` | Timeout ở bước sau giữ artifact thành công trước đó trong phản hồi `PARTIAL` |
| `G3-CR-04` | Approval continuation lỗi/timeout giữ dữ liệu hợp lệ và persist partial turn |
| `G3-CR-05` | Worker cũ không ghi đè progress execution mới cùng session |

Các vòng nội bộ còn sửa việc ghi đè nhãn cleanup/quarantine thành timeout chung, thiếu standalone budget ở caller cũ, nuốt `BudgetExhaustedError`, reservation chưa release và binding role/policy chưa thống nhất. Review cuối xác nhận 0 Critical, 0 Important, 0 Minor trong phạm vi đã kiểm.

| Kiểm chứng trên fingerprint G3 `5b2de530…` | Kết quả đã ghi nhận |
| --- | --- |
| Harness backend | API 121, HITL 35, evals 95, gate1 305, gate2 53, gate3 47 passed; report tổng hợp 656 lượt test qua các nhóm |
| Các tình huống budget/lifecycle | SQL thứ 6 và task thứ 4 bị chặn; retry pre-dispatch bị giới hạn; kiểm clock/HITL/restart, concurrent approve, timeout/quarantine và worker muộn |
| Ruff, diff check, cập nhật graph | Đạt |
| Review ngoài lần 3 ngày 07/12 | `APPROVE`, không còn finding cần xử lý trong phạm vi review |

Full run trên snapshot trước đã ghi nhận `DEV-05` chạm 5 SQL và trả `PARTIAL`, giữ kết quả hợp lệ. Một số batch bị `GoogleRateLimitError`; raw evidence được giữ nguyên, không đổi nhãn thành pass.

Live run trên fingerprint được duyệt cuối là `20261207T040223Z-9ffa9285`, chạy mục tiêu `DEV-05` và chuỗi `DEV-11 → DEV-12`: `DEV-05` hoàn tất 3 task/3 SQL, `DEV-11` hỏi kỳ với 0 SQL, `DEV-12` hoàn tất 1 task/1 SQL và numeric verdict pass; 0 provider errors/fallbacks. [Summary run cuối](../../../outputs/self-service-analytics/gate-3/20261207T040223Z-9ffa9285/summary.json) có capture/oracle execution/integrity/cleanup đạt và quality còn pending. Đây là live evidence có chọn ca trên fingerprint cuối, không phải một full run 12 ca mới trên cùng fingerprint.

## 6. Năng lực tích lũy và phần việc được bàn giao khi kết thúc G3

| Năng lực | Phần đóng góp qua G0 đến G3 |
| --- | --- |
| Đánh giá có thể truy vết | G0 tạo harness/oracle/capture và bảo vệ storage; G1 tăng độ chính xác scorer/rescore; G2 mở development từ 6 lên 12 ca cho scope override/clear và clarification; G3 thêm regression tài nguyên/vòng đời |
| Hiểu đúng dữ liệu | G1 chuẩn hóa 11 metric, grain/date role/JOIN/unit/version; G2 giữ các trường này qua các lượt hỏi |
| Hội thoại có phạm vi rõ | G0 sửa context trước Preflight; G2 thay bằng canonical context, pending draft, chain head, clock, binding và replay bền vững |
| An toàn theo quyền hiện tại | G1 kiểm phụ thuộc ngữ nghĩa/nguồn; G2 bảo vệ preflight context, projection, prior artifacts và account isolation; G3 giữ binding đó qua reservation/resume |
| Số liệu không mất precision | G1 giữ `Decimal`/`typed-v1`; G2 và G3 tiếp tục bảo toàn qua lưu trữ, reload, resume và partial response |
| Thực thi có giới hạn | G3 áp trần dùng chung đến dispatch, deadline từng call, retry/probe, HITL, quarantine và loại kết quả muộn |

Các giới hạn cần giữ khi đọc kết quả:

1. `oracle_status=passed` xác nhận chạy oracle thành công; numeric verdict nằm ở từng phép đối chiếu. `capture_status=captured` xác nhận thu được evidence. Hai nhãn này không tự cấp quality pass. Các summary G0/G2/G3 được dẫn trong báo cáo vẫn `pending_review`.
2. Số test của các group là số lượt chạy được report; một số node xuất hiện ở nhiều group, nên không coi tổng 609/656 là số test duy nhất hoặc thước đo chất lượng phân tích.
3. Holdout được đóng băng và kiểm oracle offline ở G0; các gate tiếp theo không dùng live holdout để tune. Warehouse TPC-H được báo cáo giữ nguyên hash xuyên G0 đến G3.
4. G1 cung cấp metadata, G2 chốt scope, G3 giới hạn thực thi. Kiểm SQL có đúng mục tiêu, đủ breakdown/ranking, gắn KPI vào fact đã đối soát và kiểm premise trước diễn giải được bàn giao cho G4.
5. Nhất quán KPI/narrative qua workspace, lịch sử, SavedAnalysis và export; projection toàn ứng dụng và phần frontend baseline còn lỗi được bàn giao cho G5. Human rubric, holdout và nghiệm thu chất lượng tổng thể thuộc G6.

## 7. Tài liệu nguồn để tra cứu

- [Plan tổng self-service analytics](../../plans/self-service-analytics-generalization.md).
- [Report Gate 0](gate-0-report.md) và [backlog K01 đến K06](gate-0-known-issues.md).
- [Report Gate 1](gate-1-report.md) và [approval cuối Gate 1](gate-1-codex-approval.md).
- [Report Gate 2](gate-2-report.md) và [review ngoài snapshot cũ Gate 2](gate-2-codex-review.md).
- [Report Gate 3](gate-3-report.md) và [code review Gate 3 với approval lần 3](../code-review/gate-3-code-review.md).
