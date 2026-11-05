# Kế hoạch Triển khai Kiến trúc Text2SQL Agent v4.1 (Pragmatic Minimalist)

Tài liệu này ghi lại toàn bộ lộ trình triển khai chi tiết cho việc nâng cấp hệ thống Text-to-SQL Analytics trên nhánh `feature/tpc-h` từ v4.0 lên v4.1. Kế hoạch tuân thủ tuyệt đối triết lý **Pragmatic Minimalist**, nguyên tắc **Ponytail** (chống over-engineering, loại bỏ mã thừa, ưu tiên tái sử dụng code có sẵn) và phương pháp luận **Test-Driven Development (TDD)** (viết bài test kiểm chứng lỗi trước, code tối giản để vượt qua test, sau đó mới refactor).

---

## 1. TỔNG QUAN MỤC TIÊU & CHỈ SỐ KỲ VỌNG

### 1.1. Hiện trạng & Điểm nghẽn cần tháo gỡ
1. **Lỗi đứt gãy metadata (Bug P0)**: `ControlPipelineOutput` không trả về `row_count`, `tables_used`, `columns_used`, khiến `QueryArtifact` luôn nhận `row_count = 0`.
2. **Lỗi xử lý kết quả rỗng (Bug P0)**: `ResponseSynthesizer` phân loại sai kết quả rỗng hợp lệ (`data == []`) thành lỗi thực thi hệ thống.
3. **Thiếu Semantic Validation (Bug P0)**: Các câu truy vấn có điều kiện lọc sai giá trị (ví dụ: `c_mktsegment = 'AUTO'`) không bị AST hay DuckDB báo lỗi nhưng trả về 0 dòng mà hệ thống không nhận biết được.
4. **Over-orchestration**: Câu hỏi đơn mục tiêu vẫn phải qua 4-5 bước LLM (Planner -> DeepAgent Generator -> Evidence Analyzer -> Synthesizer), gây độ trễ cao (~6-8s).
5. **Re-compile đồ thị trong runtime**: `run_control_pipeline` và `generate_sql` liên tục biên dịch lại StateGraph ở mỗi lượt gọi task và mỗi lần retry.

### 1.2. Mục tiêu đo lường được sau khi hoàn thành
- **Độ trễ trung bình (P50 Latency)**: Giảm từ **~6.8 giây** xuống **~2.2 giây** cho các câu truy vấn đơn mục tiêu (DIRECT).
- **Số lượt gọi mô hình (LLM Calls)**: Giảm từ **4-5 calls/request** xuống còn **2 calls/request** cho 80% câu hỏi thông thường.
- **Tỷ lệ chính xác thực thi (Execution Accuracy - EX)**: Tăng tối thiểu 15-20% nhờ loại trừ triệt để lỗi mất số dòng và nhận diện được silent execution failures.
- **Hàng rào an toàn**: Bảo đảm 100% các câu truy vấn bắt buộc đi qua AST Sanitizer, RBAC Enforcer, Cost Guard, HITL Approval và Audit Logger.

---

## 2. CAM KẾT PONYTAIL: NHỮNG GÌ BỊ CẮT BỎ (YAGNI CUTS)

Tuân thủ nguyên tắc Ponytail, chúng ta kiên quyết loại bỏ các thành phần phức tạp không cần thiết từ bản đề xuất học thuật v4.1:
1. **KHÔNG dùng Vector Database (ChromaDB) / BM25 cho Schema Retrieval**: TPC-H chỉ có đúng 8 bảng, 61 cột. Toàn bộ schema chỉ tốn ~1.200 token. Sử dụng keyword map kết hợp thuật toán BFS tìm đường JOIN khóa ngoại (Foreign Key Graph) chạy dưới 2ms, độ chính xác 100%, chi phí 0 đồng.
2. **KHÔNG tạo 2 tầng Pydantic kép QuerySpec VÀ QueryContract**: Tránh lãng phí 1-2 lượt gọi LLM trung gian. Tích hợp trực tiếp các kỳ vọng kiểm tra vào `AnalysisTask` và Semantic Validator.
3. **TẠM HOÃN (DEFER) Semantic Memory (AgentSM)**: Không xây dựng kho lưu trữ vector trajectory cho bộ benchmark cố định 8 bảng TPC-H, tránh nguy cơ rò rỉ dữ liệu (data leakage) và phức tạp hóa việc quản lý trạng thái phiên.
4. **KHÔNG phân rã AST kiểm thử từng CTE**: Tận dụng triệt để module `diagnostic.py` có sẵn để bắt lỗi trực tiếp từ DuckDB.

---

## 3. LỘ TRÌNH TRIỂN KHAI 5 PHA TDD (PHASED TDD ROADMAP)

```mermaid
flowchart TD
    P1[Pha 1: Sửa Lỗi Cốt lõi & Lineage\nP0 Bugs & Data Contracts] --> P2[Pha 2: Lifecycle & Async Native\nSingleton Graph & Non-blocking]
    P2 --> P3[Pha 3: Semantic Result Validation\nDeterministic Layer 3 Validator]
    P3 --> P4[Pha 4: Fast-Path Router & Single-Hop SQL\nDirect vs Multi-step Routing]
    P4 --> P5[Pha 5: Graph Grounding & Tiered Benchmark\nBFS Auto Join & Role Evaluation]
```

---

### PHA 1: KHẮC PHỤC LỖI CỐT LÕI (P0 INTEGRITY & LINEAGE)

- **Mục tiêu**: Đảm bảo số dòng và metadata các bảng/cột sử dụng truyền thông suốt từ Control Pipeline sang Task Executor; sửa dứt điểm lỗi coi kết quả rỗng là lỗi thực thi trong ResponseSynthesizer.
- **Tệp kiểm thử TDD (RED First)**: `tests/test_p0_integrity.py`
  - `test_control_pipeline_output_lineage()`: Kiểm tra `run_control_pipeline` trả về `row_count`, `tables_used`, `columns_used` đầy đủ.
  - `test_task_executor_artifact_metadata()`: Kiểm tra `QueryArtifact` nhận đúng các trường này, không bị gán mặc định về 0.
  - `test_response_synthesizer_empty_result_success()`: Kiểm tra câu truy vấn thành công với `data=[]` trả về `CalloutArtifact(variant="no_data")`, không trả về `variant="error"`.
- **Các tệp mã nguồn thay đổi**:
  - `src/models/state.py`: Mở rộng `ControlPipelineOutput` thêm `row_count: int`, `tables_used: list[str]`, `columns_used: list[str]`.
  - `src/agents/control_pipeline/nodes.py`: Hàm `execute_node()` gán đầy đủ 3 trường này vào đối tượng trả về `output`.
  - `src/agents/analytics/response_synthesizer.py`: Phân biệt rõ `successful_artifacts` (status == SUCCESS) và `artifacts_with_data` (có data). Trả về thông báo tự nhiên khi dữ liệu rỗng.
- **Tiêu chí hoàn thành (Acceptance Criteria)**: `pytest tests/test_p0_integrity.py -v` vượt qua 100%.

---

### PHA 2: QUẢN LÝ VÒNG ĐỜI GRAPH & TỐI ƯU BẤT ĐỒNG BỘ (LIFECYCLE & ASYNC)

- **Mục tiêu**: Loại bỏ overhead biên dịch lại StateGraph và DeepAgent trong runtime loop; chuyển sang gọi async native.
- **Tệp kiểm thử TDD (RED First)**: `tests/test_graph_lifecycle.py`
  - `test_control_pipeline_singleton()`: Kiểm tra `get_control_pipeline_graph_singleton()` trả về cùng 1 id đối tượng qua nhiều lần gọi.
  - `test_async_execution_native()`: Kiểm tra `aexecute_analysis_task` gọi trực tiếp `agenerate_sql` không qua `asyncio.to_thread`.
- **Các tệp mã nguồn thay đổi**:
  - `src/agents/control_pipeline/builder.py`: Thêm hàm getter singleton `get_control_pipeline_graph_singleton()`.
  - `src/agents/analytics/task_executor.py`: Nạp graph singleton vào `run_control_pipeline`, thay thế `generate_sql` bằng `await agenerate_sql(...)`.
  - `src/agents/supervisor.py`: Tái sử dụng đối tượng supervisor compiled graph.
- **Tiêu chí hoàn thành (Acceptance Criteria)**: `pytest tests/test_graph_lifecycle.py -v` vượt qua 100%.

---

### PHA 3: XÁC MINH NGỮ NGHĨA THỰC THI (DETERMINISTIC SEMANTIC VALIDATION)

- **Mục tiêu**: Ngăn chặn silent execution failures (SQL chạy thành công nhưng sai điều kiện lọc hoặc sai danh mục) bằng quy tắc Python thuần.
- **Tệp kiểm thử TDD (RED First)**: `tests/test_semantic_validator.py`
  - `test_validate_unexpected_empty_out_of_date_bounds()`: Phát hiện filter ngày ngoài phạm vi `1992-01-01` đến `1998-08-02`.
  - `test_validate_unexpected_empty_invalid_categorical()`: Phát hiện filter sai danh mục như `'AUTO'`.
  - `test_validate_null_aggregates()`: Phát hiện các cột hàm tổng hợp bị toàn bộ NULL.
  - `test_validate_pass_on_valid_data()`: Trả về `is_valid = True` tức thì khi dữ liệu hợp lệ (0ms, 0 LLM call).
- **Các tệp mã nguồn thay đổi**:
  - `src/agents/analytics/semantic_validator.py` [TẠO MỚI]: Viết hàm `validate_execution_semantics` (< 100 dòng code Python thuần).
  - `src/agents/analytics/task_executor.py`: Tích hợp bước gọi `validate_execution_semantics` ngay sau khi Control Pipeline hoàn tất. Nếu phát hiện vi phạm, kích hoạt vòng lặp tự sửa lỗi (Self-Correction tối đa 3 lần).
- **Tiêu chí hoàn thành (Acceptance Criteria)**: `pytest tests/test_semantic_validator.py -v` vượt qua 100%.

---

### PHA 4: PHÂN LUỒNG THÍCH ỨNG & SINH SQL ĐƠN NHỊP (FAST-PATH ROUTER & STRUCTURED SQL)

- **Mục tiêu**: Phân loại câu hỏi đơn (`DIRECT`) và đa bước (`MULTI_STEP`) ngay tại cửa ngõ Analytics Subgraph; bỏ qua Planner và Evidence Analyzer cho câu hỏi đơn; sinh SQL trong 1 nhịp duy nhất (<1.5s).
- **Tệp kiểm thử TDD (RED First)**: `tests/test_adaptive_router.py` & `tests/test_single_hop_sql.py`
  - `test_router_direct_classification()`: Phân loại đúng các câu hỏi đơn mục tiêu vào chế độ `DIRECT`.
  - `test_router_multistep_classification()`: Phân loại đúng các câu hỏi phân tích đa chiều vào chế độ `MULTI_STEP`.
  - `test_fast_path_graph_execution()`: Kiểm tra đồ thị chạy thẳng `executor -> presentation` khi `mode == DIRECT`.
- **Các tệp mã nguồn thay đổi**:
  - `src/agents/analytics/graph.py`: Bổ sung router node nhẹ và các conditional edges rẽ nhánh.
  - `src/agents/analytics/nodes.py`: Cập nhật `planner_node` nạp `schema_context` vào `generate_analysis_plan` (giải quyết tình trạng Planner bị "mù" schema).
  - `src/agents/sql_generator.py`: Tinh giản luồng sinh SQL mặc định: dùng `llm.with_structured_output(SQLGenerationResult)` trực tiếp với prompt đầy đủ DDL và quy tắc DuckDB.
- **Tiêu chí hoàn thành (Acceptance Criteria)**: `pytest tests/test_adaptive_router.py tests/test_single_hop_sql.py -v` vượt qua 100%.

---

### PHA 5: GROUNDING ĐỒ THỊ TỰ ĐỘNG & PHÂN TẦNG BENCHMARK

- **Mục tiêu**: Tự động tìm đường nối bảng và bảng cầu nối qua thuật toán BFS có sẵn; mở rộng runner benchmark đánh giá đa bước và quyền bảo mật RBAC.
- **Tệp kiểm thử TDD (RED First)**: `tests/test_grounding_profiling.py` & `evals/test_benchmark_matrix.py`
  - `test_bfs_bridge_table_resolution()`: Kiểm tra tự động bổ sung `orders` và `lineitem` khi chọn `customer` và `part`.
  - `test_schema_profiling_context()`: Kiểm tra context nạp vào LLM chứa đầy đủ khoảng ngày và giá trị danh mục TPC-H.
  - `test_benchmark_runner_analyst_role()`: Kiểm tra benchmark runner kiểm thử thành công quyền che mờ dữ liệu của vai trò `ANALYST`.
- **Các tệp mã nguồn thay đổi**:
  - `src/agents/schema_retriever.py`: Tái sử dụng hàm `find_join_path` từ `metadata_tools.py` để tự động hóa việc tìm đường JOIN. Xóa bỏ các khối `if/else` thủ công.
  - `evals/benchmark_runner.py`: Thêm ma trận kiểm thử role `ANALYST` và bổ sung hàm đánh giá `ResponsePackage` cho các kịch bản multi-step.
- **Tiêu chí hoàn thành (Acceptance Criteria)**: Toàn bộ test suite chạy thành công, `benchmark_runner.py --limit 5` chạy thông suốt cả role ADMIN và ANALYST.

---

## 4. CHIẾN LƯỢC KIỂM THỬ TỔNG THỂ & TIÊU CHUẨN CHẤT LƯỢNG

```powershell
# Chạy toàn bộ unit test với đo lường độ phủ
pytest tests/ -v --cov=src --cov-report=term-missing

# Kiểm tra linting và chuẩn format code
ruff check .
ruff format --check .

# Chạy thử nghiệm benchmark 5 câu hỏi đầu tiên
python -m evals.benchmark_runner --dataset evals/datasets/benchmark_vi.json --limit 5
```

---

*Tài liệu này là căn cứ kỹ thuật chính thức để thực hiện mã nguồn theo từng pha. Mọi thay đổi mã nguồn bắt buộc tuân theo thứ tự từng pha một và vượt qua bài test TDD tương ứng trước khi chuyển sang pha tiếp theo.*
