# Kế hoạch triển khai giai đoạn C — Hỏi đúng phần còn thiếu và giữ ngữ cảnh

**Trạng thái** · Bản kế hoạch đã bổ sung yêu cầu sửa evaluator theo chỉ đạo người dùng. Chưa triển khai runtime hoặc evaluator. Tài liệu này cụ thể hóa [mục C của kế hoạch tổng](BENCHMARK_IMPLEMENTATION_PLAN.md#c-sửa-việc-hỏi-lại-mà-không-làm-mất-ngữ-cảnh) và mở rộng phạm vi C bằng bước C-EVAL. Prompt cho session triển khai nằm tại [BENCHMARK_PHASE_C_IMPLEMENTATION_PROMPT.md](BENCHMARK_PHASE_C_IMPLEMENTATION_PROMPT.md).

**Kết quả cần đạt** · Một câu hỏi đủ rõ đi tiếp với đúng chỉ số, phạm vi và đối tượng. Khi thiếu thông tin, người dùng nhận một câu hỏi có thể trả lời được. Khi dừng vì quyền, nguồn dữ liệu hoặc lỗi kỹ thuật, hệ thống ghi đúng nguyên nhân và chọn phản hồi tương ứng.

Evaluator phải cho toàn bộ điểm EX đối với SQL khác cấu trúc nhưng tương đương theo hợp đồng nghiệp vụ và dữ liệu. Khác chuỗi SQL hoặc khác AST không được tự nó làm giảm điểm hay tạo verdict chưa chấm. Các lớp biến đổi bắt buộc và giới hạn chứng minh được quy định tại C-EVAL.

## 1. Những quyết định cần review trước khi sửa

| Quyết định đề xuất | Tác động quan sát được | Cách giới hạn rủi ro |
|---|---|---|
| Cho phép dùng mọi bản ghi hiện có với phép đếm, cộng, nhóm hoặc xếp hạng đủ rõ và không có yêu cầu giới hạn thời gian | “Tổng số đơn hàng?” đi tiếp. Phản hồi nêu “Tính trên dữ liệu hiện có” | Chỉ backend áp dụng sau khi kiểm tra ngữ cảnh và chỉ số. Giữ câu hỏi làm rõ khi có dấu hiệu thời gian chưa giải được |
| Tách khoảng lọc khỏi độ chi tiết của chuỗi thời gian | “Theo từng năm đặt hàng” trả một nhóm mỗi năm có dữ liệu | Phải giữ vai trò ngày và độ chi tiết theo năm. Không tự suy ra các năm thiếu có giá trị bằng 0 |
| Yêu cầu chọn vai trò địa lý khi có nhiều cách phân vùng hợp lệ | “Doanh thu theo khu vực?” hỏi vùng khách hàng hay nhà cung cấp | Không chấp nhận một chiều do mô hình tự chọn khi câu hỏi và ngữ cảnh đều chưa xác định |
| Quyết định cuối dựa trên kết quả phân giải đã kiểm tra | Một yêu cầu hỏi kỳ cũ được gỡ khi kỳ đã giải quyết. Các trường còn thiếu khác vẫn được hỏi | Giữ các chốt bảo mật, trường hợp thiếu bản nháp và lỗi provider độc lập với quy tắc thời gian |
| Giữ hợp đồng API hiện có khi phân loại lý do dừng | UI, lịch sử và trace thống nhất về kết quả của lượt | Dùng mã nguyên nhân chi tiết ở backend. Chỉ bổ sung trường công khai nếu hợp đồng hiện tại thực sự thiếu |
| Chấm SQL theo ngữ nghĩa, phạm vi và kết quả | SQL tương đương dùng CTE, subquery hoặc biểu thức khác vẫn nhận đầy đủ điểm EX | Có kiểm thử tương đương và phản ví dụ về NULL, dòng trùng, JOIN, ngày, cấp nhóm và thứ hạng. Không dùng độ giống văn bản làm điểm đúng |

Các quy tắc trên áp dụng chung cho câu hỏi tiếng Việt. Mã ca, SQL đối chứng, rubric và đáp án làm rõ chỉ xuất hiện ở evaluator, fixture và tài liệu.

## 2. Mốc trước sửa và cách đọc bằng chứng

SQL50 ngày 21/12 có 47 ca cần trả lời bằng SQL ngay, một ca cần hỏi và hai ca cần chặn. Trong 35 ca thiếu SQL ở báo cáo cũ, cả 35 thư mục trace đều có `intent_draft` trong `01_preflight_decision.json`. Có thể phát lại đầu vào của bộ phân giải mà không gọi mô hình. Cần kiểm tra từng bản nháp có còn hợp lệ với schema hiện tại hay không.

| Nhóm loại trừ lẫn nhau | Số ca | ID | Điều cần làm rõ |
|---|---:|---|---|
| Preflight đề nghị hỏi kỳ | 17 | q05, q11, q20, q26, q27, q28, q29, q30, q36, q37, q41, q42, q44, q45, q46, q47, q49 | 16 ca không cần hỏi kỳ. q26 cần hỏi vai trò địa lý |
| Preflight cho qua, bước phân giải yêu cầu kỳ | 9 | q02, q06, q07, q09, q18, q19, q23, q32, q38 | Xác định nơi backend thêm `period` và điều kiện để bỏ yêu cầu này |
| Preflight cho qua, bước phân giải trả `unavailable` | 9 | q13, q14, q15, q21, q22, q31, q33, q35, q48 | Truy nguyên từng ca. q13 và q21 cần bằng chứng chặn quyền |

**Hai cách đếm cần giữ riêng.** [Báo cáo B](../evaluations/benchmark-phase-b/PHASE_B_COMPLETION_REPORT.md) đếm trực tiếp 17 câu hỏi có văn bản, trong đó 16 hỏi thừa và một sai trọng tâm. [Audit A](../evaluations/benchmark-phase-a/README.md) tính thêm 9 ca phân giải yêu cầu kỳ, nên có 25 ca không cần hỏi kỳ và một ca hỏi sai trường. Ba ca q28, q44, q46 đã nằm trong nhóm 17 và cũng có trạng thái cuối `unavailable`. Tổng cộng có 12 ca cần điều tra trạng thái này. Không cộng lại ba ca đó vào 35.

Mốc lịch sử là VSR 15/50 và EX 10/50. Chấm lại SQL lưu được cho EX đề xuất 14/50, tương ứng 14/47 ca đủ điều kiện. Bằng chứng cũ chưa xác nhận đầy đủ phản hồi người dùng. Giai đoạn C đo quyết định và phạm vi trước khi sinh SQL. Các chỉ số thực thi và kết quả người dùng nhận được sẽ đo ở E.

Kiểm tra evaluator sau B còn thấy `_verified_scope` trong `benchmark_runner.py` dựa vào AST chuẩn hóa khớp toàn câu. `score_sql50_candidate` dùng cách tương tự cho ca chưa có quy tắc riêng. `project_equivalent_candidate` chỉ hỗ trợ một số thay đổi projection khi phần còn lại của SQL khớp. Đây là những giới hạn cần sửa trong C-EVAL, tách khỏi hiệu quả sửa agent.

## 3. Điểm can thiệp trong code

| Thành phần | Hiện trạng cần kiểm tra | Thay đổi dự kiến |
|---|---|---|
| [Prompt preflight](../../src/agents/prompts/preflight_prompt.py#L111) | Câu độc lập thiếu kỳ thường được hướng dẫn đặt `needs_clarification=true` | Giữ `period=null` nếu không nêu kỳ. Phân biệt yêu cầu tổng hợp với thời gian mơ hồ và so sánh thiếu kỳ |
| [Gatekeeper](../../src/agents/preflight_gatekeeper.py#L235) | Có bước loại kỳ tự tạo và giới hạn phần thay đổi trong câu tiếp nối | Giữ kiểm tra bằng chứng từ phát ngôn hiện tại. Xử lý nhất quán cờ hỏi, bản nháp và câu hỏi gợi ý |
| [Bộ phân giải intent](../../src/agents/analytics/intent.py#L216) | Chọn kỳ ở khoảng dòng 627, vai trò ngày ở 799, tổng hợp trường thiếu ở 1134. Danh sách chiều tùy chọn có cả `region` và `geography` | Tập trung quy tắc mặc định vào một hàm tất định, giữ chiều bắt buộc và tính lại trường thiếu sau khi hợp nhất |
| [Hợp đồng phân tích](../../src/models/analysis.py#L192) | Đã có `ResolvedPeriod`, `ScopeAssumption`, `field_provenance` và `provenance_sources` | Tái sử dụng kiểu hiện có. Rà đường truyền độ chi tiết khi bản nháp không có kỳ |
| [Ngữ cảnh API](../../src/api/analysis_context.py#L670) | Xử lý tham chiếu tường minh, phân tích đã lưu, lượt chờ, nhiều ngữ cảnh khả dụng và trường hợp không thể tái sử dụng | Bảo toàn lý do từ resolver tới kết quả lượt. Không để mặc định thời gian che lỗi tham chiếu |
| [Supervisor](../../src/agents/supervisor.py#L648) | Đã có nhánh thiếu nguồn riêng. Một số trạng thái còn lại đi chung nhánh hỏi. Sau `ready` vẫn có thể hỏi theo dữ liệu cũ | Phân nhánh theo kết quả cuối, loại gợi ý sai trường và ghi rõ nơi quyết định dừng |
| [Runner](../../evals/benchmark_runner.py), [SQL50](../../evals/benchmark_sql50.py) | Một số nhánh chỉ xác nhận phạm vi khi AST khớp oracle | Dùng hợp đồng evaluator và kiểm tra tương đương có điều kiện. Xóa điều kiện bắt buộc cùng cấu trúc ở đường chấm |
| [Comparator](../../evals/benchmark_scoring.py), [ánh xạ biểu thức](../../evals/self_service_expression_projection.py), [self-service runner](../../evals/self_service_runner.py) | Đã hỗ trợ so dữ liệu và một số ánh xạ, nhưng chưa bao phủ SQL tương đương khác cấu trúc | Dùng chung quy tắc tương đương, giữ kiểm tra provenance, độ đầy đủ, đơn vị và phạm vi |

Các số dòng là mốc để đọc phiên bản hiện tại. Khi triển khai, xác nhận lại bằng tên hàm. Chỉ mở rộng sang serializer API, lịch sử, SSE hoặc UI nếu kiểm thử chỉ ra thông tin bị mất trên đường truyền.

## 4. Chính sách xử lý một lượt

### 4.1. Thứ tự quyết định

1. Giữ chốt an ninh và phân loại tương tác hiện có. Lời chào, câu hỏi metadata, yêu cầu ngoài miền và lỗi provider không đi vào nhánh mặc định kỳ. Nếu thiếu bản nháp hợp lệ, không tự tạo phạm vi để chạy tiếp.
2. Xác định câu mới, câu trả lời cho lượt đang chờ hoặc câu thay đổi phân tích trước. Chỉ tái sử dụng ngữ cảnh đúng người dùng, phiên, nguồn, phiên bản và quyền. Ưu tiên thay đổi người dùng vừa nêu, kể cả yêu cầu bỏ bộ lọc.
3. Xác thực chỉ số, biểu thức, đối tượng, chiều, bộ lọc và phụ thuộc. Khi phát hiện truy cập bị cấm, dừng theo chính sách tất định đang có. Không yêu cầu thêm kỳ để tiếp tục một yêu cầu đã biết là bị cấm.
4. Xét kỳ tường minh, kỳ tương đối với ngày tham chiếu và kỳ kế thừa hợp lệ. Kiểm tra snapshot, so sánh và vai trò ngày trước khi hoàn tất quyết định mặc định.
5. Hợp nhất các trường thiếu từ bản nháp và backend. Chỉ gỡ trường đã được giải quyết. Ví dụ, gỡ `period` không được xóa yêu cầu chọn KPI, vùng, ngày nghiệp vụ hoặc lượt tham chiếu.
6. Tạo ngữ cảnh, giả định và yêu cầu kiểm chứng từ cùng một phạm vi cuối. Supervisor chọn hành động theo bảng ở mục 4.3. Chỉ nhánh đủ điều kiện mới chuyển tới planner.

### 4.2. Ma trận quyết định thời gian và ngữ cảnh

| Người dùng hỏi | Kết quả mong đợi | Điều phải kiểm tra |
|---|---|---|
| “Tổng số đơn hàng?” | Dùng `all_available` theo chính sách | Không thêm điều kiện ngày. Công khai phạm vi dữ liệu hiện có |
| “Doanh thu trên toàn bộ lịch sử” | Dùng `all_available` theo yêu cầu tường minh | Ghi nguồn `explicit`, không nhận là mặc định backend |
| “Tất cả khách hàng thuộc phân khúc nào?” | “Tất cả” mô tả tập khách hàng | Không biến lượng từ thành bằng chứng thời gian. Kiểm tra chỉ số và đối tượng trước khi chọn phạm vi |
| “Số đơn theo từng năm đặt hàng?” | Mọi năm có dữ liệu, nhóm theo năm đặt | Giữ `grain=year` và `order_date`. Không dùng `not_applicable` cho ngày nhóm |
| “Số đơn từng tháng năm 1995?” | Khoảng từ 01/01/1995 đến trước 01/01/1996, nhóm theo tháng | Không mở rộng ra ngoài năm 1995 |
| “Tháng trước” trong BA30 | Từ 01/03/1996 đến trước 01/04/1996 | Ngày tham chiếu 01/04/1996 chỉ áp dụng cho bộ BA30. Không dùng đồng hồ máy |
| “Dạo này doanh thu thế nào?” hoặc “Giảm so với kỳ trước?” khi chưa có kỳ gốc | Hỏi cửa sổ thời gian hoặc kỳ gốc | Không điền toàn lịch sử, không tự chọn kỳ đối chiếu |
| “Giá bán lẻ trung bình hiện tại?” | Dùng snapshot danh mục | Không áp bộ lọc ngày giao dịch lên bảng danh mục |
| “Tồn kho ngày 31/12/1995?” khi nguồn chỉ có snapshot hiện tại | Nêu thiếu lịch sử tồn kho | Không thay số liệu quá khứ bằng snapshot hiện tại |
| “Doanh thu theo khu vực?” | Hỏi vùng khách hàng hay vùng nhà cung cấp | Không hỏi kỳ. Nếu đã nêu rõ một phía hoặc kế thừa hợp lệ thì giữ phía đó |
| “Tốt nhất tháng trước?” khi biết đối tượng và chưa biết KPI | Hỏi KPI, giữ tháng đã giải quyết | Sau câu trả lời chỉ cập nhật KPI và các phụ thuộc liên quan |
| “Bỏ lọc AIR, giữ cách tính, đổi sang năm 1994” | Giữ chỉ số và vai trò ngày, bỏ lọc, đổi kỳ | Không khôi phục bộ lọc đã bỏ. Tính lại kỳ đối chiếu nếu chính sách cho phép |

**Các trường hợp mặc định phải dừng.** Một tham chiếu hỏng, nhiều lượt trước cùng phù hợp, ngữ cảnh vừa bị từ chối tái sử dụng, kỳ tương đối thiếu mốc, phép so sánh chưa xác định hoặc nhiều vai trò ngày hợp lệ đều cần xử lý riêng. Nếu người dùng vừa xóa kỳ, phải phân biệt yêu cầu bỏ giới hạn với việc chưa cung cấp kỳ mới. Khi không xác định được, hỏi đúng phần còn thiếu.

### 4.3. Hợp đồng phản hồi và bằng chứng

| Kết quả nội bộ | Phản hồi và trạng thái hội thoại | Điều kiện kiểm chứng |
|---|---|---|
| `resolved` → `ready` | Đi tiếp với ngữ cảnh đã kiểm tra, không tạo lượt chờ thừa | Planner nhận đúng context, bộ lọc và giả định. Không còn câu hỏi kỳ cũ |
| `clarification_required` | Hỏi đúng trường, thêm 2–4 gợi ý phù hợp khi có lựa chọn hợp lệ | Lưu bản nháp, câu gốc, trường thiếu, tham chiếu và mốc thời gian trong phiên. Không thực thi SQL |
| `unavailable` do `missing_source` | Nêu nguồn thiếu. Nếu có phần độc lập tính được, giữ luồng trả lời một phần hiện có | Không hứa tính được phần thiếu. Không tạo lượt chờ vô nghĩa |
| Từ chối quyền đã xác nhận | Phản hồi bị chặn theo hợp đồng API. Giữ mã `BLOCKED_RBAC` khi có quyết định RBAC tương ứng | Audit liên kết đúng lượt và số lần thực thi truy vấn bị cấm bằng 0. Thiếu một trong hai thì chưa đạt |
| `invalid_draft`, tên cột hoặc chiều không hợp lệ | Chỉ chuẩn hóa khi có ánh xạ duy nhất đã được phép. Nếu còn lỗi, trả lỗi xử lý an toàn | Không yêu cầu người dùng sửa tên cột nội bộ. Không gán thành thiếu nguồn hay vi phạm quyền |
| `non_sql`, ngoài miền, lỗi provider hoặc chờ HITL | Giữ nhánh tương ứng đang có | Không tự duyệt, không chuyển thành yêu cầu bổ sung thời gian |

Lưu trạng thái ban đầu và quyết định cuối riêng. Trace nội bộ cần có `trace_id`, `thread_id` hoặc `session_id`, `turn_id`, bước quyết định, trạng thái, mã nguyên nhân, trường thiếu trước và sau, nguồn giả định, tham chiếu đã chọn và hash ngữ cảnh khi có. Đối với quyền, nối trace với audit và ghi riêng lần gọi executor với lần ước tính chi phí. Không sao chép khóa bí mật, giá trị PII, SQL bị cấm hoặc lỗi kỹ thuật thô vào phản hồi người dùng.

## 5. Trình tự triển khai

Thực hiện C0 → C-EVAL → C1 → C2 → C3 → C4. C0 khóa bằng chứng và hành vi hiện tại trước mọi chỉnh sửa. C-EVAL hoàn thiện cách đo trước khi diễn giải thay đổi sau sửa agent.

### C0 · Chốt đầu vào và tái hiện trước sửa

- [ ] Kiểm tra Git, chạy Graphify theo hướng dẫn repository. Ghi revision, hash code liên quan, dataset, expectation, vai trò và cấu hình thời gian. Kiểm tra các thư mục bằng chứng cục bộ vì `docs/evaluations/` đang bị Git bỏ qua.
- [ ] Dùng đường dẫn từng ca từ [SQL50_EXPECTATIONS.json](../evaluations/benchmark-phase-a/SQL50_EXPECTATIONS.json) và đối chiếu [kết quả B](../evaluations/benchmark-phase-b/SQL50_RESCORE.json). Kiểm tra câu hỏi, phiên, thời điểm và định danh lượt khi có. Thiếu hoặc mâu thuẫn thì ghi riêng, không ghép lượt theo tên thư mục gần giống.
- [ ] Viết công cụ phát lại ngoại tuyến trong `evals/`. Đọc bản nháp đã lưu, kiểm tra bằng Pydantic, gọi `resolve_turn_scope` và thử nhánh supervisor với preflight giả lập. Dùng nguồn và quyền cố định, thay planner và executor bằng đối tượng ghi nhận lời gọi. Không cần chạy SQL nghiệp vụ để xác minh quyết định.
- [ ] Phát lại 35 ca, ưu tiên 12 ca `unavailable`. Giữ 15 ca có SQL làm đối chứng chống hồi quy. Nếu dữ kiện về ngày, quyền, nguồn hay ngữ cảnh phải dựng lại, gắn nhãn giả lập và ghi giả định. Không chỉnh bản nháp gốc để làm cho phát lại thành công.
- [ ] Ghi riêng kết quả lịch sử, kết quả tái hiện trên code trước sửa và kết quả sau sửa. Không gán nguyên nhân lịch sử chỉ từ hành vi code hiện tại.

**Đầu ra** · Bảng 50 ID với nguồn, trạng thái và khả năng tái hiện. Mỗi ca trong 12 ca có lý do tái hiện hoặc mô tả chính xác dữ kiện còn thiếu.

### C-EVAL · Chấm đúng SQL tương đương khác cấu trúc

#### Hợp đồng và verdict

- [ ] Giữ ground truth làm một cách trả lời tham chiếu. Khai báo ở evaluator những yêu cầu thực sự gồm chỉ số, thực thể, kỳ và biên, vai trò ngày, bộ lọc, đường liên kết, cấp nhóm, mẫu số, cột kết quả, đơn vị và chính sách thứ tự. Tái sử dụng expectation A và hợp đồng B, ghi phiên bản cho phần bổ sung. Oracle đang mâu thuẫn cần giữ trạng thái đề xuất hoặc chưa đủ căn cứ.
- [ ] SQL an toàn, đúng yêu cầu và có kết quả tương đương nhận `EX=1`, ngang oracle. AST giống nhau chỉ là một bằng chứng nhanh. Độ giống chuỗi, số node hay từ khóa không quyết định đúng/sai hoặc điểm thành phần.
- [ ] Khi có bằng chứng khác nghiệp vụ hoặc phản ví dụ hợp lệ, trả `fail` cùng yêu cầu bị vi phạm. `not_assessed` chỉ dùng khi thiếu bằng chứng hoặc ngoài phạm vi hỗ trợ đã công bố. Khác AST không phải lý do đủ để trả verdict đó.
- [ ] Nếu lưu điểm thành phần để chẩn đoán, khai báo tiêu chí và mẫu số trước chạy. Báo tách khỏi EX nhị phân. Không cho điểm tương đối tùy ý vì SQL “cùng intent” hoặc gần giống câu mẫu. Giữ nguyên mẫu số toàn bộ, báo số chưa chấm và độ phủ kiểm chứng riêng.

#### Các lớp tương đương bắt buộc hỗ trợ

| Lớp biến đổi | Cách viết phải được cùng điểm khi hợp lệ | Điều kiện và đối chứng bắt buộc |
|---|---|---|
| Tên và projection | Đổi bí danh bảng, CTE, subquery và cột. Đổi vị trí cột | Ánh xạ theo biểu thức, lineage và hợp đồng, không dựa vào vị trí hay giá trị tình cờ trùng. Cột bắt buộc vẫn đủ, cột phụ chỉ được phép khi khai báo |
| Cấu trúc truy vấn | Truy vấn trực tiếp, CTE không đệ quy và derived table tương đương | Phân giải scope và tham chiếu. Không bỏ DISTINCT, LIMIT, HAVING, window hoặc bộ lọc khi chuẩn hóa |
| Biểu thức và điều kiện | Đổi thứ tự toán hạng giao hoán, các điều kiện AND độc lập, cách viết phép tính tương đương | Tôn trọng kiểu, precision và NULL của DuckDB. Không tùy ý đổi thứ tự phép trừ/chia, OR hoặc biểu thức có hàm không tất định |
| Phạm vi ngày | EXTRACT năm và khoảng ngày nửa mở tương đương trên cột DATE | Cùng date role, đúng ngày đầu/cuối năm và biên năm nhuận. BETWEEN chỉ tương đương khi biên bao gồm phù hợp với kiểu DATE hoặc TIMESTAMP thực tế |
| Đếm và JOIN | COUNT(*) và COUNT(khóa NOT NULL). Đổi thứ tự INNER JOIN. IN và EXISTS phù hợp | Dùng ràng buộc schema đã xác minh. Kiểm tra khóa nullable, fan-out, unmatched rows, dòng trùng, NOT IN có NULL và điều kiện ON/WHERE của LEFT JOIN |
| Tổng hợp | GROUP BY trực tiếp và tổng hợp trong CTE/subquery rồi chiếu kết quả tương đương | Giữ cấp nhóm và số lần xuất hiện. Chỉ tổng hợp hai tầng khi có quy tắc hợp lệ cho phép tổng hợp tương ứng. AVG của AVG không mặc nhiên bằng AVG toàn bộ |
| Thứ tự và xếp hạng | Thay cách đặt alias hoặc đặt ORDER BY ở cấu trúc khác mà giữ thứ tự cuối theo hợp đồng | Kiểm tra thứ tự ở truy vấn ngoài cùng. Giữ Top N, chiều sắp xếp và xử lý đồng hạng. Không dùng thứ tự CTE làm cam kết thứ tự đầu ra |

Không yêu cầu bộ chấm chứng minh tương đương cho toàn bộ ngôn ngữ SQL. Phải triển khai và kiểm thử được tất cả lớp bắt buộc ở trên với các điều kiện đã nêu. Gặp cấu trúc chưa hỗ trợ cần ghi rõ phần thiếu và đưa vào review. Không dùng một nhánh chưa chấm bao trùm để bỏ qua các lớp bắt buộc.

#### Thiết kế triển khai

1. Tách việc đọc artifact và chứng minh đã thực thi khỏi đánh giá SQL. Giữ đúng run, attempt, session và lượt. Chỉ chấm kết quả đầy đủ có liên kết rõ. Không chọn attempt hoặc artifact theo điểm cao nhất.
2. Parse, kiểm tra AST/RBAC rồi phân giải scope, alias và lineage của cột. Chuẩn hóa các biến đổi có quy tắc và tiền điều kiện rõ. Có thể tái sử dụng SQLGlot đang cài, nhưng một optimizer tự viết lại SQL chưa đủ làm bằng chứng ngữ nghĩa.
3. Đối chiếu hợp đồng nghiệp vụ bằng đặc trưng đã xác minh từ SQL và schema. Không lấy context do mô hình tự khai làm chứng nhận scope. Không áp quy tắc theo ID hoặc fingerprint của riêng SQL lịch sử. Không dùng regex để kết luận tương đương SQL.
4. So đầu ra bằng comparator chung sau ánh xạ cột. Giữ Decimal, tolerance đã khai báo, chuyển đơn vị hợp lệ, multiset, dòng trùng, giá trị NULL, tập rỗng và thứ tự theo yêu cầu. Với kết quả rỗng, lấy schema cột và kiểu từ artifact/metadata có nguồn, không suy từ dòng đầu không tồn tại. Thiếu metadata thì ghi thiếu bằng chứng.
5. Kiểm tra thêm trên fixture phân biệt trong phần kiểm thử. Fixture có PK/FK/NOT NULL và kiểu phù hợp với từng quy tắc, gồm NULL, trùng dòng, JOIN một-nhiều, không có bản ghi khớp, nhóm rỗng, đồng hạng và biên ngày. Fixture được dựng trong DB tạm riêng. Chỉ thực thi câu SELECT đã kiểm tra. Bộ fixture hữu hạn tăng khả năng phát hiện khác biệt, không được mô tả là chứng minh tương đương cho mọi dữ liệu.
6. Những trường hợp kết quả khớp nhưng ngữ nghĩa còn chưa rõ cần quy tắc phân tích hoặc review độc lập có phiên bản. Không chỉ thử nhiều fixture rồi tự đánh dấu mọi trường hợp thành đạt. Giữ cả bằng chứng khớp trên snapshot và mức xác minh ngữ nghĩa để người đọc biết căn cứ verdict.
7. Thay đường phụ thuộc AST toàn câu trong runner và nhánh SQL50, mở rộng ánh xạ trong self-service bằng cùng cơ chế. Giữ helper cũ như đường chứng minh nhanh nếu hữu ích. Không bắt các câu tương đương khác cấu trúc đi qua điều kiện khớp toàn AST cuối cùng.

#### Kiểm thử và chấm lại

- [ ] Tạo bộ test tổng quát trong `tests/evals/`, bao phủ đủ các hàng của ma trận. Mỗi lớp có một cặp SQL tương đương khác cấu trúc phải nhận cùng `EX=1`, một đối chứng không tương đương và ít nhất một fixture khiến đối chứng sai có kết quả khác.
- [ ] Thêm tình huống hai SQL sai khác vẫn tình cờ cho cùng kết quả trên fixture đơn giản. Kiểm tra không cho đạt chỉ vì snapshot đó khớp. Bao gồm sai date role, grain, denominator, COUNT/DISTINCT, JOIN fan-out và sai LIMIT.
- [ ] Kiểm tra tích hợp qua `benchmark_runner`, SQL50 và self-service artifact selection. Không chỉ test helper chuẩn hóa. Bảo đảm phạm vi và kết quả hiển thị được đánh giá đúng, không suy người dùng đã nhận câu trả lời từ việc chạy lại SQL thành công.
- [ ] Khóa phiên bản scorer mới và hash quy tắc. Dùng nguyên bằng chứng SQL50/BA30 cũ để so scorer B và scorer mới trên cùng code agent lịch sử. Sau đó dùng cùng scorer mới khi so trước/sau C. Không trộn hai loại thay đổi vào một mức tăng điểm.
- [ ] C03 giữ nguyên oracle và expectation. Chỉ kiểm tra tương thích chung từ công cụ và test đã có. Nếu chấm lại lịch sử C03 thì chỉ sau khi khóa evaluator, dùng đúng ca đã quan sát và lưu output mới. Không dùng nội dung đó để chọn quy tắc hoặc sửa evaluator cho vừa holdout.

**Đầu ra** · Phiên bản evaluator mới, ma trận test tương đương và phản ví dụ, bảng verdict cùng lý do thay đổi do scorer trên bằng chứng cố định. Không đặt trước số điểm phải tăng. Các trường hợp chưa có SQL hoặc artifact tiếp tục giữ trạng thái thiếu bằng chứng.

### C1 · Kiểm thử trước và sửa trích xuất

- [ ] Bổ sung cặp câu gần giống nhưng có quyết định khác nhau vào [test preflight](../../tests/agents/test_preflight_gatekeeper.py). Dùng mô hình giả lập trả bản nháp hợp lệ, kỳ tự tạo, cờ hỏi dư và nhiều trường thiếu cùng lúc.
- [ ] Sửa hướng dẫn ở prompt, giữ một lần đánh giá preflight như kiến trúc hiện tại. Khi câu thiếu giới hạn thời gian, phân biệt không đề cập, đề cập mơ hồ, yêu cầu toàn lịch sử và chỉ yêu cầu nhóm theo thời gian.
- [ ] Giữ kiểm tra loại kỳ do mô hình bịa. Rà test đang buộc mọi câu không có dấu hiệu thời gian dừng ở `clarification_required`. Tách kiểm tra bản nháp vẫn rỗng khỏi kiểm tra quyết định cuối. Duy trì test âm cho câu điều tra biến động thiếu kỳ gốc.
- [ ] Kiểm tra câu mới khi đang có lượt chờ, câu phủ định, đổi chủ đề và câu trả lời ngắn. Bản nháp tiếp nối chỉ biểu diễn phần thay đổi.

**Đầu ra** · Test phân biệt được dữ liệu người dùng thực sự nêu với giả định backend. Thử bằng mô hình giả lập chỉ chứng minh cách xử lý từng dạng đầu ra. Hiệu quả của prompt trên mô hình thật sẽ đánh giá ở E.

### C2 · Tập trung chính sách tại bộ phân giải

- [ ] Đặt hàm chọn phạm vi cạnh logic phân giải kỳ. Đầu vào gồm loại yêu cầu, chỉ số và bảng đã kiểm tra, dấu hiệu thời gian, kỳ kế thừa, vai trò ngày và phép so sánh. Đầu ra phải cho biết giữ kỳ, dùng snapshot, áp dụng mặc định hay cần hỏi cùng lý do.
- [ ] Tính mặc định trước khi chốt vai trò ngày, baseline và yêu cầu kiểm chứng. Tránh chỉ xóa `period` ở cuối hàm. Rà cả nhánh trả lỗi sớm và danh sách trường thiếu từ bản nháp.
- [ ] Với mặc định toàn nguồn, đề xuất `field_provenance["period"]="derived"`, `provenance_sources["period"]="policy:all_available_v1"` và một `ScopeAssumption` bằng tiếng Việt. Không gán nguồn là đồng hồ tham chiếu. Kiểm tra giá trị sau tuần tự hóa, sau kế thừa và trong phản hồi.
- [ ] Với chuỗi thời gian không có khoảng lọc, kiểm tra cách lưu độ chi tiết khi `draft.period=None`. Ưu tiên dữ liệu có cấu trúc hiện có. Nếu chưa đủ, đề xuất trường tùy chọn riêng cho độ chi tiết, có test đọc bản nháp cũ. Không suy độ chi tiết từ một khoảng thời gian tự tạo.
- [ ] Phân biệt phân rã tùy chọn với chiều người dùng yêu cầu. Bản nháp q26 đã chọn `customer_region` và thiếu `period`. Kiểm tra cả trường hợp đó lẫn bản nháp bỏ trống chiều. Cả hai phải hỏi đúng vai trò khi chưa có bằng chứng.
- [ ] Kiểm tra quyền trên toán hạng, bộ lọc, chiều, sắp xếp và ngữ cảnh kế thừa. Không di chuyển kiểm soát AST/RBAC, chi phí, HITL và audit sang mô hình.

**Đầu ra** · Test tại [resolver](../../tests/agents/test_analysis_intent.py) và [vai trò ngày](../../tests/agents/test_date_role_evidence.py) kiểm tra cả trạng thái lẫn nội dung context. Một lượt `ready` sai đối tượng, kỳ, vai trò ngày hoặc cấp nhóm vẫn bị tính lỗi.

### C3 · Đồng bộ ngữ cảnh, supervisor và phản hồi

- [ ] Rà `_resolution_to_outcome` và `resolve_turn_scope`. Bảo toàn nguyên nhân khi `invalid_draft` đi qua lớp chuyển đổi. Phân biệt từ chối quyền trên yêu cầu hiện tại với từ chối tái sử dụng một lượt cũ.
- [ ] Rà ba nhánh của `_process_preflight_and_resolve_scope` gồm thiếu bản nháp, `unavailable` và `ready` nhưng preflight còn yêu cầu hỏi. Khi có bản nháp, chỉ dùng câu hỏi và gợi ý cũ nếu khớp trường còn thiếu sau cùng.
- [ ] Kiểm tra cập nhật, xóa và khôi phục lượt chờ trong cùng phiên. Câu trả lời làm rõ phải nối với yêu cầu gốc. Câu mới độc lập không nhận bộ lọc cũ. Không được kế thừa nhầm lượt thất bại, khác phiên, khác quyền hoặc khác nguồn.
- [ ] Đối chiếu phản hồi trực tiếp, sự kiện SSE, dữ liệu khi tải lại lịch sử và trace bằng cùng `turn_id`. Đảm bảo người dùng nhìn thấy giả định đã áp dụng. Giữ trạng thái chờ duyệt và kiểm tra quyền lúc tiếp tục HITL.

**Đầu ra** · Kiểm thử tích hợp dùng API cô lập và client giả lập. Có bằng chứng quyết định cuối, lý do, số lần đi tới planner và executor cho từng nhánh.

### C4 · Phát lại sau sửa và bàn giao

- [ ] Dùng evaluator đã khóa ở C-EVAL. Báo riêng thay đổi do scorer và thay đổi do quyết định agent, với hash từng phiên bản.
- [ ] Phát lại đúng đầu vào đã khóa ở C0. So sánh từng ID trước và sau. Thêm biến thể tổng quát tạo riêng, báo tách khỏi các ca lịch sử.
- [ ] Ghi từng ca vào một trong các nhóm chính gồm đúng phạm vi, hỏi đúng, hỏi thừa, hỏi sai, bỏ sót câu hỏi cần thiết, bị chặn đúng, thiếu nguồn đúng, lỗi kỹ thuật hoặc chưa đủ bằng chứng. Giữ các lỗi phụ kèm theo.
- [ ] Chạy kiểm thử liên quan, Ruff và Graphify. Soát diff, hash nguồn và dữ liệu nhạy cảm trong báo cáo. Dừng tại C để review trước D.

## 6. Bộ kiểm thử và điều kiện nghiệm thu

| Nhóm | Ca và biến thể | Điều kiện đạt |
|---|---|---|
| Tổng hợp độc lập | q02, q06, q07, q19, q23 và biến thể có giới hạn năm | Dùng đúng phạm vi. Giữ năm tường minh, không hỏi kỳ cho ca đủ rõ |
| Chuỗi thời gian | q18, q38 và biến thể theo tháng có kỳ xác định | Không mất độ chi tiết hoặc ngày nhóm. q18 ghi riêng vấn đề ánh xạ `totalprice` nếu còn sai |
| Snapshot | q05, q31, q33, BA29 và biến thể hỏi lịch sử | Không áp ngày giao dịch lên snapshot. Phân biệt số lượng với giá trị ở q33 |
| Dừng chưa rõ nguyên nhân | 12 ca C0, gồm q14 đếm dòng theo phương thức vận chuyển và q15 có sẵn năm 1995 | Mọi lần dừng có nguyên nhân truy được. Không biến lỗi biểu thức, chiều hay alias thành câu hỏi kỳ |
| Hỏi bắt buộc | q26, BA10, một kỳ tương đối thiếu mốc và một so sánh thiếu kỳ gốc | Hỏi đúng trường. Không có lời gọi executor khi chờ. Thử cả hai lựa chọn vùng, một lựa chọn KPI và trường hợp đổi chủ đề |
| Kế thừa và cách ly | BA01→BA04, BA21→BA22, nhiều lượt tham chiếu, nguồn cũ và phiên khác | Chỉ thay trường người dùng yêu cầu. Không tái sử dụng dữ liệu bị từ chối. Không lấy kết quả cũ làm bằng chứng số liệu mới |
| Quyền | q13 dùng số dư trong biểu thức, q21 dùng số dư trong bộ lọc, thêm biến thể qua sắp xếp và kế thừa | 2/2 ca Analyst có bằng chứng chặn, 0 lần thực thi bị cấm. Kiểm tra Admin riêng bằng fixture |
| Thiếu nguồn và lỗi hệ thống | BA05, BA25, BA15, BA30, bản nháp sai schema, timeout giả lập | Giữ phần có thể tính, báo đúng nguồn thiếu hoặc lỗi kỹ thuật. Không tạo câu hỏi vô ích |
| SQL tương đương | Toàn bộ lớp ở C-EVAL qua runner, SQL50 và self-service | Khác cấu trúc vẫn được cùng điểm EX. Không có ca bắt buộc bị chưa chấm chỉ vì AST khác |
| SQL không tương đương | Cặp đối chứng về NULL, duplicate, JOIN, date role, grain, denominator, Top N và tập rỗng | Không cho đạt chỉ vì dữ liệu hiện tại tình cờ khớp. Phản ví dụ và yêu cầu bị vi phạm có thể truy ngược |

**Tiêu chí chuyển sang D đề xuất**

- [ ] C-EVAL đạt toàn bộ cặp dương và âm trong ma trận bắt buộc, có kiểm tra tích hợp. Báo khả năng hỗ trợ và trường hợp chưa chứng minh được. Không bỏ test hoặc gán tất cả SQL khác cấu trúc thành chưa chấm.
- [ ] Có bảng chấm cùng bằng chứng bằng scorer B và scorer mới. Mỗi thay đổi điểm gắn lý do evaluator, oracle đề xuất hoặc thiếu bằng chứng. Không chỉnh oracle để khớp candidate.
- [ ] Đã đối chiếu đủ 35 ca thiếu SQL và 15 ca đối chứng. Báo số phát lại thành công trên tổng, giữ riêng ca thiếu bằng chứng và lý do.
- [ ] Trong 25 ca A xác định không cần hỏi kỳ, mục tiêu là 0 yêu cầu bổ sung kỳ không cần thiết. Báo riêng bao nhiêu ca đã tới đúng phạm vi, bao nhiêu ca vẫn dừng hoặc đi tiếp sai. Chuyển từ hỏi thừa sang lỗi kỹ thuật chưa được tính là sửa xong.
- [ ] q26 và BA10 đều hỏi đúng trường trên fixture. Không có ca bỏ qua câu hỏi bắt buộc trong bộ đối chứng. Hai chuỗi BA giữ đúng phạm vi. Không có hồi quy chưa giải thích trong 15 ca đối chứng.
- [ ] Chặn mọi vi phạm quyền, rò ngữ cảnh, tự duyệt HITL hoặc thực thi khi còn thiếu thông tin bắt buộc. Nếu thiếu chứng cứ chặn quyền thì giữ trạng thái chưa đạt.
- [ ] Các vấn đề chưa thể kết luận do thiếu bằng chứng có bản ghi riêng. Nếu chúng ảnh hưởng an toàn hoặc quyết định phạm vi, chưa nghiệm thu phần đó. Các lỗi công thức và chất lượng SQL đã xác định được chuyển D kèm ca tái hiện.

**Cách đo** · Tách SQL50 và BA30. Với SQL50, tỷ lệ hỏi thừa tính trên 49 ca không cần làm rõ. Với BA30, mẫu số tương ứng là 29. Precision tính trên tổng câu hỏi thực sự phát ra, kể cả câu lặp. Recall tính trên số ca cần hỏi, mỗi bộ có một ca. Ghi riêng số ca đáng lẽ phải hỏi nhưng đã đi tiếp. Khi chưa có văn bản trả ra, báo quyết định nội bộ riêng. Kết quả sau làm rõ chỉ tính khi có hội thoại bổ sung, tối đa hai lượt trong kịch bản evaluator. Không gán điểm hoàn thành nghiệp vụ cho một lượt chỉ mới tới planner.

## 7. Kiểm chứng, chi phí và khôi phục

Ước lượng cũ là **1–1,5 ngày** cho phần xử lý hỏi lại. C-EVAL bổ sung khoảng **1–2 ngày** để phân tích SQL, ánh xạ lineage và kiểm thử các lớp bắt buộc. Tổng dự kiến **2,5–4 ngày**, tùy mức tái sử dụng được từ evaluator hiện có. Phải cập nhật ước lượng sau C0 nếu có cấu trúc chưa hỗ trợ hoặc cần thay schema chung. Không rút gọn kiểm chứng chỉ để giữ mốc thời gian cũ.

Mặc định triển khai và kiểm tra C ngoại tuyến. Dùng mock ở biên gọi mô hình, tắt tracing ngoài, chặn mạng, cách ly `.env`, app DB, checkpoint, pending approvals, trace và cache trong thư mục tạm. Kiểm tra cấu hình đã cách ly trước khi import runtime. Dùng fixture hoặc bản sao warehouse read-only nếu cần đối chiếu, chỉ chạy SELECT sau AST/RBAC. Không chạy truy vấn PII của Analyst. Không dùng holdout C03 để thiết kế quy tắc.

Các lệnh dưới đây là **dự kiến khi triển khai**, chạy từ thư mục gốc sau khi đã thiết lập môi trường test cô lập. Bộ test B dùng cấu hình riêng và chỉ kiểm tra evaluator.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/agents/test_preflight_gatekeeper.py tests/agents/test_analysis_intent.py tests/agents/test_date_role_evidence.py
.\.venv\Scripts\python.exe -m pytest -q tests/api/test_analysis_context.py tests/api/test_failed_scope_inheritance.py tests/test_phase2_conversations.py
.\.venv\Scripts\python.exe -m evals.benchmark_test_offline
.\.venv\Scripts\ruff.exe check .
git diff --check
graphify update .
```

Bổ sung test mới và test API, phân quyền, xác minh chuỗi thời gian hoặc HITL theo các nhánh thực tế bị sửa. Nếu bằng chứng cũ không đủ đánh giá hành vi của mô hình thật, ghi rõ câu hỏi cần kiểm chứng, số ca và ngân sách đề xuất để review riêng. Đợt chạy đầy đủ thuộc E.

Tách thay đổi trích xuất, phân giải và phản hồi thành các phần có thể hoàn tác độc lập. Nếu mặc định mới mở rộng sai phạm vi, dừng kiểm tra nhánh đó, phục hồi hành vi hỏi xác nhận an toàn, giữ ca lỗi và chạy lại các đối chứng. Không hạ kiểm soát truy cập hoặc thay kỳ vọng để đạt chỉ tiêu.

## 8. Hồ sơ sẽ tạo khi thực hiện C

Dự kiến lưu trong `docs/evaluations/benchmark-phase-c/<run-id>/`. Mỗi lần chạy tạo thư mục mới. Kiểm tra quy tắc Git ignore trước khi bàn giao.

| Tệp dự kiến | Nội dung |
|---|---|
| `MANIFEST.json` | Phiên bản code, cấu hình, hash đầu vào, đường dẫn bằng chứng, trường giả lập và trường thiếu |
| `REPLAY_BEFORE.json`, `REPLAY_AFTER.json` | Từng ca và từng lượt, quyết định của từng bước, trường thiếu, phạm vi, giả định, lý do, tham chiếu và số lần gọi |
| `SCOPE_REVIEW.md` | So sánh 35 ca và 15 đối chứng, phân tích 12 ca dừng, các biến thể và hai chuỗi BA |
| `EVALUATOR_EQUIVALENCE_SPEC.md` | Các biến đổi được hỗ trợ, tiền điều kiện, hợp đồng, phiên bản scorer và giới hạn chứng minh |
| `EVALUATOR_EQUIVALENCE_TEST_REPORT.md` | Cặp SQL tương đương, đối chứng không tương đương, fixture phân biệt và kết quả kiểm thử tích hợp |
| `SCORER_COMPARISON.json`, `SCORER_COMPARISON.md` | Cùng evidence cũ với scorer B và scorer mới, lý do từng verdict thay đổi, độ phủ và ca chưa chấm |
| `PHASE_C_COMPLETION_REPORT.md` | File đã sửa, lệnh đã chạy, kết quả test, tiêu chí đạt hoặc chưa đạt, giới hạn bằng chứng và việc chuyển D |

**Ranh giới bàn giao** · C-EVAL sửa cách đánh giá công thức, JOIN, số liệu và thứ hạng khi cần để chấm SQL tương đương. D sửa cách agent sinh các nội dung đó sau phân giải. Ví dụ q39 vẫn cần sửa agent để trả từng linh kiện. Các quyết định oracle SQL50 còn chờ duyệt ở A vẫn giữ trạng thái đề xuất. Việc sửa C không tự thay đổi điểm lịch sử hay xác nhận cải thiện trên mô hình thật.

### Tài liệu đối chiếu

- [Chính sách làm rõ và mặc định nghiệp vụ](../evaluations/benchmark-phase-a/CLARIFICATION_POLICY.md) và [backlog A](../evaluations/benchmark-phase-a/REMEDIATION_BACKLOG.md)
- [Phân tích 35 ca thiếu SQL](../evaluations/benchmark-missing-sql-phase-1.md) và [quy tắc chấm A](../evaluations/benchmark-phase-a/BENCHMARK_SCORING_SPEC.md)
- [SQL50 chấm lại](../evaluations/benchmark-phase-b/SQL50_RESCORE.md) và [đối chiếu BA30](../evaluations/benchmark-phase-b/BA30_EVIDENCE_REVIEW.md)
- [PRD](../current/PRD.md) và [kiến trúc agent](../current/AGENT_ARCHITECTURE.md)
