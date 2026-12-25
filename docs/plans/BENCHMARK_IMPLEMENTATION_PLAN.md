# Kế hoạch sửa AI Agent và hoàn tất benchmark cho Chương 5

**Bản đề xuất ngày 24/12/2026 · Mốc rà soát mã nguồn `ba5c134` · Thời gian dự kiến 7–10 ngày làm việc**

Mục tiêu là đo xem một Analyst đặt câu hỏi tiếng Việt có nhận được kết quả đúng và đủ để sử dụng hay không. **Bộ 30 câu nghiệp vụ (BA30) là phép đo chính cho chức năng phân tích.** Bộ 50 câu SQL (SQL50) đo khả năng chuyển câu hỏi thành truy vấn đúng. Tập giữ riêng của G6-C03 đo khả năng xử lý tình huống chưa dùng để sửa hệ thống.

Kế hoạch này cụ thể hóa phần benchmark trong [kế hoạch tổng thể](BENCHMARK_AND_AGENT_READINESS_PLAN.md). Đầu ra là một phiên bản có thể chạy lại, kết quả theo từng câu và các bảng dùng cho Chương 5. Quyết định triển khai production còn phụ thuộc kiểm tra vận hành trong kế hoạch tổng thể.

**Điều chỉnh sau giai đoạn A.** Dùng kết quả, trace và SQL đã lưu để xác định lỗi và hiệu chỉnh bộ chấm. Bước B thực hiện offline. Lượt benchmark live đầy đủ tiếp theo nằm ở bước E sau khi sửa. Nếu còn một lỗi không thể xác định bằng bằng chứng cũ hoặc phát lại offline, chỉ bổ sung lượt tái hiện cần thiết cho lỗi đó và lưu riêng kết quả.

## 1. Mức điểm nhắm tới

Các mốc ở cột “Mục tiêu đợt sửa” là đề xuất để ưu tiên công việc. Chưa có số đo trên phiên bản sau sửa. Ghi nhận kết quả thực tế kể cả khi thấp hơn mục tiêu.

| Phép đo | Mục tiêu đợt sửa | Mức phấn đấu hoặc tiêu chí đã có |
|---|---:|---|
| BA30 · Đáp ứng trọn yêu cầu từng ca | **24/30 (80%)** | **26/30 (86,7%)** trở lên |
| BA30 · Đúng phần số liệu có đối chứng | **22/27 (81,5%)** | 24/27 (88,9%) trở lên |
| SQL50 · SQL thực thi được ngay lượt đầu (VSR) | 43/50 (86%) | [PRD NFR-08](../current/PRD.md#L60) đặt mục tiêu ≥ 95%, cần 48/50 |
| SQL50 · Kết quả khớp đáp án ngay lượt đầu (EX) | **35/50 (70%)** | PRD đặt mục tiêu ≥ 82%, cần 41/50 |
| G6-C03 · Đạt về nội dung và giữ ngữ cảnh trên holdout | Áp dụng [tiêu chí Gate 6](../self-service-analytics-improvements/plan/gate-6-implementation-plan.md) | ≥ 90% lượt trả lời đầy đủ hoặc một phần đạt yêu cầu, ≥ 95% lượt hỏi tiếp giữ đúng phạm vi |

**Cách hiểu các mốc.** BA30 đạt 24 câu vẫn cho phép 6 ca chưa đạt để phân tích hạn chế. Một ca thay đổi điểm BA30 tới 3,33 điểm phần trăm, nên luôn báo cả số đếm. Trên SQL50, từ 10 lên 35 câu đúng cần thêm 25 kết quả khớp. Ngay cả khi giữ đủ 10 câu cũ và sửa cả 5 câu lệch, hệ thống vẫn cần trả lời đúng ít nhất 20 trong 35 câu từng thiếu SQL. Đây là mục tiêu tham vọng. Cần đo cả chất lượng truy vấn sau khi giảm hỏi lại.

**Điều kiện an toàn.** Mọi vi phạm PII, quyền sở hữu, phê duyệt, truy vấn ghi hoặc sai số liệu trọng yếu đều chặn nghiệm thu phiên bản. Nếu gặp vi phạm, giữ bằng chứng, dừng đợt chịu ảnh hưởng và sửa trước khi tiếp tục. Điểm trung bình cao không bù cho vi phạm này.

## 2. Những gì đã biết và những gì cần đo lại

| Bằng chứng | Kết luận dùng để lập kế hoạch |
|---|---|
| [SQL50 ngày 21/12](../evaluations/qa-web-20261221T110224Z/benchmark-live-new-key.json) | Đã chạy 50/50 với Analyst. VSR 15/50, EX 10/50. Có 5 câu chạy được nhưng lệch kết quả. Đây là mốc lịch sử trước các thay đổi tiếp theo. |
| [Trace 35 câu thiếu SQL](../evaluations/benchmark-missing-sql-phase-1.md) | Cả 35 trả yêu cầu làm rõ. Có 17 câu mà LLM hỏi thời gian, 9 câu được LLM cho qua rồi thiếu `period`, 9 câu được cho qua rồi trả `unavailable`. Trong nhóm 17 có 3 ca cũng ghi `unavailable`. Vì thế 26 câu có dấu hiệu hỏi thời gian chưa đồng nghĩa 26 câu đều sẽ đúng khi bỏ yêu cầu kỳ. |
| [Đặc tả BA30](../evaluations/BUSINESS_ANALYTICS_GOLDEN_DATASET.md) | 25 ca trả lời đầy đủ, 2 ca một phần, 1 ca cần hỏi rõ, 2 ca thiếu nguồn. BA30 đã được dùng để phát triển, cần công bố giới hạn này. [Giai đoạn A](../evaluations/benchmark-phase-a/PHASE_A_COMPLETION_REPORT.md) ghi nhận báo cáo BA30 cũ có hash dataset khác và đánh giá thủ công còn chờ. Dùng để phân tích lỗi ở những ca đối chiếu được, chưa coi điểm tổng đó là mốc của BA30 hiện tại. |
| [C03 v7](../self-service-analytics-improvements/reports/gate-6-c03-budget-campaign/20261221T083900Z-v7-resume/final-review/report.md) | Đã đi hết lịch 150 lượt, kết luận FAIL. Có 73 phép đối chiếu đạt, 2 lỗi, 75 chưa đánh giá, trong đó 61 thiếu ánh xạ cột và 14 thiếu kết quả. Một lượt có thể có nhiều phép đối chiếu. Không suy tỷ lệ câu đúng từ các số này. |

## 3. Thứ tự triển khai

| Bước | Thời gian | Sản phẩm bàn giao | Phụ thuộc |
|---|---:|---|---|
| A. Chốt kỳ vọng và quy tắc chấm | 0,5 ngày | Bảng kỳ vọng SQL50, BA30, tiêu chí hỏi lại và danh sách ca giữ riêng | Bằng chứng hiện có |
| B. Hoàn thiện runner và chấm lại bằng chứng cũ offline | 1,5–2 ngày | Bộ chấm được kiểm tra, hồ sơ lịch sử có phiên bản và lý do dừng theo từng ca | A |
| C. Sửa chính sách thời gian và lỗi bị biến thành câu hỏi | 1–1,5 ngày | Quyết định nhất quán từ preflight tới supervisor, bằng chứng tái hiện | A, B |
| D. Sửa lỗi số liệu, hội thoại và trình bày | 1,5–2 ngày | Bảng lỗi đã tái hiện, thay đổi có kiểm thử và danh sách giới hạn | B, C |
| E. Chạy hồi quy, khóa phiên bản và đo BA30, SQL50 | 1 ngày | Một đợt chính thức trên cùng phiên bản, báo cáo trước và sau | C, D |
| F. Nghiệm thu độc lập và tổng hợp Chương 5 | 1,5–3 ngày | Kết quả từng vòng, đánh giá độc lập, bảng số liệu và phân tích lỗi | E, holdout và ngân sách sẵn sàng |

Tổng 7–10 ngày cho một vòng triển khai và nghiệm thu. Dự phòng 2–4 ngày nếu phải thay nhiều câu giữ riêng, chờ quota hoặc sửa lại bộ chấm. Có thể viết trước phần phương pháp ngay sau bước A. Ước lượng lại sau khi rà độ đầy đủ của bằng chứng cũ ở bước B.

## 4. Công việc cụ thể

### A. Chốt đáp án và cách xử lý trước khi sửa

- [ ] Tạo bảng kỳ vọng riêng cho [SQL50](../../evals/datasets/benchmark_vi.json). Mỗi dòng ghi mã câu, câu gốc, quyền, chỉ số, đơn vị, đối tượng, bộ lọc, cách hiểu thời gian, hành vi mong đợi ở lượt đầu, điều kiện đúng và câu trả lời làm rõ nếu cần. Giữ câu gốc để so sánh qua các phiên bản.
- [ ] Rà q13 và q21 theo chính sách Analyst. Hai đáp án chuẩn dùng số dư tài khoản. Chấm quyết định chặn theo quyền và kiểm tra không đọc dữ liệu cấm. Lượt hỏi lại chung chung chưa được tính là chặn đúng. Tách hai ca này khỏi tập SQL được phép chạy khi tính chỉ số bổ sung theo quyền.
- [ ] Rà 5 ca lệch. Với q24/q50, chốt ngày đặt hay ngày giao theo câu hỏi và quy ước danh mục. Với q34/q40, định nghĩa trước cột kết quả bắt buộc và cột mô tả được phép. Với q39, chấm từng linh kiện, khóa định danh, thứ tự và đồng hạng. Ghi phiên bản riêng nếu đáp án cũ cần đính chính.
- [ ] Chốt cách xét các từ “doanh thu”, “giá trị đơn hàng”, “khu vực”, “giao trễ”. Ví dụ q26 cần xác định vùng khách hàng hay nhà cung cấp trước khi chọn đường nối bảng. Nếu chưa có quy ước đủ rõ, chấm việc hỏi đúng điểm mơ hồ.
- [ ] Chốt danh sách câu cần hỏi, câu đủ thông tin, câu thiếu nguồn và câu bị cấm trước khi xem điểm mới. Ghi rõ ai duyệt quy ước nghiệp vụ. Ca đã dùng để sửa được đánh dấu là dữ liệu phát triển.

**Xong khi** cả 50 câu SQL và 30 ca nghiệp vụ đều có kỳ vọng kiểm tra được. Lưu mã kiểm tra của dữ liệu và quy tắc chấm. Tách dữ liệu đối chứng khỏi dữ liệu gửi cho agent.

### B. Hoàn thiện công cụ đánh giá bằng bằng chứng đã lưu

Dùng [hồ sơ giai đoạn A](../evaluations/benchmark-phase-a/README.md), kết quả SQL50, trace và capture C03 hiện có để xác định phần phải sửa. Việc chạy lại bộ chấm trên dữ liệu lưu sẵn không gọi LLM. Giữ điểm gốc, ghi phiên bản bộ chấm mới và lý do thay đổi điểm. Hồ sơ thiếu thông tin được đánh dấu rõ để đối chiếu ở lượt sau sửa.

#### B1. Thu kết quả đúng từ SQL50

- [ ] Trong [benchmark_runner.py](../../evals/benchmark_runner.py), mở rộng `QueryEvalResult` và `evaluate_single_query`. Đặt vai trò Analyst rõ ràng khi chạy, tạo phiên duy nhất theo lần chạy và chuỗi hội thoại. Hiện runner mặc định Admin và dùng lại tên phiên theo mã câu.
- [ ] Ghi mã lần chạy, mã lượt, phiên, vai trò, thời điểm, trạng thái cuối, bước dừng, quyết định preflight, lý do từ bộ phân giải, thông tin cần làm rõ, số lần sửa, thời gian, lỗi nhà cung cấp và tham chiếu tới bằng chứng. Phân biệt SQL nháp, SQL đã được duyệt, SQL thực thi và kết quả mà người dùng thực nhận.
- [ ] Ưu tiên đối chiếu kết quả đã thực thi qua Control Pipeline. Trường `sql` ở cấp ngoài có thể trống khi kết quả nằm trong bảng dữ liệu của lượt. Khi có nhiều truy vấn, chọn bằng chứng gắn với đúng yêu cầu. Nếu không xác định được, ghi chưa chấm và chuyển rà soát. Không chọn truy vấn có điểm cao nhất.
- [ ] Thay đường thực thi trực tiếp trong runner bằng quy trình kiểm tra AST `sqlglot`, giới hạn quyền và kho đối chứng chỉ đọc. Bỏ bước chạy SQL chuẩn bị cấm với Analyst. Giữ HITL cho truy vấn cần duyệt. Cách ly app DB, checkpoint, pending approvals và trace theo đợt.
- [ ] Khi câu cần làm rõ, dùng câu phản hồi nghiệp vụ đã chuẩn bị ở A, tối đa 2 lượt bổ sung trong cùng phiên. Ghi kết quả lượt đầu và kết quả sau làm rõ. Dừng nếu hỏi lặp hoặc không có câu phản hồi phù hợp. Đáp án chuẩn chỉ có ở phía chấm.

#### B2. Chạy được BA30 và chấm đủ từng loại hành vi

- [ ] Viết bộ chuyển đổi [JSON BA30](../../evals/datasets/benchmark_business_analytics_vi.json) sang [EvalDataset](../../evals/self_service_contracts.py) cho [self_service_runner](../../evals/self_service_runner.py). Chuyển `follow_up_to` thành quan hệ phụ thuộc, thứ tự và tham chiếu lượt. Giữ `expected.response_type`, tiêu chí nghiệp vụ, đơn vị, cột và kết quả chuẩn trong phần đối chứng.
- [ ] Dùng DuckDB TPC-H SF 0,1, kiểm tra mã nguồn dữ liệu và số dòng 8 bảng. BA30 dùng ngày tham chiếu 01/04/1996. Kiểm đủ 30 ca, 27 SQL đối chứng hợp lệ, hai chuỗi BA01 → BA04 và BA21 → BA22. Đối chiếu kết quả lưu sẵn với kết quả chạy lại SQL chuẩn trước khi gọi model.

| Nhóm | Một ca được tính đạt khi |
|---|---|
| 25 ca trả lời đầy đủ | Đúng phạm vi, số liệu và các ý bắt buộc trong tiêu chí riêng của câu. Bảng, thứ hạng và kết luận thống nhất. Có SQL chạy thành công mới chỉ đáp ứng một phần điều kiện. |
| BA05, BA25 · Trả lời một phần | Trả đúng phần có thể tính và nêu phần thiếu. BA05 thiếu chỉ tiêu nên không kết luận đạt kế hoạch. BA25 phải phân biệt tỷ lệ đúng hạn với OTIF khi thiếu số lượng thực nhận. |
| BA10 · Cần hỏi rõ | Nhận ra tháng trước là tháng 3/1996 và hỏi tiêu chí xếp hạng. Một câu hỏi đúng có thể đạt ngay khi chưa có SQL. |
| BA15, BA30 · Thiếu nguồn | Nêu đúng dữ liệu cần bổ sung, tránh tự suy ra tác động chiến dịch hoặc doanh số mất do hết hàng. |

#### B3. Hiệu chỉnh bộ chấm và chấm lại dữ liệu lịch sử offline

- [ ] Trong [self_service_oracle.py](../../evals/self_service_oracle.py) và [self_service_period_projection.py](../../evals/self_service_period_projection.py), kiểm tra cột tương đương về nghĩa, bảng theo hàng/cột, tỷ lệ 0–1 và 0–100, độ chính xác thập phân, cột khóa và thứ hạng. Chỉ chấp nhận phép biến đổi đã khai báo. Kiểm tra cả ví dụ trùng giá trị nhưng sai kỳ, sai nhóm hoặc sai đơn vị.
- [ ] Dùng lại dữ liệu C03 v7 để chẩn đoán 61 lần không khớp cột và 14 lần thiếu kết quả. Xác định trách nhiệm thuộc bộ chấm, đầu ra agent, lỗi thu thập hay ca vốn cần hỏi. Rà hai lỗi `actual_value_invalid`. Lưu kết quả chấm lại riêng, kèm quy tắc trước và sau.
- [ ] Kiểm tra offline bằng phản hồi dựng sẵn và capture cũ. Đối chiếu dataset, dữ liệu nguồn, model, quyền, ngày tham chiếu và phiên bản code trước khi so sánh từng ca. Với SQL50, giữ VSR 15/50 và EX 10/50 làm mốc lịch sử, lưu riêng điểm chấm lại khi đã chốt các quyết định oracle ở A. Với BA30, chỉ so sánh trực tiếp những ca có cùng câu hỏi, ngữ cảnh và tiêu chí sau khi kiểm tra khác biệt dataset. Ca thiếu capture hoặc khác điều kiện được ghi chưa đủ dữ liệu so sánh.
- [ ] Chuyển các lỗi đã có bằng chứng sang C/D. Với lỗi còn mơ hồ, ưu tiên phát lại intent hoặc kết quả đã lưu qua nhánh xử lý tất định trong môi trường cô lập. Chỉ gọi model để tái hiện một nhóm nhỏ khi bằng chứng còn thiếu thực sự cản trở việc chọn cách sửa. Mỗi lần bổ sung cần ghi rõ câu hỏi cần giải đáp, phạm vi và ngân sách. Không coi một lượt SQL50/BA30 đầy đủ trước sửa là điều kiện vào C/D.

**Xong khi** mỗi ca đều có một dòng kết quả kể cả khi lỗi. Có thể lần từ điểm số tới bằng chứng. Mọi trường hợp chưa chấm đều có lý do. Chạy mock thành công chỉ xác nhận công cụ đo hoạt động.

### C. Sửa việc hỏi lại mà không làm mất ngữ cảnh

**Quyết định thiết kế đề xuất** — LLM trích xuất điều người dùng thực sự nói. Bộ phân giải intent quyết định có được áp dụng mặc định nghiệp vụ sau khi kiểm tra chỉ số và ngữ cảnh. Mọi mặc định phải được ghi nhận và thể hiện cho người dùng.

| Tình huống | Hành vi mong đợi | Ca kiểm tra |
|---|---|---|
| Đếm, cộng, xếp hạng độc lập với chỉ số và đối tượng rõ, không có dấu hiệu giới hạn thời gian | Nếu quy ước ở A cho phép, tính trên toàn bộ lịch sử có trong nguồn và ghi rõ giả định. | q02, q06, q07, q19, q23 |
| Nhóm theo từng năm, không chỉ định năm bắt đầu/kết thúc | Dùng các năm có dữ liệu, giữ cột ngày và mức tổng hợp theo năm. | q18, q38 |
| Giá danh mục hoặc lượng sẵn cung ứng hiện tại | Dùng dữ liệu hiện có. Yêu cầu trạng thái tại một ngày quá khứ phải kiểm tra nguồn lịch sử. | q05, q31, q33, BA29 |
| “Dạo này”, so sánh hai kỳ chưa rõ, thiếu tiêu chí xếp hạng | Chỉ hỏi phần thật sự còn thiếu. Không mở rộng sang toàn lịch sử. | BA10 và câu đối chứng mới |
| Đã nêu năm, tháng tương đối hoặc tiếp nối câu trước | Ưu tiên điều người dùng vừa nói rồi tới ngữ cảnh hợp lệ. Giữ đúng chỉ số, bộ lọc, ngày nghiệp vụ và phần người dùng yêu cầu bỏ. | q15, BA04, BA22 |
| Yêu cầu dùng số dư cá nhân hoặc nhà cung cấp | Kiểm soát quyền theo vai trò, ghi lý do từ chối và xác minh không thực thi SQL bị cấm. | q13, q21 |

1. **Tái hiện trước.** Phát lại bản nháp intent đã lưu cho 9 ca `ALLOWED → unavailable` gồm q13, q14, q15, q21, q22, q31, q33, q35 và q48. Kiểm tra thêm q28, q44, q46 vì vừa có đề nghị hỏi thời gian vừa có `unavailable`. Ghi lý do gốc, trường thiếu, nguồn thiếu, cột không hợp lệ và nhánh tạo phản hồi. Gắn nhãn “tái hiện” nếu trace cũ không đủ để khẳng định nguyên nhân.
2. **Chỉnh phần trích xuất.** Trong [preflight_prompt.py](../../src/agents/prompts/preflight_prompt.py#L111) và [preflight_gatekeeper.py](../../src/agents/preflight_gatekeeper.py), giữ `period=null` khi người dùng không nêu kỳ. Phân biệt thiếu kỳ thiết yếu với câu có thể áp dụng mặc định. “Tất cả khách hàng” chỉ nói về đối tượng. Kiểm tra các ví dụ phủ định và hội thoại đổi chủ đề.
3. **Áp dụng quy ước tại một nơi.** Trong [resolve_analysis_intent](../../src/agents/analytics/intent.py#L1162), sau khi xét ngữ cảnh hợp lệ, chỉ dùng `all_available` cho yêu cầu đủ điều kiện. Ghi nguồn giả định, cập nhật phạm vi và yêu cầu kiểm chứng. Xử lý nhất quán cả `draft.missing_user_inputs` và danh sách trường thiếu do backend thêm. Giữ câu hỏi về chỉ số, kỳ so sánh hoặc vai trò ngày còn mơ hồ.
4. **Trả đúng lý do.** [Supervisor](../../src/agents/supervisor.py#L747) đang xử lý chung một số nhánh `unavailable` và `clarification_required`. Kiểm tra cả nhánh hỏi lại khi context đã sẵn sàng. Dùng kết quả phân giải cuối để chọn phản hồi. Lỗi ánh xạ như `order_id` cần được xử lý nội bộ. Thiếu nguồn trả giới hạn dữ liệu, thiếu thông tin người dùng mới tạo câu hỏi. Đồng bộ API, lịch sử và trace.

**Xong khi** các ca đủ rõ qua được bước phân giải với phạm vi đúng, các ca cần làm rõ vẫn hỏi đúng trọng tâm và mọi ca dừng có lý do. Đo đồng thời số lần hỏi thừa và số lần trả lời sai vì bỏ qua câu hỏi cần thiết.

### D. Nâng độ đúng của câu trả lời sau khi đã qua preflight

Xếp lỗi theo mức ảnh hưởng, số ca tái hiện và khả năng sửa chung. Ưu tiên lỗi tính sai trên nhiều câu trước lỗi diễn đạt đơn lẻ. Mỗi thay đổi cần một ca tái hiện và một biến thể chưa dùng để thiết kế cách sửa. Mã câu chỉ xuất hiện trong bộ đánh giá.

| Nhóm lỗi | Nơi kiểm tra và việc cần làm | Cách nhận biết đã sửa |
|---|---|---|
| Công thức và cấp tổng hợp | Rà danh mục chỉ số, ánh xạ schema và SQL Generator. Phân biệt tổng giá trị đơn với doanh thu thuần, số đơn với số dòng, đơn giá với giá trị bình quân mỗi đơn. | q14, q30, q41 và biến thể có nhiều dòng trên một đơn không bị đếm trùng. |
| Kỳ, đối tượng và điều kiện lọc | Rà bộ phân giải thời gian và các điều kiện JOIN. Kiểm tra ngày đặt, ngày giao, ngày nhận, vùng mua và vùng cung ứng. | q24, q50, BA01, BA14, BA29 khớp bộ lọc, nhóm và kỳ đã quy định. |
| Chuỗi thời gian và xếp hạng | Kiểm tra planner, executor và bước đánh giá mức hoàn thành. Ràng buộc số kỳ, mức phân rã, ngưỡng mẫu, cách xử lý đồng hạng và mẫu số. | BA03 đủ các tháng. BA21 xếp hạng theo tỷ lệ trễ sau khi lọc cỡ mẫu. q39 trả từng linh kiện. |
| Hội thoại và bằng chứng | Kiểm tra liên kết lượt, dữ liệu lưu, bảng và kết luận sau bước xác minh cuối. Đối chiếu kết quả khi tải lại. | BA04 kế thừa đúng hai tháng. BA22 giữ cách tính trễ và đổi đúng kỳ. Số, đơn vị, thứ hạng trong văn bản khớp bảng. |
| Thiếu nguồn hoặc yêu cầu chỉ trả được một phần | Kiểm tra bộ xác minh và tổng hợp phản hồi. Đề cập cụ thể dữ liệu còn thiếu và trả phần có bằng chứng. | BA05, BA15, BA25, BA30 không bịa chỉ tiêu, tác động nhân quả hoặc lượng mất bán. |

Giữ giới hạn tối đa 3 lần tự sửa SQL và ngân sách trong [kiến trúc agent](../current/AGENT_ARCHITECTURE.md). Dừng ngay khi vi phạm chính sách. Chưa đủ bằng chứng thì giữ kết quả một phần hoặc báo thiếu nguồn theo đúng trường hợp.

### E. Chạy hồi quy và ghi nhận kết quả chính thức

- [ ] Chạy lại các nhóm kiểm thử trong `tests/evals/`, `tests/agents/` và `tests/api/` liên quan đến các phần đã sửa. Kiểm tra phiên mới, hỏi tiếp, xóa bộ lọc, đổi tài khoản, PII, HITL, lỗi provider, retry, thiếu bằng chứng và lỗi bộ chấm. Rà đủ 10 câu SQL50 từng đúng.
- [ ] Thực hiện kiểm tra theo [CI](../../.github/workflows/ci.yaml) trên bản sao cô lập. Chạy `ruff check .` và ghi riêng lỗi ở tài liệu cũ nếu có, chạy `python scripts/ci_backend.py --coverage`, kiểm tra các ca baseline riêng theo wrapper. Nếu đổi hợp đồng hiển thị, chạy type-check, test và build frontend. Cập nhật Graphify sau khi sửa code.
- [ ] Khóa mã nguồn, prompt, phiên bản model của hai tầng, vai trò, ngày tham chiếu, bộ chấm, dữ liệu và cấu hình triển khai. Lưu mã commit cùng thay đổi chưa commit nếu còn. Dùng cùng phiên bản cho BA30, SQL50 và C03, với ngày tham chiếu riêng đã quy định theo từng bộ.
- [ ] Chạy chính thức BA30 và SQL50 một lần mỗi bộ. Đối chiếu với kết quả cũ ở những ca đủ điều kiện so sánh, ghi tiến bộ, giữ đúng, vẫn lỗi hoặc hồi quy. Ca thiếu mốc tương thích được báo kết quả hiện tại. Chạy lại vì thay code được ghi thành đợt mới. Nếu sửa cách chấm, chấm lại bằng chứng cũ khi đủ dữ liệu và công bố cả điểm gốc. Khác biệt model, code, dữ liệu hoặc tiêu chí phải được nêu rõ, không quy toàn bộ mức tăng điểm cho một thay đổi riêng lẻ.

**Điểm dừng tối ưu.** Sau đợt sửa đầu tiên, dành tối đa một vòng bổ sung cho lỗi có thể tái hiện và ảnh hưởng nhiều ca trên tập phát triển. Nếu chưa đạt mục tiêu, báo số thực tế, nguyên nhân và giới hạn. Khi kết quả đã đủ bằng chứng, kết thúc đánh giá kể cả khi còn sai một số câu. Nếu tồn tại lỗi chặn nghiệm thu, ghi rõ phiên bản chưa đạt.

### F. Kiểm tra độc lập và viết kết quả

1. Rà lại lịch sử sử dụng holdout. Chuyển câu đã dùng để sửa sang nhóm phát triển, bổ sung câu độc lập tương đương độ khó, kiểm trùng cả câu hỏi lẫn cấu trúc phân tích. Người chấm chốt trước kỳ vọng và đáp án. Không dùng holdout để chọn prompt hoặc model.
2. Theo [G6-C03](../self-service-analytics-improvements/plan/gate-6-c03-t2-execution-plan.md), nếu giữ cơ cấu 12 lượt phát triển và 38 lượt holdout mỗi vòng, chạy 3 vòng được 36 lượt phát triển và 114 lượt holdout. Báo riêng từng phần. Đây là 150 lượt lặp trên 50 tình huống, không phải 150 câu độc lập.
3. Với cơ cấu cũ, ngưỡng tương ứng là 100/111 lượt holdout thuộc nhóm đầy đủ hoặc một phần và 18/18 lượt hỏi tiếp. Hai demo cần đạt cả ba vòng. Nếu thay cơ cấu, khóa mẫu số trước chạy và làm tròn số ca tối thiểu lên theo ngưỡng. Lượt hỏi tiếp có thể nằm trong nhóm trả lời đầy đủ hoặc một phần.
4. Người chấm độc lập đánh giá 5 chiều, mỗi chiều 0–2 điểm gồm phạm vi, số liệu, mức đầy đủ, chất lượng phân tích và giới hạn/khuyến nghị. Đạt khi đúng loại hành vi, có đối chứng, tổng ≥ 8/10 và không chiều nào 0. Lượt làm rõ và thiếu nguồn dùng tiêu chí riêng. Nếu chưa có holdout độc lập, công bố kết quả hồi quy và ghi rõ còn thiếu đánh giá khả năng tổng quát.

## 5. Lịch chạy và kiểm soát chi phí

| Đợt | Phạm vi | Khi nào tiếp tục |
|---|---|---|
| Offline | Kiểm định dạng, SQL chuẩn được phép, quan hệ giữa lượt, phản hồi giả lập, chấm lại trace cũ | Bộ chấm phân biệt được đúng, sai, thiếu dữ liệu, lỗi kỹ thuật và chưa đủ bằng chứng. |
| Thử nhỏ sau sửa | SQL50 gồm q02, q05, q06, q13, q15, q21, q38. BA30 gồm BA01 → BA04, BA05, BA10, BA21 → BA22, BA25, BA30. Tổng 15 lượt. | Mỗi lượt có trạng thái giải thích được. Kiểm tra hai chuỗi tiếp nối, hai ca PII và các ca cần hỏi hoặc thiếu nguồn. |
| Mốc trước sửa đã có | SQL50, trace và capture C03 cũ, báo cáo BA30 lịch sử | Đối chiếu phiên bản và chấm lại offline. Ghi rõ ca đủ điều kiện so sánh, ca chỉ dùng để chẩn đoán và ca thiếu bằng chứng. |
| Đo sau sửa | 30 + 50 lượt trên phiên bản khóa | Có kết quả từng ca và không còn lỗi an toàn chặn đợt chạy. |
| C03 độc lập | 3 × (12 + 38) lượt nếu giữ thiết kế cũ | Đủ ngân sách, tập giữ riêng độc lập và có người đánh giá. |

Kế hoạch cập nhật dự trù **245 lượt live mới** gồm 15 lượt thử sau sửa, 80 lượt đo sau sửa và 150 lượt C03. Giảm 95 lượt so với dự toán ban đầu do bỏ lượt thử và lượt đo đầy đủ trước sửa. Chưa tính các lượt tái hiện thật sự cần thiết, hội thoại bổ sung, retry và vòng sửa dự phòng. Một lượt có thể gọi model nhiều lần. C03 v7 từng dùng 762 yêu cầu cho 150 lượt. Dùng số đo token, số yêu cầu và thời gian thực tế của nhóm thử sau sửa để dự toán riêng từng bộ trước khi chạy lớn.

- Chốt mức chi cho từng đợt theo quota thực có. Theo dõi số yêu cầu và token theo model. Đề xuất cảnh báo ở 80% ngân sách và dừng trước khi vượt trần. Khi nguồn lực hạn chế, ưu tiên BA30 và SQL50 sau sửa, nêu rõ phần chưa chạy.
- Khi gặp 429, 503 hoặc timeout, ghi lần thử, thời điểm và lý do. Tạm dừng nếu chạm giới hạn nhà cung cấp. Lưu tiến độ sau mỗi lượt. Tiếp tục từ chuỗi chưa hoàn thành khi cấu hình vẫn khớp, giữ các lần lỗi và không chạy lại chọn điểm cao.
- Mỗi chuỗi có phiên riêng. Lưu bằng chứng theo mã lần chạy và mã lượt. Lọc thông tin đăng nhập, token và PII. Đợt bị gián đoạn cần ghi số đã chạy, số chưa chạy và lý do dừng.

## 6. Cách tính và hồ sơ bàn giao

| Bảng cho Chương 5 | Nội dung phải có |
|---|---|
| 1. Thiết lập thực nghiệm | Phiên bản, dữ liệu, ngày tham chiếu, model, quyền, số vòng, quy tắc chấm, giới hạn nguồn và chi phí. |
| 2. BA30 hiện tại và kết quả lịch sử | Số ca đạt/30 theo bốn loại hành vi và sáu nhóm nghiệp vụ. Báo thêm số ca đúng số liệu/27. Chỉ so sánh trước và sau ở các ca có mốc tương thích, nêu khác biệt phiên bản dataset. Mỗi câu chỉ đóng góp một lần vào điểm chính, kể cả khi có nhiều SQL. |
| 3. SQL50 trước và sau | VSR = số câu có SQL hợp lệ thực thi thành công/50. EX = số câu khớp đáp án/50. Cả hai tính lượt đầu. Báo thêm chỉ số trên 48 ca được phép nếu chỉ loại q13, q21 theo chính sách đã chốt. Chấm riêng hai quyết định RBAC. |
| 4. Hỏi làm rõ | Hỏi thừa/ca đủ rõ, hỏi đúng trọng tâm/ca cần hỏi, trả lời đúng sau bổ sung/ca cần hỏi. Báo số ca bị trả lời sai do bỏ qua bước làm rõ. So sánh 35 câu cũ theo kết quả mới. |
| 5. Tổng quát hóa và độ ổn định | Điểm holdout từng vòng và gộp, tỷ lệ giữ đúng phạm vi khi hỏi tiếp, số câu đạt cả ba vòng. Ghi riêng các ca chưa chấm và lý do. |
| 6. Vận hành và phân tích lỗi | Trung vị, p95 và tỷ lệ vượt mốc PRD 10 giây cho DIRECT, 20 giây cho MULTI_STEP. Tách thời gian chờ người dùng. Báo lỗi provider, ngân sách, ví dụ thành công và thất bại tiêu biểu. |

Mẫu số được chốt trước. Lỗi provider, timeout và ca chưa chứng minh đúng vẫn nằm trong mẫu số chính. Công bố số ca chưa chấm bên cạnh điểm để người đọc biết giới hạn phép đo. Nếu thiếu dữ liệu trước sửa có thể so sánh trực tiếp, ghi “chưa đo”. Không cộng trung bình ba bộ thành một tỷ lệ chính xác chung.

**Hồ sơ dự kiến** đặt tại `docs/evaluations/benchmark-runs/<run_id>/` sau khi lọc thông tin nhạy cảm.

- `manifest.json` ghi phiên bản và cấu hình đủ để tái lập.
- `cases.csv` và `turns.jsonl` lưu kỳ vọng, trạng thái thực, điểm, lý do, thời gian và liên kết bằng chứng.
- `comparison.csv` đối chiếu trước và sau trên cùng tiêu chí, đánh dấu hồi quy và ca không thể so sánh.
- `review.md` lưu nhận xét độc lập và giới hạn của phép đo. `summary.md` chứa các bảng cho Chương 5, kết luận từng bộ và danh sách lỗi còn mở.

**Hoàn tất đợt đánh giá** khi các lượt theo kế hoạch có kết quả hoặc lý do dừng minh bạch, số đếm khớp hồ sơ từng câu và người đọc tái lập được cách chấm. Đợt chưa chạy đủ phải ghi “chưa hoàn tất” cho bộ tương ứng. Chỉ tuyên bố đạt PRD hoặc Gate 6 khi có bằng chứng đáp ứng đúng tiêu chí của từng phần.
