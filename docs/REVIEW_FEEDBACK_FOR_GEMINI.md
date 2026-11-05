# Review Feedback for Gemini: Text2SQL Agent v4.1

## Mục tiêu

Hãy xử lý các vấn đề trong review code của kiến trúc v4.1, đối chiếu với `docs/ARCHITECTURE_V4_1_IMPLEMENTATION_PLAN.md`. Ưu tiên sửa lỗi có thể làm trả lời sai, hoàn thiện các mục plan chưa thực hiện, và bổ sung test hồi quy. Giữ thay đổi tối giản; không viết lại kiến trúc nếu chưa cần.

Review được thực hiện trên hai commit `faf903f..8c8f541`. Các thay đổi chưa commit trong `.gitignore`, `note.txt`, `scripts/` và `review.md` không thuộc phạm vi review; không sửa hoặc đưa chúng vào commit nếu không được yêu cầu.

## Các việc cần xử lý

### 1. Hoàn tất vòng đời Supervisor graph

**Vị trí:** `src/agents/supervisor.py`, quanh `arun_supervisor` và các nhánh gọi `create_text2sql_supervisor`.

**Vấn đề:** Pha 2 yêu cầu tái sử dụng compiled Supervisor graph, nhưng graph vẫn được tạo lại theo từng request. Async checkpointer hiện được mở trong context manager của từng lần gọi, nên không thể chỉ lưu graph toàn cục rồi giữ tham chiếu đến checkpointer đã đóng.

**Yêu cầu sửa:** Thiết kế vòng đời graph và async checkpointer phù hợp với vòng đời ứng dụng (ví dụ app lifespan) để tái sử dụng an toàn. Không chia sẻ state giữa các session và không giữ checkpointer đã đóng.

**Kiểm tra:** Có test chứng minh graph được tái sử dụng qua nhiều request, đồng thời session/thread isolation vẫn đúng.

### 2. Thực hiện đúng fast path sinh SQL

**Vị trí:** `src/agents/sql_generator.py`, `src/agents/analytics/task_executor.py`, `src/agents/prompts/sql_generator_prompt.py`.

**Vấn đề:** Router đã cho câu hỏi `DIRECT` bỏ qua Planner và Evidence Analyzer, nhưng `agenerate_sql` vẫn gọi DeepAgent. Prompt của SQL Generator còn yêu cầu điều tra qua tools trước khi sinh SQL. Vì vậy chưa có luồng SQL trực tiếp bằng `llm.with_structured_output(SQLGenerationResult)` như Pha 4 mô tả; mục tiêu giảm latency và số lần gọi model chưa được chứng minh.

**Yêu cầu sửa:** Thêm đường sinh SQL trực tiếp, có structured output, cho câu hỏi `DIRECT`; chỉ dùng DeepAgent/tools ở các trường hợp thực sự cần. Giữ nguyên AST, RBAC, cost guard, HITL và audit trong Control Pipeline cho mọi SQL.

**Kiểm tra:** Thêm test xác nhận `DIRECT` gọi đúng structured-output path và bỏ qua tools/Planner/Evidence; `MULTI_STEP` vẫn dùng luồng hiện có. Đo hoặc ghi nhận số lần gọi model/latency trong eval thay vì suy ra từ tên fast path.

### 3. Không biến truy vấn rỗng hợp lệ thành lỗi semantic

**Vị trí:** `src/agents/analytics/semantic_validator.py:88-132`; được gọi từ `src/agents/analytics/task_executor.py:181-232`.

**Vấn đề:** Mọi truy vấn trả về 0 dòng với ngày ngoài phạm vi TPC-H đều bị đánh dấu semantic error, dù người dùng có thể chủ ý hỏi dữ liệu năm đó. `question` được truyền vào validator nhưng chưa được dùng. Executor sau đó đưa lỗi này vào vòng tự sửa, có thể đổi ý nghĩa câu hỏi hoặc kết thúc bằng lỗi thay vì trả lời rõ rằng không có bản ghi phù hợp.

**Yêu cầu sửa:** Phân biệt điều kiện lọc sai với yêu cầu hợp lệ nằm ngoài phạm vi dữ liệu. Không tự đổi năm hoặc filter do người dùng yêu cầu. Với câu hỏi hợp lệ nhưng không có dữ liệu, giữ kết quả thành công và để synthesizer trả lời `no_data`.

**Kiểm tra:** Có test cho câu hỏi yêu cầu năm 2024 trả về no-data mà không bị sửa thành năm 1992–1998; vẫn phát hiện trường hợp SQL sinh sai ngày so với câu hỏi.

### 4. Làm cho kiểm tra aggregate NULL dựa trên biểu thức, không dựa vào alias

**Vị trí:** `src/agents/analytics/semantic_validator.py:57-83`.

**Vấn đề:** Validator dò aggregate bằng các từ khóa trong tên cột kết quả, nên bỏ sót alias trung tính như `metric`, và không nhận diện `MIN`/`MAX`. Ngược lại, cột không phải aggregate nhưng có tên chứa `price`, `cost`, v.v. có thể bị xem nhầm là aggregate.

**Yêu cầu sửa:** Xác định aggregate từ SQL đã parse hoặc metadata cấu trúc có sẵn. Phân biệt aggregate NULL hợp lệ khi không có hàng phù hợp với lỗi thực sự; không dùng alias làm bằng chứng duy nhất.

**Kiểm tra:** Cover `SUM`, `AVG`, `MIN`, `MAX` với alias trung tính; cover aggregate NULL hợp lệ trên tập rỗng và cột không phải aggregate có tên chứa từ khóa.

### 5. Giới hạn categorical validation đúng predicate và bắt lỗi phù hợp

**Vị trí:** `src/agents/analytics/semantic_validator.py:134-156`.

**Vấn đề:** Validator quét mọi string literal trong SQL, không chỉ predicate trên cột categorical. Điều này có thể chẩn đoán nhầm literal trong SELECT/CASE hoặc điều kiện không liên quan. Cách nhận diện chỉ dựa alias/prefix cũng bỏ sót lỗi chính tả như `AUTOMOBLIE`.

**Yêu cầu sửa:** Chỉ đối chiếu literal với đúng cột categorical trong predicate; dùng registry/giá trị chuẩn hiện có để đưa feedback an toàn. Không tự sửa literal khi chưa xác định được cột và ý định rõ ràng.

**Kiểm tra:** Test alias `AUTO` được phát hiện trên `c_mktsegment`; typo được xử lý theo chính sách đã chọn; literal giống alias ở SELECT hoặc cột khác không tạo false positive.

### 6. Kiểm tra benchmark thực sự chứng minh RBAC và multi-step

**Vị trí:** `evals/benchmark_runner.py:188-203` và mục Pha 5 trong `docs/ARCHITECTURE_V4_1_IMPLEMENTATION_PLAN.md`.

**Vấn đề:** Runner nhận `--role ANALYST`, nhưng sau khi gọi Supervisor lại chạy SQL trực tiếp trên DuckDB rồi so sánh raw rows. Cách này không xác minh dữ liệu/API artifacts trả về cho Analyst đã được mask. Runner cũng chưa đánh giá `ResponsePackage` cho kịch bản multi-step như plan nêu. Các test `evals/test_benchmark_matrix.py` và kiểm tra Analyst masking chưa có.

**Yêu cầu sửa:** Tách execution-accuracy benchmark khỏi kiểm tra RBAC. Thêm test/eval kiểm tra response thực tế của Analyst đối với cột PII và đánh giá response multi-step dựa trên findings mong đợi. Không tuyên bố benchmark này chứng minh masking nếu nó chỉ chạy SQL trực tiếp trên connection.

**Kiểm tra:** Có test role ADMIN/ANALYST với kết quả trả về thực tế; có ít nhất một kịch bản multi-step được chấm theo numeric findings.

### 7. Đồng bộ trạng thái semantic failure với audit trail

**Vị trí:** `src/agents/analytics/task_executor.py:208-232`.

**Vấn đề:** Control Pipeline ghi audit là `SUCCESS` sau khi SQL thực thi thành công; sau đó semantic validator có thể trả artifact `SEMANTIC_ERROR`, nhưng kết quả semantic này không được ghi vào audit. Khi đó lịch sử vận hành không cho thấy vì sao task cuối cùng bị đánh dấu lỗi.

**Yêu cầu sửa:** Làm rõ hai khái niệm “SQL execution succeeded” và “semantic validation failed”; ghi verdict semantic theo đường audit phù hợp hoặc liên kết nó với audit event gốc. Không làm giảm tính xác thực của audit sự kiện thực thi.

**Kiểm tra:** Test xác nhận audit trail giữ được cả kết quả thực thi SQL lẫn semantic verdict cuối cùng.

## Báo cáo benchmark đã commit

`evals/reports/benchmark_report.json` giảm từ 50 query xuống 3 query và vẫn thể hiện 100% VSR/EX. Báo cáo hiện có latency trung bình 1 ms và dữ liệu khớp chế độ mock. Nếu đây chỉ là smoke test, hãy lưu ra file riêng hoặc khôi phục report đầy đủ để không thay thế kết quả benchmark trước đó bằng báo cáo nhỏ, dễ gây hiểu nhầm.

## Mâu thuẫn giữa hai implementation plan

`docs/ARCHITECTURE_V4_1_IMPLEMENTATION_PLAN.md` được dùng làm chuẩn cho review này. Tuy nhiên `docs/AGENT_ARCHITECTURE_IMPLEMENTATION_PLAN.md` vẫn yêu cầu tối đa 3 task với evidence check sau từng query và trạng thái `PARTIAL` khi chưa đủ evidence. Code hiện chạy toàn bộ task đang chờ trong một lượt `executor_node` (`src/agents/analytics/nodes.py`) và Evidence Analyzer đánh dấu evidence là đủ khi chạm giới hạn (`src/agents/analytics/evidence_analyzer.py`).

Hãy xác nhận tài liệu nào còn hiệu lực. Nếu yêu cầu cũ vẫn còn, cập nhật code để kiểm tra sau mỗi task và trả `PARTIAL` cùng giới hạn evidence; nếu plan mới thay thế yêu cầu cũ, đánh dấu tài liệu cũ là superseded để tránh triển khai nhầm.

## Quy tắc và phạm vi

- Giữ nguyên SELECT-only và bắt buộc mọi query đi qua AST Sanitizer, RBAC, Cost Guard, HITL khi cần, Executor và Audit Logger.
- Giữ `MAX_TASK_RETRIES = 3`; không tăng retry để che lỗi validator.
- Không chạm vào thay đổi chưa commit ngoài phạm vi V4.1 nếu không liên quan trực tiếp.
- Giữ schema grounding gọn theo TPC-H; không thêm vector database hoặc semantic memory.
- Không sửa frontend trong lượt này.

## Xác minh sau khi sửa

Chạy các test liên quan tới integrity, task executor, semantic validator, graph lifecycle, adaptive router và grounding; bổ sung test RBAC/multi-step còn thiếu. Sau đó chạy lint và toàn bộ suite theo lệnh trong plan. Báo cáo chính xác các lệnh đã chạy và kết quả; không mô tả mock benchmark như kết quả hiệu năng thực.

Review trước đó chỉ đọc test, không chạy test suite.
