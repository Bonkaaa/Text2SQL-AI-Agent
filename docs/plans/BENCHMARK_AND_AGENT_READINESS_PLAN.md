# Kế hoạch đánh giá và hoàn thiện AI Agent trước khi triển khai

**Ngày lập 22/12/2026 · Trạng thái đề xuất · Dự kiến 6–9 ngày làm việc**

Mục tiêu là xác định vì sao 35 câu thiếu SQL, sửa những lỗi có thể tái hiện và đo lại chất lượng trên cùng một phiên bản. Kết thúc đợt này, nhóm phải trả lời được ba câu hỏi.

1. Khi nào agent hỏi lại đúng, hỏi thừa hoặc gặp lỗi nội bộ?
2. Sau khi người dùng bổ sung thông tin, agent có trả đúng số liệu và giữ đúng ngữ cảnh không?
3. Phiên bản đã kiểm thử có đủ điều kiện mở cho người dùng trên môi trường thật không?

**Quyết định hiện tại** — Có thể chuẩn bị staging nội bộ. Chưa đề xuất phát hành công khai vì C03 v7 chưa đạt và các thay đổi sau đó chưa qua một đợt nghiệm thu đầy đủ. Kế hoạch này chưa khởi chạy benchmark live hay triển khai dịch vụ.

## 1. Ba bộ đánh giá phục vụ ba mục đích

| Bộ đánh giá | Dùng để quyết định | Mốc đối chiếu |
|---|---|---|
| [50 câu SQL tiếng Việt](../../evals/datasets/benchmark_vi.json) | Đo khả năng sinh SQL ngay lượt đầu, tìm nguyên nhân thiếu SQL và đo khả năng hoàn tất sau làm rõ | Bản TPC-H cập nhật 13/10/2026. [Lượt QA ngày 21/12](../evaluations/qa-web-20261221T110224Z/benchmark-live-new-key.json) chạy đủ 50 câu với vai trò Analyst. Có 15 SQL chạy được, 10 kết quả đúng, 5 kết quả lệch và 35 câu thiếu trường `sql`. |
| [30 câu nghiệp vụ BA01–BA30](../evaluations/BUSINESS_ANALYTICS_GOLDEN_DATASET.md) | Kiểm thử hồi quy về tính đúng, cách giải thích, hội thoại và xử lý thiếu dữ liệu | Bộ phát triển ghi nhận trong Git ngày 22/11/2026. Gồm 25 câu trả lời đầy đủ, 2 một phần, 1 cần làm rõ, 2 thiếu dữ liệu. Có 27 câu có SQL đối chứng. |
| [G6-C03](../self-service-analytics-improvements/plan/gate-6-c03-t2-execution-plan.md) | Nghiệm thu trên tập phát triển và tập giữ riêng để đánh giá khả năng tổng quát (holdout) | [Báo cáo v7](../self-service-analytics-improvements/reports/gate-6-c03-budget-campaign/20261221T083900Z-v7-resume/final-review/report.md) đã đi hết lịch 3 vòng × (12 + 38) = 150 lượt. Có 119 hoàn thành, 22 yêu cầu làm rõ, 8 một phần và 1 lỗi worker. Kết luận FAIL. |

50 lượt mỗi vòng C03 là bộ khác với 50 câu SQL truyền thống. Trạng thái `COMPLETED` cho biết luồng xử lý đã kết thúc. Độ đúng còn phụ thuộc vào đối chiếu với đáp án chuẩn (oracle) và đánh giá câu trả lời cuối.

## 2. Tiến độ và trách nhiệm

| Giai đoạn | Phụ trách chính | Thời lượng | Điều kiện chuyển bước |
|---|---|---:|---|
| 1. Rà soát dữ liệu cũ | QA và người phụ trách nghiệp vụ | 0,5–1 ngày | Có danh sách 35 câu thiếu SQL và 5 câu lệch, ghi rõ mức độ chắc chắn |
| 2. Sửa cách đo và kiểm thử bộ chấm | Kỹ sư phụ trách benchmark | 1 ngày | Bộ chấm phân biệt được lỗi hệ thống, hành vi đúng và ca chưa đủ bằng chứng |
| 3. Sửa agent và kiểm chứng lại | Kỹ sư backend/AI | 2–3 ngày | Lỗi tái hiện có kiểm thử hồi quy, kiểm soát an toàn vẫn đạt |
| 4. Chạy lại bộ 50 và BA30 | QA và kỹ sư benchmark | 1 ngày | Có báo cáo so sánh từng câu, đã rà soát các hồi quy trước khi khóa phiên bản |
| 5. Nghiệm thu C03 | QA và người đánh giá độc lập | 1–2 ngày | Có kết luận theo từng vòng, đủ bằng chứng cho các tiêu chí bắt buộc |
| 6. Kiểm tra staging và quyết định phát hành | Vận hành, QA và chủ sản phẩm | 0,5–1 ngày | Có kết quả kiểm tra trên môi trường đích, phương án khôi phục và quyết định phát hành |

Ước lượng **6–9 ngày** là tổng thời gian làm tuần tự cho một đợt sửa và một đợt nghiệm thu, với điều kiện có sẵn quota, người đánh giá và staging. Có thể chuẩn bị staging và bộ holdout từ giai đoạn 1. Dự phòng **10–14 ngày** nếu cần thay nhiều ca holdout, xử lý giới hạn provider hoặc nghiệm thu lại. Cập nhật dự toán sau giai đoạn 2 và 4.

## 3. Kế hoạch thực hiện

### Giai đoạn 1 — Xác định điều đã biết về 35 câu thiếu SQL

- [ ] Đối chiếu từng mã câu với JSON, log và trace cùng lượt nếu còn. [Runner cũ](../../evals/benchmark_runner.py#L155) chỉ lấy `sup_res.get("sql")` rồi ghi cùng một lỗi khi trường này trống. Với ca thiếu trace, ghi **chưa xác định**. Kết quả chạy lại được lưu thành cột riêng.
- [ ] Trước khi chạy lại, quy định hành vi mong đợi cho từng câu theo vai trò, chỉ số, phạm vi thời gian và dữ liệu sẵn có. Giữ nguyên 50 câu gốc. Nếu cần viết câu rõ hơn để kiểm tra giả thuyết, lưu thành biến thể riêng.
- [ ] Rà thêm 5 câu đã có SQL nhưng sai kết quả. Kiểm tra cột phụ ở q34/q40, ngày đặt hàng và ngày giao hàng ở q24/q50, đối tượng xếp hạng ở q39. Chỉ thay đáp án hoặc quy tắc so sánh khi có căn cứ nghiệp vụ và lưu phiên bản mới.

| Ca tiêu biểu | Bằng chứng hiện có | Phép kiểm cần làm |
|---|---|---|
| q02, q06 | [Chẩn đoán riêng](../evaluations/qa-web-20261221T110224Z/benchmark-clarification-diagnosis.json) hỏi thêm kỳ thời gian | So sánh câu gốc, câu nêu rõ toàn bộ lịch sử và câu có kỳ cụ thể. Kiểm tra việc hỏi lại có cần thiết khi người dùng đã nói “toàn bộ hệ thống”. |
| q15 | [Chẩn đoán riêng](../evaluations/qa-web-20261221T110224Z/benchmark-q15-diagnosis.json) đưa lỗi cột `order_id` vào câu hỏi làm rõ dù đề đã có năm 1995 | Xác định bước tạo tham chiếu sai. Agent phải xử lý lỗi lược đồ nội bộ, tránh yêu cầu người dùng sửa tên cột. |
| q05 | [Chẩn đoán riêng](../evaluations/qa-web-20261221T110224Z/benchmark-diagnosis.json) trả `PARTIAL` và có SQL | Kiểm tra cách lưu SQL, bằng chứng tính giá trung bình và lý do chưa xác minh được chỉ số. |
| q13, q21 | SQL chuẩn tham chiếu `s_acctbal` và `c_acctbal`, thuộc nhóm PII bị cấm với Analyst | Xác minh trạng thái chặn và không thực thi. Chỉ kết luận RBAC là nguyên nhân của lượt cũ nếu có trace tương ứng. |

**Đầu ra** — Một bảng 50 dòng có trạng thái gốc, bằng chứng, kỳ vọng, kết quả tái hiện và nhóm phụ trách. Báo riêng số ca hỏi đúng, hỏi thừa, từ chối theo quyền, lỗi kỹ thuật và chưa xác định trong 35 câu. Chỉ kết luận “đa số do câu hỏi thiếu chi tiết” nếu ít nhất 18/35 câu có bằng chứng cùng lượt rằng preflight đã hỏi lại đúng thông tin nghiệp vụ còn thiếu.

### Giai đoạn 2 — Đo đúng lượt đầu và hội thoại sau làm rõ

- [ ] Ghi `run_id`, mã câu, vai trò, phiên, số lượt, bước dừng, trạng thái, lý do, câu hỏi làm rõ, SQL đã thực thi, tham chiếu kết quả, thời gian, retry và lỗi provider. Tách trạng thái gốc khỏi nguyên nhân do người rà soát kết luận. Phân biệt SQL nháp, SQL đã chạy và trường SQL bị thiếu khi trả phản hồi.
- [ ] Tạo phiên mới cho mỗi câu độc lập và mỗi lần chạy. Chỉ dùng chung phiên trong cùng chuỗi hội thoại. Với câu thực sự cần làm rõ, dùng câu trả lời nghiệp vụ soạn trước, tối đa hai lượt bổ sung theo đề xuất. Không đưa SQL chuẩn, kết quả hay tiêu chí chấm vào prompt.
- [ ] Chấm đúng hành vi từ chối, chờ duyệt, thiếu dữ liệu và trả lời một phần. Lưu riêng lỗi 429, 503, timeout, lỗi sinh SQL và lỗi thực thi. Không tự phê duyệt để lấy điểm.
- [ ] Kiểm thử bộ chấm bằng phản hồi giả lập, gồm cả trường hợp làm rõ đúng rồi trả lời sai, hỏi lặp, có SQL nhưng thiếu bằng chứng, sai đơn vị và sai thứ hạng.
- [ ] Rà 75 kết quả oracle chưa chấm của C03 v7. Tách 61 trường hợp không ánh xạ được cột và 14 trường hợp thiếu kết quả. Dùng dữ liệu đã lưu để kiểm tra bí danh, dạng bảng, kỳ, đơn vị và độ chính xác. Giữ nguyên 73 đạt, 2 lỗi và 75 chưa chấm trong báo cáo gốc. Mọi lần chấm lại có phiên bản riêng.

| Chỉ số | Cách tính và cách đọc |
|---|---|
| VSR và EX lượt đầu | Giữ mẫu số 50 để so với 15/50 và 10/50. VSR đếm SQL chạy được, EX đếm kết quả khớp. [PRD NFR-08](../current/PRD.md#L60) đặt mục tiêu VSR ≥ 95% và EX ≥ 82%, tương ứng ít nhất 48 và 41 câu nếu dùng đủ 50. |
| Độ đúng theo quyền | Báo thêm điểm trên nhóm được phép chạy SQL đã chốt trước và số ca chặn PII đúng. Với q13 và q21 bắt buộc bị chặn, mức VSR tối đa của Analyst trên bộ gốc là 48/50 nếu mọi câu còn lại đều chạy được. Không nới quyền để tăng điểm. |
| Chất lượng làm rõ | Báo số câu hỏi đúng trên số câu cần làm rõ, số câu hỏi thừa trên số câu đủ thông tin và số ca hoàn tất đúng sau khi bổ sung trên tổng số ca cần làm rõ. Giữ nguyên điểm lượt đầu. |
| Độ phủ bộ chấm | Báo số phép đối chiếu đã chấm trên tổng số phải chấm, kèm lý do từng ca còn thiếu. Tách số phép đối chiếu khỏi số lượt hội thoại. |

### Giai đoạn 3 — Sửa agent theo lỗi đã tái hiện

| Ưu tiên | Việc cần xử lý | Kiểm thử bắt buộc |
|---|---|---|
| P0 · Làm rõ và kế thừa | Phân biệt thiếu thông tin nghiệp vụ với lỗi schema. Giữ bộ lọc, kỳ và vai trò ngày đã xác định. Xử lý xung đột khi cùng thêm và xóa một chiều phân tích. | Đổi kỳ, đổi chiều, bỏ lọc, hỏi tiếp sau tải lại. Kiểm tra cả trường hợp cần hỏi và không được hỏi thừa. |
| P0 · Độ đầy đủ và xếp hạng | Kiểm tra chuỗi tháng, phân rã, đối tượng, chiều sắp xếp, đồng hạng và cỡ mẫu. Nếu thiếu chỉ tiêu, trả phần đếm có thể xác minh và nêu giới hạn. | Bắt lỗi trả tổng năm thay 12 tháng, xếp theo số lượng thay tỷ lệ, thiếu bằng chứng hoặc gán sai đơn vị. |
| P0 · Đối soát kết luận | Đối chiếu câu trả lời sau bước sửa cuối với số liệu, kỳ, bảng, biểu đồ và dữ liệu đã lưu. | So sánh trước và sau tải lại, xuất CSV/HTML. Phân biệt cảnh báo đã sửa với lỗi còn hiện cho người dùng. |

Mỗi lỗi cần một ca tái hiện trước sửa và một biến thể kiểm tra khả năng tổng quát. Kiểm tra lại [các sửa đổi về phép đếm và trình bày](../AGENT_FIX_ACCEPTANCE.md) trước khi sửa thêm. Không viết nhánh xử lý theo mã câu hoặc ép `PARTIAL` thành `COMPLETED`.

Giữ [kiến trúc kiểm soát](../current/AGENT_ARCHITECTURE.md) cho mọi lần chạy. Dùng kho thử chỉ đọc, kiểm tra AST bằng `sqlglot` trước khi thực thi, áp dụng RBAC, giới hạn chi phí, HITL và audit. Không thử lại lỗi chính sách. Tối đa 3 lần tự sửa SQL, sau đó dừng có ghi nhận lỗi. Cô lập checkpoint và dữ liệu thử theo phiên, không ghi khóa, token hay PII vào báo cáo.

### Giai đoạn 4 — Chạy hồi quy và khóa phiên bản

1. Chạy kiểm tra offline theo [CI](../../.github/workflows/ci.yaml) trên bản sao cô lập, gồm Ruff, backend, các ca baseline chạy riêng, kiểm tra kiểu, test và build frontend. Ghi đầy đủ ca bỏ qua và lý do. Chế độ mock chỉ kiểm tra bộ chấm và SQL chuẩn.
2. Chạy thử q02, q05, q06, q13, q15, q21 trước. Khi log phân biệt được nguyên nhân, chạy lại đủ 50 câu với Analyst, cùng dữ liệu và điều kiện so sánh. Đối chiếu cả 10 câu đúng cũ để phát hiện hồi quy.
3. Kiểm tra khả năng đọc [BA30](../../evals/datasets/benchmark_business_analytics_vi.json) trước khi chạy live. Dữ liệu BA30 khác [định dạng của self_service_runner](../../evals/self_service_contracts.py#L105). Dùng bộ chuyển đổi đã kiểm chứng hoặc bổ sung nếu thiếu. Xác nhận đủ 30 ca, 27 SQL chuẩn, ngày tham chiếu 01/04/1996 và hai chuỗi BA01 → BA04, BA21 → BA22. Ba ca không có trường `ground_truth_sql` được chấm theo hành vi. BA10 cần hỏi rõ tiêu chí xếp hạng, BA15 và BA30 cần nêu dữ liệu còn thiếu.
4. Báo điểm từng nhóm và so sánh từng ca. Nếu có sai số liệu trọng yếu, lỗi quyền, hồi quy chưa giải thích hoặc bộ chấm còn bỏ sót ca bắt buộc, quay lại giai đoạn 2 hoặc 3. Ghi rõ chênh lệch với mục tiêu PRD trước khi chốt phiên bản.

### Giai đoạn 5 — Nghiệm thu G6-C03 trên dữ liệu độc lập

- [ ] Chuyển ca holdout đã dùng để sửa lỗi sang tập phát triển, bổ sung ca độc lập cùng độ khó và kiểm tra trùng lặp. Khóa trước kỳ vọng, oracle, thứ tự hội thoại, mẫu số và người chấm.
- [ ] Lưu phiên bản mã nguồn, prompt, model của hai tầng, cấu hình, vai trò, ngày tham chiếu, mã kiểm tra dữ liệu và phiên bản bộ chấm. Với C03, đối chiếu mốc 01/07/1995 UTC của v7. Ghi cả thay đổi chưa commit nếu có.
- [ ] Chạy ba vòng trên cùng bản đã khóa. Giữ lịch sử lỗi provider, timeout và mọi lần chạy lại. Khi đổi mã, model, dữ liệu hoặc tiêu chí, lập đợt mới và giữ kết quả cũ.
- [ ] Chấm độc lập theo [tiêu chí Gate 6](../self-service-analytics-improvements/plan/gate-6-implementation-plan.md). Với cơ cấu cũ, cần ít nhất **100/111** lượt trả lời đầy đủ hoặc một phần đạt yêu cầu (≥ 90%), **18/18** lượt tiếp nối giữ đúng phạm vi (≥ 95%) và cả hai demo đạt cả ba vòng. Tính lại số nguyên tối thiểu trước khi chạy nếu mẫu số thay đổi.
- [ ] Mỗi câu trả lời đủ điều kiện cần đúng loại phản hồi, đối soát được số liệu và đạt ít nhất 8/10, không chiều nào 0. Chấm phạm vi, số liệu, độ đầy đủ, chất lượng phân tích và giới hạn/khuyến nghị. Chấm riêng ca làm rõ hoặc thiếu nguồn. Không loại lỗi provider khỏi mẫu số và không tính ca chưa đánh giá là đạt.

**Ngân sách và điểm dừng** — C03 v7 dùng 762 yêu cầu cho 150 lượt. Dùng số này để dự trù riêng phần C03. Đo số yêu cầu, token và thời gian ở nhóm thử trước khi ước tính chi phí cho các bộ còn lại. Chốt quota, trần chi phí và cách ghi nhận trước khi chạy live. Dừng khi chạm trần, lệch phiên bản hoặc phát hiện lỗi an toàn. Lưu vị trí dừng và chỉ tiếp tục cùng đợt khi các điều kiện đã khóa còn nguyên.

### Giai đoạn 6 — Kiểm tra staging và quyết định phát hành

Áp dụng [hướng dẫn vận hành](../current/SETUP_AND_OPERATIONS.md) và đối chiếu [kết quả kiểm tra phục hồi cục bộ](../self-service-analytics-improvements/reports/deployment-phase-06-operational-verification.md).

- [ ] Kiểm tra CI/CD, đúng phiên bản image đã nghiệm thu, origin HTTPS, kết nối LLM thật và SSE qua proxy. Với lưu trữ hiện tại, ưu tiên một instance, một worker khi thử staging.
- [ ] Thử Analyst và Admin với dữ liệu mẫu. Kiểm tra chặn PII, cách ly tài khoản, phê duyệt và từ chối, khởi động lại khi đang chờ duyệt, lưu/mở lại và xuất phân tích.
- [ ] Đo độ trễ từng nhóm, tỷ lệ vượt mục tiêu và thời gian đến sự kiện SSE đầu tiên. Đối chiếu PRD với mốc 10 giây cho DIRECT, 20 giây cho MULTI_STEP và 1,5 giây cho SSE. Thử tải đồng thời ở mức dự kiến, giới hạn tần suất và khôi phục bản sao lưu.
- [ ] Ghi phiên bản có thể quay về, người phụ trách và kết quả thử khôi phục. Khi thấy lộ dữ liệu, sai chủ sở hữu, vượt phê duyệt hoặc sai số liệu trọng yếu, dừng phát hành và xử lý ngay.

## 4. Hồ sơ bàn giao và quyết định cuối

Mỗi đợt lưu một thư mục riêng theo mã lần chạy, có bảng từng câu, cấu hình đã lọc thông tin nhạy cảm, log, kết quả oracle, phiếu chấm, chi phí và danh sách lỗi còn mở. Một số liên kết QA ngày 21/12 nằm trong bản làm việc cục bộ. Khi chia sẻ, chỉ đính kèm bằng chứng đã lọc thông tin đăng nhập.

| Quyết định | Điều kiện |
|---|---|
| Tiếp tục sửa | Có lỗi an toàn, sai số liệu trọng yếu, hồi quy chưa xử lý hoặc chưa đủ bằng chứng để chấm tiêu chí bắt buộc. |
| Chỉ dùng staging nội bộ | Luồng kỹ thuật chạy được với dữ liệu thử nhưng C03, mục tiêu PRD hoặc kiểm tra vận hành còn thiếu. Ghi rõ phần chưa đạt và người phụ trách. |
| Đề xuất phát hành | C03 và các kiểm tra Gate 6 liên quan đạt trên cùng phiên bản, các mục tiêu PRD đã được đối chiếu, không còn lỗi nghiêm trọng hay đánh giá bắt buộc đang chờ, staging và phương án khôi phục đã được xác nhận. |
