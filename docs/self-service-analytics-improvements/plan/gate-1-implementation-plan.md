# G1 — Semantic metadata và hợp đồng ý định tổng quát

**Trạng thái:** `APPROVED_BY_CODEX — G1 CODE REVIEW SIGNED OFF (2026-12-05)` — T0–T6 cùng toàn bộ findings G1-R01..G1-R07 đã qua kiểm chứng/re-review trên fingerprint cuối; không còn actionable finding trong phạm vi đã review. Codex chạy lại gate1 **301 passed**, api **121 passed**, hitl **34 passed**, Ruff/diff-check pass; hai reviewer độc lập read-only APPROVE delta cuối, 38/38 hash code/test/development dataset và 4/4 hash evidence khớp report. Xem [sign-off Codex](../reports/gate-1-codex-approval.md) và [report G1](../reports/gate-1-report.md). Các gate G2–G6 giữ phạm vi/nghiệm thu riêng.
**Ngày:** 03/12/2026; bổ sung remediation ngày 04/12/2026; hoàn tất T0–T6 & khắc phục `G1-R01`..`G1-R07` ngày 2026-12-05.
**Nguồn chuẩn:** [plan tổng](../../plans/self-service-analytics-generalization.md), đúng mục G1; giữ nguyên số gate.  
**Điều kiện đầu vào:** G0 đã được người dùng chấp nhận ở mức baseline ngày 04/12/2026 với lỗi đã biết; [handoff](../reports/gate-0-known-issues.md) ghi evidence và phần narrative chưa chấm. Bản handoff trung gian tại thời điểm chuyển giao sang Antigravity được lưu nguyên trạng ở [gate-1-antigravity-handoff.md](../reports/gate-1-antigravity-handoff.md).
**Report sau triển khai:** `docs/self-service-analytics-improvements/reports/gate-1-report.md`.

**Bàn giao sau G0:** G0 đã đóng; plan tích hợp remediation G1–G4 cũ vẫn SUPERSEDED. Toàn bộ T0–T6 của G1 đã triển khai và kiểm chứng đầy đủ theo hợp đồng plan; không đưa verification framework (G4), hỏi tiếp liên lượt API/Preflight (G2), budget mới (G3), hoặc UI mở rộng (G5) vào G1.

G0 là bước chuẩn bị riêng; sáu plan tiếp theo là G1–G6. Baseline khảo sát là `codex/chat-first-baseline` / `82573df`; khi triển khai ghi HEAD thực tế sau gate trước, không checkout/reset để ép về SHA cũ. Không triển khai ứng dụng khi mới được giao viết plan.

## 1. Mục tiêu, phạm vi và đầu vào

G1 chỉ chi tiết hóa G1 của plan tổng: dữ liệu có nghĩa gì, scope/requirements được chuẩn hóa ra sao và giá trị gốc được vận chuyển thế nào. Context liên lượt và tích hợp Preflight thuộc G2; budget G3; verified facts/completion G4; projection toàn bộ app và UI G5. Không kéo các gate đó vào tiêu chí G1.

Đầu vào bắt buộc là manifest/source hash, golden oracle, storage cô lập và regression/lifecycle đã đạt G0. Chụp model/provider/settings/code hash thực tế, giữ các thay đổi có sẵn, stash và build output. G1 không yêu cầu sáu câu demo đã đạt mọi mục tiêu nghiệp vụ.

## 2. Semantic metadata và các định nghĩa cần triển khai

### 2.1. Mở rộng mô hình hiện có

Giữ `SemanticMetric` và các hàm `get_semantic_metrics`, `render_schema_context`, metadata tools. Mở rộng dataclass hiện có với default tương thích; validator catalogue chạy deterministic trong test/startup, không chuyển toàn bộ registry sang một dịch vụ mới.

| Thành phần | Trường cần có / ý nghĩa |
| --- | --- |
| Metric | `metric_id`, `version`, business label, aliases không mơ hồ, formula, required tables/columns, source `catalog` |
| Grain | Entity/khóa đầu vào, grain đầu ra, aggregation, additivity và điều kiện tránh fan-out |
| Unit | count, money với currency chưa xác định, quantity, percentage theo thang 0–100; precision/rounding/tolerance rõ |
| Date | Date role mặc định/hợp lệ, cột và JOIN cần thiết, hoặc `snapshot`/`not_applicable`; không tạo `date_dim` |
| Rate / average | Numerator, denominator, điều kiện tập nền, zero denominator → null/undefined có lý do; không hiển thị thành 0% |
| Limitation | Ý nghĩa proxy, thiếu timestamp/nguồn hoặc không cộng được; không dùng description để hứa dữ liệu không có |
| JOIN | Keys hai phía, cardinality, role và alias; khóa ghép partsupp phải đủ hai cột |
| Dimension | Mapping tới cột/biểu thức, entity/role và đường JOIN; customer geography khác supplier geography |

Có thể thêm `DateColumnSpec`/`DimensionSpec` nhỏ ngay trong `schema_context.py`; không tạo hierarchy plugin hay enum họ câu hỏi. Các dimension có cột và JOIN hợp lệ ngoài các alias đặt tên sẵn vẫn được resolver tiếp nhận. Biểu thức dimension mới chưa chứng minh grain phải mang cảnh báo, không được quảng cáo đã kiểm chứng.

### 2.2. Các metric nền cần hoàn thiện

| ID | Định nghĩa / quy tắc bắt buộc |
| --- | --- |
| `net_revenue` | `SUM(l_extendedprice * (1 - l_discount))`; line grain; mặc định `orders.o_orderdate` qua order key |
| `gross_revenue` — giữ ID legacy | Giữ `SUM(l_extendedprice)`; nhãn rõ “Giá trị theo giá niêm yết”; không đổi ngầm sang doanh thu sau thuế |
| `total_discount` | `SUM(l_extendedprice * l_discount)`; line grain, order date mặc định |
| `total_tax` | `SUM(l_extendedprice * (1 - l_discount) * l_tax)`; giá trị thuế theo dữ liệu, không suy chính sách VAT hoặc currency |
| `inventory_value` | `SUM(ps_availqty * ps_supplycost)`; grain `(ps_partkey, ps_suppkey)`; snapshot sẵn cung ứng, không có chuỗi tồn kho lịch sử |
| `gross_profit` | Giữ công thức net revenue trừ `ps_supplycost * l_quantity`, JOIN partsupp đủ part/supplier; ghi rõ proxy theo supply cost snapshot, chưa là COGS lịch sử |
| `late_delivery_rate` | Late = receipt date > commit date; tử/mẫu đều đếm dòng, mặc định các dòng nhận trong kỳ; không gọi là tỷ lệ đơn trễ |
| `order_count` — mới | Đếm đơn; `COUNT(DISTINCT o_orderkey)` khi phạm vi có lineitem; không dùng `COUNT(*)` sau JOIN nhiều dòng |
| `average_order_value` — mới | Net revenue / distinct orders của cùng tập lọc; `NULLIF(denominator, 0)`; công khai semantics khi chỉ tính các dòng thuộc một nhóm |
| `returned_line_rate` — mới | Dòng có `l_returnflag='R'` / dòng trong tập nền; phần trăm dòng có cờ R, không phải sự kiện trả hàng phát sinh trong kỳ |
| `revenue_with_tax` — mới | `SUM(l_extendedprice * (1-l_discount) * (1+l_tax))`; ID riêng, không thay công thức `gross_revenue` |

Đây là tập định nghĩa nền ban đầu, **không phải danh sách câu hỏi được hỗ trợ**. Không cần thêm metric mới để đổi supplier sang ship mode, thêm filter hoặc đổi thứ tự sort. Không gắn USD khi chưa có metadata nguồn xác nhận currency.

Phiên bản metric thay đổi khi ngữ nghĩa thực sự đổi; lưu version cùng context. Những ID legacy giữ công thức và không rewrite lịch sử. Khi sửa nhãn/grain/date semantics, ghi changelog tương thích và không tự nâng context cũ sang version mới.

Default nghiệp vụ cho từ “doanh thu” không có qualifier là `net_revenue`, theo quy tắc doanh thu thuần của dự án; ghi nguồn `catalog_default` và công khai giả định. Các từ chỉ rõ giá niêm yết/sau thuế ghi đè default đó. Tên nghiệp vụ mơ hồ giữa hai công thức khác nhau phải hỏi lại; exact ID legacy vẫn giữ nghĩa đã lưu, không bị resolver diễn giải lại theo một alias mới.

### 2.3. JOIN, grain và metadata retrieval

- Revenue theo customer geography đi qua orders/customer; supplier geography đi qua lineitem/supplier. Nếu cần cả hai, dùng hai alias nation/region riêng, không nối nhầm cùng một role.
- `lineitem → partsupp` luôn đủ `l_partkey=ps_partkey AND l_suppkey=ps_suppkey`. Kiểm cardinality để không nhân inventory theo số lineitem hoặc nhân order count theo số dòng.
- Một JOIN một-nhiều hợp lệ vẫn được sử dụng khi aggregate/pre-aggregate hoặc count distinct giữ đúng grain. Không cấm toàn bộ dimension chỉ vì có một-nhiều.
- Metadata tool trả formula/grain/unit/date/limitation và các JOIN liên quan; giữ trường legacy. Lookup trả candidate/ambiguity khi hai định nghĩa cùng phù hợp, không coi điểm từ khóa là chứng minh ý định.
- Render lấy từ cùng registry; bỏ hardcoded date coverage. Chỉ hiển thị observed coverage nếu có provenance nguồn tương ứng; nếu chưa có, ghi chưa biết. MIN/MAX không chứng minh kỳ đầy đủ.
- Không thêm query MIN/MAX hoặc DISTINCT ngầm trước clarification. Mọi probe warehouse phát sinh sau này phải qua kiểm soát/audit và budget G3; không tạo một đường metadata query để né guardrail.

## 3. Hợp đồng ý định và resolver backend

### 3.1. Model tối thiểu

Tạo `src/models/analysis.py`. Gate 1 chỉ hiện thực phần đang dùng; không scaffold toàn bộ VerifiedFact/AnalysisQueryBudget của gate sau.

| Model | Nội dung | Chủ thể quyết định |
| --- | --- | --- |
| `AnalysisIntentDraft` | Loại tương tác data/metadata/greeting; metric hoặc expression, kỳ/baseline/date role, nhóm/filter/sort/top/sample, các mục tiêu, yêu cầu kế thừa/reset và trường muốn bỏ | LLM đề xuất, không cấp quyền hay chứng nhận |
| `AnalysisContext` | `schema_version`, context ID/hash, original question, scope chuẩn hóa, metric versions/definition source, requirements, assumptions, field provenance, reference turn, source identity/snapshot và business reference date | Backend validate và tạo |
| `AnalysisRequirement` | ID ổn định trong lượt, mô tả mục tiêu, scope/metric refs và trạng thái ban đầu chưa có bằng chứng | Backend tạo từ mục tiêu đã chuẩn hóa |
| `ContextResolution` | `resolved`, `clarification_required` hoặc `unavailable`; missing/conflicting fields, lý do không reuse và câu hỏi làm rõ | Backend, dựa trên draft và dữ liệu đã xác thực |

Provider schema chỉ chứa draft nhỏ. Không đưa user/role/owner, source hash, runtime artifact, SQL đã thực thi, approval, budget, verification hay IDs backend vào schema sinh từ LLM. Tránh nested union/recursive schema không cần thiết; smoke structured-output trên provider đang cấu hình trước khi claim tương thích.

Requirements mô tả được nhiều mục tiêu như so sánh, nhóm đóng góp, numerator/denominator, giới hạn và đề xuất kiểm tra tiếp. Không tạo enum `BAxx`/`PhaseN` hoặc danh sách analysis type được phép. Tại Gate 1, chưa có fact để chứng minh thì không đặt `satisfied`/`verified`; giữ `missing`/chưa đánh giá phù hợp contract. G4 mới cấp verdict từ bằng chứng.

### 3.2. Ngữ nghĩa patch không mơ hồ

- Draft để trống/null một trường nghĩa là **không yêu cầu thay đổi** trường đó khi được phép kế thừa; không đồng nghĩa xóa.
- `clear_fields` cùng danh sách filter cụ thể mô tả yêu cầu xóa. “Bỏ bộ lọc phân khúc” khác “bỏ tất cả bộ lọc”; backend chỉ áp đúng field/filter được nêu. Không cho clear owner/source/quyền hoặc trường backend bảo vệ.
- `set` một giá trị được nêu rõ thắng giá trị kế thừa; không cộng MACHINERY vào filter AUTOMOBILE cũ khi người dùng nói thay phân khúc.
- Cùng một field/filter xuất hiện trong cả giá trị cần set và `clear_fields` là draft mâu thuẫn; reject validation và không dispatch, không ngầm chọn thứ tự set/xóa. Nếu mâu thuẫn nằm ngay trong yêu cầu người dùng thì hỏi chốt; lỗi cấu trúc do provider được xử lý như draft invalid ở hợp đồng lỗi resolver bên dưới.
- Không dùng string heuristic đơn độc để xác định đổi chủ đề. Nếu không rõ đang sửa scope hay hỏi việc mới, trả clarification; nếu câu mới tự đủ scope thì có thể resolve độc lập.
- Requirements của lượt mới được dựng theo yêu cầu hiện tại. Không mặc nhiên mang mọi mục tiêu next checks của lượt cũ sang câu hỏi chỉ yêu cầu một con số; “tiếp tục phần còn thiếu” mới tham chiếu mục tiêu cũ phù hợp.

### 3.3. Ví dụ scope chuẩn hóa

Ví dụ minh họa schema scope, không phải triển khai hỏi tiếp ở G1: G2 mới load/merge reference và gắn field provenance liên lượt. Đây không phải payload cho LLM hoặc SQL template:

```json
{
  "schema_version": 1,
  "reference_turn_id": "<turn-doanh-thu-thang-1>",
  "metrics": [{"id": "net_revenue", "version": "<catalog-version>", "definition_source": "catalog"}],
  "period": {"kind": "range", "start": "1995-01-01", "end_exclusive": "1995-02-01"},
  "date_role": "order_date",
  "dimensions": [],
  "filters": [{"column": "customer.c_mktsegment", "operator": "eq", "value": "MACHINERY"}],
  "assumptions": [],
  "field_provenance": {"metrics": "inherited", "period": "inherited", "filters": "explicit"}
}
```

Backend bổ sung context ID, source/snapshot, owner binding và requirements vào object runtime. Không nhận các giá trị đó do client gửi rồi tin là đã xác thực. Ví dụ dùng ngày 1995 vì chính câu hỏi nêu kỳ đó; không hardcode năm này vào resolver.

### 3.4. Scope tùy biến an toàn

Khi người dùng định nghĩa một phép tính mới, resolver tiếp nhận biểu thức và ghi `definition_source=user/derived`, giữ công thức đã chuẩn hóa. Parser kiểm expression, identifiers, functions cho phép và RBAC; reject subquery/statement/function ngoài chính sách. Không ghép trực tiếp chuỗi không tin cậy thành SQL.

Unknown metric ID không tự biến thành ID catalog. Nếu expression thiếu ý nghĩa/mẫu số thì hỏi đúng phần thiếu; expression an toàn nhưng chưa chứng minh grain/semantics có thể đi theo luồng sinh SQL với nhãn chưa đối soát. Mọi SQL cuối vẫn qua Control Pipeline. Kiểm expression tại đây không thay AST/RBAC của SQL cuối và không tự tạo verification.

Các field API/payload mới phải optional/versioned để đọc legacy; chuẩn bị contract operation status tách response_type/verification, nhưng G1 không tự cấp verdict. G4 mới populate verification từ bằng chứng, G5 mới hoàn thiện history/UI adapters.

## 4. Source identity và version

 Business source và version

Backend cấp logical `source_id`, source generation/fingerprint và metric catalog versions. Không trả connection string hoặc đường dẫn vật lý trong public context.

- Với DuckDB file hiện tại: fingerprint gồm nội dung file ổn định và trạng thái WAL nếu có; cache theo connector generation và file identity/size/mtime, invalidate khi reconnect/thay nguồn/thay file. Không hash lại toàn bộ file ở mọi node hoặc truy vấn dữ liệu để tạo fingerprint.
- Nếu file/WAL đang thay đổi hoặc không thể lấy fingerprint nhất quán, không gắn nhãn snapshot đáng tin cậy; từ chối reuse scope cũ phụ thuộc snapshot, báo source chưa ổn định. Không tự bỏ WAL khỏi nhận diện nguồn.
- Kiểm source/metric version trước reuse và trước approval resume; thay đổi làm context/approval cũ không hợp lệ cho lần chạy mới. Nếu câu mới tự đủ scope, có thể resolve context mới, nhưng phải nói rõ bỏ tham chiếu cũ; explicit reference không bị âm thầm thay.
- Fingerprint này nhận diện nguồn để tránh reuse nhầm; không tuyên bố isolation giao dịch xuyên turn hoặc kỳ dữ liệu đầy đủ. Không sửa warehouse, không seed lại để khớp hash.
- Dữ liệu persisted cũ vẫn có thể xem nếu qua projection quyền hiện tại, dù source hiện tại đã thay đổi; không được reuse nó như context hiện hành hoặc bằng chứng của lượt mới.

## 5. Precision từ connector tới persistence

 Một đường dữ liệu canonical

Sửa từ connector trước khi thêm phép đối soát. Thêm helper nhỏ `src/utils/numeric_values.py` dùng stdlib Decimal, schema/type từ cursor và serialization rõ ràng; tránh nhiều bản `str`/`float` conversion ở các caller.

1. `QueryResult`/`QueryArtifact` có metadata version, column numeric type/precision/scale và encoding. Decimal giữ nguyên trong Python hoặc thành decimal string chuẩn tắc khi serialize JSON; count giữ int, DOUBLE giữ loại riêng, không đổi mọi VARCHAR giống số thành số.
2. Checkpoint, Message, pending snapshot và SQLRun persistence lưu canonical rows/types. Pydantic/SQLite serializer phải round-trip được; bỏ `default=str` đại trà che mất lỗi kiểu dữ liệu, không để JSON encoder nhận float trước khi lưu canonical.
3. Kiểm các consumer đang cộng/so sánh/kiểm aggregate: semantic validator, synthesizer/hydrator, response assembler và approval reconstruction. Chúng đọc numeric type qua helper; không phá luồng cũ khi tiền trở thành string có type. Không mở rộng thành VerifiedFact trong G1.
4. **Persist trước projection legacy.** Tạo bản sao để API/UI legacy dùng JSON number/chart number; không mutate artifact canonical rồi lưu lại. Nội bộ `save_response` không được nhận một response đã mất precision từ lớp hiển thị. Response canonical khi tạo, sau approve và GET reload phải giống nhau về giá trị gốc.
5. Client cũ vẫn nhận trường legacy theo contract đã có; field canonical/type mới optional có version. Không nâng float trong dữ liệu cũ thành “exact Decimal”; ghi legacy precision unknown và không dùng nó như fact chính xác đã xác minh.

Chốt tên trường mới dùng chung là `data_schema_version`, `data_encoding` và `column_types`. Ví dụ canonical rows có `data_schema_version=1`, `data_encoding="typed-v1"`, `column_types={"net_revenue": {"type": "decimal", "precision": 38, "scale": 4}}`, `data=[{"net_revenue": "260320364.7229"}]`. Metadata lấy từ kiểu kết quả thực, không đoán theo tên alias. Payload cũ thiếu metadata được nhận diện là legacy, không tự gắn version 1; projection số cho legacy/chart chỉ tạo bản sao, không thay canonical rows này.

Quy tắc tiền/ratio/DOUBLE theo mục 4.4 plan tổng: tiền làm tròn HALF_UP hai chữ số khi trình bày, không epsilon ngầm; rate từ numerator/denominator, undefined khi mẫu 0; precision của SQL đã round phải được giữ đúng mức có thật. Số approximate dùng vẽ chart không được đem tính lại fact hoặc contribution.

## 6. Các bước triển khai, file và phụ thuộc

| Bước | Công việc cụ thể | Bằng chứng hoàn tất |
| --- | --- | --- |
| T0 | Hiệu chuẩn evaluator (date-role disclosure gắn phạm vi áp dụng, intended top-K `LIMIT`, unit/precision, alias ambiguity, coverage/truncation, provenance rescore/recompute, `--rescore`) và kiểm thử hồi quy | **DONE / VERIFIED** — `_validate_rescore_oracles` đối chiếu SQL, `date_role`, `comparison`, `key_columns`, ranking, `max_rows`/`max_result_rows` và `derived_ratios` (chỉ cho phép mở rộng calibration tương thích hoặc buộc `--recompute-oracles` + `--db-path`), xác thực schema/derived ratios cho legacy runs; `_sql_date_roles` duyệt toàn bộ `find_all(exp.Where)` qua CTEs/UNIONs; `tests/evals/test_self_service_runner.py` (`70 passed`) & `--group evals` (`93 passed`); offline preflight `20261205T073527Z-56c17a23` (`oracle_status="passed"`) và rescore 3 Gate 0 runs `rescore-20261205T073530Z-b3227e3f` (`legacy_sql_schema_verified`, `raw_artifacts_modified=false`) tại `outputs/self-service-analytics/gate-1/` |
| T1 | Mở rộng metric/date/dimension/JOIN metadata; validate ID, alias, cột, formula và JOIN | **DONE / VERIFIED** — đã hoàn thiện 11 semantic metrics, formula dependency, từng cặp join key với predicate, kiểm role/cardinality/alias; không hardcode kỳ 1992–1998 hoặc USD/VAT |
| T2 | Sửa metadata lookup/render/retriever dùng một registry, loại bỏ coverage hardcoded | **DONE / VERIFIED** — lookup/render/retriever dùng chung `schema_context.py`, trả candidate/ambiguity và giữ customer vs supplier geography paths tách biệt |
| T3 | Thêm draft/context/requirement và pure resolver; chuẩn hóa date/filter/sort/sample, biểu thức mới, `build_default_resolver_catalog()` và live provider smoke | **DONE / VERIFIED** — `src/models/analysis.py`, `src/agents/analytics/intent.py` (chia rõ geography roles `customer_*`/`supplier_*`, qualified `denied_columns` RBAC, bảo toàn `missing_fields` khi thiếu `period` kèm `previous_period` baseline), `scripts/smoke_intent_draft_provider.py` chạy trực tiếp trên `gemini` / `gemini-3.5-flash-lite` đạt **4/4 passed** (`outputs/self-service-analytics/gate-1/t3-provider-smoke.json`, `missing_fields: ["period"]`) |
| T4 | Backend cấp source fingerprint/version, invalidation resolver & approval-resume fail-closed xuyên luồng chat/SQLRun/task hydration | **DONE / VERIFIED** — `src/utils/db_connector.py` (canonical DB+WAL hash, generation/stat cache), `pending_store.py` (cô lập & fail-closed trên `source_identity`/`snapshot` lỗi, `invalidate_stale_approved`), `models/state.py` + `control_pipeline/{builder,nodes,routers}.py` (`_check_control_source_provenance` chặn TOCTOU tại cả `cost_guard_node` & `execute_node`), `resource_approval.py` (pre-check trước `AnalysisPlan`, chặn drift trên chained `BLOCKED_HITL`, mid-continuation partial + recovery + audit), `sql_runs.py` (`source_identity_json`), `task_executor.py`, và `tests/api/test_approval_resume_invalidation.py` |
| T5 | Canonical numeric transport (`typed-v1`) và sửa consumer/persistence/frontend chart fallback | **DONE / VERIFIED** — `src/utils/numeric_values.py`, `db_connector.py`, `response_synthesizer.py` (kể cả fallback `TableArtifact` khi `selected_artifacts=[]` giữ đủ `typed-v1` metadata), `response_assembler.py` (giữ kết quả rỗng `[]` + `data_schema_version=1`), `conversation_turns.py` (`save_response` chặn downgrade trên `data`, `artifacts`, `response_package` tables, `output_artifacts`), `sql_runs.py` (giữ `column_types={}` khi có `data_schema_version`), `src/frontend/types/api.ts`, `ChartView.tsx` & `ChartView.test.tsx` (`2 passed`) |
| T6 | Đăng ký nhóm `"gate1"` vào `scripts/run_chat_first_backend.py`, regression cô lập toàn diện, `graphify update .`, review độc lập 2 vòng `/requesting-code-review`, cập nhật plan/report & Carbon sign-off | **DONE / APPROVED** — `--group all` (`api` 121, `hitl` 33, `evals` 93, `gate1` 239 — tổng 486 passed, canary/checkout `data/` & `outputs/` không đổi), Ruff/diff-check exit 0, `graphify update .` (`5587 nodes, 15905 edges, 215 communities`), subagent reviewer Round 2 `Ready?: Yes` (0 Critical, 0 Important code issues) và Carbon đã phê duyệt fingerprint cuối |

File chính: `src/utils/schema_context.py`, `src/agents/schema_retriever.py`, `src/agents/tools/metadata_tools.py`, `src/models/analysis.py` (mới), `src/models/artifacts.py`, `src/models/state.py`, `src/agents/analytics/intent.py` (mới), `src/utils/db_connector.py`, `src/utils/numeric_values.py` (mới). Sửa các consumer numeric cần thiết trong semantic validator, synthesizer/hydrator, response assembler, SQL-run và approval serialization; đây là compatibility precision, không triển khai verification G4 hoặc projection quyền toàn app G5.

Resolver trả resolved/clarification_required/unavailable với missing fields; lỗi draft cấu trúc được ghi riêng với thiếu thông tin người dùng. G1 test resolver bằng draft hợp lệ/không hợp lệ, chưa thay luồng API Preflight. G2 mới kết hợp draft vào cùng structured call và nạp lịch sử.

## 7. Ma trận kiểm chứng

| Ca | Kỳ vọng bắt buộc |
| --- | --- |
| Net/list-price/with-tax/discount/tax | Công thức tách biệt; gross_revenue legacy không đổi nghĩa |
| Hai order có nhiều lineitem | Order count distinct; AOV cùng tập lọc, không fan-out |
| Part có hai supplier, nhiều lineitem | JOIN partsupp đủ hai khóa; inventory không bị nhân theo dòng bán |
| Late rate theo supplier và ship mode | Cùng metric/resolver, numerator/denominator đúng; mẫu 0 undefined |
| Customer/supplier khác nation/region | Đúng role và alias JOIN |
| Inventory snapshot/R flag | Không giả tồn kho lịch sử hoặc ngày trả hàng |
| Ad-hoc expression mới | Safe identifiers/functions có đường xử lý chưa đối soát; PII/unsafe bị từ chối |
| Set/clear mâu thuẫn, date invalid, sort/sample invalid | Validator phát hiện, không tự chọn một nghĩa |
| Source/WAL/reconnect/catalog version | Invalidate cache; không reuse snapshot không ổn định |
| Decimal lớn/nhiều chữ số, int/DOUBLE/VARCHAR/null | Type/scale exact qua checkpoint, pending, Message và SQLRun; không đoán VARCHAR là tiền |
| Legacy JSON và API/chart | Payload cũ không nhận exact/verified giả; caller legacy còn tương thích |

Mở rộng `tests/utils/test_schema_context.py`, `tests/utils/test_db_connector.py`, `tests/test_semantic_validator.py`, `tests/test_response_assembler.py` và test SQL-run/pending hiện có. Thêm `tests/agents/test_analysis_intent.py`, `tests/utils/test_numeric_values.py`. Oracle dùng fixture có số/tập dòng kỳ vọng độc lập; không dùng chính formula builder làm đáp án.

## 8. Lệnh kiểm chứng và nghiệm thu

Toàn bộ lệnh dưới đây đã được thực thi trên fingerprint cuối (chi tiết kết quả, run ID và SHA-256 ghi trong `docs/self-service-analytics-improvements/reports/gate-1-report.md`):

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
npm --prefix src/frontend run test -- components/workspace/views/ChartView.test.tsx
.venv\Scripts\python.exe -B scripts/smoke_intent_draft_provider.py
.venv\Scripts\python.exe -B -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --preflight --output-dir outputs/self-service-analytics/gate-1 --run-label gate1-dev-preflight-r2
.venv\Scripts\python.exe -B -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --rescore --source-run-dir outputs/self-service-analytics/gate-0/20261204T131727Z-592b8876 --source-run-dir outputs/self-service-analytics/gate-0/20261204T132121Z-6eb80fe4 --source-run-dir outputs/self-service-analytics/gate-0/20261204T132456Z-95242db2 --output-dir outputs/self-service-analytics/gate-1 --run-label gate1-t0-rescore-r2
.venv\Scripts\ruff.exe check .
git diff --check
graphify update .
```

- [x] Tất cả bullet G1 trong plan tổng có code/test tương ứng; metadata là mô tả dữ liệu, không danh sách câu hỏi.
- [x] Bảy metric cũ và bốn metric nền mới có công thức/grain/date/unit/version/limitations đúng; không thêm request/builder để đổi nhóm/kỳ.
- [x] Draft schema nhỏ chạy được với provider cấu hình (`gemini` / `gemini-3.5-flash-lite`, `4/4 passed`); không chứa quyền, budget hoặc artifact runtime.
- [x] Resolver chuẩn hóa requirements/defaults có nguồn (`metric_refs` canonical + validate RBAC/scope), kiểm đủ RBAC bảng/cột cho catalog metrics, **date role đang chọn** và **đường/khóa JOIN bắt buộc** (`_validate_scope_dependencies` dùng chung cho fresh + inherited + post-merge), và tái kiểm inherited `sample_floor`/`sort` sau thay thế metric; không tự cấp satisfied/verified khi chưa có bằng chứng G4.
- [x] Source identity do backend cấp, cache/approval-resume invalidate fail-closed xuyên chat/SQLRun/task hydration/control pipeline (kể cả native `MemorySaver` `interrupt()`/`Command(resume=...)` và cửa sổ lưu `PendingApproval` mới); không query MIN/MAX ngầm trước clarification và không gọi DB mặc định trên path không cần HITL.
- [x] Decimal canonical không qua float trước persistence; xếp hạng top-K giữ exact `Decimal` >28 chữ số (`copy_negate()` + `localcontext`), rescore khóa toàn bộ alias→cột, và toàn bộ caller/projection (`typed-v1`, `ChartView.test.tsx`) có regression.
- [x] Suite liên quan (`--group all`: `api` 121, `hitl` 34, `evals` 95, `gate1` 301; 0 failed), frontend ChartView (`4 passed`), Ruff & `git diff --check` pass, `data/tpch.duckdb` & `outputs/self-service-analytics/gate-0/` nguyên vẹn; report ghi rõ ranh giới G1, lịch sử khắc phục `G1-R01`..`G1-R07` (kể cả hoàn tất `G1-R03` `date_role`, JOIN, declared `join_path` & ad-hoc metric anchor pivot routing sau [gate-1-codex-rereview.md](../reports/gate-1-codex-rereview.md), [gate-1-codex-r03-review.md](../reports/gate-1-codex-r03-review.md) & [gate-1-codex-adhoc-path-review.md](../reports/gate-1-codex-adhoc-path-review.md)) và hợp đồng bàn giao G2.

## 9. Report, rollback và bàn giao

Report ghi HEAD/diff, mapping từng bullet G1, catalogue/version changes, schema smoke, oracle/test commands/results, numeric round-trip và source invalidation, giới hạn và contract bàn giao G2. Không tạo report DONE từ plan.

Không migration warehouse hoặc rewrite lịch sử. JSON/model mới optional/versioned; rollback code phải kiểm adapter có đọc được format canonical mới, dùng candidate app storage riêng. Giữ nguyên dữ liệu/stash/volume cũ.

Áp dụng ponytail: reuse registry/Pydantic/stdlib Decimal, không dependency/framework mới. Graphify định vị caller trước sửa và cập nhật AST sau code. Review độc lập theo requesting-code-review trước khi nghiệm thu. UI skills không phát sinh UI ở G1.

## 10. Tích hợp các phát hiện sau G0 — ngày 04/12/2026

Người dùng chọn tích hợp remediation vào G1–G4. Trình tự, file và acceptance xuyên gate nằm trong [implementation plan sửa lỗi](remediation-implementation-plan.md); mục này và các bước T0–T6 phía trên là đặc tả triển khai G1. [File Word](../reports/agent-remediation-report.docx) chỉ ghi báo cáo bằng chứng/kết quả thực tế. G0 còn narrative review; việc bổ sung plan không xác nhận G0 DONE hoặc cho phép chạy triển khai.

### 10.1. T0 bổ sung — hiệu chuẩn evaluator trước khi đo candidate

- Sửa chung `evals/self_service_runner.py`, schema oracle/dataset và test eval: kiểm date-role disclosure trên các phần narrative hiển thị (`final_answer`, direct answer, detailed insight và callout liên quan), không lấy SQL, dữ liệu bảng hoặc câu hỏi người dùng làm bằng chứng đã công khai giả định. Nếu prose mâu thuẫn hoặc không xác định được vai trò đang áp dụng thì giữ `needs_review`.
- Metadata đối sánh phải khai báo đơn vị ratio/percent và precision hiển thị; chuẩn hóa bằng Decimal, giữ nguyên numerator/denominator và rank từ số chưa làm tròn. Không suy percent chỉ vì giá trị >1. Alias singular/plural là metadata được kiểm ambiguity; cột không map được phải có lý do, không bỏ âm thầm khỏi phép chấm.
- Phân biệt full artifact, preview gửi model và dữ liệu UI đang hiển thị. DEV-02 có đủ 214 dòng trong artifact; câu narrative nói bỏ 204 dòng chưa chứng minh full result bị truncate. Chỉ dùng lineage/row count/limit đã ghi để xác nhận coverage.
- Giữ nguyên raw artifact và oracle gốc. Khi rescore, tạo output mới với scorer/schema/dataset hash, input run ID và mapping thay đổi; không ghi đè summary cũ. Chấm baseline và candidate bằng cùng scorer đã freeze; sửa metadata development phải có version/hash mới. Không mở live holdout để điều chỉnh agent.
- Kiểm chứng evaluator bằng cả trường hợp tương đương và sai thật: disclosure trong insight, disclosure xung đột, mention phủ định, alias ambiguous, 0.737864 và 73.79% ở precision khai báo, sai tử/mẫu, sai top/ranking dù rate đã làm tròn, full result khác preview và xung đột coverage/dòng cùng lineage. Không coi khớp supplier đầu bảng là full-table PASS.
- **Trạng thái G1 & kết quả kiểm chứng mới nhất (external Codex sign-off 2026-12-05):** `APPROVED_BY_CODEX`. Toàn bộ R01–R07, kể cả declared dimension path và ad-hoc anchor routing, đã resolved theo [gate-1-codex-approval.md](../reports/gate-1-codex-approval.md). Lượt Codex mới nhất: gate1 301 / api 121 / hitl 34 pass, 211 date-role checks và các repro/positive controls pass, Ruff/diff-check pass, canary và checkout data/outputs không đổi. Provider smoke, development preflight và baseline rescore là evidence của Antigravity đã đối chiếu hash; không giả ghi chúng là live runs mới của Codex. Narrative G0 pending và G2+ không được tự chuyển thành PASS.

### 10.2. T1/T3/T5 bổ sung — contract dùng chung

Metric metadata phân biệt canonical unit và display unit, grain, allowed/default date roles và nguồn mặc định. Currency không được tự gán USD. Requirements mô tả mục tiêu để G4 có thể liên kết nhiều mục tiêu với một artifact; số lượng task không phải acceptance criterion. Context ghi provenance của period/baseline và assumptions để G2 áp dụng quy tắc điều tra có điều kiện.

Đầu ra G1 gồm schema numeric/unit cùng test round-trip và báo cáo hiệu chuẩn scorer. Sau các review Codex ([gate-1-codex-review.md](../reports/gate-1-codex-review.md), [gate-1-codex-rereview.md](../reports/gate-1-codex-rereview.md), [gate-1-codex-r03-review.md](../reports/gate-1-codex-r03-review.md), và [gate-1-codex-adhoc-path-review.md](../reports/gate-1-codex-adhoc-path-review.md)), Antigravity đã hoàn tất toàn bộ `G1-R01`..`G1-R07` theo `/ponytail`, rà soát độc lập read-only qua `/requesting-code-review` (`ed1e6221-3d80-4772-84eb-f145013b4b11`, `421bf060-f18c-402a-93f2-b46b849ab633`, `18ca26ba-ad50-4f85-93d8-c7b46768c484` Vòng 2, và `291e4b70-ba4b-4213-9cc6-2567a22ce6e6` đều kết luận `Ready?: Yes`, 0 Critical / 0 Important), và kiểm chứng trên fingerprint cuối; chưa tự nhận là Codex ngoài phiên đã ký duyệt lại bản sửa `G1-R03` mới nhất này. Đây là phạm vi G1, không thay thế code review của các gate G2–G6 sau này.
