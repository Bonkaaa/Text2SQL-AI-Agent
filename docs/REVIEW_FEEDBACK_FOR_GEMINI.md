# Re-review Feedback for Gemini: Text2SQL Agent v4.1

## Kết luận

Các sửa đổi mới đã xử lý được phần lớn feedback vòng trước, nhưng vẫn còn một lỗi chặn luồng API chính và một số vấn đề có thể làm sai kết quả hoặc đánh giá sai mức độ hoàn thiện. Chưa nên coi V4.1 là đã ổn cho đến khi xử lý các mục bên dưới.

Review vòng này so sánh commit 8c8f54103a9512fef0ce9ab7a1efc2c72d0c680d..65c0db845873b9a10f37d99ae615b151af691b0e. Implementation plan hiện hành là docs/ARCHITECTURE_V4_1_IMPLEMENTATION_PLAN.md. Các mục về vòng đời graph, fast path, validator và benchmark trong feedback cũ đã được cập nhật ở đây theo trạng thái mới nhất; dùng tài liệu này làm checklist hiện hành.

## Đã được cải thiện

- Supervisor graph và async checkpointer đã được đưa vào vòng đời FastAPI.
- Đã thêm fast path structured output cho câu hỏi DIRECT và retry/fallback qua DeepAgent.
- Semantic validator đã chuyển một số kiểm tra sang AST, nhận diện aggregate từ biểu thức SQL, hỗ trợ alias trung tính và mở rộng kiểm tra categorical.
- Semantic failure cuối cùng đã có audit event.
- Benchmark report đầy đủ 50 câu đã được khôi phục và smoke report được tách riêng.
- Tài liệu implementation plan cũ đã được đánh dấu superseded.

Các mục này vẫn còn vấn đề cụ thể được nêu bên dưới; danh sách trên không có nghĩa là chúng đã hoàn tất hoàn toàn.

## Việc cần xử lý

### 1. [P1] API query đang truyền sync checkpointer vào async Supervisor

**Vị trí:** src/api/routes/query.py:221-225; src/api/dependencies.py:30-32; src/agents/supervisor.py:921-926. Approval/resume path cũng cần rà soát tại src/api/routes/query.py:475-506.

**Vấn đề:** Route /api/v1/query/ask gọi arun_supervisor với get_shared_checkpointer(). Hàm này hiện trả về sync SqliteSaver. arun_supervisor chủ động từ chối loại checkpointer này; exception bị bắt và chuyển thành response status ERROR. Vì vậy các request query thông thường không sử dụng được, dù async checkpointer đã được khởi tạo trong app lifespan.

**Yêu cầu sửa:** Đảm bảo API query và approval/resume dùng đúng compiled graph/checkpointer async thuộc app lifespan. Không truyền sync saver vào async graph. Xử lý thống nhất cả luồng ask lẫn resume/approval.

**Kiểm tra hồi quy:** Test qua route API thật hoặc dependency tương ứng, xác nhận một câu hỏi bình thường chạy tới executor thay vì trả ERROR do checkpointer. Test thêm luồng resume/approval để bảo đảm cùng một loại graph/checkpointer được dùng xuyên suốt.

### 2. [P1] Aggregate NULL hợp lệ trên kết quả rỗng vẫn bị xem là semantic error

**Vị trí:** src/agents/analytics/semantic_validator.py:78-99.

**Vấn đề:** SUM/AVG/MIN/MAX trên dữ liệu không có hàng phù hợp có thể trả về một dòng với giá trị aggregate NULL. Validator hiện coi trường hợp này là lỗi semantic chỉ vì row_count bằng 1 nhưng giá trị là NULL. Điều đó có thể tạo retry không cần thiết hoặc trả lỗi cho một truy vấn hợp lệ.

**Yêu cầu sửa:** Phân biệt aggregate NULL hợp lệ trên tập đầu vào rỗng với lỗi sinh SQL hoặc lỗi semantic thực sự. Dựa vào biểu thức aggregate và ngữ nghĩa truy vấn, không dùng riêng row_count để kết luận.

**Kiểm tra hồi quy:** Cover SUM, AVG, MIN và MAX trên filter không khớp hàng nào; xác nhận truy vấn vẫn là kết quả hợp lệ/no-data và không bị đổi nghĩa qua retry. Giữ test cho các trường hợp NULL thực sự cần bị phát hiện.

### 3. [P2] Categorical validation quét toàn bộ AST thay vì predicate lọc

**Vị trí:** src/agents/analytics/semantic_validator.py:174-196.

**Vấn đề:** find_all(exp.EQ/exp.In) duyệt mọi phần của AST. Literal trong CASE/SELECT có thể bị hiểu nhầm là giá trị filter categorical và sinh semantic error. Test CASE hiện có dùng o_orderstatus, chưa cover cột categorical như c_mktsegment.

**Yêu cầu sửa:** Chỉ kiểm tra predicate trong WHERE/HAVING (và các predicate tương đương nếu kiến trúc cần), gắn literal với đúng cột categorical. Không để literal trong SELECT/CASE tự tạo lỗi filter.

**Kiểm tra hồi quy:** Có test cho c_mktsegment = 'AUTO' trong CASE/SELECT không bị báo nhầm; predicate trong WHERE với giá trị typo vẫn được phát hiện.

### 4. [P2] Kiểm tra ngày tháng vẫn dựa trên regex SQL thô

**Vị trí:** src/agents/analytics/semantic_validator.py:115-142.

**Vấn đề:** Regex có thể bắt nhầm ngày trong comment hoặc projection, và bỏ sót điều kiện năm dạng số như EXTRACT(YEAR FROM o_orderdate) BETWEEN 2024 AND 2025. Việc xác thực filter ngày cần xét cấu trúc predicate thay vì quét văn bản SQL.

**Yêu cầu sửa:** Phân tích predicate ngày từ AST, liên kết với cột ngày tương ứng và câu hỏi người dùng. Không báo lỗi chỉ vì literal ngày xuất hiện ngoài predicate.

**Kiểm tra hồi quy:** Cover ngày trong comment/projection không gây false positive; cover EXTRACT/BETWEEN dùng số nguyên; giữ kiểm tra câu hỏi yêu cầu năm cụ thể nhưng SQL lọc sai năm.

### 5. [P2] Prompt của direct SQL path vẫn hướng model gọi tools

**Vị trí:** src/agents/sql_generator.py:406-415; src/agents/prompts/sql_generator_prompt.py:162-167.

**Vấn đề:** agenerate_sql_direct dùng _build_prompt_messages, nhưng prompt chung vẫn chỉ dẫn gọi các investigation tools. Direct path không bind tools, nên instruction và khả năng thực tế không khớp nhau. Model có thể trả lời không theo schema hoặc cố gọi tool không tồn tại.

**Yêu cầu sửa:** Dùng prompt riêng cho direct path, không yêu cầu tool call; truyền đủ schema và categorical context mà fast path cần. Giữ prompt/tool flow hiện tại cho DeepAgent path.

**Kiểm tra hồi quy:** Test xác nhận direct path nhận prompt không yêu cầu tools và vẫn tạo structured output hợp lệ; test riêng đường fallback DeepAgent.

### 6. [P2] Audit thiếu semantic verdict cho lần thử lỗi trước khi retry thành công

**Vị trí:** src/agents/analytics/task_executor.py:213-229, 255-273.

**Vấn đề:** Semantic audit event hiện chỉ được ghi khi hết retry. Nếu lần thử đầu semantic-fail rồi lần sau thành công, audit của lần đầu chỉ thể hiện SQL execution SUCCESS mà không lưu semantic verdict. Như vậy audit trail không giải thích được lý do query đã được sửa và chạy lại.

**Yêu cầu sửa:** Ghi semantic verdict cho từng attempt bị validator từ chối, đồng thời giữ nguyên audit event phản ánh SQL execution thành công. Liên kết các event bằng request/task/attempt identifier hiện có.

**Kiểm tra hồi quy:** Test một lần semantic failure rồi retry thành công; xác nhận audit giữ cả execution SUCCESS và semantic failure của attempt đầu.

### 7. [P2] RBAC test đang kiểm tra chặn truy cập, không kiểm tra masking theo yêu cầu repo

**Vị trí:** tests/evals/test_benchmark_matrix.py:75-108; đối chiếu AGENTS.md phần PII & RBAC.

**Vấn đề:** AGENTS.md mô tả c_phone, c_address, s_phone và c_acctbal được mask với người không phải Admin. Test mới chỉ xác nhận Control Pipeline trả BLOCKED_RBAC khi query đụng cột PII. Đây là chính sách deny, không phải masking, nên test không chứng minh hành vi được mô tả trong yêu cầu repo.

**Yêu cầu sửa:** Đồng bộ chính sách và đặc tả. Nếu yêu cầu vẫn là masking, triển khai/kiểm tra response API thực tế đã mask các trường PII cho ANALYST trong khi ADMIN nhận dữ liệu theo quyền. Nếu sản phẩm chủ ý deny toàn bộ query chứa PII, cập nhật tài liệu yêu cầu để ghi rõ chính sách deny thay cho masking.

**Kiểm tra hồi quy:** Test trên response thực tế của API cho ADMIN và ANALYST; không chỉ gọi riêng control node hoặc kiểm tra trạng thái BLOCKED_RBAC.

### 8. [P2] Multi-step evaluation chưa chấm findings thực từ pipeline

**Vị trí:** tests/evals/test_benchmark_matrix.py:126-239; evals/benchmark_runner.py.

**Vấn đề:** Test multi-step hiện dùng SQL, rows và quyết định synthesis được mock cứng. Nó hữu ích để kiểm tra forwarding/hydration, nhưng chưa chạy evidence loop thật và chưa so sánh các numeric findings trong response với kết quả kỳ vọng. Execution-accuracy runner vẫn chạy SQL trực tiếp để so rows, nên cũng không đánh giá response cuối của agent.

**Yêu cầu sửa:** Giữ unit test mock cho orchestration nếu cần, đồng thời thêm ít nhất một eval tích hợp qua pipeline/response package, chấm các số liệu hoặc findings quan trọng theo expected result. Ghi rõ test nào dùng mock và test nào là end-to-end.

**Kiểm tra hồi quy:** Một câu hỏi multi-step cần nhiều task phải kiểm tra được evidence/context chuyển giữa các task và numeric finding cuối khớp dữ liệu kỳ vọng.

### 9. [P3] Benchmark report cần ghi rõ dữ liệu mock

**Vị trí:** evals/reports/benchmark_report.json:4-8, 15-16.

**Vấn đề:** Report 50 query và smoke report đã được tách, xử lý đúng vấn đề report bị thay bằng 3 query ở vòng trước. Tuy nhiên latency trung bình 1 ms và SQL sinh ra trùng ground truth cho thấy report có thể là dữ liệu mock; provenance hiện chưa đủ rõ để người đọc phân biệt với benchmark chạy model thật.

**Yêu cầu sửa:** Gắn nhãn chế độ mock/smoke hoặc ghi metadata về model, nguồn SQL, thời điểm chạy và chế độ thực thi. Không dùng số liệu mock để kết luận hiệu năng hoặc độ chính xác của pipeline thật.

## Ràng buộc khi sửa

- Giữ SELECT-only và mọi query phải qua AST Sanitizer, RBAC, Cost Guard, HITL khi áp dụng, Executor và Audit Logger.
- Giữ MAX_TASK_RETRIES = 3; không tăng retry để che lỗi validator.
- Giữ state cô lập theo thread/session.
- Dùng docs/ARCHITECTURE_V4_1_IMPLEMENTATION_PLAN.md làm plan hiện hành; không khôi phục yêu cầu từ plan đã superseded nếu không có chỉ dẫn mới.
- Không sửa frontend hoặc các thay đổi ngoài phạm vi review nếu không liên quan trực tiếp.

## Xác minh cần báo cáo

Sau khi sửa, chạy test liên quan tới API/checkpointer, semantic validator, task executor/audit, RBAC và multi-step evaluation; sau đó chạy lint và các kiểm tra theo implementation plan. Báo cáo chính xác lệnh đã chạy và kết quả. Không trình bày benchmark mock như kết quả thật.

Review vòng này đọc code và test nhưng không chạy test suite.
