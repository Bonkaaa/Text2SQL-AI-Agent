# Gate 1 — Codex review sau triển khai Antigravity

**Ngày:** 05/12/2026 (Asia/Bangkok).  
**Repo:** `D:\Text2SQL-AI-Agent`.  
**Branch / HEAD:** `codex/chat-first-baseline` / `82573df39bda285f69027b8fe76e79da55f70290`.  
**Kết luận review:** **NEEDS CHANGES — 6 finding P2 đã tái hiện, 1 finding P3 về contract.** Chưa đồng ý sign-off toàn G1 trên snapshot hiện tại.

Đây là kết quả review độc lập mới theo yêu cầu người dùng, gồm correctness và kiểm tra fix cứng/khả năng tổng quát. Report Antigravity vẫn ghi COMPLETED/APPROVED; lần review này phát hiện các tổ hợp chưa được bộ test đó bắt. Không sửa source, test hoặc config; chỉ tạo báo cáo này.

## 1. Snapshot và phương pháp

- Đối chiếu `gate-1-implementation-plan.md`, `gate-1-report.md`, plan tổng, handoff và baseline G0. Worktree trộn G0/G1 chưa commit; không coi mọi diff so với HEAD là G1.
- **34/34 hash source/script/test/dataset development** được liệt kê trong report Antigravity khớp worktree trước và sau kiểm chứng. Hash trùng chứng minh đúng file được review, không chứng minh chất lượng.
- **4/4 hash evidence G1** khớp report: provider smoke, development preflight summary, rescore manifest và rescore summary.
- Dùng Graphify để định vị source; graph hiện có 5587 nodes. Đọc source/diff và caller thực tế, không dùng approval cũ làm chứng cứ đủ.
- Ba reviewer read-only `gpt-6.1-sol/xhigh` rà độc lập T0, T4 và T1/T2/T3. Agent chính rà thêm T5/compatibility, chạy suites và tự chạy lại các repro đã đưa thành finding.
- Không gọi live provider hay warehouse production, không mở holdout, không sửa oracle/expected answer. Các repro dùng pure resolver, in-memory DuckDB SELECT, actual LangGraph + in-memory checkpointer và connector mock. Tests chạy bằng storage tạm cô lập.

## 2. Review correctness — các finding cần sửa

### G1-R01 — P2: native LangGraph resume bỏ qua nguồn đã capture trong checkpoint

**Vị trí:** [src/agents/control_pipeline/nodes.py:89](D:/Text2SQL-AI-Agent/src/agents/control_pipeline/nodes.py:89), nhánh accept ở dòng 116–118.

`_check_control_source_provenance` chỉ bắt buộc kiểm tra khi có `expected_source_identity` hoặc `expected_snapshot.source_identity`. Nó bỏ qua `captured_source_identity` đã lưu trong checkpoint trước HITL interrupt.

**Trigger đã tái hiện:** tạo graph bằng `build_control_pipeline_graph(checkpointer=MemorySaver())`, để cost guard capture nguồn A và interrupt, đổi nguồn thành B, rồi `graph.invoke(Command(resume={"hitl_approved": True}))`. Kết quả là `SUCCESS` và connector execute được gọi một lần. Thay metric version cũng cho cùng kết quả.

~~~text
NATIVE_RESUME source interrupted True status SUCCESS warehouse_calls 1 expected None
NATIVE_RESUME metric interrupted True status SUCCESS warehouse_calls 1 expected None
~~~

**Tác động:** interface control-pipeline native vẫn được hỗ trợ/test nhưng approval không còn ràng buộc với nguồn/định nghĩa metric đã được duyệt. API hiện từ chối một số checkpoint-only approvals giúp thu hẹp đường vào, không sửa interface native này.

**Hướng sửa tổng quát:** bind provenance được capture trước interrupt vào quyết định resume và kiểm tại điểm dispatch. Không yêu cầu caller native phải tự đoán/chèn trường expected. Thêm regression cho nguồn/metric đổi, không đổi, thiếu/corrupt provenance trên native resume.

### G1-R02 — P2: pending approval mới được đóng dấu bằng nguồn mới thay vì nguồn đã kiểm

**Vị trí:** [src/agents/analytics/task_executor.py:520](D:/Text2SQL-AI-Agent/src/agents/analytics/task_executor.py:520). Caller lưu snapshot cả plan/artifacts tại [src/agents/analytics/nodes.py:155](D:/Text2SQL-AI-Agent/src/agents/analytics/nodes.py:155).

Khi pipeline trả `BLOCKED_HITL`, code đọc lại `get_current_source_identity()` để tạo pending record, không giữ `pipeline_output.captured_source_identity` hay expected identity của continuation.

**Trigger đã tái hiện:** pipeline vừa kiểm/capture A, nguồn chuyển sang B trước khi tạo pending. Record mới chứa B và sau đó được `validate_approval_resume_source` chấp nhận trên B:

~~~text
expected = snapshot-A
pipeline captured = snapshot-A
saved pending = snapshot-B
next approval accepted = True
~~~

Reviewer đã kiểm cả source drift/metric-version drift và first pending/continuation; agent chính chạy lại source-drift repro. Cùng một nguyên nhân và một vị trí sửa.

**Tác động:** ở task kế tiếp của continuation, snapshot có thể chứa plan/artifact cũ của A nhưng được đóng dấu B, cho phép kết quả trộn nguồn thay vì báo invalidation. Cùng-task replacement guard trong `resource_approval.py` không bao phủ việc tạo approval ở task tiếp theo.

**Hướng sửa tổng quát:** giữ expected/captured identity ban đầu; nếu cần đọc nguồn hiện tại thì so sánh trước khi lưu pending và fail-closed khi lệch. Không thay identity cũ bằng bản mới. Test drift ở đúng khoảng giữa pipeline return và pending save.

### G1-R03 — P2: metric catalog bỏ qua RBAC dependency của bảng/cột

**Vị trí:** [src/agents/analytics/intent.py:501](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:501); adapter bỏ dependency ở [intent.py:338](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:338).

Nhánh exact catalog ID và alias trả `_catalog_metric_ref` mà không kiểm required tables/columns theo `allowed_tables`/`denied_columns`. `CatalogMetricInfo`/adapter không giữ dependency này, dù semantic registry có chúng.

**Trigger đã tái hiện:** draft `net_revenue` cho tháng 01/2004 vẫn `resolved` với một trong hai chính sách:

~~~text
allowed_tables = {"customer"}
denied_columns = {"lineitem.l_discount"}
~~~

Biểu thức ad-hoc tương đương `SUM(lineitem.l_extendedprice * (1-lineitem.l_discount))` đều bị `unavailable` theo đúng chính sách.

**Tác động:** normalized scope được gắn kết quả hợp lệ theo quyền một cách không nhất quán giữa catalog metric và biểu thức tương đương. **Không khẳng định đây là bypass thực thi SQL** — final Control Pipeline vẫn có guard riêng. Finding nằm ở contract validate scope/RBAC của resolver G1.

**Hướng sửa tổng quát:** mang dependencies từ registry chung qua catalog adapter và dùng cùng kiểm quyền cho exact ID, alias/default và inherited metric. Không vá riêng `net_revenue` hoặc một cột PII.

### G1-R04 — P2: đổi metric để lại sample floor kế thừa không hợp lệ

**Vị trí:** [src/agents/analytics/intent.py:1751](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:1751).

Nhánh inherit sample floor copy thẳng giá trị cũ, không tái kiểm nó với tập metric đã được thay thế trong cùng lượt. Điều này khác cách xử lý sort đang tham chiếu metric bị bỏ.

**Chuỗi đã tái hiện bằng pure resolver:**

1. `order_count` + sample floor `order_count >= 20` → `resolved`.
2. Thay metric bằng `net_revenue`, giữ phần scope khác → vẫn `resolved`, sample floor cũ còn tồn tại dù metric `order_count` đã bị bỏ.
3. Reuse nguyên context vừa được resolver tạo → `clarification_required` / `inherited_scope_stale` / `Unknown schema column 'order_count'`.

**Tác động:** resolver phát hành một context mà chính nó từ chối ở lần reuse không thay đổi tiếp theo. Đây là lỗi pure scope contract G1; không yêu cầu tích hợp hỏi tiếp API G2 để tái hiện.

**Hướng sửa tổng quát:** sau merge/set/clear, validate mọi tham chiếu phụ thuộc metric trên scope cuối. Nếu target floor không còn hợp lệ thì yêu cầu làm rõ/clear tường minh hoặc giữ dependency theo contract đã định; không âm thầm copy hoặc tự bỏ ngưỡng người dùng.

### G1-R05 — P2: top-K giảm dần làm tròn Decimal trước khi xếp hạng

**Vị trí:** [evals/self_service_runner.py:1089](D:/Text2SQL-AI-Agent/evals/self_service_runner.py:1089).

Unary `-` trên Decimal áp dụng precision của decimal context (mặc định 28 chữ số). Vì vậy nhánh descending top-K có thể làm bằng nhau hai giá trị `DECIMAL(38,0)` khác nhau trước khi dùng khóa phụ.

**Trigger đã tái hiện bằng in-memory DuckDB SELECT:**

~~~text
k=1, amount=1234567890123456789012345678901233
k=2, amount=1234567890123456789012345678901234
rank_direction=desc, rank_limit=1, key_columns=["k"]

runner_top_key = 1
exact_top_key = 2
~~~

**Tác động:** golden top-K có thể chọn sai entity, làm một câu trả lời đúng bị chấm fail. Đây là lỗi trong nhánh rank-limit G1, trái với yêu cầu giữ thứ hạng từ giá trị chưa làm tròn.

**Hướng sửa tổng quát:** sort chính xác mà không dùng phép toán làm tròn ranking key (hoặc dùng thao tác Decimal không áp context); giữ đúng secondary-key policy. Test >28 chữ số, cả hai chiều và tie thật/không thật.

### G1-R06 — P2: đổi binding alias thường không bị phát hiện trong rescore provenance

**Vị trí:** [evals/self_service_runner.py:1039](D:/Text2SQL-AI-Agent/evals/self_service_runner.py:1039), fast accept ở [self_service_runner.py:3690](D:/Text2SQL-AI-Agent/evals/self_service_runner.py:3690).

`_oracle_execution_spec` chỉ đưa typed alias có unit/scale vào spec. String alias và alias không có override bị loại. Vì vậy removal/reassignment của alias cũ không làm spec hash thay đổi.

**Trigger đã tái hiện:**

~~~text
expected = {"a": 1, "b": 2}
actual   = {"x": 2, "y": 1}

old aliases: a -> x, b -> y  => fail
new aliases: a -> y, b -> x  => pass
_validate_rescore_oracles(...) => ("full_spec", [])
~~~

Đây là **chuyển binding có sẵn sang metric khác**, không phải bổ sung alias tương thích. SQL, oracle ID và hàng expected không thay đổi.

**Tác động:** một kết quả sai đổi thành PASS trong khi provenance khai báo full spec giống hệt và không ghi calibration change. Điều này làm yếu safeguard T0 về thay đổi cài đặt chấm điểm.

**Hướng sửa tổng quát:** fingerprint/validate toàn bộ alias→canonical-column binding. Có thể cho phép bổ sung alias không mơ hồ theo chính sách calibration, nhưng không coi removal/reassignment là full-spec không đổi; ghi rõ thay đổi được cho phép hoặc reject/recompute phù hợp.

### G1-R07 — P3: metric refs trong requirements chưa được chuẩn hóa/validate

**Vị trí:** [src/agents/analytics/intent.py:809](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:809).

`_build_requirements` copy `obj.metric_refs` nguyên trạng. Draft metric alias `revenue` được chuẩn hóa sang `net_revenue`, nhưng requirement vẫn tham chiếu `revenue`. Ref hoàn toàn không tồn tại cũng được chấp nhận.

~~~text
resolved metrics=["net_revenue"], requirement.metric_refs=["revenue"]
resolved metrics=["net_revenue"], requirement.metric_refs=["hallucinated_metric"]
~~~

**Tác động hiện tại:** contract requirement có dangling/unnormalized reference. Không suy diễn rằng verification G4 đã chạy sai; G4 chưa triển khai.

**Hướng sửa:** canonicalize/validate objective refs theo catalog và metric refs của scope, hoặc định nghĩa rõ cách biểu diễn mục tiêu nhắc metric chưa resolve. Bổ sung check alias hợp lệ, unknown ref và nhiều mục tiêu.

## 3. Kiểm tra fix cứng và khả năng tổng quát

### Kết quả rà fix cứng

**Không phát hiện nhánh fix cứng theo DEV ID/câu hỏi mẫu/supplier cụ thể/kỳ demo/expected answer trong production logic G1 đã đọc.** Rà cả source và các điểm quyết định thực tế, không chỉ search chuỗi.

- Registry chứa schema TPC-H, công thức metric, role ngày, JOIN và categorical values là metadata nghiệp vụ hợp lệ.
- Default “doanh thu/revenue → net_revenue” là quy tắc đã ghi trong plan; không coi đó là case-specific hack.
- `Supplier#000000001`/`Customer#000000001` trong DDL comment, giá trị categorical như `MACHINERY`, và ngày trong fixture/smoke là ví dụ/metadata; không thấy chúng điều khiển nhánh trả lời cho ca cụ thể.
- Không thấy `DEV-*`/`BAxx` dispatch trong runner/resolver để chọn đáp án.
- Các lỗi R01–R06 là lỗi invariant/coverage ở tổ hợp hợp lệ; không cần hardcode mới tái hiện được.

Kết luận này giới hạn ở source/diff và đường caller đã review, không phải chứng minh mọi hành vi tương lai hoặc mọi input đều đúng.

### Ma trận bổ sung ngoài ca demo

Agent chính chạy lại **79 kiểm tra pure resolver**, dùng kỳ Q2/2022 ngoài ví dụ benchmark:

| Nhóm | Số kiểm tra | Kết quả |
| --- | --- | --- |
| 10 metric theo thời gian × 6 dimension: supplier, ship_mode, customer_nation, supplier_region, part_brand, orders.o_orderstatus | 60 | Đúng status kỳ vọng |
| Inventory snapshot × supplier / supplier_nation / part_brand | 3 | Đúng status kỳ vọng |
| Filter `eq/neq/in/not_in/gt/gte/lt/lte` | 8 | Đúng status kỳ vọng |
| Bốn cách viết PII qualified/unqualified × Admin/Analyst | 8 | Đúng status kỳ vọng |

Tổng: `pure_resolver_checks=79, unexpected_results=[]`. Đây là kiểm tra resolver acceptance/RBAC status, **không** chứng minh SQL grain/JOIN/results đúng cho 79 trường hợp.

Các repro âm bổ sung đã chứng minh R01–R07; chúng chưa nằm trong suite ứng dụng và không được ghi thành “test suite PASS”. Cần Antigravity thêm regression tổng quát khi sửa.

## 4. Kiểm chứng chạy lại trong lượt review

| Kiểm chứng | Kết quả mới |
| --- | --- |
| `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group gate1` | **239 passed in 65.15s**; canary và checkout data/outputs unchanged |
| `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group api` | **121 passed in 54.73s**; app/checkpoints/pending/DuckDB/audit/trace verified; canary và data/outputs unchanged |
| `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group hitl` | **33 passed in 2.59s**; canary và data/outputs unchanged |
| `tests/evals/test_self_service_runner.py` qua pytest trong process/cwd/env/storage tạm, dotenv disabled, không cache | **70 passed in 2.06s** |
| `npm --prefix src/frontend run test -- components/workspace/views/ChartView.test.tsx` | **2 passed** |
| `.venv\Scripts\ruff.exe check .` | **All checks passed!** |
| `git diff --check` | **Exit 0**, chỉ có warning LF/CRLF |
| Pure resolver matrix | **79/79 status checks** như mục 3 |
| Repro đối kháng R01–R07 | Tái hiện đúng các lỗi mô tả; không sửa source/test |

Không cộng các suite thành số test duy nhất: các group có file/node trùng nhau.

## 5. Evidence Antigravity đã đối chiếu và phạm vi chưa chạy lại

- Provider smoke artifact có `provider=gemini`, `model=gemini-3.5-flash-lite`, `all_passed=true`, 4 cases. Hash artifact khớp report. Đây là evidence lịch sử, không phải provider call mới của lần review.
- Smoke script chủ yếu assert status/missing fields của bốn ví dụ; 4/4 không chứng minh extraction chuẩn cho mọi metric/scope hoặc mọi provider.
- Development preflight summary `20261205T073527Z-56c17a23` có integrity/cleanup/oracle passed, errors rỗng; hash khớp.
- Rescore manifest `rescore-20261205T073530Z-b3227e3f` có `raw_artifacts_modified=false`, ba source runs, cả ba mode `legacy_sql_schema_verified`; manifest/summary hash khớp.
- Không rerun live provider, preflight/rescore, đọc raw artifacts G0 hoặc chạy full eval group có holdout. Không chấm/tune live holdout.
- G2 live context/Preflight integration, budget G3, facts/completion G4 và projection/UI G5 nằm ngoài verdict G1 này.
- Không chứng minh isolation giao dịch xuyên turn hay mọi race giữa filesystem/source update và SQL dispatch. Finding R01/R02 là các đường cụ thể đã tái hiện, không phải khẳng định mọi race đã được rà hết.
- Các file code vẫn khớp 34 hash report sau kiểm chứng; không sửa code để làm xanh.

## 6. Đề nghị xử lý trong Antigravity

1. Sửa từng invariant R01–R06 bằng helper/đường chung phù hợp, không branch cho ca repro. R03 áp cho toàn catalog; R04 áp cho mọi dependency sau merge; R05 áp mọi precision/direction; R06 áp mọi alias binding.
2. Với mỗi lỗi, thêm regression có cả ca đúng và ca sai, nhiều giá trị/metric/source/version thay vì chỉ chép số ví dụ.
3. Xử lý R07 hoặc ghi rõ contract/defer có lý do; không dùng dữ liệu requirement chưa chuẩn hóa như ref đã được backend xác thực.
4. Rerun affected suites và các regression G0/G1 liên quan trong storage cô lập. Nếu code đổi, chụp fingerprint mới và review lại.
5. Cập nhật plan/report phản ánh findings còn mở. Không giữ “G1 signed off hoàn toàn” như một kết luận đã được lần review này xác nhận.

**Ghi chú vận hành:** lần chạy repro đầu có lỗi cleanup thư mục tạm do process đang đứng trong thư mục đó; đã chạy lại các repro với đổi cwd trước cleanup và kết quả sạch. Lệnh dọn ba thư mục tạm cũ sau đó bị policy chặn, không có lý do chi tiết; không thử né hoặc xóa lại bằng công cụ khác. Các thư mục đó ở %TEMP%, không nằm trong repo. Việc này không làm thay đổi kết quả repro hoặc mã nguồn.

