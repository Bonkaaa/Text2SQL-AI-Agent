# Kiến trúc Hệ thống Tác nhân AI (Hybrid AI Agent Architecture v4)

> **Trạng thái**: Chuẩn hiện hành (khớp mã nguồn `src/agents/`, `src/utils/`, `src/models/`)

---

## 1. Triết lý thiết kế cốt lõi

Kiến trúc AI Agent của hệ thống được thiết kế theo mô hình **Đa tác nhân lai (Hybrid Multi-Agent Architecture)** dựa trên ba nguyên tắc kỹ thuật:

1. **Phân tách suy luận xác suất và kiểm soát tất định**: Mô hình ngôn ngữ lớn (LLM) chỉ đảm nhiệm hiểu ý định, lập kế hoạch phân rã, sinh dự thảo SQL và diễn giải tóm tắt. Toàn bộ khâu thẩm định an ninh cú pháp (AST), kiểm soát truy cập cột nhạy cảm (RBAC), ước lượng chi phí (`EXPLAIN`), kiểm soát ngân sách thực thi (`QueryBudget`), đối soát số học hậu thực thi (Gate 4 Verification) và bơm dữ liệu vào cấu trúc hiển thị (Data Hydration) đều thực thi bằng mã nguồn Python tất định.
2. **Nhạc trưởng thuần túy và cô lập ngữ cảnh tác nhân con (Pure Orchestrator + CompiledSubAgents)**: Tác nhân điều phối trung tâm (`Master Supervisor`) không trực tiếp giữ công cụ truy vấn kho dữ liệu nhằm tránh phình ngữ cảnh và ngăn LLM đi tắt qua hàng rào an toàn. Các tác vụ chuyên sâu được ủy quyền cho hai tác nhân con độc lập: `consultation-agent` và `analytics-subagent`.
3. **Quản trị ngân sách thực thi ở cấp Backend (`QueryBudget` — `src/agents/analytics/query_budget.py`)**: Mỗi lượt hỏi được cấp một đối tượng ngân sách bất biến chặn trần tài nguyên:
   - `HARD_MAX_TASKS = 3`: Tối đa 3 nhiệm vụ con trong một kế hoạch phân tích.
   - `HARD_MAX_SQL_DISPATCHES = 5`: Tối đa 5 lần gửi truy vấn xuống đường ống kiểm soát (tính cả các lần tự sửa lỗi).
   - `HARD_MAX_RETRIES_PER_TASK = 3`: Tối đa 3 lần thử lại tự sửa lỗi cho mỗi nhiệm vụ.
   - `HARD_MAX_EXPLAIN_PROBES = 16`: Giới hạn số lượt gọi thăm dò `EXPLAIN`.
   - `HARD_MAX_ACTIVE_SECONDS = 120.0`: Thời gian xử lý chủ động tối đa 120 giây (tách biệt đồng hồ xử lý chủ động với thời gian tạm dừng chờ con người phê duyệt HITL, đi kèm `ExecutionCancellationToken` để hủy an toàn các tiến trình chạy lố giờ).

---

## 2. Tầng 0: Tiền kiểm an ninh hai lớp, làm rõ yêu cầu và phân giải ngữ cảnh

Trước khi khởi chạy đồ thị tác nhân nặng, câu hỏi người dùng đi qua chuỗi xử lý biên tại Backend:

1. **Lớp 1 — Tiền kiểm biểu thức chính quy cục bộ (`src/agents/guardrails/regex_guard.py`)**:
   - Hàm `evaluate_input_preflight_regex` quét tức thời với chi phí 0 token để chặn các yêu cầu chứa mẫu tấn công tiêm chỉ thị (*prompt injection*), yêu cầu thay đổi cấu trúc/dữ liệu rõ ràng (DDL/DML) hoặc truy vấn hệ thống trái phép.
2. **Lớp 2 — Cổng tiền kiểm LLM hợp nhất (`src/agents/preflight_gatekeeper.py`, `clarification.py`)**:
   - Sử dụng mô hình Tier 2 sinh đầu ra có cấu trúc `InputPreflightEvaluation` trong một lượt gọi duy nhất để đồng thời: (i) thẩm định an toàn ngữ nghĩa và phạm vi nghiệp vụ, (ii) phát hiện câu hỏi mơ hồ thiếu tham số trọng yếu (như mốc thời gian, chiều so sánh, chỉ số mục tiêu) để sinh câu hỏi làm rõ kèm 2–4 gợi ý chọn nhanh, và (iii) trích xuất bản nháp ý định `intent_draft`.
3. **Phân giải ngữ cảnh hội thoại đa lượt (`src/agents/turn_resolution.py`, `analytics/intent.py`, `comparison_period.py`)**:
   - Kế thừa có kiểm soát phạm vi lọc từ các lượt hội thoại trước (có thẩm tra lại theo quyền RBAC hiện thời của người dùng), phân giải kỳ gốc và kỳ đối chiếu (ví dụ: *"so với năm trước"*, *"quý kế tiếp"*) và đóng băng thành hợp đồng `AnalysisContext` + danh sách `AnalysisRequirement` cố định cho toàn bộ lượt thực thi, ngăn hiện tượng trôi phạm vi (*scope drift*).

---

## 3. Tầng 1: Master Supervisor và nhánh Tư vấn lược đồ

- **Master Supervisor (`src/agents/supervisor.py`)**:
  - Khởi tạo qua `create_deep_agent` với không gian trạng thái cô lập theo phiên (`StateBackend` gắn với `thread_id`) và lưu trữ bền vững trên `SqliteSaver` (`data/checkpoints.sqlite`, chế độ WAL).
  - Tích hợp 3 lớp middleware bảo vệ vòng đời hội thoại: `SummarizationMiddleware` (tự động tóm tắt khi lịch sử vượt 40 tin nhắn, giữ nguyên 20 tin nhắn gần nhất), `ModelCallLimitMiddleware` (giới hạn 20 lượt gọi LLM/lượt chạy, 100 lượt/luồng) và `ToolCallLimitMiddleware` (20 lượt gọi công cụ/lượt chạy, 100 lượt/luồng).
- **Nhánh Tư vấn lược đồ (`consultation-agent` — `src/agents/consultation.py`, `tools/metadata_tools.py`)**:
  - Phục vụ các câu hỏi tra cứu cấu trúc bảng, ý nghĩa cột, quan hệ khóa ngoại và công thức chỉ số nghiệp vụ mà không cần quét dữ liệu thực tế, sử dụng bộ công cụ siêu dữ liệu chỉ đọc (`list_tables_summary`, `inspect_table_schema`, `find_join_path` bằng BFS, `list_semantic_metrics`).

---

## 4. Tầng 2: Đồ thị thực thi phân tích đa bước (`Analytics Subgraph` — 7 nút)

Tác nhân `analytics-subagent` (`src/agents/analytics/graph.py`) được biên dịch từ `StateGraph(AnalyticsState)` gồm **7 nút xử lý** và bọc thành `CompiledSubAgent` qua `RunnableLambda`:

1. **`router` (`classify_analysis_mode`)**: Phân loại yêu cầu thành hai chế độ thực thi thích ứng:
   - `DIRECT`: Câu hỏi đơn giản một mục tiêu — bỏ qua bước gọi LLM lập kế hoạch, dựng trực tiếp 1 `AnalysisTask` tất định để giảm độ trễ.
   - `MULTI_STEP`: Câu hỏi phân tích đa chiều, so sánh biến động hoặc tìm nguyên nhân — chuyển sang `planner`.
2. **`planner` (`planner.py`)**: Phân rã yêu cầu thành kế hoạch `AnalysisPlan` có cấu trúc gồm tối đa 3 nhiệm vụ tuần tự (`AnalysisTask`), mỗi nhiệm vụ gắn rõ mục tiêu, chỉ số ngữ nghĩa và tập bảng dự kiến.
3. **`executor` (`task_executor.py`)**: Thực thi nhiệm vụ hiện thời theo quy trình 4 bước khép kín:
   - *Liên kết lược đồ & giá trị danh mục (`schema_retriever.py`)*: Chọn bảng theo từ khóa ngữ nghĩa, tự động tìm bảng cầu nối ngắn nhất qua thuật toán **BFS** (`find_join_path`), nạp công thức chỉ số chuẩn từ `TPCH_SEMANTIC_METRICS` và đối khớp mờ giá trị thực tế trong CSDL bằng thư viện **`rapidfuzz`** (`categorical_search.py`, ngưỡng tương đồng $\ge 65$).
   - *Sinh câu lệnh SQL (`sql_generator.py`)*: Gọi mô hình Tier 1 (`temperature = 0.0`) sinh kết quả `SQLGenerationOutput` theo phương ngữ đích.
   - *Tiền kiểm ngữ nghĩa & kế hoạch (`semantic_validator.py`, `verification.py`)*: Đối chiếu câu SQL với yêu cầu nhiệm vụ (`verify_sql_pre_execution`) trước khi chuyển xuống đường ống kiểm soát.
   - *Ủy quyền thực thi qua `Control & Diagnostic Pipeline`* và kích hoạt vòng lặp tự sửa lỗi tối đa 3 lần nếu gặp lỗi cú pháp/lược đồ có thể khắc phục (tuyệt đối không retry các lỗi vi phạm chính sách bảo mật như `BLOCKED_RBAC` hoặc `FORBIDDEN_STATEMENT`).
4. **`evidence` (`evidence_analyzer.py`)**: Thu thập kết quả thực thi thành các gói bằng chứng `TaskEvidence` và kiểm tra tiến độ hoàn thành danh sách nhiệm vụ để lặp lại `executor` nếu còn nhiệm vụ kế tiếp.
5. **`verification` (`verification.py` — Gate 4)**: Thực thi kiểm chứng hậu thực thi tất định (`verify_post_execution`), trích xuất các khẳng định số học đã xác thực (`VerifiedFact`), kiểm tra dòng dõi bao phủ dữ liệu (`ArtifactCoverageLineage`), đối soát bất biến cộng gộp phân vùng (*4-condition Additive Partition Rollup Proof*) và kiểm tra nhất quán tổng số liệu xuyên bảng/biểu đồ.
6. **`completion` (`evaluate_completion`)**: Đánh giá toàn bộ bằng chứng so với tập `AnalysisRequirement` ban đầu; hỗ trợ lập kế hoạch bù có giới hạn (*bounded replan*) nếu còn thiếu chiều dữ liệu và ngân sách `QueryBudget` vẫn còn hiệu lực.
7. **`presentation` (`response_synthesizer.py`)**: Tổng hợp gói phản hồi cuối cùng theo quy trình 2 nhịp (xem Mục 6).

---

## 5. Tầng 3: Đường ống kiểm soát an toàn tất định (`Control & Diagnostic Pipeline` — 8 nút)

Đồ thị `StateGraph(ControlState)` (`src/agents/control_pipeline/builder.py`) gồm **8 nút tất định**, đóng vai trò cổng an ninh bắt buộc cho mọi câu lệnh SQL:

1. **`ast_check` (`src/utils/ast_sanitizer.py`)**: Phân tích câu lệnh bằng `sqlglot` thành cây AST; từ chối chuỗi đa câu lệnh và cấm cứng 9 nhóm lệnh ghi/quản trị (`Insert`, `Update`, `Delete`, `Drop`, `Alter`, `Create`, `TruncateTable`, `Command`, `Merge`); tự động gắn giới hạn `LIMIT 1000` nếu câu truy vấn trả bản ghi chi tiết chưa có giới hạn.
2. **`rbac_check` (`src/utils/rbac_enforcer.py`)**: Áp dụng chính sách **Fail-Closed Zero-Trust RBAC**. Kiểm tra quyền truy cập bảng và quét toàn bộ tham chiếu cột (bao gồm cả trường hợp dùng wildcard `SELECT *` trên bảng chứa PII). Nếu người dùng vai trò `Analyst` chạm vào bất kỳ cột nào trong 6 cột PII (`c_phone`, `c_address`, `c_acctbal`, `s_phone`, `s_address`, `s_acctbal`), truy vấn bị chặn ngay lập tức với trạng thái `BLOCKED_RBAC`.
3. **`cost_guard` (`db_connector.py`)**: Chạy mô phỏng `EXPLAIN (FORMAT JSON)` với timeout riêng (`5.0s`, nghiêm cấm `EXPLAIN ANALYZE`) để ước tính số dòng quét, dung lượng byte quét và phát hiện sớm lỗi binder/catalog từ DuckDB. Chặn cứng nếu dung lượng ước tính vượt trần ngân sách `max_bytes_scanned` (mặc định 1 GB).
4. **`hitl_gate` (`hitl_evaluator.py`, `pending_store.py`)**: Chấm điểm rủi ro tổng hợp (**Composite Risk Scoring**, thang 0–100) dựa trên 4 tiêu chí: (i) tỷ lệ dung lượng quét so với ngân sách ($\ge 40\%$ cộng 30 điểm, $\ge 70\%$ cộng 45 điểm), (ii) số dòng quét vượt `1.500.000` dòng (+25 điểm), (iii) truy vấn bảng lớn (`lineitem`, `orders`, `partsupp`) thiếu bộ lọc cột thời gian trong `WHERE` (+35 điểm), và (iv) nguy cơ tích Đề-các / `CROSS JOIN` (+50 điểm). Nếu tổng điểm $\ge 45$, luồng thực thi tạm dừng, lưu hồ sơ vào `pending_approvals` kèm chữ ký bất biến `canonical_sql` + `SourceIdentity`. Khi người dùng phê duyệt tiếp tục, hệ thống thẩm tra quyền sở hữu nguyên tử (atomic claim) và xác nhận nguồn dữ liệu cũng như chính sách RBAC không thay đổi trước khi cho phép chạy.
5. **`execute` (`db_connector.py`)**: Thực thi câu lệnh chỉ đọc trên DuckDB với giới hạn thời gian `query_timeout_seconds = 30s`, chuẩn hóa kiểu dữ liệu số chính xác (`typed-v1`) và cô lập worker nếu quá thời gian dọn dẹp.
6. **`err_node`** & 7. **`diagnostic` (`diagnostic.py`)**: Chuẩn hóa mã lỗi và phân tích nguyên nhân gốc rễ, sinh hướng dẫn sửa lỗi có cấu trúc (*actionable feedback*) gửi trả về `executor` để phục vụ vòng lặp tự sửa lỗi.
8. **`audit` (`src/utils/audit_logger.py`)**: Ghi nhận bất biến 100% lượt thực thi (thành công, thất bại, bị chặn bảo mật hoặc chờ/từ chối HITL) vào bảng `audit_logs`.

---

## 6. Tầng 4: Tổng hợp phản hồi hai nhịp định kiểu mạnh (`ResponseSynthesizer`)

Nhằm loại bỏ nguy cơ LLM chép sai con số hoặc làm vỡ định dạng giao diện, nút `presentation` (`src/agents/analytics/response_synthesizer.py`) tách quá trình tổng hợp thành **2 nhịp**:

- **Nhịp 1 — Quyết định cấu trúc và diễn giải một lượt (`SynthesisDecision`)**: LLM chỉ nhận bản tóm tắt thống kê và danh sách `VerifiedFact` để chọn loại biểu đồ phù hợp, ánh xạ trục `x_key`/`y_keys` và viết lời nhận xét điều hành; tiếp đó hàm tất định `validate_and_reconcile_narrative` đối soát lại văn bản để bảo đảm không mâu thuẫn với số liệu đã xác minh.
- **Nhịp 2 — Bơm dữ liệu tất định (Deterministic Data Hydration)**: Mã nguồn Python trực tiếp trích xuất các bản ghi gốc từ kết quả kho dữ liệu để đúc thành gói hợp đồng **`ResponsePackage`** (Pydantic v2, `src/models/artifacts.py`) gồm `KpiArtifact`, `ChartArtifact`, `TableArtifact` và `CalloutArtifact` gửi về Frontend.
