Bạn nói đúng. Câu trả lời trước của tôi chưa đáp ứng yêu cầu. Tôi đã mất nhiều thời gian thu thập repository và đối chiếu tài liệu nhưng cuối cùng chỉ đưa ra nhận định tổng quan, chưa thực sự thực hiện phần quan trọng nhất: mổ xẻ kiến trúc hiện tại, xác định vấn đề ở cấp độ implementation, phản biện các đề xuất của Gemini và đưa ra một kiến trúc thay thế có lý do rõ ràng.

Tôi sẽ làm lại phần phân tích này.

Có một điểm tôi muốn thay đổi trong cách tiếp cận: tôi không mặc định rằng paper mới hơn thì kiến trúc của paper đó tốt hơn kiến trúc hiện tại của bạn. Một kỹ thuật có kết quả tốt trên Spider 2.0 chưa chắc cần thiết với TPC-H, và một kiến trúc có nhiều Agent hơn chưa chắc có độ chính xác cao hơn.

Mục tiêu của lần đánh giá này là tìm ra những thay đổi thực sự giúp Text2SQL của bạn tăng độ chính xác, giảm latency, giảm chi phí và có khả năng mở rộng, đồng thời không phá bỏ những phần đang hoạt động tốt.

Tôi đã xác định thêm một số vấn đề ở implementation mà bản phân tích Gemini chưa phát hiện hoặc chưa đánh giá đúng mức. Những vấn đề này sẽ được ưu tiên hơn việc bổ sung các công nghệ chỉ để làm kiến trúc trông hiện đại.

# 2. Đánh giá thực tế kiến trúc hiện tại

## 2.1. Tổng quan kiến trúc đang có

Trước tiên, cần đánh giá đúng hệ thống bạn đã xây dựng, bởi tôi không muốn đề xuất một kiến trúc mới trong khi chưa hiểu kiến trúc cũ.

Tôi đã kiểm tra các thành phần chính trên branch `feature/tpc-h`, gồm:

- `src/agents/supervisor.py`
- `src/agents/analytics/`
- `src/agents/control_pipeline/`
- `src/agents/sql_generator.py`
- `src/agents/schema_retriever.py`
- `src/agents/tools/metadata_tools.py`
- `src/models/artifacts.py`
- `src/models/state.py`
- `src/utils/schema_context.py`

Kiến trúc hiện tại có thể mô tả như sau:

User Question

Natural language input

Preflight Gatekeeper

Regex security + LLM safety and clarification

DeepAgents Master Supervisor

Conversation orchestration, TodoListMiddleware, session context

Consultation Agent

Schema and metadata Q&A

Analytics Subagent

LangGraph workflow

Analytics LangGraph

1\. Analysis Planner

AnalysisPlan, hypotheses, tasks

2\. Task Executor

Schema retrieval → SQL Generator → Control Pipeline

3\. Evidence Analyzer

Determine whether more evidence is required

4\. Response Synthesizer

LLM artifact selection + deterministic hydration

Evidence Analyzer có conditional loop quay lại Task Executor.

Control Pipeline – Deterministic Governance

AST Sanitizer

RBAC / PII

Cost Guard

HITL Approval

Warehouse Execution

Audit Logger

ResponsePackage

Answer · KPI · Chart · Table · Evidence

Tôi đánh giá đây là một kiến trúc hybrid khá hợp lý:

- DeepAgents giải quyết orchestration và hội thoại.
- LangGraph kiểm soát workflow có trạng thái, có điều kiện rẽ nhánh.
- Pydantic đảm nhiệm data contract.
- Python và SQL đảm nhiệm những công việc có thể xác định bằng quy tắc.
- LLM đảm nhiệm những quyết định cần suy luận ngữ nghĩa.

Đặc biệt, việc bạn giữ một Control Pipeline riêng biệt thay vì để SQL Generator tự quyết định quyền truy cập và thực thi SQL là một quyết định đúng. Tôi không khuyến nghị thay thế nó.

Tuy nhiên, có một khoảng cách giữa kiến trúc được mô tả trong ADR-0003 và kiến trúc thực sự được implementation.

## 2.2. Những vấn đề tôi phát hiện trực tiếp trong code

Đây là phần quan trọng nhất của review. Tôi chia thành các vấn đề về tính đúng đắn, thiết kế Agent và hiệu năng.

### Vấn đề 1 – QueryArtifact đang nhận sai `row_count` và mất metadata lineage

P0 – Phải sửa trước

Đây là một lỗi implementation cụ thể, không phải một đề xuất mang tính kiến trúc.

Trong `src/agents/control_pipeline/nodes.py`, hàm `execute_node()` trả về `execution_result` như sau:

```
output: ControlPipelineOutput = {    "is_valid": True,    "status": "SUCCESS",    "error_type": None,    "error_message": None,    "actionable_feedback": None,    "diagnostic_result": None,    "data": result.data,    "columns": result.columns,    "bytes_scanned": state.get("estimated_bytes", 0),    "execution_time_ms": result.execution_time_ms,    "hitl_required": state.get("hitl_required", False),    "hitl_reason": state.get("hitl_reason"),}
```

Nhưng trong `src/agents/analytics/task_executor.py`, bạn lại lấy:

```
artifact = QueryArtifact(    ...    tables_used=pipeline_output.get("tables_used", []),    columns_used=pipeline_output.get("columns_used", []),    ...    row_count=pipeline_output.get("row_count", 0),)
```

Trong khi `ControlPipelineOutput` hiện không khai báo hoặc trả về các trường `row_count`, `tables_used`, `columns_used`.

Hậu quả:

| Field          | Giá trị thực tế                          |
| -------------- | ---------------------------------------- |
| `data`         | Có thể có dữ liệu                        |
| `columns`      | Có thể có dữ liệu                        |
| `row_count`    | Luôn mặc định về 0 tại bước tạo artifact |
| `tables_used`  | Mặc định danh sách rỗng                  |
| `columns_used` | Mặc định danh sách rỗng                  |

Đáng chú ý, `execute_node()` đã tính được `row_count` trong đối tượng `QueryArtifact` nội bộ, nhưng `run_control_pipeline()` lại trả về `execution_result`, không trả về đối tượng `query_artifact` nội bộ đó.

Như vậy, kết quả tính toán đã bị mất trên đường truyền giữa hai tầng.

Tại sao vấn đề này nghiêm trọng?

1. Evidence Analyzer đang nhận thông tin `Rows: 0` ngay cả khi truy vấn có dữ liệu.
2. Các bước phân tích tiếp theo có thể đánh giá sai mức độ đầy đủ của bằng chứng.
3. Bạn mất khả năng theo dõi chính xác những bảng và cột đã được sử dụng.
4. Response synthesis có thể dựa vào các thống kê sai.

Đây là lỗi nên sửa ngay, trước cả việc tích hợp AgentSM hoặc các công nghệ mới.

Tôi đề xuất mở rộng `ControlPipelineOutput` và trả về đầy đủ metadata:

```
class ControlPipelineOutput(TypedDict):    is_valid: bool    status: ...    data: list[dict[str, Any]] | None    columns: list[str] | None    row_count: int    tables_used: list[str]    columns_used: list[str]    bytes_scanned: int    execution_time_ms: float
```

Và tại `execute_node()`:

```
output = {    ...    "data": result.data,    "columns": result.columns,    "row_count": len(result.data or []),    "tables_used": state.get("tables_used", []),    "columns_used": state.get("columns_used", []),}
```

Sau đó cần test xuyên suốt từ Control Pipeline đến QueryArtifact, không chỉ unit test riêng một node.

File liên quan: [control_pipeline/nodes.py](https://github.com/Bonkaaa/Text2SQL-AI-Agent/blob/feature/tpc-h/src/agents/control_pipeline/nodes.py?utm_source=chatgpt.com), [task_executor.py](https://github.com/Bonkaaa/Text2SQL-AI-Agent/blob/feature/tpc-h/src/agents/analytics/task_executor.py?utm_source=chatgpt.com), [state.py](https://github.com/Bonkaaa/Text2SQL-AI-Agent/blob/feature/tpc-h/src/models/state.py?utm_source=chatgpt.com).

### Vấn đề 2 – Bạn chưa có Semantic Execution Validation

P0 – Quan trọng nhất về độ chính xác SQL

Đây cũng là điểm mà Gemini xác định đúng, và tôi hoàn toàn đồng ý với bản chất của vấn đề.

Hiện tại, workflow của bạn có thể chấp nhận một câu SQL như sau:

```
SELECT
    c_mktsegment,
    COUNT(*) AS customer_count
FROM customer
WHERE c_mktsegment = 'AUTO'
GROUP BY c_mktsegment;
```

Giả sử database chỉ có các giá trị:

```
AUTOMOBILE
BUILDING
FURNITURE
HOUSEHOLD
MACHINERY
```

Câu truy vấn trên hoàn toàn hợp lệ về mặt syntax. AST Sanitizer cũng không có lý do để chặn nó. DuckDB thực thi thành công.

Nhưng kết quả là 0 dòng.

Hệ thống hiện có thể đi theo luồng:

```
SQL Generated
    |
    v
AST Validation       PASS
    |
    v
RBAC                 PASS
    |
    v
Cost Guard           PASS
    |
    v
Execution            SUCCESS
    |
    v
QueryArtifact        SUCCESS
    |
    v
ResponseSynthesizer
```

Bạn không phát hiện được rằng truy vấn có thể đã diễn giải sai ý định.

Đây chính là vấn đề mà các paper đang cố giải quyết:

- MAG-SQL có Sub-SQL Refiner kiểm tra cả khả năng thực thi, kết quả rỗng và giá trị NULL.&#x20;

  2408.07930v4.pdf

- MAC-SQL có Refiner kiểm tra tính khả thi và kết quả thực thi trước khi chấp nhận truy vấn.&#x20;

  2025.coling-main.36.pdf

- ReFoRCE đưa empty result vào cơ chế self-refinement và sử dụng CTE để kiểm tra kết quả trung gian.&#x20;

  5_ReFoRCE_A_Text_to_SQL_Agent\_.pdf

- Spatial Text-to-SQL nhấn mạnh các silent execution failures: câu truy vấn có thể chạy được nhưng không phản ánh đúng ý định người dùng.&#x20;

  From questions to queries  an AI-powered multi-agent framework for spatial text-to-Sql.pdf



Nhưng tôi muốn phản biện một chi tiết trong đề xuất Gemini.

Không phải cứ `row_count == 0` là phải retry.

Ví dụ:

- Người dùng hỏi khách hàng nào chưa từng đặt hàng.
- Người dùng hỏi những đơn hàng bị giao trễ trong một khoảng thời gian không có sự cố.
- Người dùng hỏi những sản phẩm không có nhà cung cấp.

Kết quả rỗng trong các trường hợp đó có thể hoàn toàn đúng.

Tương tự, không phải tất cả giá trị NULL đều thể hiện lỗi. Một số phép tổng hợp `SUM`, `AVG`, `MIN`, `MAX` có thể trả về NULL khi không có dữ liệu phù hợp; trong khi `COUNT` có hành vi khác.

Do đó, tôi đề xuất một tầng mới:

Semantic Result Validator

Tầng này sẽ kiểm tra ba khía cạnh:

| Kiểm tra         | Ví dụ                                                                         |
| ---------------- | ----------------------------------------------------------------------------- |
| Result shape     | Có đủ các cột và aliases cần thiết không?                                     |
| Result semantics | Kết quả có phù hợp với điều kiện và mục tiêu nghiệp vụ không?                 |
| Result sanity    | Empty, NULL, kiểu dữ liệu, cardinality và giá trị bất thường có hợp lý không? |

Điểm quan trọng: Validator cần biết trước kết quả mà truy vấn được kỳ vọng sẽ trả về.

Tôi sẽ đề xuất xây dựng một `QueryContract` (trình bày ở phần kiến trúc mới), thay vì chỉ thêm một boolean `is_empty`.

Luồng mới sẽ là:

```
SQL Generation
      |
      v
Deterministic Control Pipeline
      |
      v
Database Execution
      |
      v
Semantic Result Validator
      |
      +---- VALID
      |       |
      |       v
      |    QueryArtifact
      |
      +---- INVALID / SUSPICIOUS
              |
              v
       Error Diagnosis
              |
              v
       Bounded SQL Repair
              |
              v
       Re-validation
```

Lưu ý rằng tầng kiểm tra ngữ nghĩa này nên đặt sau khi thực thi, bên cạnh Task Executor. Không nên trộn nó với AST/RBAC/Cost Guard vốn là những hàng rào kiểm soát tất định.

### Vấn đề 3 – Agent architecture đang có dấu hiệu over-orchestration

P1 – Nên cải tiến

Tôi không cho rằng bạn đang sử dụng quá nhiều framework. Tôi cho rằng bạn đang thực hiện quá nhiều bước suy luận có thể trùng lặp cho cùng một mục tiêu.

Xét một câu hỏi đơn giản:

> Top 10 khách hàng có tổng giá trị đơn hàng cao nhất?

Luồng hiện tại có thể cần:

1. Preflight LLM đánh giá câu hỏi.
2. Master Supervisor LLM lựa chọn Analytics Subagent.
3. Analysis Planner LLM tạo AnalysisPlan.
4. Task Executor gọi Schema Retriever.
5. SQL Generator DeepAgent thực hiện sinh SQL và có thể gọi metadata tools.
6. Control Pipeline thực hiện governance và execution.
7. Evidence Analyzer LLM đánh giá bằng chứng.
8. Response Synthesizer LLM lựa chọn artifacts và tạo câu trả lời.

Không phải tất cả các thành phần đều nhất thiết phải gọi LLM trong mọi lần chạy. Chẳng hạn Diagnostic Agent chỉ được kích hoạt khi lỗi. Tuy nhiên, workflow vẫn có thể tốn nhiều lượt model invocation ngay cả với những truy vấn đơn giản.

Tôi thấy có ba điểm đáng chú ý.

Thứ nhất: SQL Generator đang là một DeepAgent riêng, mặc dù đã được cung cấp schema context trước đó.

Trong `task_executor.py`:

```
schema_res = retrieve_schema_context(task.description)schema_context = schema_res.context_markdown
```

Sau đó:

```
sql_result = await asyncio.to_thread(    generate_sql,    question=question,    schema_context=schema_context,    error_context=error_context,)
```

Nhưng trong `sql_generator.py`:

```
active_agent = agent or create_sql_generator_agent(    model=active_llm,    tools=tools,    skills=skills,)
```

SQL Generator vẫn được trang bị bốn metadata tools:

- `search_tables_and_columns`
- `get_column_samples_and_values`
- `find_join_path`
- `search_business_definition`

Như vậy, có hai cơ chế grounding cùng tồn tại:

1. Schema Retriever chạy trước và tạo context.
2. SQL Generator có thể tiếp tục sử dụng các tools để tìm lại thông tin.

Tôi không thể khẳng định từ mã nguồn rằng cả bốn tools đều được gọi mỗi lần. Điều đó cần kiểm tra execution trace. Nhưng thiết kế hiện tại cho phép trùng lặp công việc.

Thứ hai: Bạn đang khởi tạo lại các graph/agent trong runtime.

Có hai trường hợp rất rõ:

- `run_control_pipeline()` gọi `build_control_pipeline_graph()` khi không được truyền graph đã compile.
- `generate_sql()` gọi `create_sql_generator_agent()` khi không được truyền agent đã compile.

Trong `task_executor.py`, cả hai đều không truyền graph hoặc agent đã compile vào các hàm trên.

Ngoài ra, `arun_supervisor()` cũng tạo Supervisor mới khi không được truyền agent vào.

Đây là một vấn đề về lifecycle và hiệu năng. Việc khởi tạo graph không đồng nghĩa với việc phát sinh thêm LLM call, nhưng nó tạo thêm overhead không cần thiết.

Bạn nên tách:

- Application lifecycle: Khởi tạo và compile các graph/agent một lần.
- Request lifecycle: Chỉ invoke graph với state và context riêng của request.
- Task lifecycle: Thực hiện generation, validation và retry.

Một điểm nữa: `agenerate_sql()` đã tồn tại nhưng `task_executor.py` vẫn dùng `generate_sql()` đồng bộ thông qua `asyncio.to_thread()`. Tôi ưu tiên chuyển sang async native sau khi giải quyết việc tái sử dụng agent.

Thứ ba: Evidence Analyzer đang chưa thực sự hoạt động theo mô hình dynamic reasoning như mô tả trong ADR.

Bạn có khai báo:

```
depends_on: list[str]
```

trong `AnalysisTask`.

Nhưng `executor_node()` hiện tại thực hiện:

```
pending_tasks = [    t for t in plan.tasks    if t.status == "PLANNED"]for task in pending_tasks:    artifact = await aexecute_analysis_task(        task=task,        user_context=user_context,        prior_artifacts=current_artifacts,    )
```

Điều này có nghĩa:

- Các task ban đầu được Planner tạo ra đều được thực thi trong một vòng executor.
- `depends_on` chưa được dùng để kiểm tra phụ thuộc.
- Evidence Analyzer chỉ đánh giá sau khi batch các task đang chờ đã thực thi xong.
- Nó có thể bổ sung task mới ở vòng sau, nhưng không điều phối từng task theo một DAG thực sự.

Đây không phải là thực thi song song. Các task vẫn chạy tuần tự trong Python loop. Nhưng nó cũng chưa phải một dynamic task planning workflow đầy đủ.

Ví dụ, với câu hỏi:

> Tại sao doanh thu khu vực Asia giảm? Nhà cung cấp nào đóng góp lớn nhất vào sự sụt giảm đó?

Một workflow hợp lý hơn là:

```
Task 1: Xác định xu hướng doanh thu Asia
         |
         v
Task 2: Xác định các yếu tố đóng góp
         |
         v
Evidence Evaluation
         |
         v
Task 3: Drill-down nhà cung cấp
         |
         v
Final Analysis
```

Task 3 có thể chỉ được tạo sau khi Task 2 phát hiện một hướng cần điều tra.

Tôi khuyên bạn giữ Evidence Analyzer nhưng thay đổi cách điều phối: Planner chỉ tạo các bước thực sự cần thiết ban đầu, và các bước phụ thuộc được lên kế hoạch hoặc thực thi theo kết quả đã quan sát.

Đặc biệt, `planner_node()` hiện cũng gọi `generate_analysis_plan(question=question)` mà không truyền `schema_context`. Planner vì vậy không được grounding trước vào schema như tên cột, quan hệ bảng hay các business metrics. Đây là một điểm có thể cải thiện để tránh phân rã task thành những nhiệm vụ không khả thi.

## 2.3. Những vấn đề khác ở Schema Grounding và Data Layer

Đây là một số phát hiện nhỏ hơn nhưng đáng lưu ý.

| Thành phần          | Hiện trạng thực tế                             | Nhận định                                                                                                           |
| ------------------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Schema selection    | Keyword matching qua `TABLE_KEYWORD_MAP`       | Đủ dùng cho TPC-H nhỏ, nhưng có giới hạn với câu hỏi diễn đạt đa dạng                                               |
| Categorical linking | Exact substring và RapidFuzz `token_set_ratio` | Chưa phải semantic embedding-based schema retrieval                                                                 |
| Join path           | BFS được cung cấp dưới dạng metadata tool      | Không được gọi trực tiếp trong `retrieve_schema_context()`                                                          |
| Join enrichment     | Có các quy tắc bổ sung bridge table thủ công   | Chưa tổng quát hóa thành một thuật toán chọn connected join subgraph                                                |
| Business metrics    | Có `TPCH_SEMANTIC_METRICS`                     | Đây là một điểm mạnh, nhưng context renderer đang đưa toàn bộ metrics vào context thay vì chỉ các metrics liên quan |
| Data profiling      | DDL, quan hệ và mô tả tĩnh                     | Chưa có profiling thực tế theo từng bảng/cột                                                                        |

Có hai chi tiết cần làm rõ:

Một là, Gemini có nhắc đến ChromaDB/vector retrieval ở tầng categorical/schema. Tôi không thấy bằng chứng cho việc schema retriever hiện tại sử dụng vector embeddings để semantic-search bảng/cột. Cụ thể, `categorical_search.py` đang sử dụng exact matching và RapidFuzz. Vì vậy, không nên xem đây là một thành phần RAG schema hoàn chỉnh.

Hai là, `find_join_path()` thực sự có BFS, nhưng không có nghĩa toàn bộ `retrieve_schema_context()` đang sử dụng BFS. Hàm này hiện chọn bảng bằng keyword và bổ sung bridge tables bằng các điều kiện thủ công. Đường nối BFS được cung cấp cho SQL Generator như một tool tùy chọn.

Ngoài ra, `render_schema_context()` đang đưa toàn bộ `TPCH_SEMANTIC_METRICS` vào context, bất kể task chỉ cần một vài chỉ số. Cách này chấp nhận được với schema nhỏ, nhưng sẽ tạo prompt bloat khi mở rộng.

File liên quan: [schema_retriever.py](https://github.com/Bonkaaa/Text2SQL-AI-Agent/blob/feature/tpc-h/src/agents/schema_retriever.py?utm_source=chatgpt.com), [schema_context.py](https://github.com/Bonkaaa/Text2SQL-AI-Agent/blob/feature/tpc-h/src/utils/schema_context.py?utm_source=chatgpt.com), [categorical_search.py](https://github.com/Bonkaaa/Text2SQL-AI-Agent/blob/feature/tpc-h/src/utils/categorical_search.py?utm_source=chatgpt.com).

## 2.4. Một vấn đề nữa: Benchmark hiện tại chưa đánh giá đúng Multi-Query Agent

Đây là một vấn đề tôi muốn bạn đặc biệt lưu tâm, vì nếu metric đánh giá sai thì việc so sánh kiến trúc cũ và mới sẽ không đáng tin cậy.

Trong `analytics/graph.py`, sau khi hoàn tất các task, code lấy câu SQL đầu tiên có trạng thái `SUCCESS` để đưa về Supervisor:

```
for a in artifacts:    if getattr(a, "status", "") == "SUCCESS":        primary_sql = getattr(a, "sql", None)        primary_data = getattr(a, "data", None)        primary_columns = getattr(a, "columns", None)        break
```

Trong `evals/benchmark_runner.py`, benchmark lại lấy:

```
generated_sql = sup_res.get("sql")
```

Rồi thực thi một câu SQL đó và so sánh với kết quả của một câu Ground Truth SQL.

Điều này tạo ra một vấn đề:

Nếu một câu hỏi cần ba truy vấn để phân tích, benchmark chỉ đối chiếu truy vấn thành công đầu tiên với Ground Truth.

Nói cách khác, benchmark hiện tại đang đánh giá một phần của Analytics Workflow, chứ chưa đánh giá đúng khả năng trả lời của toàn bộ Multi-Query Agent.

Tôi cũng nhận thấy:

- Benchmark sử dụng role `ADMIN`, vì vậy chưa kiểm tra được mức độ tuân thủ thực tế của role Analyst.
- Hàm so sánh kết quả chuẩn hóa số thực bằng cách làm tròn hai chữ số, có thể làm mất khác biệt có ý nghĩa.
- Benchmark không thể hiện đầy đủ độ chính xác của business insight cuối cùng.

Đề xuất của tôi là giữ Execution Accuracy cho các bài toán một SQL, nhưng bổ sung một bộ đánh giá riêng cho các bài toán multi-query dựa trên kết quả cuối cùng và từng bằng chứng cần thu thập.

File: [benchmark_runner.py](https://github.com/Bonkaaa/Text2SQL-AI-Agent/blob/feature/tpc-h/evals/benchmark_runner.py?utm_source=chatgpt.com).

## 2.5. Những gì tôi khuyên bạn giữ nguyên

Tôi không muốn phần review chỉ tập trung vào lỗi. Có một số quyết định trong kiến trúc hiện tại mà tôi đánh giá cao và không khuyến nghị thay đổi.

| Thành phần                     | Quyết định                                        |
| ------------------------------ | ------------------------------------------------- |
| DeepAgents Master Supervisor   | Giữ                                               |
| LangGraph Analytics Subgraph   | Giữ                                               |
| Deterministic Control Pipeline | Giữ tuyệt đối                                     |
| Pydantic Typed Contracts       | Giữ và mở rộng                                    |
| AnalysisPlan / QueryArtifact   | Giữ, cải thiện schema                             |
| Evidence Analyzer              | Giữ nhưng thay đổi điều kiện kích hoạt và routing |
| Response Synthesizer           | Giữ, tiếp tục tách data hydration khỏi LLM        |
| RBAC / HITL / Audit            | Giữ                                               |
| Bounded Self-Correction        | Giữ nhưng bổ sung semantic validation             |

Tóm lại, theo tôi vấn đề không nằm ở việc bạn lựa chọn sai framework hoặc sai kiến trúc nền tảng. Vấn đề nằm ở sự thiếu hoàn thiện của vòng lặp SQL generation → execution → semantic validation → correction, cùng một số overhead do các tầng orchestration và grounding chưa được tối ưu.

# 3. Đối chiếu 5 paper: Nên học gì và không nên áp dụng gì?

Đây là phần tôi muốn phân tích sâu hơn, bởi năm paper có những triết lý thiết kế khác nhau. Chúng không nhất thiết bổ sung cho nhau theo kiểu lấy tất cả kỹ thuật rồi ghép vào một hệ thống.

## 3.1. AgentSM – Structured Semantic Memory

Khuyến nghị áp dụng

AgentSM: Semantic Memory for Agentic Text-to-SQL · 2026 · File 2601.15709v1

Paper này tập trung vào một vấn đề: Agent thường lặp lại các bước khám phá dữ liệu đã làm trước đó, ngay cả khi câu hỏi mới có sự tương đồng với những câu hỏi cũ.

AgentSM đưa ra một ý tưởng rất đáng quan tâm:

Thay vì lưu lịch sử hội thoại đơn thuần, hãy lưu lại các trajectory đã thực hiện thành công dưới dạng có cấu trúc và có thể tái sử dụng.

Ví dụ, giả sử người dùng từng hỏi:

> Top 10 khách hàng theo tổng doanh thu năm 1995?

Agent có thể đã khám phá ra:

- Bảng cần dùng: `customer`, `orders`, `lineitem`.
- Join path: customer → orders → lineitem.
- Metric: `SUM(l_extendedprice * (1 - l_discount))`.
- Filter: `o_orderdate` thuộc năm 1995.
- SQL đã thực thi thành công.

Một câu hỏi mới:

> Những khách hàng có doanh thu cao nhất trong năm 1996?

Không cần Agent khám phá toàn bộ cấu trúc một lần nữa.

Nó có thể retrieve trajectory cũ để tái sử dụng join logic và metric definition, sau đó thay đổi điều kiện thời gian.

Paper tổ chức trajectory thành các phần ngữ nghĩa và chỉ truy xuất những phần cần thiết, thay vì đưa toàn bộ raw conversation vào context. Paper cũng giới thiệu Composite Tools để hợp nhất các chuỗi thao tác thường xuyên xuất hiện cùng nhau.&#x20;

2601.15709v1.pdf



Tôi đặc biệt thích hướng này vì nó phù hợp trực tiếp với Text2SQL của bạn.

Bạn đang có hai nguồn dữ liệu rất có giá trị:

1. `evals/datasets/benchmark_vi.json`: câu hỏi và Ground Truth SQL.
2. Audit logs: các câu SQL được thực thi trong thực tế.

Tôi đề xuất thiết kế Semantic Memory như sau:

Semantic Trajectory Memory

Verified Query Experience

```
{
  "question": "...",
  "tables_used": ["customer", "orders", "lineitem"],
  "join_path": ["customer", "orders", "lineitem"],
  "business_metrics": ["net_revenue"],
  "filters": ["o_orderdate"],
  "verified_sql": "SELECT ...",
  "output_schema": ["customer", "revenue"],
  "validation_status": "VERIFIED"
}
```

Memory Retriever

Retrieve similar questions + same schema + same business metrics

# Top 2–3

Verified experiences

SQL Generator

Use previous experience as reference, not as ground truth for the new question.

Tuy nhiên, có ba nguyên tắc tôi muốn nhấn mạnh:

- Không lưu mọi câu SQL. Chỉ lưu các trajectory đạt điều kiện xác minh.
- Phân biệt success về execution với success về semantic correctness.
- Không sử dụng trực tiếp Ground Truth của tập test làm memory trong lúc chạy benchmark. Điều đó sẽ gây data leakage. Bạn cần tách dữ liệu memory/dev khỏi held-out test set.

Một điểm rất đáng chú ý trong paper là kết quả thí nghiệm về cách biểu diễn trajectory. Trên một mẫu 20 câu hỏi Spider 2.0 Lite, cấu trúc JSON đạt 15.12 bước trung bình và 50% execution accuracy, trong khi không dùng trajectory là 22.62 bước và 25% accuracy. Đây là bằng chứng đáng chú ý cho việc cấu trúc hóa memory, nhưng không thể suy ra rằng dự án TPC-H của bạn sẽ nhận được đúng mức cải thiện đó.&#x20;

2601.15709v1.pdf



Kết luận: Tôi ưu tiên AgentSM là một trong những cải tiến đáng đầu tư nhất của dự án.

## 3.2. MAC-SQL – Selector, Decomposer, Refiner

Nên áp dụng một phần

MAC-SQL · 2025 · COLING paper bạn cung cấp

MAC-SQL có ba Agent:

| Agent      | Vai trò                                           |
| ---------- | ------------------------------------------------- |
| Selector   | Lựa chọn các bảng và cột cần thiết                |
| Decomposer | Phân rã câu hỏi thành các sub-question và sub-SQL |
| Refiner    | Kiểm tra và sửa SQL theo execution feedback       |

Ý tưởng quan trọng nhất của MAC-SQL là nhận ra rằng đưa toàn bộ database schema vào LLM không phải lúc nào cũng tốt. Nó có thể khiến model chọn sai bảng/cột, tăng token và làm giảm khả năng reasoning.

Selector sẽ cắt schema thành một phần phù hợp với câu hỏi. Đáng chú ý, paper không yêu cầu chạy Selector mọi lúc; nó được kích hoạt khi schema vượt ngưỡng độ dài nhất định.&#x20;

2025.coling-main.36.pdf



### Liên hệ với dự án

Bạn đã có sẵn một phần Selector trong `schema_retriever.py`.

Tuy nhiên, implementation hiện tại của bạn sử dụng keyword matching, chưa phải một semantic schema linker hoàn chỉnh.

Tôi đề xuất nâng cấp theo hướng:

```
Question
   |
   v
Schema Retrieval
   |
   +--> Table Selection
   |
   +--> Column Selection
   |
   +--> Foreign-key Join Relationships
   |
   +--> Relevant Business Metrics
   |
   v
Compact Schema Context
```

Không nhất thiết phải có một Agent riêng cho Selector.

Bạn có thể thực hiện bước này bằng hybrid retrieval kết hợp:

- Keyword/BM25 matching.
- Embedding similarity.
- Metadata constraints.
- Foreign-key graph.

Tôi không khuyến nghị đưa đầy đủ ba Agent của MAC-SQL vào kiến trúc hiện tại.

Bạn đã có Analysis Planner, Schema Retriever và SQL Generator. Tạo thêm Selector Agent và Refiner Agent thành hai tầng hội thoại riêng sẽ làm tăng độ phức tạp mà chưa chắc cải thiện hiệu quả.

Nên học cách chia trách nhiệm của MAC-SQL thay vì sao chép nguyên mô hình.

## 3.3. MAG-SQL – Targets, Conditions và Sub-SQL Refinement

Khuyến nghị áp dụng

MAG-SQL · arXiv:2408.07930v4

Tôi đánh giá MAG-SQL có một đóng góp rất phù hợp với vấn đề của bạn: Targets-Conditions Decomposition.

Thay vì yêu cầu SQL Generator lập tức tạo câu SQL hoàn chỉnh, hệ thống phân tích yêu cầu thành:

- Targets: Người dùng muốn lấy thông tin gì?
- Conditions: Những điều kiện cần thỏa mãn?
- Schema: Những bảng/cột liên quan?
- Sub-questions: Những phần nào cần giải quyết trước?

Ví dụ:

> Tính doanh thu từng khu vực trong năm 1995, lấy 3 khu vực có doanh thu cao nhất.

Có thể xây dựng một structured representation:

```
{
  "targets": [
    "region_name",
    "net_revenue"
  ],
  "dimensions": [
    "region"
  ],
  "conditions": [
    {
      "column": "o_orderdate",
      "operator": "BETWEEN",
      "value": ["1995-01-01", "1995-12-31"]
    }
  ],
  "aggregation": {
    "function": "SUM",
    "formula": "l_extendedprice * (1 - l_discount)"
  },
  "ordering": {
    "column": "net_revenue",
    "direction": "DESC"
  },
  "limit": 3
}
```

Đây chính là cầu nối giữa ngôn ngữ tự nhiên và SQL mà kiến trúc hiện tại của bạn còn thiếu.

Hiện tại, `AnalysisTask` chỉ chứa:

```
class AnalysisTask(BaseModel):    task_id: str    description: str    depends_on: list[str]
```

Thông tin nghiệp vụ vẫn chủ yếu được diễn đạt bằng `description`.

Tôi muốn bạn bổ sung một representation có cấu trúc, để SQL Generator không phải tự suy luận lại toàn bộ ý định từ một đoạn văn bản tự nhiên.

MAG-SQL cũng có Sub-SQL Refiner để kiểm tra từng bước tạo query, bao gồm lỗi thực thi, kết quả rỗng và NULL detection.&#x20;

2408.07930v4.pdf



Kết luận: Tôi sẽ mượn Targets-Conditions Decomposition để cải thiện Planner và SQL Generator, thay vì tạo một hệ thống nhiều Sub-SQL Agent như paper.

## 3.4. ReFoRCE – Column Exploration, Format Restriction và Self-Refinement

Khuyến nghị áp dụng có chọn lọc

ReFoRCE · ICLR 2025

ReFoRCE có bốn ý tưởng đáng chú ý:

1. Table Information Compression.
2. Expected Answer Format Restriction.
3. Column Exploration.
4. Self-Refinement kết hợp Self-Consistency và CTE-based Refinement.

5_ReFoRCE_A_Text_to_SQL_Agent\_.pdf

Tôi đặc biệt quan tâm đến hai kỹ thuật.

A. Expected Answer Format Restriction

Ví dụ người dùng hỏi:

> Khách hàng nào có doanh thu lớn nhất?

Kỳ vọng đầu ra có thể là:

```
customer_name: VARCHAR
total_revenue: DECIMAL
row_count: exactly 1
```

Điều này giúp giảm khả năng model trả ra kết quả không phù hợp.

Repo của bạn hiện có `ArtifactSpec` để cấu hình KPI, Chart, Table. Tuy nhiên, đó là cấu hình presentation, không phải contract về dữ liệu đầu ra SQL.

Tôi đề xuất chuyển expected output format thành một phần của QueryContract, được sinh ra trước SQL.

B. CTE-based Refinement

Ví dụ:

```
WITH customer_orders AS (
    SELECT ...
),
customer_revenue AS (
    SELECT ...
),
ranked_customers AS (
    SELECT ...
)
SELECT ...
```

Nếu truy vấn cuối có lỗi logic hoặc trả về dữ liệu bất thường, có thể lần lượt kiểm tra kết quả trung gian.

Tuy nhiên, tôi không đồng ý áp dụng máy móc đề xuất Gemini rằng chỉ cần:

```
SELECT COUNT(*) FROM cte_name;
```

là đủ.

CTE không tồn tại độc lập sau khi câu SQL kết thúc. Muốn kiểm tra CTE thứ hai, cần giữ nguyên các CTE phụ thuộc phía trước trong cùng một câu SQL hoặc tái dựng đúng phạm vi của chúng. Chỉ đếm số dòng cũng không chứng minh được các giá trị và điều kiện bên trong CTE là đúng.

Tôi đề xuất:

- Parse query bằng sqlglot.
- Phân tích dependency giữa các CTE.
- Reconstruct câu query kiểm tra theo đúng dependency order.
- Thu thập số dòng và một mẫu kết quả nhỏ.
- Chuyển kết quả trung gian cho Diagnostic Agent khi phát hiện vấn đề.

Kỹ thuật này chỉ kích hoạt với truy vấn phức tạp hoặc khi có dấu hiệu semantic failure, không cần chạy với tất cả câu SQL.

Tôi không khuyến nghị áp dụng parallel self-consistency voting mặc định. Nó có thể tăng đáng kể số lần sinh SQL và chi phí kiểm tra. Với TPC-H hiện tại, tôi muốn hệ thống có một candidate tốt và một quy trình xác minh đáng tin cậy trước.

## 3.5. Spatial Text-to-SQL – Cognitive Separation và Review Agent

Khuyến nghị áp dụng các nguyên tắc kiến trúc

From Questions to Queries: An AI-powered multi-agent framework for spatial Text-to-SQL

Paper này sử dụng một pipeline có các vai trò riêng:

1. Entity Extraction Agent.
2. Metadata Retrieval Agent.
3. Query Logic Agent.
4. SQL Generation Agent.
5. Review Agent.

Điểm đáng học không phải là tạo năm Agent. Đó là cách mỗi tầng chỉ giải quyết một loại vấn đề và chỉ truyền kết quả định kiểu cho tầng tiếp theo.

Paper cũng đề xuất profiling metadata theo hai pha:

- Pha 1: Programmatic profiling – thống kê cấu trúc, kiểu dữ liệu, số dòng, null count, value range và temporal coverage.
- Pha 2: LLM narrative enrichment – chuyển số liệu kỹ thuật thành mô tả ngữ nghĩa giúp Agent hiểu database.&#x20;

  From questions to queries  an AI-powered multi-agent framework for spatial text-to-Sql.pdf



Đây là một hướng tôi rất muốn đưa vào dự án.

Ví dụ, thay vì chỉ cung cấp:

```
o_orderdate DATE
```

Schema metadata có thể bao gồm:

```
{
  "table": "orders",
  "column": "o_orderdate",
  "type": "DATE",
  "min_value": "1992-01-01",
  "max_value": "1998-08-02",
  "null_count": 0
}
```

Như vậy, nếu người dùng hỏi dữ liệu năm 2025 trong TPC-H, Agent có thể nhận ra rằng khoảng thời gian này nằm ngoài dữ liệu hiện có, thay vì sinh truy vấn rồi mới gặp kết quả rỗng.

Điều quan trọng là profiling phải được thực hiện bằng SQL/Python, không cần LLM tính toán các thống kê này. LLM chỉ sử dụng và diễn giải thông tin đã được xác minh.

Các kỹ thuật đặc thù về geometry, CRS và spatial predicates của paper không cần đưa vào TPC-H. Ta chỉ kế thừa các nguyên tắc grounding, profiling, typed intermediate representation và execution-aware review.

# 4. Phản biện báo cáo phân tích của Gemini

Tôi đã đối chiếu lại từng đề xuất trong `gemini-code-1792919568998.txt` với mã nguồn. Nhìn chung, Gemini đi đúng hướng, nhưng có một số điểm tôi sẽ điều chỉnh trước khi đưa vào implementation.

| Đề xuất Gemini                       | Đánh giá của tôi                                                  | Quyết định          |
| ------------------------------------ | ----------------------------------------------------------------- | ------------------- |
| 1. Semantic Result Validation        | Rất cần thiết, nhưng không được coi mọi empty/NULL là lỗi         | Giữ và thiết kế lại |
| 2. Composite Tools                   | Có cơ sở, nhưng phải xử lý tình trạng grounding trùng lặp         | Giữ                 |
| 3. Loại DeepAgent khỏi SQL Generator | Hợp lý cho đường xử lý đơn giản, chưa nên loại hoàn toàn          | Giữ có điều kiện    |
| 4. Fast-path bỏ Evidence Analyzer    | Tốt nhưng điều kiện `len(tasks) == 1` chưa đủ                     | Điều chỉnh          |
| 5. Semantic Memory                   | Rất đáng triển khai                                               | Giữ                 |
| 6. CTE-based Refinement              | Có giá trị với query phức tạp, nhưng cách triển khai cần cẩn thận | Giữ có điều kiện    |
| 7. Schema Profiling                  | Hữu ích, nhất là khi mở rộng database                             | Giữ                 |
| 8. Expected Answer Format            | Đúng ý tưởng nhưng cần nâng cấp thành QueryContract               | Mở rộng             |

gemini-code-1792919568998.txt

Tôi muốn làm rõ bốn điểm quan trọng.

### 4.1. Không nên xóa DeepAgent khỏi SQL Generator một cách tuyệt đối

Gemini muốn thay SQL Generator DeepAgent bằng một Structured LLM Node.

Tôi đồng ý rằng đây là lựa chọn tốt cho phần lớn truy vấn TPC-H đơn giản.

Tuy nhiên, SQL Generator vẫn có thể cần khả năng khám phá schema hoặc kiểm tra những thông tin chưa được grounding trước đó.

Tôi sẽ sử dụng hai chế độ:

- Standard SQL Generation: Một Structured LLM Node nhận QuerySpec và GroundingBundle, tạo SQL.
- Advanced SQL Generation: Một tool-enabled SQL Agent được kích hoạt khi độ phức tạp cao hoặc grounding chưa đủ.

Như vậy, không cần duy trì một DeepAgent đầy đủ cho mọi truy vấn, nhưng cũng không loại bỏ năng lực agentic khi thực sự cần.

### 4.2. Không nên mặc định gộp tất cả metadata tools

Gemini muốn gộp bốn metadata tools thành một Composite Grounding Tool.

Đây là một ý tưởng tốt nhưng tôi muốn phân biệt hai trường hợp:

- Những tác vụ luôn xuất hiện cùng nhau và có đầu vào/đầu ra ổn định: nên gộp.
- Những tác vụ chỉ được dùng khi có điều kiện: nên giữ thành tool riêng.

AgentSM cũng không chủ trương gộp tất cả tools thành một công cụ khổng lồ. Paper xây dựng composite từ những chuỗi thao tác có tần suất đồng xuất hiện đủ cao, đồng thời giữ các tool dùng ở nhiều giai đoạn riêng biệt.&#x20;

2601.15709v1.pdf



Do đó, tôi đề xuất một `build_grounding_bundle()` làm thao tác mặc định, nhưng vẫn giữ những primitive tools để Agent sử dụng khi cần thêm thông tin.

### 4.3. Fast-path không nên chỉ dựa vào số lượng task

Gemini đề xuất:

```
if len(plan.tasks) == 1 and artifact.row_count > 0:    skip_evidence_analyzer()
```

Ý tưởng giảm một LLM call là đúng.

Nhưng trường hợp một task vẫn có thể tạo ra kết quả thiếu một chiều phân tích quan trọng. Ngược lại, một số câu hỏi có hai task độc lập nhưng không cần một vòng Evidence Analyzer nữa.

Tôi đề xuất dùng một trường thể hiện loại workflow:

```
class AnalysisMode(str, Enum):    DIRECT = "DIRECT"    MULTI_STEP = "MULTI_STEP"    INVESTIGATIVE = "INVESTIGATIVE"
```

Khi đó:

- `DIRECT`: Một truy vấn, thực hiện validation, trả kết quả.
- `MULTI_STEP`: Các truy vấn đã được xác định trong kế hoạch.
- `INVESTIGATIVE`: Thu thập bằng chứng, đánh giá và quyết định bước điều tra tiếp theo.

Evidence Analyzer chỉ cần hoạt động ở hai chế độ sau khi có lý do thực sự.

### 4.4. CTE-based Refinement không nên đưa vào control pipeline như một tác vụ bắt buộc

Control Pipeline cần bảo đảm:

- SQL an toàn.
- Đúng quyền.
- Nằm trong ngân sách.
- Có phê duyệt khi cần.
- Thực thi trong môi trường được kiểm soát.

CTE refinement lại là hoạt động reasoning và debugging.

Tôi muốn giữ ranh giới rõ ràng:

Control Pipeline = Can this query safely execute?

Semantic Reviewer = Does this query produce an answer that is consistent with the request?

Điều này giúp tránh biến một workflow an ninh tất định thành một hệ thống LLM có thể tự thay đổi logic kiểm soát.

# 5. Kiến trúc tôi đề xuất: Text2SQL Agent v4.1

Đây là phần quan trọng nhất. Tôi không muốn chỉ nói rằng bạn nên áp dụng AgentSM hay ReFoRCE, mà muốn kết hợp những ý tưởng có giá trị thành một kiến trúc thống nhất.

## 5.1. Triết lý thiết kế mới

Tôi muốn thay đổi định hướng từ:

Multi-Agent Orchestration → Adaptive Agentic Text-to-SQL

Có nghĩa là hệ thống không phải lúc nào cũng chạy qua mọi Agent. Nó sẽ lựa chọn mức độ reasoning dựa trên độ phức tạp của câu hỏi.

Có ba cấp độ.

Level 1 – Direct SQL

Fast path

Câu hỏi đơn giản, mục tiêu rõ, ít bảng, một phép tổng hợp.

Ví dụ: Top 10 khách hàng có doanh thu cao nhất.

Question → QuerySpec → Grounding → SQL → Validation → Answer

Level 2 – Planned Multi-Query

Structured workflow

Câu hỏi cần nhiều phép truy vấn nhưng các mục tiêu có thể xác định trước.

Ví dụ: So sánh doanh thu, số đơn hàng và số khách hàng giữa ba khu vực.

Planner → AnalysisPlan → Task Execution → Evidence Aggregation → Answer

Level 3 – Investigative Analytics

Agentic reasoning

Câu hỏi cần đặt giả thuyết, thu thập bằng chứng và quyết định hướng điều tra tiếp theo.

Ví dụ: Vì sao doanh thu khu vực Asia giảm và yếu tố nào đóng góp nhiều nhất?

Hypothesis → Evidence → Evaluation → Drill-down → Verification → Answer

Điểm khác biệt lớn là Direct SQL không cần phải đi qua toàn bộ Planner, Evidence Analyzer và các tầng reasoning chuyên sâu.

Đây là cách tôi muốn kết hợp tính hiệu quả của các hệ thống có ít bước với năng lực suy luận đa bước của các agentic Text-to-SQL system.

## 5.2. Sơ đồ kiến trúc đề xuất

```
flowchart TD
    A[User Question] --> B[Input Guard & Intent Classification]
    B --> C{Intent}
    C -->|Conversation / Metadata| D[Consultation Agent]
    C -->|Analytics| E[Complexity Router]

    E --> F[Direct SQL]
    E --> G[Multi-step Planning]
    E --> H[Investigative Planning]

    F --> I[QuerySpec Builder]
    G --> J[AnalysisPlan Builder]
    H --> J

    I --> K[Grounding Service]
    J --> K

    K --> K1[Schema Linking]
    K --> K2[Join Graph]
    K --> K3[Value Linking]
    K --> K4[Business Metrics]
    K --> K5[Data Profiling]
    K --> K6[Semantic Memory]

    K1 --> L[GroundingBundle]
    K2 --> L
    K3 --> L
    K4 --> L
    K5 --> L
    K6 --> L

    L --> M[Adaptive SQL Generator]
    M --> N[Structured SQL Result]
    N --> O[AST + RBAC + Cost + HITL]
    O --> P[Read-only Execution]
    P --> Q[Semantic Result Validator]

    Q -->|Valid| R{Workflow Mode}
    Q -->|Suspicious / Invalid| S[Diagnostic & Bounded Repair]
    S --> M

    R -->|Direct / Multi-step complete| T[Response Synthesizer]
    R -->|More evidence required| J

    T --> U[ResponsePackage]
    D --> U
```

Đây là kiến trúc mục tiêu về mặt chức năng. Trong implementation, tôi vẫn sẽ giữ các module hiện tại và chuyển đổi dần, không rewrite nguyên hệ thống.

## 5.3. Component 1 – Adaptive Query Planner

Đề xuất mới quan trọng

Thay vì chỉ có Analysis Planner sinh ra một danh sách task, tôi muốn có một tầng đưa ra quyết định về workflow.

Đầu vào:

```
User Question
Conversation Context
User Role
Schema Metadata
```

Đầu ra:

```
class WorkflowDecision(BaseModel):    mode: AnalysisMode    requires_clarification: bool    query_goal: str    reasoning_complexity: str    plan: AnalysisPlan | None
```

Trong trường hợp `DIRECT`, hệ thống không cần tạo một AnalysisPlan với một task chỉ để chạy tiếp một vòng graph.

Trong trường hợp `MULTI_STEP`, Planner tạo các task và dependency cụ thể.

Trong trường hợp `INVESTIGATIVE`, Planner xây dựng các giả thuyết và có thể bổ sung task sau khi nhận được evidence.

Tôi muốn đặc biệt nhấn mạnh việc phân biệt hai kiểu planning:

- Static planning: Biết trước các truy vấn cần thực hiện.
- Dynamic planning: Quyết định truy vấn tiếp theo dựa vào dữ liệu vừa thu thập.

Đây là một cách áp dụng tư tưởng của MAG-SQL và AgentSM mà không cần chia thành quá nhiều Agent độc lập.

## 5.4. Component 2 – Grounding Service

Ưu tiên cao

Đây là phần tôi muốn đầu tư mạnh nhất trong việc nâng cấp Schema Retrieval.

Tôi không muốn chỉ đổi `rapidfuzz` sang một vector database rồi gọi đó là cải tiến.

Một Grounding Service tốt phải giải quyết được bốn câu hỏi:

1. Bảng nào chứa dữ liệu cần tìm?
2. Cột nào tương ứng với business concept?
3. Các bảng phải JOIN theo đường nào?
4. Giá trị thực tế và công thức nghiệp vụ cần sử dụng là gì?

Tôi đề xuất cấu trúc:

```
Grounding Service
│
├── Schema Linker
│     ├── Keyword / BM25
│     ├── Embedding Retrieval
│     └── Metadata Constraints
│
├── Join Graph Engine
│     ├── Foreign Key Graph
│     ├── Join Path Search
│     └── Bridge Table Resolution
│
├── Value Linker
│     ├── Categorical Matching
│     ├── Fuzzy Matching
│     └── Sample Value Retrieval
│
├── Semantic Metrics
│     ├── Metric Definitions
│     └── Formula Resolution
│
├── Database Profiler
│     ├── Min / Max
│     ├── Null Count
│     ├── Cardinality
│     └── Temporal Coverage
│
└── Semantic Memory Retriever
```

Tất cả trả về một object duy nhất:

```
class GroundingBundle(BaseModel):    selected_tables: list[str]    selected_columns: list[str]    join_paths: list[str]    categorical_values: list[dict]    business_metrics: list[dict]    column_profiles: list[dict]    similar_experiences: list[dict]
```

Ở đây, tôi muốn lưu ý rằng bạn không nhất thiết phải sử dụng vector database cho mọi thành phần.

Ví dụ:

| Thành phần         | Công nghệ phù hợp                     |
| ------------------ | ------------------------------------- |
| Schema retrieval   | BM25 + Embedding                      |
| Foreign-key graph  | NetworkX hoặc graph Python thuần      |
| Categorical values | Exact + RapidFuzz                     |
| Data profiling     | DuckDB SQL                            |
| Business metrics   | Pydantic / YAML / Semantic Layer      |
| Semantic memory    | Vector retrieval + structured storage |

Đối với TPC-H chỉ có tám bảng, bạn hoàn toàn có thể bắt đầu với một hệ thống rất nhẹ. Chỉ khi mở rộng schema lớn hơn mới cần tăng mức độ sử dụng vector retrieval.

## 5.5. Component 3 – QuerySpec và QueryContract

Đây là thay đổi tôi đánh giá có giá trị lâu dài nhất ở tầng data reasoning.

Tôi muốn tách hai khái niệm:

QuerySpec: Mô tả người dùng muốn truy xuất và tính toán điều gì.

QueryContract: Mô tả kết quả trả về phải thỏa mãn những điều kiện nào.

Ví dụ:

```
class QuerySpec(BaseModel):    target_columns: list[str]    dimensions: list[str] = []    metrics: list[str] = []    filters: list[dict] = []    group_by: list[str] = []    order_by: list[dict] = []    limit: int | None = Noneclass QueryContract(BaseModel):    required_columns: list[str]    expected_grain: list[str]    expected_cardinality: str    allow_empty: bool    null_policy: dict[str, str]    output_semantics: str
```

Tôi muốn SQL Generator nhận QuerySpec, Schema Context và GroundingBundle; sau đó Validator dùng QueryContract để kiểm tra kết quả.

Điều này tạo ra một chuỗi reasoning có kiểm soát:

```
Natural Language
       |
       v
QuerySpec
       |
       v
GroundingBundle
       |
       v
SQL Generation
       |
       v
QueryContract Validation
       |
       v
Verified QueryArtifact
```

Ví dụ:

```
Question:
Top 10 customers by revenue
```

QuerySpec yêu cầu:

- Dimension: Customer.
- Metric: Net Revenue.
- Group by: Customer.
- Order: DESC.
- Limit: 10.

QueryContract kỳ vọng:

- Có customer identifier/name.
- Có metric revenue.
- Một dòng tương ứng với một customer.
- Tối đa 10 dòng.
- Không được bỏ sót metric.
- Revenue không được NULL trong trường hợp có dữ liệu hợp lệ để tính toán.

Đây là cách sử dụng Expected Answer Format Restriction của ReFoRCE ở một mức tổng quát và có tính cấu trúc hơn.

## 5.6. Component 4 – Adaptive SQL Generator

Tôi đề xuất không sử dụng một SQL Generator duy nhất cho mọi tình huống theo cách hiện tại.

Thay vào đó:

SQL Generation Engine

Standard Generator

Default

Structured LLM Node

QuerySpec + GroundingBundle + QueryContract → SQLGenerationResult

Không cần vòng lặp tool calling nhiều lượt cho truy vấn thông thường.

Advanced Generator

Conditional

Tool-enabled SQL Agent

Bổ sung schema exploration, column inspection, intermediate SQL exploration khi thực sự cần.

Repair Generator

Failure recovery

Targeted SQL Correction

Nhận lỗi đã được phân loại, SQL cũ và feedback cụ thể để sửa đúng phần sai.

Cả ba có thể dùng chung một model service và các structured Pydantic output, thay vì mỗi lần retry khởi tạo một DeepAgent mới.

Đối với Standard Generator, tôi sẽ ưu tiên `with_structured_output(SQLGenerationResult)` hoặc structured tool calling. Với Advanced Generator, có thể tiếp tục sử dụng DeepAgents.

Tôi cũng muốn đưa Model Tiering vào:

| Stage              | Model strategy                           |
| ------------------ | ---------------------------------------- |
| Intent / QuerySpec | Fast model                               |
| Schema retrieval   | Deterministic trước, LLM khi cần         |
| SQL generation     | Quality-oriented model                   |
| Diagnostic         | Fast model hoặc rule-based               |
| Response synthesis | Fast model đủ năng lực structured output |

Không nhất thiết phải dùng model mạnh nhất cho toàn bộ pipeline.

## 5.7. Component 5 – Semantic Result Validation và Review

Đây là thành phần mới mà tôi muốn bạn ưu tiên xây dựng.

Tôi sẽ chia việc kiểm tra SQL thành ba lớp:

| Lớp     | Kiểm tra           | Cách thực hiện                             |
| ------- | ------------------ | ------------------------------------------ |
| Layer 1 | Syntax và security | sqlglot, RBAC, AST                         |
| Layer 2 | Execution validity | Dry-run, execution, timeout, cost          |
| Layer 3 | Semantic validity  | QueryContract, result sanity, logic review |

Layer 3 có thể được thiết kế:

```
Semantic Result Validator
│
├── Schema Contract Checker
│     └── Expected columns / aliases / types
│
├── Cardinality Checker
│     └── Expected row count / result grain
│
├── Value Checker
│     └── NULL / range / categorical values
│
├── Filter Checker
│     └── Time range / categorical conditions
│
└── Semantic Review Agent
      └── LLM-assisted review when necessary
```

Tôi không muốn mỗi truy vấn đều phải gọi Semantic Review Agent.

Các kiểm tra có thể giải quyết bằng Python hoặc SQL phải được thực hiện trước. LLM chỉ tham gia khi cần đánh giá ngữ nghĩa mà các quy tắc tất định không thể kết luận.

Đây là tư tưởng rất đáng kế thừa từ Review Agent trong Spatial Text-to-SQL và cơ chế refinement trong MAC-SQL, MAG-SQL.&#x20;

2408.07930v4.pdf

2025.coling-main.36.pdf

From questions to queries  an AI-powered multi-agent framework for spatial text-to-Sql.pdf



Vòng lặp sửa lỗi cũng cần có failure classification:

| Failure type            | Cách xử lý                                                    |
| ----------------------- | ------------------------------------------------------------- |
| SQL syntax error        | SQL repair                                                    |
| Invalid table/column    | Re-ground schema, sau đó repair                               |
| Wrong categorical value | Value linker + repair                                         |
| Unexpected empty result | Kiểm tra điều kiện và data coverage                           |
| Wrong output columns    | QueryContract-guided repair                                   |
| Wrong join semantics    | Join path inspection                                          |
| RBAC violation          | Không thực thi; không cho phép sửa vượt quyền                 |
| Cost exceeded           | Điều chỉnh truy vấn hoặc yêu cầu người dùng bổ sung điều kiện |
| HITL rejected           | Dừng và chờ quyết định người dùng                             |

Giới hạn retry hiện tại của bạn là ba lần. Tôi sẽ giữ nguyên ngân sách này trong giai đoạn đầu, nhưng không cho phép retry vô điều kiện tất cả loại lỗi. Mỗi retry phải có một failure reason rõ ràng.

## 5.8. Component 6 – Dynamic Evidence Engine

Tôi không muốn loại bỏ Evidence Analyzer vì đây là thành phần có ý nghĩa với bài toán phân tích dữ liệu nhiều bước.

Tuy nhiên, tôi muốn thay đổi workflow:

Hiện tại:

```
Planner
   |
   v
Execute all planned tasks
   |
   v
Evidence Analyzer
   |
   +--> More tasks?
```

Đề xuất:

```
Planner
   |
   v
Select next executable task
   |
   v
Execute task
   |
   v
Validate + Store Evidence
   |
   v
Evaluate evidence
   |
   +---- Sufficient --> Synthesis
   |
   +---- More evidence needed
              |
              v
         Create next task
              |
              v
         Dependency check
              |
              +---- Execute next task
```

Tôi muốn bổ sung cho `AnalysisPlan`:

```
class AnalysisPlan(BaseModel):    mode: AnalysisMode    goal: str    hypotheses: list[str]    tasks: list[AnalysisTask]    max_tasks: int    completed_tasks: list[str] = []    pending_tasks: list[str] = []    evidence_summary: str | None = None
```

Với `AnalysisTask`, cần sử dụng đúng `depends_on`, không chỉ khai báo rồi bỏ qua.

Đối với những task không phụ thuộc lẫn nhau, có thể cân nhắc parallel execution sau này. Nhưng cần đánh giá connection limits, concurrency và isolation của warehouse trước khi triển khai. Tôi không khuyến nghị chuyển sang parallel execution chỉ vì một paper sử dụng nó.

## 5.9. Component 7 – Agent Semantic Memory

Tôi muốn đây là một module độc lập, không gắn chặt vào một Agent cụ thể.

Cấu trúc đề xuất:

```
src/
  memory/
    semantic_memory/
      models.py
      storage.py
      embeddings.py
      retriever.py
      trajectory_builder.py
      trajectory_validator.py
```

Memory record nên lưu:

| Trường              | Nội dung                             |
| ------------------- | ------------------------------------ |
| Question            | Câu hỏi gốc                          |
| Query intent        | Ý định nghiệp vụ                     |
| Selected schema     | Bảng/cột liên quan                   |
| Join path           | Đường JOIN                           |
| Business metrics    | Công thức và metric ID               |
| Verified SQL        | SQL đã xác minh                      |
| Output contract     | Kết quả được kỳ vọng                 |
| Execution status    | Kết quả thực thi                     |
| Semantic validation | Đã được xác nhận đúng ngữ nghĩa chưa |
| Dialect             | DuckDB/BigQuery                      |
| Schema version      | Phiên bản database metadata          |

Khi một truy vấn thành công:

```
Query Execution
      |
      v
Semantic Validation
      |
      v
Verified Trajectory
      |
      v
Semantic Memory Storage
```

Khi có câu hỏi mới:

```
New Question
      |
      v
Semantic Memory Retrieval
      |
      v
Similar Verified Trajectories
      |
      v
Grounding + SQL Generation
```

Một lưu ý quan trọng: Tôi khuyên chỉ lưu operational trajectory, tức là những hành động đã thực hiện, schema đã sử dụng, SQL và kết quả kiểm tra. Không cần lưu hoặc tái sử dụng toàn bộ private reasoning trace của LLM.

## 5.10. Component 8 – Response Synthesizer

Thành phần này tôi tương đối hài lòng với implementation hiện tại.

Bạn đã thực hiện một thiết kế tốt:

```
LLM
 |
 v
SynthesisDecision
 |
 v
ArtifactSpec
 |
 v
Deterministic Data Hydration
 |
 v
ResponsePackage
```

LLM quyết định:

- Câu trả lời chính.
- Insight.
- Nên có KPI hay không.
- Nên có Chart hay Table.
- Cấu hình artifact cần thiết.

Sau đó Python lấy dữ liệu thật để hydrate.

Tôi muốn giữ nguyên hướng này vì nó hạn chế việc LLM tự bịa số liệu hoặc tạo ra cấu hình biểu đồ không khớp dữ liệu.

Tuy nhiên cần sửa một lỗi liên quan:

Trong `response_synthesizer.py`, bạn đang dùng:

```
successful_artifacts = [    a for a in artifacts    if a.status == "SUCCESS" and a.data]
```

Một truy vấn có trạng thái SUCCESS nhưng trả về `data=[]` sẽ bị loại khỏi danh sách thành công.

Sau đó, nếu không có artifact nào khác, hệ thống trả về Callout `error` và thông báo tất cả truy vấn thất bại.

Đây là cách xử lý chưa đúng: một truy vấn thực thi thành công nhưng không tìm được bản ghi không đồng nghĩa với một truy vấn thực thi thất bại.

Sau khi bổ sung Semantic Result Validation, bạn nên để Response Synthesizer phân biệt:

- Execution failed.
- Execution succeeded, expected empty result.
- Execution succeeded, unexpected empty result.
- Execution succeeded with valid data.

Như vậy phần trình diễn mới phản ánh đúng trạng thái nghiệp vụ.

# 6. Bảng ưu tiên triển khai v4.1

Tôi không khuyên bạn thực hiện đồng loạt tất cả đề xuất. Đây là thứ tự tôi sẽ chọn nếu trực tiếp phát triển dự án.

| Priority | Thành phần             | Thay đổi                                   | Tác động chính         |
| -------- | ---------------------- | ------------------------------------------ | ---------------------- |
| P0       | Artifact/Data Contract | Fix row_count, lineage, execution metadata | Tính đúng đắn          |
| P0       | Semantic Validator     | Phát hiện silent failure                   | SQL accuracy           |
| P0       | Response Synthesizer   | Phân biệt empty và failed                  | Output reliability     |
| P0       | Benchmark              | Đánh giá đúng multi-query workflow         | Evaluation validity    |
| P1       | Adaptive Planner       | Direct / Multi-step / Investigative        | Giảm latency           |
| P1       | Grounding Service      | Consolidate retrieval, sửa join-path logic | Schema accuracy        |
| P1       | SQL Generator          | Structured default, Agentic fallback       | Cost và latency        |
| P1       | Runtime lifecycle      | Cache compiled agents/graphs               | Runtime efficiency     |
| P1       | Task Dependency        | Sử dụng DAG dependency thực sự             | Analytical reasoning   |
| P2       | Semantic Memory        | Reuse verified trajectories                | Accuracy và efficiency |
| P2       | Database Profiling     | Min/max, null ratio, temporal coverage     | Grounding reliability  |
| P2       | CTE Refinement         | Debug từng CTE có điều kiện                | Complex query repair   |

### Thứ tự tôi sẽ thực hiện

1. Phase 1 – Reliability Foundation

   Sửa metadata contract, row_count, empty-result handling, semantic validator và benchmark.

   Mục tiêu: Đảm bảo hệ thống đánh giá đúng những gì nó thực sự thực hiện.
2. Phase 2 – Adaptive Agent Architecture

   Thêm QuerySpec, QueryContract, Adaptive Planner, Standard/Advanced SQL Generator và tối ưu graph lifecycle.

   Mục tiêu: Ít bước hơn với truy vấn đơn giản, có reasoning thực sự với truy vấn phức tạp.
3. Phase 3 – Smarter Grounding

   Nâng cấp Schema Linker, Join Graph, GroundingBundle và Database Profiler.

   Mục tiêu: Giảm schema hallucination và dữ liệu đầu vào sai.
4. Phase 4 – Agent Learning

   Xây Semantic Memory, trajectory retrieval và composite tools dựa trên execution traces.

   Mục tiêu: Tái sử dụng kiến thức và kinh nghiệm đã được kiểm chứng.
5. Phase 5 – Advanced Analytics

   Bổ sung CTE-aware refinement, dynamic task dependency và tối ưu các workflow phức tạp.

   Mục tiêu: Nâng khả năng xử lý những câu hỏi phân tích dạng điều tra.

# 7. Đánh giá cuối cùng: Có nên thay đổi Agent Architecture không?

Quan điểm cuối cùng của tôi là:

# Không cần rewrite kiến trúc

Nên nâng cấp từ v4.0 lên v4.1 theo hướng Adaptive Agentic Text-to-SQL.

Kiến trúc DeepAgents + LangGraph hiện tại vẫn có giá trị. Những gì cần thay đổi chủ yếu là cách lập kế hoạch, grounding, xác minh kết quả và tái sử dụng kinh nghiệm.

Tôi sẽ đưa ra quyết định như sau:

| Câu hỏi                                         | Kết luận                                |
| ----------------------------------------------- | --------------------------------------- |
| Có nên bỏ DeepAgents?                           | Không                                   |
| Có nên bỏ LangGraph?                            | Không                                   |
| Có nên thay toàn bộ Multi-Agent bằng một Agent? | Không                                   |
| Có nên giữ SQL Generator DeepAgent hiện tại?    | Có, nhưng chỉ dùng khi cần              |
| Có nên bổ sung Semantic Result Validator?       | Có, ưu tiên cao nhất                    |
| Có nên bổ sung Agent Semantic Memory?           | Có                                      |
| Có nên bổ sung QuerySpec / QueryContract?       | Rất nên                                 |
| Có nên bổ sung Schema Profiling?                | Có                                      |
| Có nên bỏ Evidence Analyzer?                    | Không, chỉ thay đổi điều kiện kích hoạt |
| Có nên sử dụng Parallel Agents?                 | Chưa cần ở giai đoạn này                |

## 7.1. Ba thay đổi quan trọng nhất

Nếu chỉ được lựa chọn ba cải tiến để làm trước, tôi sẽ chọn:

1\. Semantic Result Validation + QueryContract

Đây là thay đổi tác động trực tiếp nhất đến độ chính xác. Một SQL query chạy thành công không có nghĩa là nó trả lời đúng câu hỏi.

2\. Adaptive Planner + Structured Query Generation

Đây là thay đổi tác động đến hiệu quả kiến trúc. Không nên bắt một truy vấn đơn giản đi qua một chuỗi nhiều Agent vốn chỉ cần thiết đối với bài toán phân tích phức tạp.

3\. Agent Semantic Memory

Đây là thay đổi giúp hệ thống có khả năng tái sử dụng kinh nghiệm giữa các lần truy vấn, thay vì luôn bắt đầu từ đầu.

Ba hướng này bổ sung cho nhau:

- QuerySpec giúp Agent hiểu đúng câu hỏi.
- Grounding và QueryContract giúp sinh và xác minh SQL.
- Semantic Memory giúp không phải khám phá lại những gì đã biết.

## 7.2. Bạn cần đánh giá hiệu quả cải tiến như thế nào?

Tôi không muốn bạn triển khai năm paper rồi chỉ nhìn xem hệ thống chạy có vẻ thông minh hơn hay không.

Hãy xây dựng một ablation study:

| Experiment | Cấu hình                       |
| ---------- | ------------------------------ |
| B0         | Kiến trúc v4.0 hiện tại        |
| B1         | B0 + QuerySpec / QueryContract |
| B2         | B1 + Semantic Result Validator |
| B3         | B2 + Adaptive Planner          |
| B4         | B3 + Improved Grounding        |
| B5         | B4 + Agent Semantic Memory     |

Đo các chỉ số:

| Metric                 | Mục đích                                       |
| ---------------------- | ---------------------------------------------- |
| Execution Accuracy     | Độ chính xác thực thi SQL                      |
| Semantic Accuracy      | Độ chính xác về ý nghĩa nghiệp vụ              |
| Valid SQL Rate         | Tỷ lệ SQL vượt qua validation                  |
| Repair Success Rate    | Tỷ lệ sửa lỗi thành công                       |
| Empty Result Detection | Khả năng nhận diện kết quả rỗng đúng/sai       |
| Average LLM Calls      | Số lần gọi model                               |
| Token Consumption      | Chi phí token                                  |
| P50 / P95 Latency      | Độ trễ thực tế                                 |
| Evidence Completeness  | Mức độ đầy đủ của bằng chứng trong multi-query |

Đặc biệt, cần xây dựng dataset thành ít nhất ba nhóm:

- Single-query Text-to-SQL.
- Complex SQL với JOIN, aggregation, subquery, CTE.
- Multi-step Business Analytics.

Đối với nhóm cuối, cần có ground-truth evidence hoặc expected business findings, chứ không thể chỉ có một câu Ground Truth SQL.

Memory retrieval cũng phải sử dụng tập dữ liệu tách biệt với held-out evaluation set.

Chỉ khi chạy các phép đo này bạn mới có thể kết luận kiến trúc v4.1 tốt hơn v4.0, thay vì chỉ cảm thấy nó tốt hơn.

# 8. Một số điểm cần thống nhất trước khi implementation

Có hai giới hạn tôi muốn nói rõ để tránh đưa ra kết luận quá mức.

Thứ nhất, đánh giá implementation phía trên dựa trên việc kiểm tra mã nguồn của branch `feature/tpc-h` tại repository snapshot tôi đã truy xuất. Tôi chưa chạy toàn bộ pytest, dựng DuckDB và chạy lại benchmark trong môi trường thực thi của repository. Vì vậy, các vấn đề về luồng truyền `row_count`, lineage và xử lý empty results là những lỗi nhìn thấy trực tiếp trong code; mức độ ảnh hưởng runtime vẫn cần được xác nhận bằng integration tests.

Thứ hai, README và các module runtime của branch bạn gửi đang tập trung vào TPC-H 8 bảng, trong khi một số tài liệu kiến trúc cũ nhắc đến TPC-DS 24 bảng. Tôi sẽ ưu tiên TPC-H làm phạm vi chuẩn cho v4.1. Những cải tiến liên quan tới schema lớn sẽ được thiết kế để mở rộng về sau, không mặc định rằng bạn cần triển khai ngay TPC-DS.

## 9. Kết luận và hướng đi tôi khuyên bạn chọn

Tôi muốn bạn nhìn nhận Text2SQL của mình không đơn thuần là một ứng dụng chuyển ngôn ngữ tự nhiên thành SQL.

Đây nên là một Agentic Analytics System có khả năng:

1. Hiểu ý định và mục tiêu phân tích của người dùng.
2. Ground business concepts vào database schema.
3. Lập kế hoạch và phân rã những câu hỏi phức tạp.
4. Tạo SQL có kiểm soát.
5. Xác minh kết quả bằng cả execution và semantic validation.
6. Tự sửa lỗi trong giới hạn cho phép.
7. Tích lũy kinh nghiệm từ những truy vấn đã được xác minh.
8. Tổng hợp bằng chứng thành câu trả lời và visualization.

Và tôi nghĩ bạn đang có một nền móng khá tốt để xây dựng hệ thống đó.

Đừng cố biến dự án thành một hệ thống có càng nhiều Agent càng tốt. Hãy biến nó thành hệ thống có thể lựa chọn đúng lượng reasoning cần thiết cho từng câu hỏi, và có cơ chế chứng minh rằng kết quả nó trả về đáng tin cậy.

Đó là hướng v4.1 mà tôi thực sự khuyến nghị.

Bước tiếp theo tôi đề xuất: Chuyển phần P0 thành một implementation specification chi tiết theo từng file, bao gồm class mới, function cần sửa, luồng dữ liệu, acceptance criteria và test cases, sau đó mới bắt đầu refactor.

🛠️Lập implementation specification v4.1Tap to set up