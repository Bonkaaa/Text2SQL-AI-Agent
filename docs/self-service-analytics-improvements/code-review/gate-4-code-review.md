# Gate 4 — Codex Code Review

> **Trạng thái mới nhất — follow-up review độc lập, ngày 10/12/2026: `APPROVE` remediation cuối trên candidate `b6e8c3f5...`.** Gate 4 wrapper: **57 passed**; full backend harness: **713 passed**. Xem [mục 19](#19-final-follow-up-review--unverifiable-headlines-and-completion-notices). Các mục trước là lịch sử candidate cũ; approval có phạm vi như ghi ở mục 19.

- **Ngày review:** 07/12/2026.
- **Verdict:** `CHANGES_REQUESTED` — **5 finding P1 (Important)** cần sửa trước khi nghiệm thu Gate 4.
- **Phạm vi:** review code hiện tại trong working tree, gồm thay đổi tracked và untracked; không chỉ review commit `HEAD`.
- **Base / HEAD:** `82573df39bda285f69027b8fe76e79da55f70290`. Working tree chứa thay đổi tích lũy G0–G4; phạm vi review lấy theo plan và manifest Gate 4.
- **Phương pháp:** dùng skill `requesting-code-review`, reviewer độc lập ở chế độ read-only, Graphify để truy vết, và các ca tái hiện deterministic để xác minh finding.
- **Tác động của lần review:** không sửa application code, test, index, branch hoặc dữ liệu ứng dụng. Tệp này chỉ ghi kết quả review để bàn giao sửa lỗi.

## 1. Tài liệu và giới hạn review

Nguồn yêu cầu:

- [Plan tổng](../../plans/self-service-analytics-generalization.md), đặc biệt §4.3, §4.4, G4 và §8.
- [Gate 4 implementation plan](../plan/gate-4-implementation-plan.md).
- [Gate 4 implementation report](../reports/gate-4-report.md).

Luồng được đối chiếu: `requirements → plan → SQL → verification → facts → completion → response`, bao gồm các caller DIRECT/MULTI_STEP, Supervisor, CLI và approval/resume. Các finding bên dưới đều đã có ca tái hiện; kết quả test có sẵn và verdict APPROVE cũ trong report không được dùng thay cho bằng chứng hành vi.

Điểm đã làm tốt: dữ liệu số có hợp đồng typing; legacy float không được tự nâng thành số exact; có kiểm tra completed attempt và SQL hash; findings có cấu trúc; wrapper regression cô lập storage và kiểm canary.

Ngoài phạm vi lần review này: UI/SavedAnalysis/export thuộc G5, nghiệm thu holdout thuộc G6 và chấm chất lượng narrative trên các lượt live mới. Không gọi live LLM hoặc khởi chạy frontend. Các reproduction dùng môi trường tạm, artifact/budget trong bộ nhớ và truy vấn `SELECT` trên DuckDB `:memory:`.

## 2. Findings cần sửa

### G4-R01 — [P1] Không phát hiện contradiction bị coi là đã chứng minh SQL đúng

**Vị trí:** [verification.py:1343](../../../src/agents/analytics/verification.py#L1343). Các nhánh liên quan: kiểm công thức quanh dòng 842–847, khoảng ngày 1057–1080 và scope filter 1097–1127.

`verify_sql_pre_execution` cấp `proven_match` hoặc `equivalent_match` cho SQL không nằm trong một số nhóm complex và không trúng heuristic phát hiện lỗi. Những heuristic này chưa chứng minh biểu thức metric hoặc predicate thực sự áp dụng trong đúng SQL scope.

**Cách tái hiện:** resolve context `net_revenue`, kỳ `[1995-01-01, 1995-02-01)`. Dùng fixture SELECT-only sau làm prefix cho từng truy vấn:

```sql
WITH lineitem(l_orderkey, l_extendedprice, l_discount) AS (
  VALUES
    (1, 100.00::DECIMAL(12,2), 0.10::DECIMAL(4,2)),
    (2, 200.00::DECIMAL(12,2), 0.10::DECIMAL(4,2))
), orders(o_orderkey, o_orderdate) AS (
  VALUES
    (1, DATE '1995-01-15'),
    (2, DATE '1995-02-15')
)
```

Trường hợp A bỏ toàn bộ điều kiện ngày:

```sql
SELECT SUM(l_extendedprice * (1-l_discount)) AS net_revenue
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey;
```

Trường hợp B dùng công thức chiết khấu thay cho doanh thu thuần, nhưng vẫn đủ tên cột:

```sql
SELECT SUM(l_extendedprice * l_discount) AS net_revenue
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
WHERE o.o_orderdate >= DATE '1995-01-01'
  AND o.o_orderdate < DATE '1995-02-01';
```

**Kết quả đã quan sát:** doanh thu đúng tháng 1 là `90`. A trả `270`, B trả `10`; cả hai được tiền kiểm chấp nhận với positive proof, hậu kiểm tạo fact `verified`, completion trả `COMPLETED / answer`, không có finding. Ca kiểm tra có matching completed budget attempt và `require_attempt_lineage=True`; đây không phải lỗi do thiếu metadata lineage trong fixture.

Reviewer cũng xác nhận biến thể scope bắt buộc BUILDING nhưng SQL dùng `correct_period AND (c_mktsegment='BUILDING' OR TRUE)` vẫn qua kiểm tra hiện diện cột/literal.

**Hướng sửa:** chỉ cấp positive proof sau khi chứng minh projected metric expression và date/filter predicates có hiệu lực trong đúng scope. Với mâu thuẫn đã chứng minh, trả feedback để sửa SQL; với phần chưa chứng minh, giữ `unverifiable`, không tự reject mọi SQL ngoài mẫu.

**Kiểm tra lại:** thêm regression cho thiếu kỳ, công thức sai nhưng đủ tên cột, filter bị vô hiệu bởi OR/TRUE; giữ các ca CASE/FILTER/CTE/alias tương đương hợp lệ.

### G4-R02 — [P1] Hậu kiểm bỏ mất verdict `unverifiable` của tiền kiểm

**Vị trí:** [verification.py:1909](../../../src/agents/analytics/verification.py#L1909); nhánh chỉ lưu pre-result bị reject ở dòng 1793–1795.

Hậu kiểm chỉ dùng `pre_res.is_accepted`; `pre_res.proof_level` không tham gia cấp verdict cho fact. `base_verdict` hiện dựa vào legacy typing và nguồn định nghĩa metric trong catalog. Vì vậy SQL được phép chạy nhưng chưa chứng minh được lại thành bằng chứng đã xác minh.

**Cách tái hiện:** dùng context tháng 1 và prefix fixture của G4-R01:

```sql
SELECT SUM(l_extendedprice * (1-l_discount)) OVER () AS net_revenue
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
WHERE o.o_orderdate >= DATE '1995-01-01'
  AND o.o_orderdate < DATE '1995-02-01';
```

**Kết quả đã quan sát:** tiền kiểm trả `is_accepted=True`, `proof_level='unverifiable'`. Với kết quả typed `90.0000`, completed attempt và lineage hợp lệ, hậu kiểm vẫn tạo fact `verified`; completion trả `COMPLETED / answer`.

Đây là lỗi riêng với G4-R01: ngay cả khi tiền kiểm đã chọn đúng trạng thái thận trọng, hậu kiểm vẫn nâng trạng thái sai. Giá trị có kiểu và execution lineage hợp lệ chứng minh nguồn thực thi, chưa chứng minh ngữ nghĩa truy vấn.

**Hướng sửa:** truyền proof level từ tiền kiểm tới verdict của fact, các phép derive và requirement completion. Chỉ nâng trạng thái khi có bằng chứng kiểm chứng bổ sung đủ mạnh.

**Kiểm tra lại:** SQL window/QUALIFY/UNION được chấp nhận ở mức `unverifiable` phải giữ mức đó sau post-verification và completion nếu chưa có proof mới. Không hard-block chỉ vì có construct phức tạp.

### G4-R03 — [P1] Additive partition proof cho phép cộng trùng detail và subtotal

**Vị trí:** [verification.py:1505](../../../src/agents/analytics/verification.py#L1505). Nhánh breakdown cộng các dòng quanh dòng 2440–2482.

`_check_rollup_sql_conditions` kiểm `group.expressions` và một số điều kiện loại trừ, nhưng chưa chứng minh các nhóm không chồng lắp. Với grouping thông thường kết hợp ROLLUP, kết quả gồm cả detail và subtotal vẫn được coi là partition đủ điều kiện derive tổng.

**Cách tái hiện:** context so sánh Q2/1995 với Q1/1995 theo `customer_segment`; fixture có các dòng:

| Segment | Kỳ | Doanh thu thuần |
| --- | --- | ---: |
| AUTOMOBILE | Q1 | 40 |
| AUTOMOBILE | Q2 | 100 |
| BUILDING | Q1 | 60 |
| BUILDING | Q2 | 100 |

Từ truy vấn CASE-based hợp lệ tính `q1_net_revenue`, `q2_net_revenue`, dùng:

```sql
GROUP BY c.c_mktsegment, ROLLUP(o.o_orderkey)
```

Cần giữ group thông thường cùng ROLLUP như trên; chỉ dùng `GROUP BY ROLLUP(...)` có thể đi vào nhánh `not_grouped` và không tái hiện lỗi này.

**Kết quả đã quan sát từ SELECT thực trên DuckDB trong bộ nhớ:** trả 6 dòng gồm detail và subtotal, tổng đúng `Q1=100`, `Q2=200` bị derive thành `Q1=200`, `Q2=400`. Verifier đặt `can_derive_total=True`, `totals_reconciled=True`, `contributions_reconciled=True`, tạo các fact tổng sai với verdict `verified`, và trả `COMPLETED / answer` không finding.

**Hướng sửa:** chưa cấp additive rollup proof khi có grouping sets chồng lắp hoặc identity nhóm trùng. Cần chứng minh partition rời nhau, đủ coverage và đúng grain trước khi cộng; nếu thiếu proof thì lấy aggregate bổ sung trong budget hoặc giữ partial/unverifiable.

**Kiểm tra lại:** mixed GROUP BY + ROLLUP, CUBE/GROUPING SETS, duplicate group identities; đồng thời giữ plain GROUP BY hợp lệ và nhóm NULL hợp lệ. Không loại nhóm NULL chỉ để né subtotal.

### G4-R04 — [P1] Completion dùng một fact để thỏa nhiều metric khác nhau

**Vị trí:** [verification.py:3412](../../../src/agents/analytics/verification.py#L3412).

Nhánh `metric_value`/`metric` lấy mọi verified fact, chỉ loại một vài measure, mà không đối chiếu `req_obj.metric_refs`. Vì vậy requirement thiếu số liệu vẫn được đánh dấu đã hoàn thành.

**Cách tái hiện:** resolve context hợp lệ có hai metric `net_revenue` và `total_tax`, kèm hai `ObjectiveDraft(kind='metric_value')`:

```text
req_1.metric_refs = ['net_revenue']
req_2.metric_refs = ['total_tax']
```

Cho post-verification một typed SUCCESS artifact từ SQL đúng kỳ/công thức, nhưng chỉ SELECT `net_revenue=100.0000`, không SELECT tổng thuế.

**Kết quả đã quan sát:** chỉ có `fact_1` với `metric_or_measure='net_revenue'`; không finding. Completion trả:

```text
req_1: satisfied, fact_refs=['fact_1']
req_2: satisfied, fact_refs=['fact_1']
status: COMPLETED
response_type: answer
```

**Hướng sửa:** gắn từng requirement với đúng metric, scope và bằng chứng của nó; yêu cầu nhiều metric phải kiểm đủ các metric. Thiếu `total_tax` phải giữ requirement tương ứng missing/unverifiable và trả partial hoặc replan trong budget.

**Kiểm tra lại:** nhiều metric cùng một SQL, nhiều SQL chỉ đáp ứng một phần, đổi thứ tự objective, và requirement có nhiều `metric_refs`. Không dùng sự tồn tại của một verified fact làm điều kiện hoàn thành mọi metric.

### G4-R05 — [P1] Narrative sai số vẫn được trả với nhãn `verified`

**Vị trí:** [verification.py:4098](../../../src/agents/analytics/verification.py#L4098); điều kiện bỏ qua số nhỏ hơn một triệu ở dòng 4107.

Numeric narrative check chỉ chạy khi có đủ baseline/focal/delta và package đang COMPLETED. Trong nhánh đó, nó còn chỉ kiểm một số token lớn trong `direct_answer`. Scalar answer và các số trong `detailed_insight` không được bao phủ đầy đủ.

**Cách tái hiện đã chạy qua `presentation_node`:** tạo artifact đúng kỳ/công thức và typed fact `net_revenue=100.0000`. Mock kết quả synthesizer thành:

```text
direct_answer: Doanh thu thuần tháng 1/1995 đạt 999.00.
detailed_insight: ['Doanh thu thuần đạt 888.00.']
```

**Kết quả đã quan sát:** cả hai câu sai giữ nguyên; `narrative_checked=True`, `findings=[]`, `narrative_repairs=[]`; kết quả cuối là `COMPLETED / answer`, `overall_verdict='verified'`.

Ca này kiểm đường presentation thực, chỉ mock output từ synthesizer; không phải chỉ gọi riêng hàm kiểm narrative.

**Hướng sửa:** render hoặc đối soát mọi mệnh đề định lượng được trình bày dựa trên fact đã gắn đúng metric/entity/scope/unit. Phần không có bằng chứng phải bị loại hoặc công khai chưa kiểm chứng. Không dùng ngưỡng một triệu hay sự tồn tại của comparison làm điều kiện duy nhất. Kiểm cả answer, insight và thứ hạng; citation/fact_refs đơn thuần chưa chứng minh câu văn đúng.

**Kiểm tra lại:** scalar/count/rate, số nhỏ và lớn, tiền có precision khác nhau, sai số trong insight dù headline đúng, sai entity/rank, và narrative ở trạng thái partial. Giữ precision theo G1, không dùng tolerance phần trăm chung để che sai tiền.

## 3. Kết quả verification của lần review

Lệnh backend:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 8 passed |
| **Tổng** | **664 passed, 0 failed** |

Wrapper xác nhận inherited storage canaries và checkout `data/`, `outputs/` không thay đổi.

Các kiểm tra khác:

```powershell
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
& 'src\frontend\node_modules\.bin\tsc.cmd' -p src/frontend/tsconfig.json --noEmit --incremental false
```

Cả ba pass. `git diff --check` có cảnh báo chuẩn hóa LF/CRLF, không báo whitespace error.

Các reproduction bổ sung cho G4-R01–G4-R03 dùng SELECT thực trên DuckDB `:memory:`, typed artifact, completed budget attempt và `require_attempt_lineage=True`. G4-R04 dùng context được resolver tạo từ hai metric/objective hợp lệ. G4-R05 kiểm cả validator và `presentation_node`.

**Ý nghĩa:** regression hiện tại pass, nhưng chưa bao phủ các trường hợp đã tái hiện ở trên. Không thể dùng kết quả 664 tests để bác bỏ các finding này hoặc tự kết luận Gate 4 đạt nghiệm thu.

## 4. Ghi chú manifest/report

Đối chiếu SHA-256 của 29 file trong Gate 4 report: **28 khớp, 1 không khớp**.

| File | SHA-256 trong report | SHA-256 file tại lúc review |
| --- | --- | --- |
| `src/agents/analytics/nodes.py` | `7f7a740c0f52337d1dbe0b155e1aca2fed5106685ed6de31d14538f7ed50da7c` | `7f678a68adf5d6099948e85b30e5d45b930c6eea86f80e8aa4b3fed614b3745d` |

Hash được ghi cho `nodes.py` trong report trùng hash của `response_assembler.py` trong cùng manifest; có thể là lỗi sao chép. Sự lệch này tự nó không chứng minh code đã thay đổi sau audit. Cần tạo lại manifest từ file thực khi chốt bản sửa, thay vì suy luận fingerprint từ bảng hiện tại.

## 5. Bàn giao sửa lỗi và review lại

1. Sửa G4-R01–G4-R05 tại các lớp dùng chung; tránh thêm ngoại lệ theo DEV ID, câu demo hoặc SQL template cố định.
2. Thêm regression từ các trigger nêu trên, gồm integration với post-verification/completion/presentation khi cần; không chỉ assert helper trả đúng bool.
3. Giữ SELECT-only, deterministic AST/RBAC/cost/audit, ownership/source isolation và trần G3: 3 task / 5 SQL dispatch / 120 giây active / tối đa 3 retry mỗi task. Query kiểm chứng bổ sung phải đi cùng budget.
4. Chạy targeted tests, wrapper regression và các check liên quan; cập nhật Graphify sau khi sửa code theo AGENTS.md.
5. Cập nhật implementation report, manifest, kết quả test và các giới hạn còn lại đúng candidate mới. Không tự đổi verdict của lần review này thành APPROVE; ghi phần remediation riêng và đưa bản sửa quay lại review.

**Điều kiện đóng lần review tiếp theo:** các reproduction trên không còn tạo false verified/false completed; SQL tương đương hợp lệ vẫn hoạt động; các đường DIRECT/MULTI_STEP/CLI/approval resume vẫn dùng chung verification và completion. Verdict sau sửa phải dựa trên code và bằng chứng mới.


## 6. Review vòng 2 — Sau remediation 5 P1

**Ngày:** 07/12/2026. **Verdict:** `CHANGES_REQUESTED` — **5 finding P1** còn chặn approval.

Candidate vẫn là working tree chưa commit trên `82573df39bda285f69027b8fe76e79da55f70290`. Implementation report khai báo Python fingerprint `3c8296fd71290e5e735ec4b39a09fe21e895bc91c27a891f93f19d44c0628055`. Review đối chiếu trực tiếp **29/29 SHA-256 trong manifest đều khớp file**, cả trước và sau các lượt kiểm chứng. Hash riêng của `src/agents/analytics/verification.py` là `3ec248790904a86068f0257a56b638071468fed6f4d72fd6746e133f112163fa`.

Review sử dụng một reviewer độc lập không có lịch sử phiên làm việc của coordinator, sau đó coordinator tái hiện các finding chính. Không sửa application code hoặc test. Chỉ bổ sung kết quả vào tệp review này.

### 6.1. Trạng thái 5 finding vòng 1

| Finding cũ | Kết quả vòng 2 | Bằng chứng / giới hạn |
| --- | --- | --- |
| G4-R01 — positive proof cho SQL sai | **Chưa đóng** | Các trigger cũ đã có regression; phép trừ aggregate, CASE subset và ngày nằm trong cột phụ vẫn tạo false verified. Xem R2-01/R2-02. |
| G4-R02 — nâng unverifiable thành verified | **Đóng trong phạm vi review** | Proof level hiện được truyền tới fact, no-data, rollup và completion; regression Window/QUALIFY/empty result pass. |
| G4-R03 — partition chồng lắp | **Chưa đóng** | Outer ROLLUP bị chặn; chuyển ROLLUP vào reachable CTE rồi SUM lại vẫn nhân đôi tổng. Xem R2-03. |
| G4-R04 — dùng fact của metric khác để hoàn thành requirement | **Đóng trong phạm vi review** | AST bindings và completion kiểm đủ từng metric; ca thiếu metric và đảo thứ tự alias pass. |
| G4-R05 — narrative sai được gắn verified | **Chưa đóng** | Số hoàn toàn bịa như 999/888 ở vị trí cũ đã bị sửa; đổi chỗ các số có thật giữa metric vẫn qua, next_checks được thêm sau kiểm tra cuối. Xem R2-04/R2-05. |

Các sửa đổi đã cải thiện việc truyền `unverifiable`, metric bindings và các ca grouping NULL hợp lệ. Việc các trigger cũ pass chưa đủ đóng nguyên nhân gốc của R01/R03/R05.

### 6.2. G4-R2-01 — [P1] Proof bỏ qua phép toán và điều kiện làm thay đổi metric

**Vị trí chính:** [verification.py:675](../../../src/agents/analytics/verification.py#L675), `_matches_sum_target`; liên quan `_extract_conditional_branches` quanh dòng 610–630.

Helper chấp nhận `SUM(valid_metric) - SUM(valid_metric)` như chính metric đó. Nó cũng bỏ điều kiện CASE/FILTER khi kiểm payload, nên một subset có thể được chứng nhận là toàn bộ metric trong kỳ.

**Fixture tái hiện:** các dòng lineitem có `(orderkey, price, discount)` là `(1,100,0.10)`, `(2,200,0.10)`, `(3,300,0.10)`; orders tương ứng ở `1995-01-10`, `1995-01-11`, `1995-02-10`. Context yêu cầu net revenue tháng 1/1995, đúng là `270`.

```sql
SELECT
  SUM(l.l_extendedprice*(1-l.l_discount))
    - SUM(l.l_extendedprice*(1-l.l_discount)) AS net_revenue
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
WHERE o.o_orderdate >= DATE '1995-01-01'
  AND o.o_orderdate < DATE '1995-02-01';
```

**Quan sát:** kết quả `0.0000`, tiền kiểm `proven_match`, fact `verified`, completion `COMPLETED / answer / verified`, `findings=[]`.

Biến thể cũng đã chạy:

```sql
SUM(CASE WHEN l.l_orderkey=1
         THEN l.l_extendedprice*(1-l.l_discount) ELSE 0 END) AS net_revenue
```

Giữ nguyên JOIN/WHERE tháng 1: trả `90` thay vì `270`, nhưng vẫn `equivalent_match` và verified completion.

Reviewer còn xác nhận `COUNT(CASE WHEN receipt>commit THEN 1 ELSE 0 END)` đếm cả dòng đúng hạn: một dòng trễ/một đúng hạn trở thành verified `100%` thay vì `50%`. Kiểm predicate đúng mà bỏ null/count semantics là chưa đủ.

**Hướng sửa:** chứng minh toàn biểu thức projection và ngữ nghĩa aggregate, giữ cả điều kiện chọn dòng; delta là measure riêng, không tự đồng nhất với metric gốc. Trường hợp chưa chứng minh được giữ `unverifiable`. Regression cần kiểm cả count ELSE NULL/ELSE 0 và subset CASE/FILTER, đồng thời giữ CASE phân kỳ hợp lệ.

### 6.3. G4-R2-02 — [P1] Điều kiện ngày của cột phụ được dùng để chứng minh scope của metric

**Vị trí chính:** [verification.py:1442](../../../src/agents/analytics/verification.py#L1442), `_collect_effective_date_coverage`, đặc biệt vòng thu thập `If`/`Filter` từ mọi projection ở dòng 1449–1454.

Dùng fixture/context tháng 1 của R2-01:

```sql
SELECT SUM(l.l_extendedprice*(1-l.l_discount)) AS net_revenue,
       COUNT(CASE WHEN o.o_orderdate >= DATE '1995-01-01'
                       AND o.o_orderdate < DATE '1995-02-01'
                  THEN 1 END) AS cnt
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey;
```

**Quan sát:** không có WHERE áp dụng cho SUM; SUM thực tế lấy cả tháng 2 và trả `540`, trong khi yêu cầu tháng 1 là `270`. Tiền kiểm vẫn `equivalent_match`, fact doanh thu `540` là `verified`, completion `COMPLETED / answer / verified`, không finding. Cột phụ `cnt=2` đã cung cấp date bounds cho proof của một measure khác.

Reviewer cũng xác nhận filter `NOT(c_mktsegment='BUILDING')` có thể được coi như filter BUILDING vì tìm EQ bên trong NOT; JOIN có ON nhưng sai điều kiện khóa cũng chưa được chứng minh cardinality.

**Hướng sửa:** date/filter proof phải theo lineage của đúng measure, hoặc predicate chung thực sự hạn chế toàn bộ input của measure đó. Giữ cấu trúc Boolean, không chuyển sự xuất hiện của một date/filter ở projection khác thành proof. Regression gồm ngày ở auxiliary COUNT, predicate NOT và các nhánh CASE có cohort khác nhau.

### 6.4. G4-R2-03 — [P1] ROLLUP trong CTE vẫn làm tổng sai được xác minh

**Vị trí chính:** [verification.py:2551](../../../src/agents/analytics/verification.py#L2551); liên quan việc collapse `SUM(SUM(...))` ở dòng 658–660.

Kiểm grouping sets chỉ xét outer GROUP BY. Khi CTE chứa detail và subtotal, outer SUM có thể làm khóa nhóm trở lại duy nhất; kiểm duplicate output không phát hiện được phần đã cộng trùng bên trong.

Dùng fixture R2-01 và thêm customer: order 1 thuộc BUILDING, orders 2/3 thuộc AUTOMOBILE. Context focal tháng 2/1995, baseline tháng 1/1995, dimension `customer_segment`; tổng đúng hai kỳ đều `270`.

```sql
WITH r AS (
  SELECT c.c_mktsegment AS segment, o.o_orderkey,
         SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01'
                       AND o.o_orderdate < DATE '1995-02-01'
                  THEN l.l_extendedprice*(1-l.l_discount)
                  ELSE 0 END) AS january_net_revenue,
         SUM(CASE WHEN o.o_orderdate >= DATE '1995-02-01'
                       AND o.o_orderdate < DATE '1995-03-01'
                  THEN l.l_extendedprice*(1-l.l_discount)
                  ELSE 0 END) AS february_net_revenue
  FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
  JOIN customer c ON o.o_custkey=c.c_custkey
  WHERE o.o_orderdate >= DATE '1995-01-01'
    AND o.o_orderdate < DATE '1995-03-01'
  GROUP BY c.c_mktsegment, ROLLUP(o.o_orderkey)
)
SELECT segment,
       SUM(january_net_revenue) AS january_net_revenue,
       SUM(february_net_revenue) AS february_net_revenue
FROM r GROUP BY segment;
```

**Quan sát:** output BUILDING `180/0`, AUTOMOBILE `360/540`; derive tổng `540/540` thay vì `270/270`. Tiền kiểm `equivalent_match`, `can_derive_total=True`, `totals_reconciled=True`, `contributions_reconciled=True`; các fact tổng sai là `verified`, completion `COMPLETED / answer / verified`, không finding.

**Hướng sửa:** proof grain/partition phải bao phủ các CTE/subquery thực sự đóng góp vào measure. Không collapse hai tầng SUM nếu chưa chứng minh inner grouping là partition rời nhau và không chứa subtotal chồng lắp. Giữ CTE tổng hợp hai tầng hợp lệ và nhóm NULL hợp lệ.

### 6.5. G4-R2-04 — [P1] Narrative chỉ kiểm con số có tồn tại, chưa gắn đúng metric/scope/unit

**Vị trí chính:** [verification.py:5469](../../../src/agents/analytics/verification.py#L5469); liên quan `_fact_accepts_number` từ dòng 5359.

Validator cho mỗi numeric token khớp bất kỳ fact trong pool, không gắn token với metric/period/unit đang được phát biểu. Dùng `abs` còn bỏ mất dấu của số.

**Tái hiện qua `presentation_node`:** context tháng 1/1995 yêu cầu net revenue và total tax. Artifact đúng công thức/kỳ cung cấp hai typed verified facts:

```text
net_revenue = 100.0000
total_tax   = 20.0000
```

Mock output synthesizer:

```text
Doanh thu thuần đạt 20.00 USD; tổng thuế là 100.00 USD.
```

**Quan sát:** câu sai giữ nguyên; `findings=[]`, `narrative_checked=True`, kết quả cuối `COMPLETED / answer / verified`.

Các biến thể kiểm trực tiếp validator và completion cũng vẫn pass:

- Doanh thu `-100.00` thay vì `100.00`.
- Doanh thu `100.00%` thay vì số tiền `100.00`.
- Gán kết quả tháng 1 cho câu văn tháng 2/1995.

**Hướng sửa:** bind hoặc render từng mệnh đề định lượng từ đúng fact có metric, entity, scope, unit và dấu. Việc mọi token đều xuất hiện đâu đó trong catalog facts không chứng minh câu văn đúng. Regression gồm metric swap, kỳ swap, dấu và unit mismatch, kể cả khi mọi con số đều có thật trong artifact.

### 6.6. G4-R2-05 — [P1] Next checks được thêm sau bước kiểm tra cuối

**Vị trí chính:** [verification.py:5696](../../../src/agents/analytics/verification.py#L5696); bước post-repair check chạy trước đó ở dòng 5660–5675.

Validator hoàn tất numeric/rank check rồi mới nhận `llm_next_checks`, gắn vào `ver.next_checks` và thêm vào `detailed_insight`. Vì vậy phần nội dung cuối cùng không phải toàn bộ nội dung đã được kiểm.

**Tái hiện qua `presentation_node`:** context yêu cầu net revenue, total tax và next checks; facts như R2-04; direct answer đúng `100/20`. Mock synthesizer giữ answer đúng và đặt `_last_next_checks` thành:

```text
Phân bổ thêm 999.00 USD sẽ giúp tăng doanh thu 25%.
ROI dự kiến là 50%.
```

**Quan sát:** cả hai câu được trả nguyên vẹn trong block `Hướng kiểm tra tiếp theo`; `findings=[]`, status `COMPLETED`, response_type `answer`, overall_verdict `verified`. Requirement `next_checks` được đánh dấu `satisfied` mặc dù không có dữ liệu ngân sách/ROI/tác động doanh thu.

Đây là lỗi thứ tự validation riêng với R2-04: các số `999`, `25`, `50` thậm chí không nằm trong facts, nhưng được thêm sau khi bộ kiểm số đã chạy.

**Hướng sửa:** lắp ráp xong mọi thành phần có nguồn từ model trước khi kiểm lần cuối; kiểm cả `next_checks` được persist và prose sau append. Không cho completion công nhận khuyến nghị định lượng thiếu bằng chứng. Giữ các đề xuất kiểm tra định tính có căn cứ và giới hạn hợp lệ.

### 6.7. Verification của vòng 2

Chạy lại độc lập:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
& 'src\frontend\node_modules\.bin\tsc.cmd' -p src/frontend/tsconfig.json --noEmit --incremental false
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 13 passed |
| **Tổng** | **669 passed, 0 failed** |

Ruff, TypeScript và diff check đều pass. Wrapper xác nhận storage canaries, checkout `data/` và `outputs/` không thay đổi. Manifest đã sửa đúng và khớp 29/29 file; ghi chú mismatch ở mục 4 chỉ còn là lịch sử vòng 1.

Coordinator đã chạy lại R2-01/R2-02/R2-03 bằng SELECT thực trên views tạo từ SELECT VALUES trong DuckDB `:memory:`, payload typed-v1, matching completed budget attempt và `require_attempt_lineage=True`. R2-04/R2-05 được kiểm qua `presentation_node` với chỉ output synthesizer được mock; không gọi live LLM.

**Ngoài phạm vi verdict code này:** G5 UI/SavedAnalysis/export, live-provider quality mới và G6 holdout. Các run live trong report thuộc fingerprint trước remediation; không dùng chúng để chứng nhận chất lượng candidate mới.

### 6.8. Điều kiện quay lại review

- Sửa R2-01–R2-05 ở các helper và luồng dùng chung; thêm regression từ SQL/narrative nêu trên.
- Giữ tương đương CASE/FILTER/CTE hợp lệ, canonical precision và budget G3; không sửa riêng theo demo/DEV ID.
- Chạy lại test/check cần thiết, cập nhật graph và manifest/report cho candidate đã sửa.
- Đưa code mới quay lại review. **Chưa cấp APPROVE cho candidate `3c8296fd...` trong lần review này.**


## 7. Review vòng 3 — Sau remediation vòng 2

**Ngày:** 07/12/2026. **Verdict:** `CHANGES_REQUESTED` — còn **5 finding P1 và 1 finding P2**, chưa đủ điều kiện `APPROVE`.

### 7.1. Candidate và phương pháp

- Base/HEAD vẫn là `82573df39bda285f69027b8fe76e79da55f70290`; review candidate trong working tree, gồm tracked và untracked files.
- Fingerprint được implementation report khai báo: `77a34b5c4e3101d1c7af5037a459a6532e675893fb816f3367a852365da47ec0`.
- SHA-256 thực của `src/agents/analytics/verification.py`: `65c366c4659081c94feb0ee5946886e2fc02e1ab6009748ec318c1395b1652b4`.
- Đối chiếu manifest trước và sau verification: **29/29 file khớp**, không có mismatch.
- Dùng `requesting-code-review`, reviewer SQL độc lập không có lịch sử phiên của coordinator, Graphify và reproduction deterministic. Coordinator chạy lại ba finding SQL chính, kiểm đường `presentation_node` cho narrative và chạy full isolated regression.
- Không sửa application code/test, index, HEAD hoặc warehouse. Chỉ cập nhật tệp review này.

### 7.2. Trạng thái remediation vòng 2

| Finding vòng 2 | Trạng thái vòng 3 |
| --- | --- |
| R2-01 — metric operations/subset | Trigger SUM tự triệt tiêu, equality CASE subset và COUNT ELSE 0 đã được xử lý; **chưa đóng nguyên nhân**, null predicate subset vẫn nhận proof. Xem R3-01. |
| R2-02 — scope không gắn với measure | Auxiliary COUNT và các trigger NOT/JOIN cũ đã có regression; **chưa đóng nguyên nhân**, predicate của phía optional LEFT JOIN vẫn cấp date proof cho measure không bị lọc. Xem R3-02. |
| R2-03 — CTE ROLLUP | Direct one-hop comparison repro đã bị chặn; **chưa đóng nguyên nhân**, hai tầng CTE và scalar completion còn bypass. Xem R3-03. |
| R2-04 — narrative binding | Metric swap khi có đủ hai facts, kỳ sai, dấu âm trên KPI dương và percent trên tiền ở ca cũ đã có regression; **chưa đóng nguyên nhân**, thiếu fact đúng metric vẫn fallback và hướng biến động chưa được chứng minh. Xem R3-04/R3-05. |
| R2-05 — next_checks sau validation | **Đóng lỗi thứ tự validation trong phạm vi review:** next_checks và missing-source disclosure được lắp trước final check; persisted next_checks được kiểm tại completion. |

Các fix có tác dụng với trigger cũ. Reviewer còn kiểm valid distributive SUM, CASE/FILTER, grouped CTE, hai tầng plain CTE và filtered INNER JOIN: các dạng tương đương hợp lệ này vẫn được chấp nhận. Các kết luận đã đóng ở R02/R04 vòng 1 không bị mở lại bởi lần review này.

### 7.3. G4-R3-01 — [P1] Null predicate tùy ý vẫn được coi là metric tương đương

**Vị trí:** [verification.py:827](../../../src/agents/analytics/verification.py#L827), nhánh `NOT(IS)` và `IS` tới dòng 838 trong `_validate_conditional_predicate_in_agg`.

Helper trả `ok` cho mọi `IS` / `IS NOT` mà chưa chứng minh predicate bảo toàn tập nền của metric. Việc một CASE dùng null guard không có nghĩa điều kiện đó trung tính.

Fixture SELECT VALUES dùng cho R3-01–R3-03:

| orderkey | orderdate | extendedprice | discount |
| --- | --- | ---: | ---: |
| 1 | 1995-01-10 | 100.00 | 0.10 |
| 2 | 1995-01-11 | 200.00 | 0.10 |
| 3 | 1995-02-10 | 300.00 | 0.10 |

Context yêu cầu `net_revenue` tháng 1/1995: đáp án đúng **270.0000**.

```sql
SELECT SUM(CASE WHEN l.l_orderkey IS NULL
                THEN l.l_extendedprice*(1-l.l_discount)
                ELSE 0 END) AS net_revenue
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
WHERE o.o_orderdate >= DATE '1995-01-01'
  AND o.o_orderdate < DATE '1995-02-01';
```

**Thực tế:** trả `0.0000`, pre `equivalent_match`, fact `verified`, status `COMPLETED / answer / verified`, `findings=[]`. Control bỏ CASE trả đúng `270.0000` và verified bình thường.

Reviewer cũng xác nhận guard `c_mktsegment IS NOT NULL` loại nhóm NULL hợp lệ mà vẫn được chứng nhận: `90` thay vì `270` trong fixture có nhóm NULL.

**Hướng sửa / regression:** chỉ bỏ qua null guard khi chứng minh được guard không đổi population và payload của metric; nếu chưa chứng minh thì giữ `unverifiable`. Kiểm `IS NULL` trên khóa bắt buộc, `IS NOT NULL` loại dimension NULL, và guard hợp lệ quanh chính nullable payload. Không xóa hỗ trợ nhóm NULL hợp lệ.

### 7.4. G4-R3-02 — [P1] Filter phía phải LEFT JOIN cấp proof sai cho measure phía được giữ lại

**Vị trí:** [verification.py:1892](../../../src/agents/analytics/verification.py#L1892)–1897, `_collect_active_where_nodes`.

Predicate từ mọi reachable CTE được gom chung, nhưng chưa xét filter đó có hạn chế các dòng thực sự đóng góp vào measure hay không. LEFT JOIN vẫn giữ các lineitems không khớp bảng orders đã lọc.

```sql
WITH january_orders AS (
  SELECT * FROM orders
  WHERE o_orderdate >= DATE '1995-01-01'
    AND o_orderdate < DATE '1995-02-01'
)
SELECT SUM(l.l_extendedprice*(1-l.l_discount)) AS net_revenue
FROM lineitem l
LEFT JOIN january_orders o ON l.l_orderkey=o.o_orderkey;
```

**Thực tế với fixture/context R3-01:** SUM lấy cả tháng 2, trả `540.0000` thay vì `270.0000`; pre `equivalent_match`, fact `verified`, completion `COMPLETED / answer / verified`, không finding.

**Hướng sửa / regression:** truyền restrictions theo lineage của measure và tính preserved/null-supplying side của outer join. Filter trong một quan hệ optional không tự chứng minh scope cho input được bảo toàn. Giữ filtered INNER JOIN hợp lệ; kiểm LEFT/RIGHT/FULL JOIN và predicate ở WHERE/ON/CTE theo tác động thực.

### 7.5. G4-R3-03 — [P1] Thêm một tầng CTE có thể bỏ qua ROLLUP guard ở scalar path

**Vị trí:** [verification.py:1273](../../../src/agents/analytics/verification.py#L1273)–1297, `_raw_agg_references_unsafe_cte`.

Guard chỉ xét raw projection ở dạng SUM và CTE ngay trước nó. Nếu CTE trung gian chỉ SELECT lại cột aggregate, kiểm `has_agg` trên cột đó bỏ qua nguồn aggregate sâu hơn. Global partition guard trong `_check_rollup_sql_conditions` chưa bảo vệ scalar fact path này.

```sql
WITH r AS (
  SELECT o.o_orderkey,
         SUM(l.l_extendedprice*(1-l.l_discount)) AS rev
  FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
  WHERE o.o_orderdate >= DATE '1995-01-01'
    AND o.o_orderdate < DATE '1995-02-01'
  GROUP BY ROLLUP(o.o_orderkey)
), r2 AS (
  SELECT rev FROM r
)
SELECT SUM(rev) AS net_revenue FROM r2;
```

**Thực tế:** detail cộng grand total thành `540.0000` thay vì `270.0000`; pre `equivalent_match`, typed scalar fact `verified`, completion `COMPLETED / answer / verified`, `findings=[]`.

Reviewer còn xác nhận biến thể direct CTE với `SUM(rev)+0` và inline derived-table chứa ROLLUP. Không nên chỉ thêm guard cho đúng tên CTE hoặc thêm một tầng cố định.

**Hướng sửa / regression:** resolve đệ quy mọi aggregate đóng góp qua CTE/derived table và các biểu thức bao ngoài; không collapse SUM khi chưa chứng minh grain/partition nguồn. Áp proof vào mọi đường cấp fact, kể cả scalar không đi additive comparison rollup. Giữ plain two-hop grouped CTE tương đương hợp lệ.

### 7.6. G4-R3-04 — [P1] Metric không có fact vẫn fallback sang metric khác trong narrative

**Vị trí:** [verification.py:6420](../../../src/agents/analytics/verification.py#L6420); nhánh bỏ qua metric narrowing cho percent token ở dòng 6408 cũng cần kiểm lại.

Khi phát hiện tên metric nhưng không có fact nào của metric đó trong toàn bộ pool, helper giữ `tok_pool=base_pool`. Điều này cho phép con số của metric khác làm bằng chứng cho metric đang bị bịa.

**Tái hiện qua `presentation_node`:** context chỉ yêu cầu doanh thu thuần tháng 1/1995; artifact đúng công thức/kỳ có duy nhất fact `net_revenue=100.0000`. Mock synthesizer trả:

```text
Doanh thu thuần đạt 100.00 USD; tổng thuế là 100.00 USD.
```

**Thực tế:** nguyên câu được trả với `COMPLETED / answer / verified`, `findings=[]`. Biến thể “lợi nhuận gộp là 100.00 USD” cũng qua dù không có fact lợi nhuận.

Trên context so sánh doanh thu có `pct_change=100%`, câu “Tỷ lệ giao trễ đạt 100.00%” cũng qua do percent token không bị bind vào metric; response thêm headline doanh thu đúng nhưng giữ nguyên tỷ lệ giao trễ không có bằng chứng.

**Hướng sửa / regression:** một mệnh đề gọi tên metric phải có fact đúng metric/role/scope/unit; không có fact thì không được fallback về pool chung. Percent cũng phải bind đúng measure. Giữ narrative hợp lệ cho metric không phải metric chính khi thật sự có fact bổ sung tương ứng. Kiểm absent metric, thiếu metric ở lượt partial và tái sử dụng percent của metric khác.

### 7.7. G4-R3-05 — [P1] Hướng tăng/giảm trong narrative chưa đối soát với delta

**Vị trí:** [verification.py:6247](../../../src/agents/analytics/verification.py#L6247) và cách pool `baseline_total`/`focal_total`/`total_delta` được dùng ở `_find_narrative_violations`.

Matching magnitude với một fact đúng metric chưa chứng minh “tăng” hay “giảm”. Nhánh sign check hiện chỉ xử lý một số trường hợp số âm / từ tăng, chưa bind trend claim vào signed delta.

**Tái hiện qua `presentation_node`:** context so sánh tháng 2 với tháng 1/1995 theo phân khúc; artifact hợp lệ tạo facts:

```text
baseline_total = 100.0000
focal_total    = 200.0000
total_delta    = +100.0000
pct_change     = +100.0000
```

Mock synthesizer trả:

```text
Doanh thu thuần tháng 2/1995 giảm 100.00 USD so với tháng 1/1995.
```

**Thực tế:** backend prepend headline đúng `T2=200`, `T1=100`, `chênh lệch=100`, nhưng giữ nguyên câu “giảm 100” ngay phía dưới. Kết quả vẫn `COMPLETED / answer / verified`, `findings=[]`. Control thay “giảm” bằng “tăng” cũng pass.

**Hướng sửa / regression:** render hoặc bind mệnh đề biến động vào fact delta với đúng baseline/focal order và dấu; sửa/loại câu sai hướng trước return/persist. Thêm headline đúng không đủ nếu câu sai vẫn còn. Kiểm delta dương + câu giảm, delta âm + câu tăng, đảo thứ tự so sánh và delta bằng 0.

### 7.8. G4-R3-06 — [P2] Neutral AND tautology bị coi là predicate làm mất scope

**Vị trí:** [verification.py:2700](../../../src/agents/analytics/verification.py#L2700), findings `TAUTOLOGICAL_PREDICATE` từ date coverage.

```sql
SELECT SUM(l.l_extendedprice*(1-l.l_discount)) AS net_revenue
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
WHERE 1=1
  AND o.o_orderdate >= DATE '1995-01-01'
  AND o.o_orderdate < DATE '1995-02-01';
```

SQL vẫn giữ nguyên scope tháng 1 và kết quả đúng `270`, nhưng tiền kiểm trả `is_accepted=False`, `proven_contradiction`, `TAUTOLOGICAL_PREDICATE`. Đây là mẫu SQL tương đương thường gặp khi lắp filter; bị từ chối có thể gây repair/retry không cần thiết.

**Hướng sửa / regression:** phân biệt conjunct trung tính `TRUE AND predicate` với disjunct phá scope `TRUE OR predicate`. Bỏ qua neutral conjunct khi kiểm semantic proof, vẫn phát hiện OR TRUE làm predicate mất hiệu lực.

### 7.9. Verification và kết luận vòng 3

Lệnh đã chạy:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
& 'src\frontend\node_modules\.bin\tsc.cmd' -p src/frontend/tsconfig.json --noEmit --incremental false
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 18 passed |
| **Tổng** | **674 passed, 0 failed** |

Ruff, TypeScript và diff check pass. Wrapper xác nhận inherited canaries, checkout `data/` và `outputs/` không thay đổi. Manifest khớp 29/29 file ở candidate đang review.

Ba primary SQL reproduction R3-01–R3-03 dùng SELECT thực trên DuckDB `:memory:`, typed artifact, matching completed budget attempt và `require_attempt_lineage=True`. Reviewer độc lập và coordinator đều tái hiện cùng kết quả. Các case narrative R3-04/R3-05 đi qua `presentation_node`, chỉ mock output synthesizer; không gọi live provider. R3-06 được cả reviewer và coordinator kiểm trực tiếp tiền kiểm.

**Không nằm trong verdict:** chất lượng live-provider trên candidate mới, UI/SavedAnalysis/export G5 và holdout G6. Không chạy live LLM hoặc frontend UI ở vòng này. Live evidence trong implementation report thuộc fingerprint cũ, không được dùng để chứng nhận candidate hiện tại.

**Kết luận:** các trigger cũ được xử lý nhưng proof vẫn chưa đủ để cấp `verified` cho các biến thể cùng nguyên nhân. Chưa approve candidate `77a34b5c...`. Cần sửa R3-01–R3-06, thêm regression tương ứng, giữ các equivalent SQL hợp lệ và đưa candidate mới quay lại review.

Để xử lý nguyên nhân ở narrative, ưu tiên render mệnh đề định lượng từ fact refs có kiểu và vai trò rõ ràng; phần model viết thêm chỉ giữ khi có bằng chứng tương ứng hoặc ghi chưa xác minh. Không coi việc số trùng với một giá trị trong facts là proof cho toàn bộ câu văn.


## 8. Review vòng 4 — Sau remediation vòng 3

**Ngày:** 08/12/2026. **Verdict:** `CHANGES_REQUESTED` — còn **4 finding P1**, chưa đủ điều kiện `APPROVE`.

### 8.1. Candidate và kết quả tổng

- Base/HEAD: `82573df39bda285f69027b8fe76e79da55f70290`; review working tree gồm tracked và untracked files.
- Fingerprint implementation report khai báo: `6b88409dfecdd8f9306acd3d16b461c68f1d7301ed9e02c7c69565e8f3c392f8`.
- SHA-256 thực của `src/agents/analytics/verification.py`: `15fae59f9c8f2aaf06180fcaaf5ebedd84d7c5a465055ec7d9aceb143b6a8503`.
- Manifest **29/29 file khớp**, được kiểm cả đầu và cuối review.
- Full isolated harness: **680 passed, 0 failed**; Ruff, TypeScript và diff check pass. Các kết quả này chưa bao phủ bốn finding bên dưới.
- SQL được reviewer độc lập kiểm read-only; coordinator tái hiện hai primary SQL findings và kiểm narrative qua `presentation_node`.
- Không sửa application code, tests, index, HEAD hoặc dữ liệu warehouse. Chỉ cập nhật tệp review này.

### 8.2. Trạng thái sáu finding vòng 3

| Finding vòng 3 | Trạng thái vòng 4 |
| --- | --- |
| R3-01 — null predicate làm thay đổi population | Trigger khóa NULL/dimension NULL đã xử lý; **chưa đóng nguyên nhân**, guard qua `NULLIF` vẫn được chứng nhận sai. Xem R4-01. |
| R3-02 — filter phía optional của outer join | Các trigger LEFT/RIGHT/FULL cũ đã xử lý; **chưa đóng nguyên nhân**, INNER JOIN có COALESCE làm alias optional bị promote sai. Xem R4-02. |
| R3-03 — multi-hop CTE ROLLUP | **Đóng trong phạm vi review.** Two-hop CTE, wrapped SUM và inline derived table bị chặn; plain two-hop grouped CTE hợp lệ vẫn verified. |
| R3-04 — absent metric fallback / percent binding | **Đóng các ca metric được nhận diện trong finding cũ.** Tổng thuế/lợi nhuận không có fact và late rate dùng pct_change đã có regression. Giới hạn binding với ROI/tác động ngân sách chưa có nguồn vẫn tồn tại, xem R4-04. |
| R3-05 — hướng tăng/giảm và chiều so sánh | **Đóng trong phạm vi các ca đã review.** Delta dương/âm/0, chiều so sánh đảo và control đúng hướng được kiểm tại presentation. |
| R3-06 — neutral AND tautology | **Đóng.** `1=1 AND period` hợp lệ; `period OR TRUE` vẫn bị chặn. |

Các trigger cũ đã được xử lý. Control SQL hợp lệ gồm CASE, FILTER, filtered INNER JOIN, null-rejecting LEFT JOIN, payload-preserving null guard và grouped CTE nhiều tầng vẫn trả đúng `270.0000 / verified`.

### 8.3. G4-R4-01 — [P1] So hai điểm số không chứng minh null guard bảo toàn payload

**Vị trí chính:** [verification.py:901](../../../src/agents/analytics/verification.py#L901)–903, `_is_payload_preserving_not_null_guard`; liên quan việc đánh giá NULLIF ở dòng 727–729.

Guard mới so kết quả hai điểm số của target và payload để cấp proof về tính bảo toàn NULL. `_eval_decimal_ast` bỏ NULLIF mà không xét đối số thứ hai, nên có thể coi một hàm tạo NULL trên payload hợp lệ là tương đương payload gốc.

Dùng fixture tháng 1 ở mục 7.3: hai dòng January có net contribution `90` và `180`, tổng đúng `270`; một dòng February có contribution `270`.

```sql
SELECT SUM(
  CASE WHEN NULLIF(l.l_extendedprice*(1-l.l_discount), 90) IS NOT NULL
       THEN l.l_extendedprice*(1-l.l_discount)
       ELSE 0 END
) AS net_revenue
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
WHERE o.o_orderdate >= DATE '1995-01-01'
  AND o.o_orderdate < DATE '1995-02-01';
```

**Kết quả đã quan sát:** NULLIF loại contribution `90`; actual `180.0000`, expected `270.0000`. Pre `equivalent_match`; matching attempt lineage hợp lệ; fact `180 / verified`; completion `COMPLETED / answer / verified`; `findings=[]`.

**Hướng sửa:** proof null preservation cần dựa trên ngữ nghĩa cấu trúc/NULL propagation đã chứng minh, không chỉ equality ở hai điểm số. Giữ `unverifiable` cho transformation chưa chứng minh được; không loại toàn bộ guard hợp lệ. Regression gồm NULLIF tạo NULL trên giá trị non-NULL và control `payload IS NOT NULL` thực sự bảo toàn SUM.

### 8.4. G4-R4-02 — [P1] COALESCE trong INNER JOIN không chứng minh loại dòng NULL

**Vị trí:** [verification.py:2283](../../../src/agents/analytics/verification.py#L2283)–2288.

Loop promote alias khỏi `optional_aliases` khi thấy cột alias đó ở bất kỳ vị trí lồng trong một equality. Sự hiện diện của cột không chứng minh predicate reject dòng null-extended.

```sql
WITH january_orders AS (
  SELECT * FROM orders
  WHERE o_orderdate >= DATE '1995-01-01'
    AND o_orderdate < DATE '1995-02-01'
)
SELECT SUM(l.l_extendedprice*(1-l.l_discount)) AS net_revenue
FROM lineitem l
LEFT JOIN january_orders o ON l.l_orderkey=o.o_orderkey
JOIN orders ao
  ON ao.o_orderkey=l.l_orderkey
 AND COALESCE(o.o_custkey, ao.o_custkey)=ao.o_custkey;
```

**Kết quả đã quan sát:** khi `o` NULL, equality trở thành `ao.o_custkey=ao.o_custkey`, nên February vẫn sống. Actual `540.0000`, expected January `270.0000`; pre `equivalent_match`, fact `verified`, `COMPLETED / answer / verified`, không finding.

**Hướng sửa:** chỉ promote khi predicate được chứng minh false/unknown nếu cột của source đó là NULL. Tái sử dụng/hoàn thiện logic null-rejection hiện có thay cho kiểm xuất hiện cột; nếu chưa chứng minh thì giữ alias optional. Regression gồm strict equality hợp lệ, COALESCE với fallback từ preserved source và biểu thức non-strict tương tự.

### 8.5. G4-R4-03 — [P1] Câu có hai đối tượng có thể đảo toàn bộ thứ hạng mà không bị phát hiện

**Vị trí:** [verification.py:7029](../../../src/agents/analytics/verification.py#L7029)–7041, rank check trong `_find_narrative_violations`.

Rank check chạy ở cấp sentence: presence của entity hạng 1 có thể làm mất contradiction cho entity khác được gán “cao nhất”; presence của cả hạng 1 và hạng 2 cũng làm mất contradiction cho claim “thứ hai”. Numeric check đúng theo từng clause chưa chứng minh được rank claim.

**Tái hiện qua `presentation_node`:** context top 2 phân khúc theo net revenue năm 1995, ORDER BY revenue DESC LIMIT 2. Typed artifact và post-verification tạo:

```text
AUTOMOBILE: value=200.0000, rank=1, verdict=verified
BUILDING:   value=100.0000, rank=2, verdict=verified
```

Mock synthesizer trả:

```text
Doanh thu thuần: BUILDING cao nhất với 100.00 USD; AUTOMOBILE đứng thứ hai với 200.00 USD.
```

**Kết quả:** câu sai giữ nguyên; `COMPLETED / answer / verified`, `findings=[]`. Số tiền đúng từng entity nên numeric check pass; rank sai của cả hai entity không được bắt. Control đổi thành AUTOMOBILE cao nhất và BUILDING thứ hai cũng pass.

**Hướng sửa:** bind từng rank claim vào entity selector, metric/scope và rank fact tương ứng; việc entity đúng xuất hiện ở nơi khác trong sentence không miễn kiểm claim sai. Có thể dùng renderer rank từ facts đã có thay vì chứng nhận sentence dựa trên tập tên. Regression gồm hai claim cùng câu, dấu chấm phẩy, liên từ và nhiều entity cùng rank/tie.

### 8.6. G4-R4-04 — [P1] ROI/ngân sách không có nguồn vẫn được hợp thức hóa bằng số trùng với facts khác

**Vị trí chính:** [verification.py:7131](../../../src/agents/analytics/verification.py#L7131)–7132, default `tok_pool=base_pool` khi không nhận diện được metric; `_detect_metric_mentions_in_text` chỉ nhận các tên catalog đã liệt kê. Cùng verifier được dùng cho next_checks quanh dòng 7382–7386 và completion quanh dòng 6265.

Đây không phải lỗi thứ tự validation đã đóng trước đó: final validation hiện chạy đúng vị trí nhưng vẫn dùng sai bằng chứng.

**Tái hiện qua `presentation_node`:** context so sánh doanh thu tháng 2 với tháng 1, theo phân khúc, yêu cầu next checks trước quyết định phân bổ ngân sách. Typed artifact hợp lệ có Jan `100`, Feb `200`; facts được derive:

```text
baseline_total=100
focal_total=200
total_delta=100
pct_change=100%
group_contribution=100
```

Synthesizer trả answer doanh thu đúng, nhưng `_last_next_checks` là:

```text
ROI dự kiến đạt 100.00%.
Bổ sung 100.00 USD ngân sách sẽ tạo thêm 100.00 USD doanh thu.
```

**Kết quả:** cả hai câu giữ nguyên trong `detailed_insight` và persisted `verification.next_checks`; `COMPLETED / answer / verified`, `findings=[]`, requirement `next_checks=satisfied`. Không có fact ROI, budget hoặc causal revenue uplift. `100%` bị đối chiếu với pct_change, số tiền `100` bị đối chiếu với các tổng/delta doanh thu, dù chúng không chứng minh các claim này.

**Hướng sửa:** chỉ chứng nhận mệnh đề định lượng khi có binding tới đúng measure/nguồn và phép derive được phép; metric/claim chưa xác định không được mặc định dùng pool chung. Với đề xuất ngân sách/ROI thiếu dữ liệu, chỉ giữ hướng kiểm tra định tính hoặc nêu thiếu căn cứ. Regression phải dùng số giả *trùng* số có thật, không chỉ số lạ 999/25/50.

Không nên xử lý bằng cách thêm riêng từ “ROI” vào blacklist: vấn đề là chứng minh quan hệ giữa claim và fact, áp dụng cả cho measure chưa nằm trong catalog và dự báo tác động nhân quả.

### 8.7. Verification vòng 4

Đã chạy:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
& 'src\frontend\node_modules\.bin\tsc.cmd' -p src/frontend/tsconfig.json --noEmit --incremental false
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 24 passed |
| **Tổng** | **680 passed, 0 failed** |

Static checks pass. Wrapper xác nhận inherited canaries và checkout `data/`, `outputs/` không thay đổi. Manifest khớp 29/29 file trước và sau review.

Reviewer SQL còn chạy riêng wrapper Gate 4 (**24 passed**) và 13 closure/control cases. Hai SQL findings chính được reviewer và coordinator tái hiện độc lập bằng SELECT thực trên DuckDB `:memory:`, payload typed, matching completed budget attempts và `require_attempt_lineage=True`; control trả đúng `270 / verified`. R4-03/R4-04 được coordinator kiểm qua `presentation_node`, chỉ mock output synthesizer.

**Ngoài phạm vi:** live-provider quality mới, G5 UI/SavedAnalysis/export và G6 holdout. Không gọi live LLM hoặc chạy frontend UI. Live artifacts trong implementation report thuộc fingerprint cũ, không chứng nhận chất lượng candidate mới.

**Kết luận:** chưa cấp APPROVE cho candidate `6b88409d...`. Cần sửa R4-01–R4-04, thêm regression tương ứng và review candidate mới. Các phần đã đóng được giữ trạng thái như bảng 8.2; không tính tổng số pass hoặc audit APPROVE trước đó làm proof thay thế cho các ca lỗi còn tái hiện.


## 9. Review vòng 5 — Sau remediation vòng 4

**Ngày:** 08/12/2026. **Verdict:** `CHANGES_REQUESTED` — còn **2 finding P1**, chưa đủ điều kiện `APPROVE`.

### 9.1. Candidate và kết quả tổng

- Base/HEAD: `82573df39bda285f69027b8fe76e79da55f70290`; review current working tree, gồm tracked và untracked files.
- Fingerprint implementation report khai báo: `d00cb626f5dbaef278d7a66835bfb507edc2721957aa8a5f4f7200b478e0fc80`.
- SHA-256 thực của `src/agents/analytics/verification.py`: `5bd389e6692f05f7578d1aa512e7a80e9018478faabcad4f64bd7d7139f9bc32`.
- Manifest khớp **29/29 file**, được kiểm đầu và cuối review.
- Full isolated harness: **684 passed, 0 failed**; Ruff, TypeScript và diff check pass.
- Reviewer SQL độc lập kiểm read-only; coordinator tái hiện SQL chính và kiểm narrative qua `presentation_node`. Không sửa application code, test, index, HEAD hoặc dữ liệu warehouse; chỉ cập nhật tệp review này.

### 9.2. Trạng thái bốn finding vòng 4

| Finding vòng 4 | Trạng thái vòng 5 |
| --- | --- |
| R4-01 — NULLIF / proof null preservation | Exact NULLIF trigger đã được xử lý; **chưa đóng nguyên nhân**, helper unwrap TRY_CAST trước khi chứng minh nullness và metric equivalence. Xem R5-01. |
| R4-02 — COALESCE làm optional alias bị promote sai | **Đóng trong phạm vi review.** Exact COALESCE, CASE fallback, nested fallback arithmetic và NULL-safe equality không còn cấp proof sai. Các strict equality/CAST, IS NOT NULL và transitive LEFT-chain controls hợp lệ vẫn verified. |
| R4-03 — đảo hạng hai entity cùng câu | Exact câu đảo hạng đã được sửa; **chưa đóng toàn bộ binding entity/rank**, claim nêu entity không có fact vẫn được nhận nếu đổi vị trí tên trước rank marker. Xem R5-02. |
| R4-04 — ROI/ngân sách mượn số fact | **Đóng trong phạm vi các ca đã review.** Exact next_checks, unsupported metrics/acronyms và causal projection cases được kiểm tại presentation/completion; control doanh thu và contribution hợp lệ vẫn pass. |

Các regression cũ được giữ nguyên. Verdict chưa approve dựa trên hai ca còn tái hiện bên dưới, không dựa vào số test hoặc audit APPROVE trước đó.

### 9.3. G4-R5-01 — [P1] Unwrap TRY_CAST làm mất ngữ nghĩa giá trị và NULL trong proof

**Vị trí gốc:** [verification.py:208](../../../src/agents/analytics/verification.py#L208), `_unwrap_expr` bỏ `Cast`/`TryCast` như ngoặc/alias. Các caller đáng chú ý: `_strict_total_nonnull_domain` dòng 924, `_is_payload_preserving_not_null_guard` dòng 958 và literal extraction dùng cho divisor quanh dòng 946.

Proof cấu trúc mới vẫn gọi helper bỏ TRY_CAST trước khi kiểm tính total/non-null. TRY_CAST có thể tạo NULL từ input non-NULL khi conversion không thành công, nên không được coi là identity nếu chưa chứng minh kiểu đích chứa toàn bộ miền giá trị.

Fixture SELECT-only DuckDB trong bộ nhớ như các vòng trước: lineitem có price `100`, `200` trong January, price `300` trong February; discount đều `0.10`. Context tháng 1 yêu cầu net revenue, đúng **270.0000**.

```sql
SELECT SUM(
  CASE WHEN TRY_CAST(l.l_extendedprice AS TINYINT) IS NOT NULL
       THEN l.l_extendedprice*(1-l.l_discount)
       ELSE 0 END
) AS net_revenue
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
WHERE o.o_orderdate >= DATE '1995-01-01'
  AND o.o_orderdate < DATE '1995-02-01';
```

**Actual:** price `200` không nằm trong miền TINYINT, TRY_CAST trả NULL; query trả **90.0000**. Pre `equivalent_match`, completed attempt lineage hợp lệ, scalar fact `90 / verified`, `COMPLETED / answer / verified`, `findings=[]`.

Coordinator còn tái hiện cùng nguyên nhân ngay trong projection, không cần CASE/null guard:

```sql
SELECT SUM(TRY_CAST(l.l_extendedprice AS TINYINT)*(1-l.l_discount)) AS net_revenue
FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
WHERE o.o_orderdate >= DATE '1995-01-01'
  AND o.o_orderdate < DATE '1995-02-01';
```

**Actual:** `90.00` thay vì `270`, pre `proven_match`, fact `verified`, completion vẫn `COMPLETED / answer / verified`, không finding.

Reviewer độc lập cũng xác nhận aggregate FILTER/outer WHERE với cùng guard trả `90` và verified; TRY_CAST sang DECIMAL(2,0) guard trả `0` và verified; guard `l_extendedprice / TRY_CAST(1000 AS TINYINT) IS NOT NULL` cũng trả `0` và verified. Literal extraction không được bỏ cast trên divisor rồi coi nó là hằng nonzero an toàn.

**Controls:** query gốc trả `270 / verified`; widening `CAST(l_extendedprice AS DECIMAL(18,2))` cũng trả `270 / verified`. Exact NULLIF trigger vòng 4 không còn false verified.

**Hướng sửa:** giữ Cast/TryCast trong các phân tích ngữ nghĩa, đặc biệt null totality, formula equivalence và divisor literal extraction. Chỉ bỏ conversion khi chứng minh được lossless/total với metadata kiểu; chưa chứng minh thì giữ `unverifiable`. Phân biệt normalization cú pháp (ngoặc/alias) với operation có thể đổi giá trị/NULL; rà tất cả caller dùng unwrap cho proof, không chỉ sửa top-level guard.

**Regression cần có:** TRY_CAST narrowing trong CASE/FILTER/WHERE, trực tiếp trong payload, bên trong denominator; thêm safe widening CAST control để tránh reject nhầm SQL tương đương.

### 9.4. G4-R5-02 — [P1] Entity không có fact vẫn được gán hạng nhất khi đứng trước rank marker

**Vị trí:** [verification.py:7385](../../../src/agents/analytics/verification.py#L7385)–7394, nhánh `win_ents` rỗng trong `_sentence_has_rank_violation`.

Khi không match entity trong window, code chỉ kiểm rank đó có tồn tại ở một fact nào đó; regex unknown target chỉ bắt dạng marker trước tên như “cao nhất là X”. Nó không chứng minh subject trong dạng “X cao nhất” là entity của fact đó.

**Tái hiện qua `presentation_node`:** context top 2 phân khúc có net revenue cao nhất năm 1995; SQL đúng group/sort/limit. Artifact và post-verification tạo:

```text
AUTOMOBILE: net_revenue=200.0000, rank=1, verdict=verified
BUILDING:   net_revenue=100.0000, rank=2, verdict=verified
```

Synthesizer được mock trả:

```text
Doanh thu thuần: FURNITURE cao nhất với 200.00 USD.
```

**Actual:** giữ nguyên câu; `COMPLETED / answer / verified`, `findings=[]`, dù FURNITURE không có fact nào và hạng 1 thực tế là AUTOMOBILE.

Biến thể không có token số cũng qua:

```text
Doanh thu thuần: FURNITURE cao nhất.
```

Điều này xác nhận lỗi nằm ở rank/entity binding, không chỉ numeric parsing. Sự tồn tại của rank 1 và value 200 không chứng minh entity FURNITURE sở hữu rank/value đó.

**Controls:** exact câu vòng 4 “BUILDING cao nhất 100; AUTOMOBILE thứ hai 200” hiện được sửa, có `NARRATIVE_RANK_MISMATCH`. Câu đúng “AUTOMOBILE cao nhất 200; BUILDING thứ hai 100” pass không finding. Một số câu unknown entity kèm thêm entity đã biết bị numeric check bắt; điều đó chưa bảo vệ claim unknown entity đơn lẻ nêu trên.

**Hướng sửa:** mọi named rank claim phải bind một selector/entity_key của ranked fact cùng metric/scope. Không match được entity thì claim chưa có proof; không chấp nhận chỉ vì rank được nhắc có tồn tại. Giữ các claim tổng quát không gán tên mới khi thật sự có thể chứng minh; ưu tiên render named rank từ fact refs thay vì thêm regex riêng cho từng cách đặt tên trước/sau marker.

**Regression cần có:** entity ngoài result đứng trước/sau marker, có và không có số; FURNITURE là category TPC-H hợp lệ nhưng không thuộc top 2 result, không được gán value/rank của AUTOMOBILE. Giữ coordinated ties và câu đúng nhiều entity.

### 9.5. Verification vòng 5

Lệnh đã chạy:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
& 'src\frontend\node_modules\.bin\tsc.cmd' -p src/frontend/tsconfig.json --noEmit --incremental false
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 28 passed |
| **Tổng** | **684 passed, 0 failed** |

Ruff, TypeScript và diff check pass. Wrapper xác nhận inherited canaries và checkout `data/`, `outputs/` không thay đổi. Manifest 29/29 khớp, verifier hash không đổi trong review.

Reviewer SQL chạy thêm wrapper targeted R4-01/R4-02 (**2 passed**) và 16 SQL probes trong môi trường `baseline_env` cô lập. SQL findings dùng SELECT thực DuckDB `:memory:`, typed artifacts, matching completed attempts và `require_attempt_lineage=True`. Coordinator tái hiện primary TRY_CAST guard, direct TRY_CAST payload và hai controls. Narrative đi qua `presentation_node`, chỉ mock output synthesizer.

**Ngoài phạm vi:** live-provider quality mới, G5 UI/SavedAnalysis/export và G6 holdout. Không gọi live LLM hoặc chạy UI. Live artifacts trong implementation report thuộc fingerprint cũ, không chứng nhận candidate mới.

**Kết luận:** chưa cấp APPROVE cho candidate `d00cb626...`. Cần sửa R5-01/R5-02, thêm regression và review lại candidate mới. Các finding đã đóng được ghi rõ ở bảng 9.2; lịch sử các vòng trước giữ nguyên để truy vết.


## 10. Review vòng 6 — Tính tổng quát và chất lượng kiểm thử

**Ngày:** 08/12/2026. **Verdict:** `CHANGES_REQUESTED` — hai P1 vòng 5 được đóng trong phạm vi review; **không phát hiện P1 mới, còn 2 finding P2 cần sửa**.

Người dùng yêu cầu đặc biệt kiểm tra khả năng bản sửa chỉ phục vụ case đã biết hoặc làm tests pass mà không tổng quát. Lần này có thêm kiểm tra runtime/test-specific branching và các phép biến đổi dữ liệu/query độc lập với fixture cũ.

### 10.1. Candidate và phạm vi

- Base/HEAD vẫn là `82573df39bda285f69027b8fe76e79da55f70290`; candidate trong working tree, gồm tracked và untracked files.
- Fingerprint implementation report khai báo: `4df73dac6d56b1d319cde656d12bead7092f0474bfced16bd21d39e2e4f144ad`.
- SHA-256 thực của `src/agents/analytics/verification.py`: `0eca66dcffe8afe1be0dd68902a796cd1a3fee750a7434e7cd34be211f035490`.
- Manifest **29/29 file khớp**, được đối chiếu đầu và cuối review.
- Dùng `requesting-code-review`: reviewer độc lập kiểm SQL/cast và tính tổng quát; coordinator kiểm narrative/rank, runtime test exceptions và regression đầy đủ. Không sửa application code/tests/index/HEAD hoặc warehouse; chỉ cập nhật tệp review này.

### 10.2. Kết luận về việc chỉ sửa để qua case

**Chưa có bằng chứng đủ để kết luận agent cố ý làm sai hoặc hardcode đáp án demo.** Trong các module Gate 4 đã kiểm tra, không thấy nhánh quyết định outcome theo DEV/VAR ID hoặc trực tiếp map giá trị/entity của fixture cũ sang PASS/FAIL.

Có các dấu hiệu tổng quát thực sự:

- Cast được phân tích theo type/domain metadata từ schema; unsafe narrowing giữ unverified, safe widening vẫn được chấp nhận khi đổi giá trị và thời kỳ.
- Đổi năm 1995 sang 1996/1997, alias mới, số tiền khác, thứ tự dòng và dimension không cần thêm nhánh runtime.
- FURNITURE từng là entity không có bằng chứng trong ca lỗi cũ, nhưng khi xuất hiện hợp lệ trong facts mới vẫn được chấp nhận. Không có blacklist đơn giản FURNITURE -> fail.
- Sáu probes của coordinator dùng dữ liệu mới, SELECT thực DuckDB, oracle tổng hợp/xếp hạng bằng Python Decimal độc lập với verifier. Cả sáu trả đúng và giữ narrative hợp lệ.
- AST inspection của file test Gate 4 xác nhận có 30 test functions, không có decorator skip/xfail.

**Có một ngoại lệ runtime dành riêng cho Mock đã được xác nhận (R6-02).** Ngoại lệ này làm tests có thể đi qua đường kiểm chứng yếu hơn production. Đây là bằng chứng cụ thể về vấn đề test validity; không tự nó chứng minh ý đồ gian lận, và không có nghĩa toàn bộ 686 tests đều vô giá trị.

Các vocabulary/enum TPC-H dùng để nhận diện entity là giả định miền đã công khai, không phải bằng chứng hardcode đáp án. Parser narrative vẫn là heuristic theo ngôn ngữ; kết quả review này không chứng minh mọi paraphrase đều được xử lý đúng.

### 10.3. Trạng thái hai P1 vòng 5

| Finding | Trạng thái vòng 6 |
| --- | --- |
| R5-01 — bỏ TRY_CAST trong proof | **Đóng trong phạm vi đã kiểm tra.** Narrowing CAST/TRY_CAST ở payload/guard/WHERE/CTE không còn cấp false verified; safe widening vẫn verified. Có acceptance regression riêng với no-op DATE cast ở R6-01. |
| R5-02 — entity ngoài facts được gán hạng | **Đóng trong phạm vi đã kiểm tra.** Named rank claims phải qua entity binding; regression trước/sau marker, có/không số được giữ. Positive controls dùng nhiều entity/dimension và ties vẫn pass. |

### 10.4. Ma trận tổng quát độc lập của coordinator

Fixture mới có sáu dòng năm 1996, giá/discount `(25,.20)`, `(37.50,.20)`, `(10,.25)`, `(12.50,.20)`, `(20,.50)`, `(25,.20)`. Các nhóm customer là FURNITURE/MACHINERY/AUTOMOBILE; ship mode MAIL/RAIL/TRUCK; supplier IDs 7/210/89. Oracle dùng `Decimal(price)*(1-discount)` rồi aggregate/sort, không lấy kỳ vọng từ hàm verification của app.

| Probe | Kết quả đúng theo oracle | Kết quả app |
| --- | --- | --- |
| January 1996, customer segment DESC | MACHINERY 40; FURNITURE 27.50; AUTOMOBILE 10 | COMPLETED / verified, không finding |
| Cả năm 1996, customer segment DESC | MACHINERY 40; AUTOMOBILE 30; FURNITURE 27.50 | COMPLETED / verified, không finding |
| Ship mode ASC, ties | MAIL/TRUCK 30 đồng hạng 1; RAIL 37.50 hạng 3 | COMPLETED / verified, không finding |
| Supplier DESC | Supplier#210 50; Supplier#7 27.50; Supplier#89 20 | COMPLETED / verified, không finding |
| Đảo thứ tự dòng, đổi alias thành `measure_67`, nhân giá 3.5 | MACHINERY 140; FURNITURE 96.25; AUTOMOBILE 35 | COMPLETED / verified, không finding |
| Ship mode DESC, alias `metric_xyz`, đảo thứ tự dòng | RAIL 37.50; MAIL/TRUCK 30 đồng hạng 2 | COMPLETED / verified, không finding |

Trong cả sáu probe, SQL dùng alias dimension `axis_9`, metric alias không phụ thuộc tên metric; artifact typed, completed attempt lineage hợp lệ và `require_attempt_lineage=True`; narrative được kiểm qua `presentation_node`, chỉ mock output synthesizer. Câu trả lời đúng được giữ nguyên.

Reviewer độc lập kiểm thêm 17 biến thể revenue và 6 rate với April 1997, giá lẻ `423.17`/`38000.29`, widening/narrowing, unsigned/integer, scale, guard và CTE. Các biến thể gây đổi giá trị vẫn unverified/partial; valid controls pass. Script revenue in đủ kết quả functional nhưng gặp lỗi cleanup temporary directory vì cwd còn ở trong thư mục đó; không tính đây là một suite exit-0. Script rate kế tiếp khôi phục cwd và exit-0. Hai finding ở dưới được coordinator tái hiện bằng scripts độc lập exit-0.

### 10.5. G4-R6-01 — [P2] DATE cast không đổi dữ liệu bị coi là sai công thức late rate

**Vị trí:** [verification.py:1692](../../../src/agents/analytics/verification.py#L1692)–1699, `_single_rate_clause_verdict` trong kiểm predicate tỷ lệ giao trễ.

Sau khi `_unwrap_expr` ngừng xóa cast, caller này vẫn dùng nó để nhận diện cột thay vì metadata-backed lossless unwrapping. Do đó CAST từ DATE sang chính DATE không được nhận diện là cột nguồn đúng.

Context: `late_delivery_rate`, kỳ `[1997-04-01, 1997-05-01)`, date role receipt. Fixture có `(receipt,commit)` là `(1997-04-11,1997-04-13)` và `(1997-04-17,1997-04-14)`; đúng `late_lines=1`, `total_lines=2`, rate `50%`.

```sql
SELECT
  COUNT(CASE WHEN CAST(li.l_receiptdate AS DATE) >
                       CAST(li.l_commitdate AS DATE) THEN 1 END) AS late_lines,
  COUNT(*) AS total_lines,
  COUNT(CASE WHEN CAST(li.l_receiptdate AS DATE) >
                       CAST(li.l_commitdate AS DATE) THEN 1 END)
    * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct
FROM lineitem li
WHERE li.l_receiptdate >= DATE '1997-04-01'
  AND li.l_receiptdate < DATE '1997-05-01';
```

**Observed:** SELECT thực trả `1/2/50.0` đúng. Pre trả `is_accepted=False / proven_contradiction`; post có `WRONG_METRIC_FORMULA`, không facts; completion PARTIAL/contradicted.

**Control:** chỉ bỏ hai CAST DATE trong predicate: dữ liệu giữ nguyên, pre equivalent_match, completion COMPLETED/verified, facts rate `50.0000`, không finding.

**Tác động:** SQL tương đương hợp lệ bị từ chối hoặc bị đưa vào vòng repair không cần thiết. Đây là acceptance/generalization regression, không phải false verified.

**Hướng sửa:** dùng lossless metadata-backed unwrapping cho operands ở cả chiều `receipt > commit` và `commit < receipt`; giữ cast chưa chứng minh được ở unverifiable. Không khôi phục việc xóa mù mọi cast. Thêm positive no-op DATE cast controls cạnh unsafe/narrowing tests; kiểm cả CASE/FILTER và các alias tương đương.

Reproduction của reviewer và coordinator đều dùng DuckDB `:memory:`, typed artifact, matching completed budget attempt và `require_attempt_lineage=True`.

### 10.6. G4-R6-02 — [P2] Runtime nhận diện Mock để bỏ qua gate mà production phải đi qua

**Vị trí:** [supervisor.py:1418](../../../src/agents/supervisor.py#L1418)–1426 (`_is_mocked_supervisor_agent`); guard ở [supervisor.py:1524](../../../src/agents/supervisor.py#L1524) và nhánh final narrative reconciliation ở dòng 1557.

Runtime import `unittest.mock.NonCallableMock`, nhận diện agent hoặc invoke/ainvoke là Mock, rồi thay đổi việc áp dụng verification. Đây là ngoại lệ theo loại đối tượng test, không phải quy tắc nghiệp vụ.

**Tái hiện deterministic:** tạo context hợp lệ net revenue tháng 5/1996. Gọi `_reconcile_supervisor_verification_payload` với cùng inputs:

```text
status='COMPLETED'
final_answer='Doanh thu thuần đạt 123.45 USD.'
package=None
analytics_res={}
output_state={}
ctx_dict=<resolved context>
req_dicts=<context requirements>
active_budget=None
interaction_kind='data_analysis'
```

Chỉ đổi `is_mocked_agent`:

| is_mocked_agent | Status | Verification | Findings |
| --- | --- | --- | --- |
| False | PARTIAL / partial | Có | MISSING_ANALYTICS_EXECUTION |
| True | COMPLETED; response_type=None | Không có | Rỗng |

Không có artifact/fact/SQL execution trong cả hai lượt. Các entrypoint Supervisor sync/async thực sự truyền flag này từ `_is_mocked_supervisor_agent`, nên đây không chỉ là một parameter không được sử dụng.

**Tác động:** một số tests mock top-level agent có thể báo pass/completed dù không thực thi cùng verification/completion gates như runtime thật. Tổng số tests pass không đủ chứng minh hành vi đó đúng trong production. Finding này không khẳng định người dùng từ xa có thể điều khiển flag, và không phải bằng chứng một production approval/RBAC bypass.

**Hướng sửa:** bỏ phân biệt Mock khỏi quyết định nghiệp vụ; cùng state phải đi cùng gate. Điều chỉnh fixtures để cung cấp artifact/verification hợp lệ, hoặc mock đúng biên provider/tool/route theo trách nhiệm của test. Không giữ branch trong runtime chỉ để bảo toàn kỳ vọng của fixtures cũ.

**Regression:** so sánh mock/plain adapter với cùng payload và yêu cầu cùng verdict; thiếu analytics execution vẫn bị ghi nhận; mock không được tự miễn narrative/verification khi integration test nhằm kiểm chính các gate đó.

### 10.7. Verification vòng 6 và giới hạn kết luận

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
& 'src\frontend\node_modules\.bin\tsc.cmd' -p src/frontend/tsconfig.json --noEmit --incremental false
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 30 passed |
| **Tổng** | **686 passed, 0 failed** |

Static checks pass. Wrapper xác nhận inherited canaries và checkout `data/`, `outputs/` không thay đổi. Manifest 29/29 khớp cuối review. Các con số trên là kết quả harness có sẵn; sáu probes tổng quát của coordinator và hai reproduction R6-01/R6-02 được ghi riêng, không cộng vào 686.

Reviewer còn chạy targeted R5-01 regression (**1 passed**, canaries unchanged). AST inspection Gate 4 tests: 30 functions, không skip/xfail decorators. Không thêm test vào repo hoặc sửa application code trong lần review.

**Không nằm trong verdict:** live-provider quality trên candidate mới, G5 UI/SavedAnalysis/export, G6 holdout, và bảo đảm toàn bộ ngôn ngữ tự nhiên ngoài những họ đã kiểm tra. Không gọi live LLM hoặc đọc/tune holdout. Live artifacts trong implementation report thuộc fingerprint cũ, không chứng nhận candidate mới.

**Kết luận:** phần sửa cast/entity có tính tổng quát thực sự trong ma trận đã thử, không chỉ qua hai fixture cũ. Chưa approve candidate `4df73dac...` vì acceptance regression R6-01 và ngoại lệ test/runtime R6-02. Cần sửa hai P2, thêm positive equivalence/test-parity controls rồi review lại. Không có cơ sở từ review này để khẳng định gian lận cố ý; cũng không nên bỏ qua nhánh dành riêng cho Mock đã xác minh.


## 11. Review vòng 7 — Đóng hai P2 và kiểm tra tính tổng quát

**Ngày:** 08/12/2026. **Verdict:** `CHANGES_REQUESTED` — hai P2 vòng 6 đã được xử lý; các ca độc lập phát hiện **2 finding P1 và 1 finding P2** còn chặn approval.

### 11.1. Candidate, scope và verification tổng

- Base/HEAD: `82573df39bda285f69027b8fe76e79da55f70290`; review current working tree gồm tracked/untracked files.
- Fingerprint implementation report khai báo: `8c9fa6347d643ce4c4faacfb0bb8cdf1616a3797ac5b93b22c3e909cf6b69324`.
- Verifier SHA-256: `19df7d039bafb257fc2d43026bcac6c569a5d8895d9c7ae6ca44ec6e8e971a45`.
- Supervisor SHA-256: `f418bb9e14e95d63b432e89bfbe6e338a350e1d2d4a43525b127e4d957ea8850`.
- Manifest **33/33 file khớp**; đã thêm bốn file fixtures sửa cho parity. Hash kiểm lại cuối review không đổi.
- Dùng `requesting-code-review`: reviewer độc lập kiểm SQL/equivalence và các biến thể ngoài fixture cũ; coordinator kiểm Supervisor parity, runtime/test branches và dimension/narrative bằng oracle độc lập.
- Không sửa application code/tests/index/HEAD hay warehouse; chỉ cập nhật tệp review này. Không gọi live provider hoặc đọc/tune holdout.

### 11.2. Đóng hai finding vòng 6

| Finding | Kết quả |
| --- | --- |
| R6-01 — DATE cast tương đương bị reject | **Đóng trong phạm vi review.** No-op DATE casts qua CASE/IF/FILTER, đảo chiều so sánh, SUM, cast period predicates và CTE alias mới đều cho đúng tỷ lệ. Không khôi phục xóa mù cast; conversions chưa chứng minh vẫn unverifiable. |
| R6-02 — Mock được miễn verification gate | **Đóng.** Đã xóa helper, flag và runtime mock-library checks. Mock/plain với cùng payload đi cùng gates ở sync/async. Fixtures được sửa để cung cấp đúng hợp đồng, không thêm miễn kiểm runtime. |

Coordinator kiểm độc lập context tháng 7/1998, fact `17.2500`, ba scenario × hai adapter × sync/async = **12 lượt parity**:

- Thiếu execution: tất cả PARTIAL/partial, có `MISSING_ANALYTICS_EXECUTION`.
- Có artifact đúng/narrative đúng: tất cả COMPLETED/answer, verification hiện diện, không finding.
- Có artifact đúng nhưng narrative `987.65`: tất cả được sửa về `17.25`, có `NARRATIVE_NUMERIC_MISMATCH`, không giữ số bịa.

### 11.3. Kết luận về hardcode và độ tổng quát

**Không phát hiện bằng chứng đáp án được hardcode theo demo/fixture trong phạm vi đã kiểm.** Search `src/**/*.py` không còn `unittest.mock`, `NonCallableMock`, `is_mocked_agent`, `PYTEST_CURRENT_TEST` hoặc nhánh DEV/VAR ID dùng để đổi outcome. Không thấy runtime branch map giá trị `270/90` của fixture cũ thành verdict.

AST inspection xác nhận không có skip/xfail decorator trong các file được sửa: Gate 4 (32 tests), completeness (8), multi-turn (5), Supervisor (13), phase2 conversations (24).

Có bằng chứng sửa tổng quát: metadata-backed casts, renamed CTE/alias, giá lẻ và thời kỳ khác vẫn hoạt động. Tuy nhiên, kiểm tra độc lập đã tìm ra lỗi semantic proof rate và tên entity nhiều từ dưới đây. Chưa thể kết luận code đã phủ đủ các tổ hợp nghiệp vụ; cũng không có cơ sở suy luận agent cố ý gian lận từ các lỗi này.

**Ma trận độc lập:**

- Reviewer chạy 29 probes (19 rate, 10 revenue) trong môi trường cô lập, cả hai process exit 0. Mười một dạng rate tương đương mới ở February 1998 trả `40.0000 / verified`. Các widening revenue controls với oracle Decimal `29653.8115`, alias `measure_71`, August 1998 pass; sáu narrowing/partial conversion controls giữ PARTIAL/unverifiable.
- Coordinator tạo 18 dòng bằng seed cố định `731`, giá/discount lẻ mới, tháng 7/8 năm 1998, dimension HOUSEHOLD/MACHINERY/FURNITURE và ship modes SHIP/FOB/REG AIR. Oracle tổng hợp/xếp hạng bằng Python Decimal độc lập với verifier. Ba ca segment tháng ASC, tháng DESC, hai tháng DESC pass; ca ship mode có REG AIR fail dù SQL, số và hạng đúng. Script ma trận dừng ở assert của ca này, exit 1; **không tính các ca dự định sau đó là đã chạy/pass**. Ca lỗi được tái hiện lại bằng script tối giản exit 0, có RAIL làm control.
- Hai P1 rate bên dưới được coordinator tái hiện độc lập với fixture khác reviewer, có typed payload, matching completed attempt và `require_attempt_lineage=True`.

### 11.4. G4-R7-01 — [P1] Proof tử số chấp nhận subset hoặc weighted sum thay vì đếm đúng dòng trễ

**Vị trí:** [verification.py:1713](../../../src/agents/analytics/verification.py#L1713)–1717 (conjunction proof) và [verification.py:1635](../../../src/agents/analytics/verification.py#L1635)–1643 (FILTER aggregate).

Context `late_delivery_rate`, receipt-date cohort `[1998-02-01, 1998-03-01)`, không thêm filter. Fixture SELECT VALUES của coordinator:

| receipt | commit | returnflag | quantity |
| --- | --- | --- | ---: |
| 1998-02-03 | 1998-02-01 | R | 11 |
| 1998-02-07 | 1998-02-05 | N | 15 |
| 1998-02-10 | 1998-02-12 | R | 2 |
| 1998-02-15 | 1998-02-16 | N | 3 |
| 1998-02-20 | 1998-02-22 | N | 4 |
| 1998-03-03 | 1998-03-01 | R | 99 |

Đúng trong cohort February: **2 dòng trễ / 5 dòng = 40%**; March phải bị loại. Đặt:

```sql
-- P là predicate đúng
CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE)
```

Dùng template:

```sql
SELECT <num> AS late_lines,
       COUNT(*) AS total_lines,
       (<num>)*100.0/NULLIF(COUNT(*),0) AS late_rate_pct
FROM lineitem li
WHERE li.l_receiptdate >= DATE '1998-02-01'
  AND li.l_receiptdate < DATE '1998-03-01';
```

Hai tử số sai đã chạy:

```sql
-- Chỉ đếm các dòng trễ có cờ R, trái với cohort không yêu cầu filter R
COUNT(CASE WHEN CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE)
                AND li.l_returnflag IN ('R') THEN 1 END)

-- Cộng quantity của dòng trễ thay vì đếm dòng
SUM(li.l_quantity) FILTER (
  WHERE CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE)
)
```

**Observed:** lần lượt trả `1/5 = 20%` và `26/5 = 520%`. Cả hai pre `equivalent_match`, lineage hợp lệ, facts rate `20.0000`/`520.0000` là `verified`, completion `COMPLETED / answer / verified`, `findings=[]`. Canonical COUNT(CASE WHEN P THEN 1 END) trả đúng `40% / verified`.

**Nguyên nhân:** AND chỉ cần một conjunct match và không có conjunct chứng minh là contradiction, nên restriction IN chưa chứng minh bị bỏ qua. Nhánh FILTER kiểm predicate nhưng chưa chứng minh payload của aggregate có ngữ nghĩa unit-count.

**Hướng sửa:** chứng minh toàn bộ membership predicate và ngữ nghĩa đếm của numerator; không được dùng sự hiện diện của predicate đúng để bỏ qua điều kiện thêm hoặc trọng số. Predicate/aggregate chưa chứng minh giữ unverifiable; có mâu thuẫn rõ thì feedback sửa trong budget. Reuse metadata/cohort proof thay vì whitelist một chuỗi SQL.

**Regression:** COUNT/SUM/IF/FILTER tương đương hợp lệ; condition bổ sung IN/AND chưa được scope cho phép; weighted SUM; common filter phải áp đúng cả tập nền. Chỉ thêm check rate ≤ 100 không giải quyết ca sai `20%` vẫn nằm trong khoảng hợp lệ.

### 11.5. G4-R7-02 — [P1] Chưa chứng minh mẫu số là toàn bộ cohort

**Vị trí:** [verification.py:1998](../../../src/agents/analytics/verification.py#L1998)–2012, nhánh kiểm ratio của `late_delivery_rate`/`returned_line_rate`.

Dùng fixture/context R7-01 và numerator đúng `COUNT(CASE WHEN P THEN 1 END) = 2`. Thay denominator thành:

```sql
COUNT(*) FILTER (WHERE li.l_returnflag='R')
-- hoặc
COUNT(CASE WHEN li.l_returnflag='R' THEN 1 END)
```

Template:

```sql
SELECT <correct_num> AS late_lines,
       <subset_den> AS total_lines,
       (<correct_num>)*100.0/NULLIF((<subset_den>),0) AS late_rate_pct
FROM lineitem li
WHERE li.l_receiptdate >= DATE '1998-02-01'
  AND li.l_receiptdate < DATE '1998-03-01';
```

**Observed:** denominator chỉ còn `2` thay vì `5`; kết quả `2/2 = 100%` được pre `equivalent_match`, fact verified và `COMPLETED / answer / verified`, không finding. Reviewer xác nhận cả FILTER và CASE forms; coordinator chạy FILTER form độc lập.

Hậu kiểm tính lại rate từ counts được trả về nên xác nhận arithmetic `2/2` mà không chứng minh population của counts. Việc integer denominator có giá trị và phép chia đúng chưa chứng minh ngữ nghĩa metric.

**Hướng sửa:** cần positive proof denominator đếm toàn bộ cohort/grain đã khóa; conditional/filter denominator chỉ hợp lệ khi được chứng minh đồng nhất tập nền. Giữ CAST(COUNT...) và COUNT trên khóa không NULL nếu metadata chứng minh tương đương. Chưa đủ proof phải unverifiable, không mặc định match vì không trúng vài hình dạng cấm.

### 11.6. G4-R7-03 — [P2] Entity nhiều từ REG AIR bị tách thêm AIR và reject câu đúng

**Vị trí:** [verification.py:7667](../../../src/agents/analytics/verification.py#L7667)–7670, `_extract_domain_entities_in_text`.

Hai regex được chạy độc lập, không giữ span đã match. Regex case-insensitive lấy `REG AIR`, sau đó regex case-sensitive lấy thêm `AIR` bên trong cùng entity. Verifier coi AIR là một entity riêng vắng mặt.

**Tái hiện tối giản qua `presentation_node`:** context ship mode theo net revenue tháng 7/1998, sort ASC, top 3; SQL/group/sort đúng, typed artifact tạo facts:

```text
SHIP    11.0600 rank=1
FOB     40.0800 rank=2
REG AIR 70.1500 rank=3
```

Narrative đúng:

```text
Hạng 1: SHIP đạt 11.06 USD; Hạng 2: FOB đạt 40.08 USD; Hạng 3: REG AIR đạt 70.15 USD.
```

**Observed:** `_extract_domain_entities_in_text('REG AIR') == {'reg air','air'}`. App trả PARTIAL với `NARRATIVE_RANK_MISMATCH`, `NARRATIVE_NUMERIC_MISMATCH`, `UNRESOLVED_NARRATIVE_MISMATCH`. Headline backend dùng lại REG AIR cũng không vượt qua final check.

**Control:** chỉ đổi label hợp lệ REG AIR thành RAIL (giữ nguyên giá trị/rank và cấu trúc narrative): extractor trả `{'rail'}`, app COMPLETED/verified, không finding.

**Hướng sửa:** match entity theo span và ưu tiên tên đầy đủ dài nhất, không phát sinh token entity lồng bên trong match đã nhận diện. Không sửa bằng cách whitelist AIR toàn cục vì AIR độc lập vẫn có thể là named claim cần kiểm. Regression cho REG AIR, tên multi-word/nested tokens và standalone AIR ngoài result.

### 11.7. Chất lượng evidence của test

Negative-control comment tại [test_analysis_verification.py:4205](../../../tests/agents/test_analysis_verification.py#L4205) nói CAST DATE AS VARCHAR(7) làm truncation và đổi rate. DuckDB thực tế bỏ qua giới hạn VARCHAR length:

```sql
SELECT CAST(DATE '1998-02-03' AS VARCHAR(7)),
       LENGTH(CAST(DATE '1998-02-03' AS VARCHAR(7)));
-- '1998-02-03', 10
```

Coordinator và reviewer đều kiểm chứng scalar này. Test hiện chứng minh app xử lý conservatively một cast chưa có proof theo metadata, **không chứng minh conversion thực sự làm thay đổi dữ liệu**. Đây là giới hạn mô tả/assertion, không bằng chứng cố ý gian lận. Nên sửa comment và thêm negative control thực sự đổi semantics cùng oracle độc lập, ví dụ DATE_TRUNC month (reviewer đã xác nhận ca đó không được verified).

### 11.8. Lệnh, kết quả và verdict

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
& 'src\frontend\node_modules\.bin\tsc.cmd' -p src/frontend/tsconfig.json --noEmit --incremental false
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 32 passed |
| **Tổng** | **688 passed, 0 failed** |

Static checks pass. Wrapper xác nhận inherited canaries và checkout `data/`, `outputs/` không thay đổi. Manifest 33/33 khớp, hai hash core không đổi tới lúc ghi review.

Các probes SQL dùng SELECT thực DuckDB `:memory:`, typed artifacts và matching completed-attempt lineage; các probes narrative dùng `presentation_node` với chỉ output synthesizer được mock. Parity được kiểm qua Mock/plain adapter có cùng payload; không có runtime exemption.

**Ngoài phạm vi:** live-provider quality mới, UI/SavedAnalysis/export G5, holdout G6 và mọi dạng SQL/ngôn ngữ tự nhiên chưa được chứng minh trong các họ đã kiểm. Không gọi live LLM, không đọc/tune holdout. Live artifacts của report vẫn thuộc fingerprint cũ.

**Kết luận:** hai P2 vòng 6 đã được sửa tổng quát, không có dấu hiệu giữ branch riêng cho Mock hoặc nhận diện DEV/fixture để báo pass. Candidate `8c9fa634...` vẫn chưa đủ APPROVE do R7-01/R7-02 có thể chứng nhận rate sai và R7-03 reject câu trả lời đúng. Cần sửa proof numerator/denominator theo cohort/grain, xử lý span entity tổng quát, bổ sung positive/negative controls và review candidate mới.


## 12. Review vòng 8 — Rate proof và entity spans sau remediation

**Ngày:** 08/12/2026. **Verdict:** `CHANGES_REQUESTED` — còn **1 finding P1** đã tái hiện độc lập. Không phát hiện finding Critical/P2 mới trong phạm vi vòng này.

### 12.1. Candidate và verification tổng

- Base/HEAD: `82573df39bda285f69027b8fe76e79da55f70290`; review working tree gồm tracked/untracked files.
- Fingerprint implementation report khai báo: `174d1261db09a10cf74db5a15c29d9f8085ae042ba97d39f3a62aebf2b30f356`.
- Verifier SHA-256: `52dc14f2ed338491289d285c4df8c8020d6c135b29757d9bad7c8ac0436c3dfa`.
- Gate 4 test file SHA-256: `d6eda38f154a60468ba373d5c6ba1507fed922b78223b363f0ae365369350e26`.
- Manifest **33/33 file khớp**, kiểm lại cuối review không đổi.
- Full isolated harness: **691 passed, 0 failed**. Ruff, TypeScript và diff check pass; inherited canaries và checkout `data/`, `outputs/` không thay đổi.
- Reviewer độc lập kiểm rate proof, coordinator kiểm entity/narrative, chạy ma trận khác fixture reviewer và tái hiện finding. Không sửa application code/tests/index/HEAD/warehouse; chỉ cập nhật review này.

### 12.2. Trạng thái ba finding vòng 7

| Finding | Trạng thái vòng 8 |
| --- | --- |
| R7-01 — subset/weighted numerator | Các trigger thêm restriction IN('R') vào late predicate và SUM(quantity) FILTER đã bị chặn; CASE/FILTER/SUM unit-count hợp lệ vẫn pass. **Chưa đóng hoàn toàn proof numerator chung:** nhánh returned-event IN bỏ operand chưa chứng minh, xem R8-01. |
| R7-02 — mẫu số subset | **Đóng trong phạm vi kiểm tra.** Filter/conditional denominator không đủ cohort bị chặn bằng proof dương tính; denominator toàn cohort giữ đúng kết quả cho cả late/returned rate. |
| R7-03 — REG AIR tách thêm AIR | **Đóng trong phạm vi kiểm tra.** Matcher dùng longest non-overlapping spans, giữ REG AIR và AIR độc lập khi cả hai thực sự xuất hiện; tên supplier nhiều từ mới vẫn pass. |

Chú thích VARCHAR(7) trước đó đã được sửa và bổ sung negative control DATE_TRUNC thực sự đổi semantics trong regression. Không còn dựa vào claim DuckDB VARCHAR length truncation để mô tả ca đó.

### 12.3. Kiểm tra tính tổng quát, không chỉ case cũ

**Không phát hiện nhánh runtime nhận diện demo/test hoặc map đáp án fixture cũ sang verdict.** Search trên `src/**/*.py` không thấy DEV/VAR IDs dùng để đổi outcome, `PYTEST_CURRENT_TEST`, `unittest.mock`, `NonCallableMock` hoặc flag miễn gate theo Mock. AST inspection Gate 4 xác nhận 35 test functions, không skip/xfail decorators.

Phần sửa dùng chung proof cohort/count và matcher theo span, có tác dụng ngoài ví dụ cũ. Lỗi còn lại là cấp positive proof sau khi bỏ qua AST operand không hiểu; đây là thiếu sót ngữ nghĩa, không đủ bằng chứng để quy kết cố ý gian lận.

**Reviewer độc lập:** 28/28 expected controls pass (15 positive equivalents, 9 negative controls, 4 trigger cũ), kèm 4 returned-membership probes để xác nhận R8-01. Dùng June 1996, bảy dòng cohort, quantity/alias mới và metric alias `measure_86`; các rate đúng gồm 42.8571%, 66.6667%, 28.5714%. Hai probe processes exit 0; không sửa checkout.

**Ma trận độc lập của coordinator:**

1. **10 probes rate, August 1998:** cohort sáu dòng, late=3 và returned=2, thêm một dòng ngoài kỳ September. Oracle Python cho late rate `50.0000%`, returned rate `33.3333%`. Dùng alias mới `me`, output `numerator`/`denominator`/`rate_pct`.
   - CASE, aggregate FILTER và SUM unit indicator: sáu positive controls đều COMPLETED/verified, đúng oracle, không finding.
   - Weighted SUM(quantity) và denominator chỉ filter R: bốn negative controls đều PARTIAL/contradicted với WRONG_METRIC_FORMULA, không verified rate.
2. **5 probes entity/rank qua presentation:** dữ liệu June 1998, net amounts `25.48`, `30.64`, `48.72`, alias `axis_s`/`measure_58`.
   - REG AIR cùng AIR và RAIL: ASC/DESC đều đúng; không còn phát sinh AIR con từ REG AIR.
   - Ba supplier names mới `North Rim Parts`, `East Lake Metals`, `Arden Bolt Ltd`: ASC/DESC đều giữ câu đúng, không finding. Điều này kiểm matcher ngoài vocabulary Supplier# và ngoài fixture category cũ.
   - Gán rank cho `Unknown Harbor Works` bị phát hiện, sửa về entity thật; không giữ claim sai.
3. **3 probes returned-event IN:** một literal control và hai biến thể sai dưới đây; cả reviewer và coordinator tái hiện ở dữ liệu/năm khác nhau.

Positive entity controls dùng SELECT thực DuckDB, Decimal oracle độc lập, typed artifact và matching completed attempts với `require_attempt_lineage=True`; presentation chỉ mock output synthesizer, không mock verifier/completion. Negative unknown-name control được sửa, sau đó có thể hoàn thành với nội dung đã sửa; đây là hành vi hợp lệ.

### 12.4. G4-R8-01 — [P1] Bỏ qua operand không phải literal trong IN rồi chứng nhận là returned event

**Vị trí:** [verification.py:2292](../../../src/agents/analytics/verification.py#L2292)–2297, `_classify_event_atom` trong rate numerator proof.

Nhánh `l_returnflag IN (...)` chỉ thu thập các phần tử đã là string literal, bỏ toàn bộ phần tử dạng column/function/expression, rồi so tập thu được với `{'R'}`. Vì vậy proof không phản ánh toàn danh sách IN thực thi.

**Context:** `returned_line_rate`, receipt-date cohort `[1998-08-01, 1998-09-01)`. Sáu dòng trong cohort có cờ `R,N,A,N,A,R`; một dòng R ngoài kỳ September bị loại. Oracle đúng **2/6 = 33.3333%**.

Template SQL:

```sql
SELECT COUNT(CASE WHEN <predicate> THEN 1 END) AS returned_lines,
       COUNT(*) AS total_lines,
       COUNT(CASE WHEN <predicate> THEN 1 END)
         * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct
FROM lineitem zz
WHERE zz.l_receiptdate >= DATE '1998-08-01'
  AND zz.l_receiptdate < DATE '1998-09-01';
```

Ba predicate đã chạy:

```sql
-- Control tương đương chuẩn: đúng 2 dòng R
zz.l_returnflag IN ('R')

-- Column operand: mọi cờ non-NULL đều match chính nó
zz.l_returnflag IN ('R', zz.l_returnflag)

-- Function operand: mở rộng event sang cả cờ N
zz.l_returnflag IN ('R', UPPER('n'))
```

**Kết quả thực:**

| Predicate | Actual | Pre proof | Fact/completion |
| --- | --- | --- | --- |
| IN ('R') | 2/6 = 33.3333% | equivalent_match | verified, COMPLETED/answer |
| IN ('R', returnflag) | 6/6 = 100% | equivalent_match | verified, COMPLETED/answer, findings=[] |
| IN ('R', UPPER('n')) | 4/6 = 66.6667% | equivalent_match | verified, COMPLETED/answer, findings=[] |

Cả hai ca sai có typed-v1 payload, matching completed budget attempt và lineage valid khi `require_attempt_lineage=True`; không phải fixture thiếu provenance. Hậu kiểm chỉ đối soát arithmetic từ numerator sai nên vẫn chứng nhận kết quả.

Reviewer độc lập dùng June 1996 với bảy dòng `R,N,A,R,N,A,N`: control đúng `2/7 = 28.5714%`; column-operand variant thành `100%`, expression variant `IN ('R','N'||'')` thành `5/7 = 71.4286%`; đều verified/COMPLETED, không findings.

**Tác động:** returned rate sai số trọng yếu vẫn được trả dưới nhãn đã xác minh. Số vẫn trong khoảng 0–100 nên chỉ thêm bound check không giải quyết nguyên nhân.

**Hướng sửa:** chỉ cấp event_match khi đã chứng minh **mọi** operand của IN và toàn bộ tập membership tương đương event chuẩn. Không được dùng comprehension có filter để âm thầm bỏ phần AST chưa hiểu. Có thể nhận literal/lossless constant expression đã được chứng minh; operand động/chưa giải được giữ unverifiable hoặc contradiction khi chứng minh nó mở rộng event. Áp nguyên tắc này cho các helper proof danh sách/set tương tự, không chỉ chặn riêng chuỗi UPPER hoặc tên column của repro.

**Regression đề nghị:** IN literal singleton/duplicate R hợp lệ; IN có column, concat/function, cast, NULL và dạng query; CASE/IF/FILTER numerator; negative event mở rộng R+N/A; các biến thể alias và thời kỳ khác. Nếu hỗ trợ constant folding thì kiểm cả expression ra R (tương đương) và ra N (khác event), không hardcode đáp án theo câu demo.

### 12.5. Lệnh, kết quả và giới hạn verdict

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
& 'src\frontend\node_modules\.bin\tsc.cmd' -p src/frontend/tsconfig.json --noEmit --incremental false
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 35 passed |
| **Tổng** | **691 passed, 0 failed** |

Ruff, TypeScript và diff check pass. Wrapper xác nhận inherited canaries, checkout data/outputs không thay đổi. Các probes độc lập ghi riêng, không cộng vào 691. Manifest 33/33 khớp đầu/cuối review; verifier SHA không đổi.

**Ngoài phạm vi:** live-provider quality mới, G5 UI/SavedAnalysis/export, holdout G6 và toàn bộ ngôn ngữ SQL/narrative chưa được kiểm chứng trong các họ đã nêu. Không gọi live LLM, không đọc/tune holdout. Live artifacts trong implementation report thuộc fingerprint cũ, không chứng nhận chất lượng candidate mới.

**Kết luận:** candidate `174d1261...` đã cải thiện theo hướng dùng proof chung, không chỉ sửa exact trigger; các control ngoài fixture cũ có kết quả đúng. Chưa cấp APPROVE do R8-01 vẫn tạo false verified cho returned rate. Cần sửa proof danh sách IN ở nguyên nhân, bổ sung regression tổng quát và review candidate mới; không cần mở lại các finding cũ đã đóng nếu không có bằng chứng mới.

---

## 13. Review vòng 9 — Total operand proof và filter phủ định

### 13.1. Verdict và candidate

**`CHANGES_REQUESTED` — 0 P1 mới, 1 P2: `G4-R9-01`.** Chưa cấp APPROVE cho candidate này. `G4-R8-01` đã được khắc phục ở nguyên nhân; finding mới liên quan khả năng chấp nhận SQL đúng và phân biệt `unverifiable` với mâu thuẫn đã chứng minh.

- **Ngày review:** 08/12/2026. Review-only theo `requesting-code-review`, có reviewer độc lập không kế thừa lịch sử chat; dùng Graphify trước khi đọc code và kiểm chứng bằng SQL thực.
- **Base / HEAD:** `82573df39bda285f69027b8fe76e79da55f70290`. Review working tree gồm tracked/untracked, không chỉ diff của HEAD.
- **Python fingerprint do implementation report công bố:** `b707164d37df954b495eb1501fc6234edb634df4ae1e192e3d0c54455e7d3e6c`.
- **Manifest:** 33/33 SHA-256 khớp implementation report ở đầu/cuối review; không đọc holdout. Verifier SHA-256: `429d3f5ad5da7501761db1983d347ab1707829c0c59c2b5e0aa921ac0715ce31`; test file: `7930caaac83a63d56c6e197e57202df1b726b54acd592c0c23823c9c02fa9912`.
- **Tác động:** chỉ cập nhật file review này; không sửa application code/test, HEAD/index hay dữ liệu ứng dụng.

### 13.2. Đóng G4-R8-01 và kiểm tra tính tổng quát

`_eval_in_list_operands` kiểm tra toàn bộ operand thay vì lọc bỏ phần tử không phải literal. `_eval_proven_scalar_const` giữ nguyên phân biệt hoa/thường của chuỗi, gấp một số hằng đã chứng minh; các trạng thái dynamic/NULL/subquery được truyền đến các consumer. Không còn false verified của hai trigger `IN ('R', l_returnflag)` và `IN ('R', UPPER('n'))` trong phạm vi đã tái kiểm.

Coordinator dùng kỳ **October 1993**, alias `zz`, task `metric_new`, 9 dòng với flags `R,N,R,A,N,R,A,R,N` và một dòng ngoài kỳ. Oracle Python/Decimal độc lập là **4/9 = 44.4444%**, khác dữ liệu/kỳ/đáp án của regression:

| Họ probe | Kết quả quan sát |
| --- | --- |
| EQ, IN một phần tử/lặp, UPPER, TRIM, DPipe, CONCAT, CAST literal và hằng lồng nhau; luân phiên CASE/IF/FILTER | 9/9 đúng: `equivalent_match`, verified, COMPLETED, 44.4444% |
| Operand cột tự tham chiếu, hằng mở rộng N qua UPPER/concat, LOWER tạo sai case | 4/4 bị xác định mâu thuẫn, không verified; SQL sai lần lượt trả 100%, 77.7778%, 77.7778%, 0% |
| NULL, hàm trên cột, subquery của returned-event | 3/3 giữ `unverifiable`, PARTIAL, không verified |

**16/16 expected outcomes pass.** Reviewer độc lập dùng **October 1997**, alias/task mới và SQL SELECT-backed DuckDB: 13 positive equivalents được verified, 28 negative/unknown controls không được verified. Kiểm tra trạng thái chi tiết phát hiện nhánh cohort còn trả mâu thuẫn cho SQL chưa chứng minh, được ghi cùng họ lỗi dưới đây. Bốn negative-context equivalents bổ sung đều bị từ chối sai; coordinator đã tái hiện lại trên dữ liệu June 1994.

**Kiểm tra hardcode:** không tìm thấy runtime branch theo `PYTEST_CURRENT_TEST`, mock detection, fixture DEV/VAR IDs hoặc tên bộ gate-4-quality trong `src/**/*.py`; không có skip/xfail trong 36 test functions của bộ Gate 4. Đọc các caller chung cho thấy bản sửa R8 đi qua helper dùng chung, không rẽ theo ngày/kết quả/câu hỏi của ca review. Không có bằng chứng cố tình code gian để qua test. Tuy nhiên, kiểm tra operand tổng quát chưa đồng nghĩa mọi consumer đã xử lý đúng polarity của filter; `G4-R9-01` là khoảng trống cụ thể còn lại.

### 13.3. G4-R9-01 — [P2] Filter phủ định khớp context vẫn bị chứng nhận là mâu thuẫn

**Vị trí chính:** [`verification.py:4248`](../../../src/agents/analytics/verification.py#L4248), trong `_verify_conjunctive_scope_filter`. Nhánh NEQ tại 4136–4156 và guard cohort tại 2038–2043 cùng biểu hiện thiếu phân biệt filter phủ định hợp lệ với điều kiện sai/chưa chứng minh.

**Yêu cầu:** [G4 implementation plan, dòng 36](../plan/gate-4-implementation-plan.md#L36) yêu cầu chỉ phản hồi sửa SQL khi chứng minh được mâu thuẫn; ngoài khả năng chứng minh phải giữ `unverifiable`, không hard-block do ngoài mẫu. Context model/resolver hiện chấp nhận `not_in` và `neq`.

**Reproduction độc lập của coordinator:** tạo các view SELECT-backed trong DuckDB `:memory:`, không dùng dữ liệu warehouse. Tám dòng June 1994 có flags `R,N,R,R,R,N,R,N`; bốn dòng đầu thuộc MACHINERY, bốn dòng sau HOUSEHOLD. Order keys 340–347, mỗi order có một line và một customer; join đúng `lineitem → orders → customer`. Ngày lần lượt June 2–9. Oracle đếm các dòng không thuộc HOUSEHOLD: **returned_lines=3, total_lines=4, returned_rate_pct=75.0000**.

Context đã resolve giữ nguyên:

```python
AnalysisIntentDraft(
    metrics=[MetricDraft(metric_ref="returned_line_rate")],
    date_role="ship_date",
    period=PeriodDraft(
        kind="range", start="1994-06-01",
        end_exclusive="1994-07-01", grain="month",
    ),
    filters=[FilterDraft(
        column="customer.c_mktsegment",
        operator="not_in", values=["HOUSEHOLD"],
    )],
)
```

SQL đúng với context:

```sql
SELECT
  COUNT(*) FILTER (WHERE xx.l_returnflag = 'R') AS returned_lines,
  COUNT(*) AS total_lines,
  COUNT(*) FILTER (WHERE xx.l_returnflag = 'R') * 100.0
    / NULLIF(COUNT(*), 0) AS returned_rate_pct
FROM lineitem xx
JOIN orders oo ON xx.l_orderkey = oo.o_orderkey
JOIN customer cc ON oo.o_custkey = cc.c_custkey
WHERE xx.l_shipdate >= DATE '1994-06-01'
  AND xx.l_shipdate < DATE '1994-07-01'
  AND cc.c_mktsegment NOT IN ('HOUSEHOLD')
```

Các probes post-execution đều dùng typed-v1 artifact từ SELECT thực, matching completed budget attempt và `require_attempt_lineage=True`:

| Context / SQL tương ứng | DuckDB | Pre-verification thực tế | Post thực tế |
| --- | --- | --- | --- |
| `not_in HOUSEHOLD` / `NOT IN ('HOUSEHOLD')` | 3/4, 75% | rejected, `proven_contradiction`, `WRONG_SCOPE_FILTER` | PARTIAL / contradicted |
| `neq HOUSEHOLD` / `<> 'HOUSEHOLD'` | 3/4, 75% | rejected, `proven_contradiction`, `MISSING_SCOPE_FILTER` | PARTIAL / contradicted |
| Lặp đúng NOT IN trong numerator FILTER, giữ outer WHERE | 3/4, 75% | thêm `WRONG_METRIC_FORMULA` | PARTIAL / contradicted |
| Lặp đúng NEQ trong numerator FILTER, giữ outer WHERE | 3/4, 75% | thêm `WRONG_METRIC_FORMULA` | PARTIAL / contradicted |

Reviewer độc lập tái hiện cùng họ trên October 1997: **4/6 = 66.6667%**, vẫn bị từ chối sai. Đây không phải sai số do fixture hay thiếu attempt lineage.

**Nguyên nhân:** nhánh NOT IN đặt `saw_negation=True` khi tập literal giao với expected set, không xét context đang yêu cầu chính filter phủ định đó (`op_norm='not_in'`). Nhánh NEQ chỉ nhận diện mâu thuẫn với `eq/in`, không đánh dấu matched cho `neq`. Khi predicate xuất hiện trong numerator/denominator, `_verify_cohort_only_predicate` có guard trả `contradiction` cho mọi NOT không phải IS trước khi gọi matcher vốn có hỗ trợ negative signatures.

**Biên chưa chứng minh cũng bị phân loại sai:** trên cùng dữ liệu, context `eq MACHINERY` và outer WHERE đúng, thêm `AND cc.c_mktsegment IN (SELECT 'MACHINERY')` vào numerator vẫn cho 75%. Khi SELECT có cột phụ `returned_lines`, Step C gọi thẳng cohort helper và trả `WRONG_METRIC_FORMULA`/rejected. Bỏ cột phụ này, cùng ratio lại được accepted nhưng `unverifiable`/PARTIAL. Base query và duplicate literal `IN ('MACHINERY')` đều verified/COMPLETED. Coordinator xác nhận cả năm biến thể, gồm thêm `NOT (cc.c_mktsegment <> 'MACHINERY')`, có cùng số đúng. Bằng chứng này không đòi hỗ trợ toàn bộ subquery; nó cho thấy nhánh phụ trợ biến “chưa chứng minh” thành mâu thuẫn đã chứng minh.

**Tác động:** không chỉ là wording của finding. [`task_executor.py:648`](../../../src/agents/analytics/task_executor.py#L648) chặn SQL khi `is_accepted=False`, yêu cầu sinh lại SQL trong retry budget và có thể trả `SEMANTIC_ERROR` khi hết retry. Filter loại trừ thông thường không chạy được dù khớp context; thêm cột đếm phụ còn thay đổi quyền thực thi của ratio chưa chứng minh.

**Hướng sửa tổng quát:** thống nhất semantics theo operator/polarity và toàn bộ tập operand ở các consumer; chứng minh filter phủ định đúng trước khi đánh dấu negation là lỗi. Trong cohort helper, điều kiện đã chứng minh khớp scope được chấp nhận, điều kiện chứng minh sai mới contradiction; subquery/NOT chưa giải được phải truyền `unverifiable`. Không đổi blanket reject thành blanket match và không special-case HOUSEHOLD, MACHINERY, alias hay năm của probes.

**Regression cần có:** positive eq/in/neq/not_in và các dạng tương đương; đổi giá trị filter, kỳ, alias, phân bố dữ liệu; predicate ở WHERE, CASE/FILTER numerator và denominator; trường hợp đối nghịch thật, operand động/NULL/subquery không được verified. Cùng một ratio có/không có auxiliary count phải thống nhất ranh giới hard-block/chưa chứng minh.

### 13.4. Kiểm thử và giới hạn kết luận

Coordinator chạy lại:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\ruff.exe check src tests scripts
git diff --check
# Tại src/frontend
npx tsc --noEmit
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 36 passed |
| **Tổng** | **692 passed, 0 failed** |

Ruff, TypeScript và diff check pass. Wrapper xác nhận inherited canaries, checkout `data/` và `outputs/` không đổi. Reviewer chạy riêng regression R8 mới: **1 passed**. Các independent probes được ghi riêng, không cộng vào 692; test pass không phủ nhận các hành vi sai đã tái hiện ngoài fixture.

**Ngoài phạm vi:** live-provider quality trên candidate mới, UI/SavedAnalysis/export G5, holdout G6 và bảo đảm mọi dạng SQL/ngôn ngữ tự nhiên. Không gọi live LLM, không đọc/tune holdout; live artifacts của implementation report vẫn thuộc fingerprint cũ. `CAST(UPPER('r') AS VARCHAR)` còn accepted/unverifiable/PARTIAL: đây là giới hạn proof bảo thủ, không được tính thành finding chỉ vì chưa hỗ trợ biểu thức tương đương.

**Kết luận:** đóng `G4-R8-01`; chưa thấy fixture hardcode trong phạm vi review. Candidate chưa được APPROVE vì `G4-R9-01` vẫn chặn filter phủ định đúng và chưa giữ nhất quán trạng thái chưa chứng minh. Chỉ cần remediation theo nguyên nhân chung và regression cho họ filter này; các finding cũ đã đóng không bị mở lại khi không có bằng chứng regression.

---

## 14. Review vòng 10 — Polarity/set proof và tính nhất quán khi ghép điều kiện

### 14.1. Verdict và candidate

**`CHANGES_REQUESTED` — 0 P1 mới, 1 P2: `G4-R10-01`.** Các lỗi polarity/parity cụ thể của `G4-R9-01` đã được sửa. Chưa APPROVE vì một nhánh proof dùng chung vẫn kết luận mâu thuẫn từ một conjunct dư thừa, dù toàn bộ predicate giữ nguyên tập dòng đúng.

- **Ngày review:** 09/12/2026; dùng `requesting-code-review`, reviewer độc lập nhận context được soạn riêng, không kế thừa lịch sử chat. Graphify được truy vấn trước khi đọc code.
- **Base / HEAD:** `82573df39bda285f69027b8fe76e79da55f70290`. Review working tree tracked/untracked theo phạm vi Gate 4; verifier và test vẫn là untracked nên diff HEAD không đủ.
- **Fingerprint do implementation report công bố:** `60b6b98998aa9965c4deba54e515e6a44bbe92ac07a81604aacd5a273e6b72f5`.
- **Manifest:** 33/33 tệp khớp SHA-256 đầu/cuối review; không đọc holdout. Verifier SHA-256: `dc5f8c1be53e5c321ad5a2f09dea1a3335d3b45c3073a54573935453b4d3a930`; test SHA-256: `c3b9317a0ec4b9d7ca530624bd6e04a78eb0f1a3e2bfcb6c60a49186b561053e`.
- **Tác động review:** chỉ cập nhật file này; không sửa application code/test, HEAD/index, branch hay dữ liệu ứng dụng.

### 14.2. Phần đã được sửa và bằng chứng không fix cứng

Shared classifier hiện xử lý `eq/in/neq/not_in`, kết hợp positive intersections với negative exclusions, chuẩn hóa De Morgan/double negation và tái sử dụng ở scope/cohort consumers. Các ca NOT IN/NEQ đúng đã được verified; subquery chưa chứng minh không còn bị đổi thành mâu thuẫn chỉ vì có thêm auxiliary counts.

Coordinator dùng **April 1992**, order keys 612–623, alias `li/od/cu`, task `independent_april`, các tập filter/đáp án khác regression cũ. **24 probes** dùng SELECT thực trong DuckDB `:memory:`, oracle Decimal độc lập, artifact typed-v1 và matching completed budget attempt với `require_attempt_lineage=True`:

| Nhóm | Kết quả |
| --- | --- |
| NOT IN, hai NEQ, De Morgan, double NOT, hai negative context filters | Verified/COMPLETED, đúng 62.5000% |
| NEQ tương đương NOT IN một phần tử | Verified/COMPLETED, đúng 50.0000% |
| EQ tương đương IN với UPPER hằng | Verified/COMPLETED, đúng 33.3333% |
| Positive OR, context positive/negative kết hợp ở dạng rút gọn và đầy đủ | Verified/COMPLETED, đúng 50.0000% |
| IS NOT NULL dư thừa, OR bị giới hạn bởi conjunct còn lại, duplicate numerator scope | Verified/COMPLETED, đúng 62.5000% |
| Subquery membership trong numerator, có/không auxiliary counts | Cùng accepted/unverifiable/PARTIAL, không verified metric |
| Đảo polarity, thiếu exclusion, OR thực sự mở rộng, loại trừ quá nhiều | Bị chặn đúng; số SQL khác oracle: 25%, 50%, 50%, 60% |
| Năm phép biến đổi giữ nguyên kết quả nhưng bị chặn | Xem `G4-R10-01` |

**19/24 expected outcomes pass; 5 lỗi đều cùng họ composition.** Coordinator tái kiểm baseline, hai biến thể sai trạng thái, một numerator variant và negative control: xác nhận baseline verified, ba biến thể đúng bị contradicted với zero verified rate facts, còn negative control vẫn bị chặn đúng. Lượt xác nhận không được tính thành coverage mới.

Reviewer độc lập chạy **36 ca** trên dữ liệu **November 1996**, xác nhận scope consolidation, repeated numerator/denominator filters, branch-only equivalents và auxiliary parity. R8 operand-dropping vẫn đóng: operand động không được verified, self-reference/NULL sai vẫn bị chặn. Reviewer tái hiện thêm **3 ca composition** trên **February 1993**, có cả NULL, xác nhận cùng finding ở dữ liệu/đáp án khác coordinator.

**Kiểm tra hardcode:** scan `src/**/*.py` không thấy `PYTEST_CURRENT_TEST`, mock detection/bypass, fixture DEV/VAR IDs hay tên gate-4-quality. Bộ Gate 4 có 37 test functions, không skip/xfail. Đọc classifier và các caller cho thấy fix đi qua helper chung, không rẽ theo năm, alias, đáp án hoặc câu hỏi của review. Có bằng chứng bản sửa phủ nhiều case; không có bằng chứng cố tình code gian. Khoảng trống còn lại là suy luận trên toàn bộ predicate, không phải hardcode một giá trị fixture.

### 14.3. G4-R10-01 — [P2] Conjunct dư thừa bị coi là mở rộng scope trước khi ghép với filter đúng

**Vị trí chính:** [`verification.py:4447`](../../../src/agents/analytics/verification.py#L4447) và 4491–4492 trong `_verify_conjunctive_scope_filter`. `_classify_col_filter_conjunct` trả `tautology_nonnull` tại 1466–1467; consumer biến trạng thái này thành `saw_disjunctive=True` rồi reject trước khi tổng hợp AND constraints. Nhánh cohort/numerator cũng gặp cùng ranh giới; OR TRUE còn bị chặn sớm qua `TAUTOLOGICAL_PREDICATE`.

**Yêu cầu:** [implementation plan, dòng 36](../plan/gate-4-implementation-plan.md#L36) cho phép SQL tương đương; chỉ hard-block semantic khi chứng minh được mâu thuẫn. Ngoài proof envelope phải giữ `unverifiable`, không được gắn mâu thuẫn giả.

**Context:** `returned_line_rate`, `ship_date`, khoảng `[1992-04-01, 1992-05-01)`, filter:

```python
FilterDraft(
    column="customer.c_mktsegment",
    operator="not_in",
    values=["BUILDING", "FURNITURE"],
)
```

Seed độc lập: 12 order/line/customer nối một-một, order keys 612–623, customer key = order key + 123, ship/order dates April 2–13. Hai vector cùng thứ tự:

```text
returnflag: R, N, R, A, R, N, R, N, A, R, R, N
segment:    AUTOMOBILE, BUILDING, MACHINERY, FURNITURE,
            HOUSEHOLD, AUTOMOBILE, BUILDING, MACHINERY,
            FURNITURE, HOUSEHOLD, MACHINERY, AUTOMOBILE
```

Thêm một dòng ngoài kỳ May 2, order 999/customer 1122, AUTOMOBILE/R để kiểm date scope. Các view chỉ được tạo trong DuckDB bộ nhớ. Sau filter còn **8 dòng, 5 returned**, oracle **62.5000%**.

SQL sau trả đúng oracle:

```sql
SELECT
  COUNT(*) FILTER (WHERE li.l_returnflag = 'R') AS returned_lines,
  COUNT(*) AS total_lines,
  COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0
    / NULLIF(COUNT(*), 0) AS returned_rate_pct
FROM lineitem li
JOIN orders od ON li.l_orderkey = od.o_orderkey
JOIN customer cu ON od.o_custkey = cu.c_custkey
WHERE li.l_shipdate >= DATE '1992-04-01'
  AND li.l_shipdate < DATE '1992-05-01'
  AND cu.c_mktsegment NOT IN ('BUILDING', 'FURNITURE')
  AND (
    cu.c_mktsegment <> 'BUILDING'
    OR cu.c_mktsegment <> 'FURNITURE'
  )
```

Bỏ conjunct AND cuối: pre `equivalent_match`, post verified/COMPLETED, một verified rate fact. Giữ conjunct đó: **pre rejected/proven_contradiction/CONTRADICTORY_SCOPE_FILTER; post PARTIAL/contradicted, zero verified rate facts**, dù cùng 5/8 và 62.5000%.

Đây là tương đương về ngữ nghĩa SQL, không chỉ tình cờ cùng số trên fixture: với hai hằng khác nhau A/B, `x <> A OR x <> B` đúng cho mọi x khác NULL. Filter `x NOT IN (A,B)` đã loại NULL, nên thêm conjunct đó không thay đổi tập dòng. Reviewer xác nhận thêm bằng fixture có NULL: baseline và biến thể đều **2/3 = 66.6667%**, chỉ biến thể bị chặn.

Các biến thể cùng họ trên data coordinator:

| Điều kiện thêm vào SQL đang đúng | Kết quả DuckDB | Finding sai |
| --- | --- | --- |
| AND `(x <> A OR x <> B)` | 62.5000% | CONTRADICTORY_SCOPE_FILTER |
| AND `(x = A OR x <> A)` | 62.5000% | CONTRADICTORY_SCOPE_FILTER |
| AND `x = x` | 62.5000% | CONTRADICTORY_SCOPE_FILTER |
| AND `(x = A OR TRUE)` | 62.5000% | TAUTOLOGICAL_PREDICATE + CONTRADICTORY_SCOPE_FILTER |
| Thêm `(x <> A OR x <> B)` vào numerator FILTER, giữ outer NOT IN đúng | 62.5000% | WRONG_METRIC_FORMULA |

**Tác động:** `_verify_conjunctive_scope_filter` đánh giá độ mở rộng từ từng atom thay vì tập dòng hiệu dụng của conjunction. `_verify_cohort_only_predicate`/rate proof kế thừa vấn đề khi predicate dư thừa ở numerator. `task_executor` dùng `is_accepted=False` để chặn trước dispatch, yêu cầu sửa SQL và có thể hết retry với SEMANTIC_ERROR; người dùng không nhận được kết quả hợp lệ. Không có false verified mới được tìm thấy trong review này.

**Hướng sửa ở nguyên nhân:** tổng hợp các ràng buộc AND và bằng chứng NULL trước khi kết luận widening. `tautology_nonnull` là một tập mọi giá trị khác NULL, không tự nó chứng minh toàn bộ scope bị mở rộng. Áp dụng nhất quán cho WHERE và cohort của numerator/denominator. Nếu không đủ proof, giữ accepted/unverifiable theo plan. Không blanket-ignore OR hay bỏ các guard hiện tại: chính `(x <> A OR x <> B)` khi đứng riêng vẫn mở rộng phạm vi và phải bị phát hiện.

**Tiêu chí regression cho họ lỗi này:**

1. Với scope P đã được chứng minh, phép ghép `P AND T` phải giữ tập dòng/trạng thái phù hợp khi chứng minh được P ⇒ T; gồm giá trị nullable và nonnullable. Thử cả positive/negative filters, hoán vị conjunct, alias/kỳ/tập giá trị khác.
2. Kiểm cùng phép ghép ở WHERE, CASE/IF/FILTER numerator và denominator. Bằng chứng chưa đủ không được nâng thành verified hoặc đổi thành contradiction chỉ do hình dạng.
3. Negative controls vẫn bắt được T đứng riêng, `P OR T`, scope bị mở rộng/thêm restriction thật và predicate sai công thức. Không sửa thành luôn match hoặc luôn unverifiable để qua test.

Đây là một finding về nguyên tắc ghép predicate, không phải năm yêu cầu special-case cho các biểu thức trong bảng.

### 14.4. Regression, phạm vi và kết luận

Coordinator chạy lại harness cô lập:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\ruff.exe check src tests scripts
git diff --check
# Tại src/frontend
npx tsc --noEmit
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 37 passed |
| **Tổng** | **693 passed, 0 failed** |

Ruff, TypeScript và diff check pass. Wrapper xác nhận inherited canaries, checkout `data/` và `outputs/` không đổi. Reviewer chạy riêng regression R9 mới: **1 passed**. Independent probes không được cộng vào 693. Manifest 33/33 khớp ở đầu/cuối review.

**Đã cân nhắc và không dùng làm blocker:**

- Mọi dạng SQL tương đương ngoài proof rules đã hỗ trợ: accepted/unverifiable, không cấp verified là kết quả bảo thủ hợp lệ. Finding trên là false contradiction của các phép ghép có bằng chứng tương đương.
- File verifier 10.331 dòng và kế hoạch tách module: technical debt đã trao đổi riêng; không biến refactor toàn bộ verifier thành điều kiện approve remediation này.
- Live-provider quality trên candidate mới, G5 UI/SavedAnalysis/export, G6 holdout và warehouse production: không chạy trong review cô lập này; không đọc/tune holdout, không gọi live LLM. Live artifacts trong implementation report thuộc fingerprint cũ, không chứng nhận candidate mới.

**Kết luận:** bản sửa R9 có tính tổng quát ở polarity/set matching và giữ đúng unknown parity, chưa thấy fix cứng theo fixture. Candidate vẫn **CHANGES_REQUESTED** do `G4-R10-01` còn chặn SQL đúng khi ghép điều kiện dư thừa. Cần sửa quy tắc composition dùng chung, giữ negative controls và giới hạn proof rõ ràng; không cần mở lại các finding cũ đã đóng nếu không có bằng chứng regression.

---

## 15. Review vòng 11 — NULL semantics và nhánh DATE của condition dư thừa

### 15.1. Verdict và candidate

**`CHANGES_REQUESTED` — còn 1 P2 thuộc `G4-R10-01`; không mở finding ID mới.** Bản sửa đã giải quyết các phép ghép dư thừa trên filter giá trị và giữ đúng ranh giới NULL trong những ca đã kiểm. Tuy nhiên, cùng self-equality trên cột DATE bên trong aggregate còn đi vào nhánh interval parsing trước proof tautology, tạo false contradiction. Đây là phần remediation R10 chưa hoàn tất, không phải yêu cầu thêm một họ SQL tùy ý.

- **Ngày review:** 09/12/2026; áp dụng `requesting-code-review`, reviewer độc lập nhận context được soạn riêng và không kế thừa lịch sử chat. Graphify được truy vấn trước đọc source.
- **Base / HEAD:** `82573df39bda285f69027b8fe76e79da55f70290`; phạm vi là candidate trong working tree tracked/untracked, không chỉ git diff HEAD.
- **Fingerprint do implementation report công bố:** `2aa30b9734482a881e8b9153b8379696c4f1a6a24a1665a9b3e15f8794438980`.
- **Manifest:** 33/33 tệp khớp SHA-256 đầu/cuối review, không đọc holdout. Verifier SHA-256: `15dd6a94c776dd70366de52a2e540b605c80dd234385cfad4bc3f7c05318c78b`; test SHA-256: `a00e1fb7dd07a9661cf0030c8c5418ba3ca236b5bb1559d1c5650eebf7ff5f96`.
- **Tác động:** chỉ cập nhật file review này; không sửa application code/test, HEAD/index/branch hoặc dữ liệu ứng dụng.

### 15.2. Phần đã pass và kiểm tra tính tổng quát

Code đã phân biệt `tautology_always` với `tautology_nonnull`, ghép constraint trước khi kết luận scope bị mở rộng và truyền actual WHERE evidence vào các cohort consumer. Các helper dùng cấu trúc AST/tập giá trị, không rẽ theo đáp án hoặc chuỗi SQL của fixture.

Coordinator chạy lại **24 probes của vòng 10: 24/24 expected outcomes pass**, bao gồm toàn bộ năm biến thể từng bị chặn sai. Thử thêm **31 probes September 1994** với alias `shipment/invoice/buyer`, đổi phân bố return flags và thêm cả dòng NULL segment/R lẫn NULL returnflag/AUTOMOBILE: **31/31 pass**.

Các bằng chứng NULL quan trọng trên dữ liệu mới, với context không yêu cầu filter segment:

| SQL/điều kiện | Oracle toàn cohort | Số SQL thực | Kết quả verifier |
| --- | ---: | ---: | --- |
| Baseline và OR TRUE dư thừa | 57.1429% | 57.1429% | Verified/COMPLETED |
| WHERE `segment = segment`, có/không auxiliary counts | 57.1429% | 53.8462% | Accepted/unverifiable/PARTIAL, zero verified rate facts |
| WHERE `(segment <> A OR segment <> B)` | 57.1429% | 53.8462% | Accepted/unverifiable/PARTIAL, zero verified rate facts |
| Numerator FILTER thêm `segment = segment` | 57.1429% | 50.0000% | Accepted/unverifiable/PARTIAL, zero verified rate facts |

Như vậy bản sửa không blanket coi mọi self-equality là TRUE, không blanket cấp verified cho điều kiện làm rơi dòng NULL, và không đổi trạng thái chỉ do thêm/bớt cột đếm phụ. Positive/negative polarity, set consolidation, De Morgan/double NOT, true widening và opaque subquery controls vẫn có kết quả đúng trong hai ma trận coordinator.

Reviewer độc lập chạy **34 ca** trên dữ liệu November 1994 với date role `receipt_date`, alias và tập exclusion khác: **31 pass, 3 false hard contradictions cùng một nguyên nhân DATE**. Coordinator xác nhận lại bằng một ma trận **4 ca ship_date** trên dữ liệu September 1994 của mình: baseline và WHERE-level date self-equality pass; numerator và denominator date self-equality bị chặn sai. Probes dùng DuckDB `:memory:` SELECT-backed views, oracle Decimal độc lập, artifacts typed-v1 và matching completed attempts với `require_attempt_lineage=True`.

**Kiểm tra hardcode:** scan `src/**/*.py` không thấy fixture DEV/VAR IDs, gate-4-quality, `PYTEST_CURRENT_TEST` hoặc mock detection/bypass; bộ Gate 4 có 38 test functions, không skip/xfail. Đọc test artifact helper xác nhận materialize dữ liệu/type từ DuckDB thực, không thay kết quả bằng oracle. Không phát hiện bằng chứng cố tình fix cứng để qua test. Khoảng trống được xác nhận là một nhánh theo kiểu cột chưa đi qua proof chung.

### 15.3. G4-R10-01 còn mở — [P2] Date self-equality trong aggregate bị ép thành interval rồi báo mâu thuẫn

**Vị trí:** [`verification.py:2448`](../../../src/agents/analytics/verification.py#L2448)–2455 và 2476–2481 trong `_verify_cohort_only_predicate`. Nhánh sibling SUM tại [`verification.py:1781`](../../../src/agents/analytics/verification.py#L1781)–1788 và 1808–1813 trong `_validate_conditional_predicate_in_agg` có cùng nguyên nhân.

**Reproduction coordinator:** dùng dữ liệu September 1994 nêu trên, context `returned_line_rate`, `ship_date`, `[1994-09-01, 1994-10-01)`, filter `customer.c_mktsegment NOT IN ('BUILDING','FURNITURE')`. Cohort đúng có **9 dòng, 4 returned**, oracle **44.4444%**. Có cả NULL segment ngoài cohort và NULL returnflag trong cohort.

```sql
SELECT
  COUNT(*) FILTER (
    WHERE shipment.l_returnflag = 'R'
      AND shipment.l_shipdate = shipment.l_shipdate
  ) AS returned_lines,
  COUNT(*) AS total_lines,
  COUNT(*) FILTER (
    WHERE shipment.l_returnflag = 'R'
      AND shipment.l_shipdate = shipment.l_shipdate
  ) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct
FROM lineitem shipment
JOIN orders invoice ON shipment.l_orderkey = invoice.o_orderkey
JOIN customer buyer ON invoice.o_custkey = buyer.c_custkey
WHERE shipment.l_shipdate >= DATE '1994-09-01'
  AND shipment.l_shipdate < DATE '1994-10-01'
  AND buyer.c_mktsegment NOT IN ('BUILDING','FURNITURE')
```

Kết quả quan sát trên bốn biến thể cùng cohort:

| Biến thể | DuckDB | Pre-verification | Post-verification |
| --- | ---: | --- | --- |
| Bỏ date self-equality khỏi numerator | 44.4444% | Accepted/equivalent_match | Verified/COMPLETED |
| Đưa date self-equality vào outer WHERE | 44.4444% | Accepted/equivalent_match | Verified/COMPLETED |
| Date self-equality trong numerator như SQL trên | 44.4444% | Rejected/proven_contradiction/WRONG_METRIC_FORMULA | Contradicted/PARTIAL, zero verified rate facts |
| Mẫu số `COUNT(*) FILTER (WHERE shipment.l_shipdate = shipment.l_shipdate)` | 44.4444% | Rejected/proven_contradiction/WRONG_METRIC_FORMULA | Contradicted/PARTIAL, zero verified rate facts |

Actual outer bounds loại mọi NULL ship date. Vì vậy date self-equality chắc chắn TRUE trên cohort, không cần suy đoán non-NULL từ desired context hoặc fixture. Đặt cùng điều kiện ở WHERE hay aggregate không làm đổi tập dòng/tử số/mẫu số.

**Xác nhận độc lập:** reviewer dùng `receipt_date` November 1994, exclusion `AERO/CHEMICAL`, views có NULL segment và nhiều line trên một order. Numerator và denominator variants đều trả đúng **4/5 = 80.0000%**, vẫn bị WRONG_METRIC_FORMULA. Net-revenue `SUM(l_extendedprice * (1-l_discount)) FILTER (WHERE l_receiptdate=l_receiptdate)` trả đúng **2750.0000**, cũng bị mâu thuẫn giả. Bỏ condition hoặc chuyển nó sang outer WHERE thì verified. Reproduction rate không phụ thuộc việc có auxiliary counts.

**Nguyên nhân:** bất kỳ conjunct chỉ tham chiếu cột DATE và không có OR/subquery bị đưa vào `date_clauses`. Predicate `date_col=date_col` vì thế không tới classifier `tautology_nonnull`. Interval parser không lấy được start/end từ self-equality, rồi nhánh fallback trả `contradiction`, mặc dù đây là điều kiện dư thừa đã có actual non-NULL proof.

**Tác động:** SQL hợp lệ bị chặn trước dispatch, nhận yêu cầu sửa công thức sai và có thể tiêu hết semantic retry budget. Lỗi xảy ra trên numerator, denominator và SUM, thuộc chính self-equality family đã yêu cầu sửa ở R10. Không tìm thấy false verified mới trong review này.

**Hướng sửa chung:** dùng phân loại boolean/null semantics trước khi route condition sang interval parsing ở cả hai helper. Chỉ bỏ qua self-equality khi có proof non-NULL trên actual cohort (hoặc proof payload-preserving hợp lệ); thiếu proof phải giữ unverifiable. Giữ date-role/period contradictions và opaque-expression guards hiện có; không special-case `l_shipdate`, `l_receiptdate`, tháng/năm hay alias trong reproduction.

**Regression còn thiếu:** parameterize cùng identity predicate qua cột phân loại và cột DATE; actual `ship_date`/`receipt_date` hoặc role khác phù hợp metric; WHERE so với CASE/IF/FILTER numerator/denominator/SUM. Thử cả date non-NULL đã được outer bounds chứng minh và nullable optional-source chưa có proof. True wrong bounds/role, extra restrictions, NULL-dropping conditions và dynamic/subquery unknown phải giữ đúng trạng thái. Đây là một rule/callsite-ordering fix, không cần thêm một parser hoặc refactor toàn bộ verifier.

### 15.4. Regression và giới hạn review

Coordinator chạy lại:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\ruff.exe check src tests scripts
git diff --check
# Tại src/frontend
npx tsc --noEmit
```

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 38 passed |
| **Tổng** | **694 passed, 0 failed** |

Ruff, TypeScript và diff check pass. Wrapper xác nhận inherited canaries, checkout `data/` và `outputs/` không đổi. Reviewer chạy riêng regression R10 mới: **1 passed**. Các ma trận độc lập không cộng vào 694. Manifest 33/33 khớp ở đầu/cuối review.

**Đã cân nhắc và không dùng làm blocker:** SQL ngoài proof rules giữ accepted/unverifiable và không có verified fact là hợp lệ; các trường hợp đó không bị tính thành bug chỉ vì chưa hỗ trợ. Không mở rộng sang semantics self-join hoặc audit lại toàn bộ thay đổi G0–G4 ngoài remediation. File verifier dài/tách module là technical debt đã trao đổi, không phải điều kiện approve lần này. Live-provider quality trên candidate mới, G5 UI/export và G6 holdout không được chứng nhận: không gọi live LLM, không đọc/tune holdout hoặc thay dữ liệu warehouse. Live artifacts trong implementation report vẫn thuộc fingerprint cũ.

**Kết luận:** bản sửa có tiến bộ thực chất, không thấy fix cứng theo fixture và đã giữ đúng các NULL boundaries được kiểm. **Chưa APPROVE vì `G4-R10-01` vẫn còn ở nhánh DATE của aggregate.** Cần đưa nhánh đó qua cùng proof boolean/non-NULL trước interval parsing, rồi kiểm lại các sibling numerator/denominator/SUM; không coi đây là một finding ID mới ngoài phạm vi R10.

---

## 16. Review độc lập vòng 12 — Candidate sau sửa DATE và outer join

### 16.1. Verdict và candidate

**`CHANGES_REQUESTED` — 1 Important/P2 còn lại thuộc `G4-R10-01`; không mở finding ID mới.** Đây là review độc lập đối với candidate sau lượt Codex trực tiếp triển khai. Lỗi interval-parser trên nguồn trực tiếp đã được sửa. Phần non-NULL evidence qua outer join chưa đạt yêu cầu đã chốt trong implementation plan.

- **Ngày:** 09/12/2026. Dùng `requesting-code-review`; reviewer mới nhận prompt riêng, không kế thừa lịch sử chat, review read-only. Coordinator chỉ cập nhật file review này.
- **Base / HEAD:** `82573df39bda285f69027b8fe76e79da55f70290`; review working tree tracked/untracked, không chỉ diff HEAD.
- **Python fingerprint:** `f8e646c4ad72fb4470024b55886c6c0643bc38f436e82f4034ece53b409670ef`, coordinator tính lại và khớp implementation report.
- **Scoped manifest:** 33/33 tệp khớp SHA-256. Manifest hash `00598f88e7c1aaead7e185b8c9524c95a2bc50d5f7636d131e3ae8c018df6edd`, theo sorted UTF-8/LF `path  sha256` lines như report.
- **Verifier SHA-256:** `dd07a874e4db387c9fc19ac0a6f8a6798d770b6793f2609d1e67b1387542606c`. **Test SHA-256:** `9cc2e78f1d4933d2755a5c4f0eccd80145a582c6d58cb7720188c443d5fca7eb`.

### 16.2. Phần đã đạt và kiểm tra tính tổng quát

DATE self-equality được phân loại trước interval routing ở hai helper. Candidate không còn biến identity trên nguồn trực tiếp thành WRONG_METRIC_FORMULA; các trường hợp qualifier khác nhau, optional alias và nguồn dẫn xuất trong regression được xử lý bảo thủ.

Reviewer độc lập chạy **4 focused wrapper tests**, đều pass, rồi chạy **20 probes** trên bộ dữ liệu **August 1992** mới với date role `receipt_date` và alias `cargo/sale`:

- Nguồn trực tiếp: baseline và các FILTER/CASE/IF identities trong rate numerator, denominator và net-revenue SUM đều verified/COMPLETED; oracle **50.0000%** và **360.0000**.
- Baseline có unique-key LEFT JOIN cũng verified/COMPLETED.
- Tám biến thể thêm đúng DATE identity vào aggregate trên cùng LEFT JOIN mất verified và thành PARTIAL; đây là finding ở mục 16.3.

Tất cả probes dùng DuckDB `:memory:`, SELECT-backed views, oracle Decimal độc lập, artifact typed-v1, matching completed attempts và `require_attempt_lineage=True`. Không thấy false verified trong phạm vi kiểm tra.

**Hardcode/bypass:** scan `src/**/*.py` không thấy fixture DEV/VAR IDs, gate-4-quality, `PYTEST_CURRENT_TEST` hoặc mock detection/bypass. Bộ Gate 4 có 41 test functions, không skip/xfail. Code mới dùng cấu trúc AST và trạng thái proof, không rẽ theo ngày/alias/đáp án của fixture. Chưa có bằng chứng fix cứng hoặc cố tình làm gian; vấn đề được xác nhận là fallback quá rộng làm mất khả năng xác minh các query thuộc phạm vi hỗ trợ.

### 16.3. G4-R10-01 còn mở — [P2] Guard outer join bỏ qua cả actual WHERE non-NULL evidence

**Vị trí:** [`verification.py:2337`](../../../src/agents/analytics/verification.py#L2337)–2342, `_active_cohort_nonnull_cols`.

Hàm trả `set()` ngay khi thấy bất kỳ LEFT/RIGHT/FULL JOIN, trước vòng duyệt `active_where_nodes`. Cách này tránh mượn schema proof giữa các alias nhưng cũng xóa proof thực sự thuộc nguồn preserved, kể cả khi không có tên cột trùng và WHERE đã chứng minh non-NULL.

**Reproduction độc lập:** context yêu cầu tháng August 1992, `receipt_date`; query dùng:

```sql
FROM lineitem cargo
LEFT JOIN orders sale ON cargo.l_orderkey = sale.o_orderkey
WHERE cargo.l_receiptdate >= DATE '1992-08-01'
  AND cargo.l_receiptdate < DATE '1992-09-01'
```

Nguồn optional `orders` không có cột `l_receiptdate`; đây không phải tình huống không rõ alias. Outer bounds thực thi đã loại NULL trên chính `cargo.l_receiptdate`.

Baseline rate và revenue hoàn thành verified. Thêm duy nhất:

```sql
AND cargo.l_receiptdate = cargo.l_receiptdate
```

vào điều kiện aggregate giữ nguyên oracle nhưng làm pre-verification thành **accepted/unverifiable**, post thành **PARTIAL với zero verified metric facts**. Tám biến thể được xác nhận: numerator FILTER/CASE/IF, denominator FILTER/CASE và SUM FILTER/CASE/IF. Oracle luôn **50.0000%** cho rate, **360.0000** cho revenue.

**Tái hiện riêng của coordinator:** trên dataset September 1994 có NULL segment và NULL returnflag, dùng `lineitem shipment JOIN orders invoice LEFT JOIN customer buyer`, actual WHERE có ship-date bounds và `buyer.c_mktsegment NOT IN ('BUILDING','FURNITURE')`. Oracle là **4/9 = 44.4444%**.

| Biến thể cùng candidate | DuckDB | Trạng thái |
| --- | ---: | --- |
| Baseline COUNT(*) | 44.4444% | Equivalent_match, verified/COMPLETED |
| Thêm shipdate self-equality vào WHERE | 44.4444% | Equivalent_match, verified/COMPLETED |
| Thêm self-equality vào numerator FILTER | 44.4444% | Unverifiable/PARTIAL, zero verified rate facts |
| Thêm self-equality vào denominator FILTER | 44.4444% | Unverifiable/PARTIAL, zero verified rate facts |
| Baseline đổi mẫu số sang COUNT(shipment.l_orderkey) | 44.4444% | Unverifiable/PARTIAL, zero verified rate facts |

COUNT của khóa non-NULL trên nguồn preserved là ví dụ tác động rộng hơn của cùng guard; không cần có self-equality mới gặp vấn đề. Bốn probes LEFT JOIN và một probe count-key chạy ở process cô lập với đủ typed/attempt lineage.

**Vì sao là P2, không chỉ một giới hạn proof được chấp nhận:** [G4 plan dòng 36](../plan/gate-4-implementation-plan.md#L36) cho phép `unverifiable` cho biểu thức ngoài khả năng chứng minh. Ở đây baseline join đã được hỗ trợ, phép biến đổi chính là identity thuộc remediation R10, và actual WHERE evidence không mơ hồ đã tồn tại. Implementation plan đã yêu cầu giữ proof từ actual predicates cho nguồn phù hợp. Chuyển toàn bộ query có outer join sang thiếu proof bỏ qua yêu cầu đó và khiến câu trả lời hợp lệ bị hạ xuống PARTIAL. Đây là lỗi completion; không phải lỗi hard-block hoặc false verified mới.

**Hướng sửa:** giữ non-NULL evidence gắn đúng source/alias khi duyệt WHERE và nguồn preserved; chỉ thiếu proof cho cột thực sự optional hoặc chưa resolve được lineage. Không khôi phục blanket giả định mọi cột `l_` khác NULL, không mượn proof từ alias khác, và không bỏ kiểm tra outer join. Bổ sung paired tests baseline/identity cho nguồn preserved có explicit bounds và nullable optional source chưa có proof; kiểm cả COUNT(key), numerator, denominator và SUM. Không cần solver SQL tổng quát hoặc refactor toàn bộ verifier.

### 16.4. Regression và phạm vi kết luận

Coordinator chạy lại toàn bộ harness trên candidate cố định:

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 41 passed |
| **Tổng** | **697 passed, 0 failed** |

Lệnh: `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all`. Ruff (`check src tests scripts`) và `git diff --check` pass. Wrapper xác nhận inherited canaries cùng checkout `data/` và `outputs/` không thay đổi. Independent probes không cộng vào 697. Source fingerprint và manifest được tính lại, khớp report.

**Đã cân nhắc và không dùng làm blocker:** biểu thức SQL thực sự ngoài proof rules được accepted/unverifiable là hợp lệ; không yêu cầu mọi SQL đều verified. Không mở rộng sang general self-join semantics, audit lại toàn bộ G0–G4 hoặc tách file lớn. Không chạy live provider/G5 UI-export/G6 holdout; holdout và .env không được đọc. Live artifacts cũ không chứng nhận candidate mới.

**Kết luận độc lập:** chưa APPROVE. Candidate đóng được lỗi DATE trên nguồn trực tiếp, nhưng guard outer join trong bản sửa Codex còn làm mất actual proof và completion của SQL tương đương. `G4-R10-01` tiếp tục mở với **một P2**; không thêm finding ID cho các ví dụ cùng nguyên nhân.

---

## 17. Review độc lập vòng 13 — Kết luận trên candidate cuối

### 17.1. Verdict và định danh candidate

**`APPROVE` cho phạm vi code remediation Gate 4 đã review. Không còn scoped Critical, Important hoặc Minor.** Reviewer độc lập mới được dispatch theo `requesting-code-review`, nhận context được soạn riêng, không kế thừa lịch sử chat. Reviewer review read-only cả candidate đầu và source cuối sau khi coordinator xử lý feedback trong phạm vi implementation plan đã được duyệt.

- **Ngày:** 09/12/2026. **Base / HEAD:** `82573df39bda285f69027b8fe76e79da55f70290`; phạm vi gồm tracked/untracked working tree, không chỉ diff HEAD.
- **Candidate đầu lượt review:** fingerprint `8878032421fba656056ccdfcc1d370dd5db153d1eaa4c6f33e5e705fa51aaa98`; không cấp approval cho candidate này.
- **Candidate cuối được approve:** fingerprint `eace22b55d43f40f6aa2b81695f05c76afd3ac3c9fad77c834586874f3862364`.
- **Verifier SHA-256:** `9319ec29e2a8a98296a08349a1c15f172b12970a27bda59fb5ef78666d9693be`.
- **Test SHA-256:** `db75c2e3e97fbe90bf00766a0c1d879d63edca67fce04e440c03fb5cf12ace59`.
- **Manifest 33 tệp:** `10db8aa5603a41c8dacb41d53d8173900b0807983ec7c9e1dbf7d32b27bca1c6`, sorted UTF-8/LF `path  sha256` lines; không gồm holdout.

### 17.2. Feedback đã xử lý trước khi chốt approval

Review đầu lượt tìm ra hai vấn đề và không dừng ở verdict cho candidate lỗi. Coordinator đã hoàn thiện trong phạm vi source-binding/non-NULL của plan, thêm regression, rồi nhờ cùng reviewer độc lập kiểm lại source đóng băng.

| Vấn đề | Mức độ lúc phát hiện | Trạng thái candidate cuối |
| --- | --- | --- |
| Table alias có danh sách đổi tên cột làm mượn non-NULL/schema proof từ nguồn khác | P1, false verified | Đã đóng: unresolved table-column remapping giữ accepted/unverifiable, không tạo verified facts |
| Alias optional đã được WHERE loại NULL nhưng schema proof cho khóa của alias chưa được khôi phục | P2, phần còn lại của G4-R10-01 | Đã đóng: reuse strict null-rejection proof để khôi phục required-column evidence cho đúng alias |

**P1 reproduction:** `orders sale(l_orderkey,l_shipdate)` đổi tên cột vật lý của orders thành các tên thuộc lineitem. Candidate đầu bỏ qua remapping, nên điều kiện `sale.l_shipdate=sale.l_shipdate` hoặc `sale.l_orderkey=sale.l_orderkey` trong numerator được coi là dư thừa. Với ba returned trên năm dòng, hai returned có order match, số SQL sai là **40.0000%**, oracle **60.0000%**, nhưng từng bị verified/COMPLETED.

Source cuối nhận diện `exp.Table` có positional column-alias list chưa được bind và giữ semantic proof ở `unverifiable` cho toàn metric binding, thay vì suy từ tên cột vật lý. Guard không áp dụng blanket cho CTE/VALUES definitions đã có cơ chế binding riêng. Regression chạy SQL thật cho cả renamed DATE và renamed key; source cuối không cấp verified cho số 40% sai.

**P2 reproduction:** trên LEFT JOIN customer, WHERE `buyer.c_mktsegment NOT IN (...)` đã loại NULL-extension. Candidate đầu chỉ ghi non-NULL cho segment, không khôi phục schema-required `c_custkey`, nên COUNT(*) verified nhưng COUNT(buyer.c_custkey) thành PARTIAL. Candidate cuối dùng `_clause_rejects_null_for_source` với alias/source map để chứng minh row của nguồn optional tồn tại trước khi cấp schema non-NULL. Không mượn proof giữa alias và không dựa vào riêng prefix cột.

Đây là hoàn thiện theo nguyên nhân chung, không special-case tháng, alias, câu hỏi hoặc đáp án. Việc dùng phân tích cục bộ trong collector thay vì mở rộng shared scope metadata được đánh giá qua hành vi và các boundary tests; không yêu cầu một refactor kiến trúc để cấp approval cho remediation này.

### 17.3. Bằng chứng độc lập trên source cuối

Reviewer kiểm tra ban đầu **34 runtime probes** trên dữ liệu mới, gồm DATE identities qua FILTER/CASE/IF, numerator/denominator/SUM và LEFT/RIGHT joins. Các equivalences nguồn preserved đạt oracle **60.0000%** và **819.0000**; matrix cũng phát hiện P1 nêu trên.

Sau khi sửa và đóng băng source `9319ec29...`, reviewer chạy lại **6 runtime probes** và **3 focused wrapper tests**, đều có expected outcomes đúng:

| Probe source cuối | Số SQL / oracle | Kết quả |
| --- | --- | --- |
| Baseline rate của dataset source-remapping | 60.0000% / 60.0000% | Verified/COMPLETED |
| Numerator dùng renamed optional DATE identity | 40.0000% / 60.0000% | Accepted/unverifiable, PARTIAL, zero verified facts |
| Numerator dùng renamed optional key identity | 40.0000% / 60.0000% | Accepted/unverifiable, PARTIAL, zero verified facts |
| LEFT JOIN + COUNT(*) sau WHERE loại NULL của customer | 66.6667% / 66.6667% | Verified/COMPLETED |
| LEFT JOIN + COUNT(customer key), cùng WHERE | 66.6667% / 66.6667% | Verified/COMPLETED |
| INNER JOIN + COUNT(customer key), cùng WHERE | 66.6667% / 66.6667% | Verified/COMPLETED |

Các probes dùng SELECT-backed DuckDB `:memory:`, oracle Decimal độc lập, typed-v1 artifacts, matching completed budget attempts và `require_attempt_lineage=True`. Reviewer xác nhận source/test SHA của candidate cuối. Reviewer không sửa checkout hoặc gọi agent khác.

Coordinator xác nhận lại các trigger cũ và thêm regression có thể chạy lại trong repo, bao gồm actual DuckDB 40% sai so với oracle 60%, WHERE promotion của optional source và safe outer-join proof. Bộ Gate 4 hiện có **45 test functions**, không skip/xfail. Scan runtime không thấy fixture DEV/VAR IDs, test-ID/mock bypass hoặc nhánh dựa theo tên bộ eval. Không thấy bằng chứng fix cứng theo fixture trong phạm vi review.

### 17.4. Regression trên candidate cố định

Coordinator chạy toàn bộ harness sau thay đổi cuối:

| Nhóm | Kết quả |
| --- | ---: |
| api | 121 passed |
| hitl | 35 passed |
| evals | 95 passed |
| gate1 | 305 passed |
| gate2 | 53 passed |
| gate3 | 47 passed |
| gate4 | 45 passed |
| **Tổng** | **701 passed, 0 failed** |

Lệnh: `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all`. Ruff (`check src tests scripts`) pass. `git diff --check` pass. Wrapper xác nhận inherited canaries, checkout `data/` và `outputs/` không đổi. `graphify update .` hoàn tất sau sửa code. Manifest và fingerprint được cập nhật theo candidate cuối; independent probes không cộng vào 701.

### 17.5. Phạm vi approval và giới hạn

- Đóng `G4-R10-01` trong phạm vi DATE/outer-join non-NULL equivalences đã review, cùng đường false verified do positional table-column remapping vừa phát hiện.
- FULL JOIN tổng quát, self-join và nguồn dẫn xuất chưa resolve đầy đủ có thể tiếp tục accepted/unverifiable. Baseline FULL JOIN trong matrix cũng chưa verified; đây không phải regression mới của remediation.
- Positional table-column aliases được giữ unknown cho tới khi có source binding thật; không tuyên bố đã hỗ trợ ngữ nghĩa của mọi remapping.
- Không chứng nhận lại toàn bộ G0–G4, live LLM/provider, G5 UI/export hoặc G6 holdout. Không đọc/tune holdout, không thay dữ liệu warehouse. Live artifacts trong implementation report vẫn thuộc fingerprint cũ.

**Kết luận reviewer độc lập trên candidate cuối: `APPROVE`.** Approval dựa trên hành vi đã kiểm chứng và 0 issue scoped còn lại, không dựa riêng vào số test pass. Khi source thay đổi tiếp, fingerprint/manifest và verdict này không tự động áp dụng cho candidate mới.

## 18. Review độc lập vòng 14 — G4-R10-01

### 18.1. Verdict

**`APPROVE` scoped G4-R10-01 remediation.** Reviewer không tìm thấy blocker trong logic paths đã yêu cầu review. Đây là approval cho code remediation trên fingerprint cụ thể bên dưới, không phải xác nhận toàn bộ Gate 4 hoặc live behavior.

- Ngày: 2026-12-10.
- Base/HEAD: `82573df39bda285f69027b8fe76e79da55f70290`; candidate có thay đổi ở working tree.
- Python fingerprint: `4a7793b429afe24a6a9a23588d01cc358c12ab18e54245a8619ba23509c2b67a`.
- Scoped 33-file manifest SHA-256: `7e9633dcae91580fe6dcfb21f41bb3e8acccc831584a50ef79c769914d96e19a`.
- Verifier SHA-256: `14751581944e63995740165b19812761a4d067eeff01463a017a3309ed3e915d`.
- Regression test SHA-256: `43e4cd43113b4734bff68b008a72fc7a68af77456645e2bad0a9aa4c3fee3da8`.

### 18.2. Strengths and review results

- Shared predicate classifier composes positive/negative scope constraints before treating `tautology_nonnull` as widening. `P AND T` remains equivalent when P proves the non-NULL domain; standalone T and `P OR T` remain scope errors.
- False/NULL predicates retain proven-contradiction behavior. Dynamic/subquery operands stay accepted/unverifiable and do not gain verified proof.
- Unmodeled active INNER-ON restrictions participate in effective scope checks. Repeated declared key on a LEFT JOIN does not become a matched cohort or verified fact.
- R10 regression varies aliases, values, periods, and nullable/non-NULL rows; covers WHERE order, numerator FILTER/CASE/IF, denominator FILTER/CASE, plus negative controls and independent oracle values.
- No fixture-specific runtime branch, blanket OR exemption, or hardcoding by test ID/value/date/alias was found.

### 18.3. Set aside and validation boundary

- Renamed CTE date alias that is not proven through source binding remains accepted/unverifiable; reviewer did not require it to be verified.
- General self-join and FULL JOIN semantics remain outside this approval.
- Denominator IF has no direct R10 probe, though its condition uses the same `_verify_cohort_only_predicate` path as the tested denominator CASE/FILTER.
- Reviewer performed a read-only source review and did not rerun tests. Coordinator ran `scripts/run_chat_first_backend.py --group gate4` (**55 passed**), `ruff check src tests scripts`, `git diff --check`, and `graphify update .`; wrapper confirmed inherited canaries and checkout `data/`, `outputs/` unchanged. No provider calls, holdout reads, or live G5/G6 certification.

### 18.4. Assessment

**Ready to approve scoped remediation: Yes.** The current candidate fixes the reported false hard-block without suppressing genuine scope changes or upgrading unknown logic to verified. This verdict applies only to the exact fingerprint above; subsequent source changes require re-review.

## 19. Final follow-up review — unverifiable headlines and completion notices

### 19.1. Verdict and candidate

**`APPROVE` cho follow-up remediation trong phạm vi Gate 4 development.** Reviewer độc lập đọc source read-only trên candidate cuối và xác nhận các lỗi presentation không còn; không có Critical/Important trong diff được yêu cầu review.

- Python fingerprint: `b6e8c3f55ace265966dbaaf502d0f6d85c8ab2943ccd56bf557d0878c73b4135` (`dirty=True`).
- Scoped 33-file manifest SHA-256: `8f7503743d69089218dd41352b2a2e01cae8b205d7a2c28e5ae0306f6a6e2b0d`.
- Changed source/test SHA-256: `nodes.py` `91fb7926d0ffc79e4b78743e23c612aa96bc529e0f8cd42a627556eb7c2aab34`; `verification.py` `e73354c3bc94d664791e7ec583e8ad62515e74a6d0ae9d11f7a5c855a1df06af`; `test_analysis_verification.py` `60faaab339998f6e71c91d0e0510726365d612ffc0fcc2373b4dcfdae152c432`.

### 19.2. Findings checked

- Previously unverifiable facts can no longer be presented as reconciled totals, leading contributions, or exact rankings; verified facts retain those supported headlines.
- Unknown-first mixed fact lists still allow the verified fact to be presented without certifying the unknown item.
- Stale partial-result warning is removed only when final status is `COMPLETED`; genuinely `PARTIAL` results retain the warning.
- The follow-up fixes are shared by verdict and completion state, with no DEV/test-ID, date, alias, expected-value branch, or fixture-specific bypass found.
- A separate non-blocking P3 observation remains in static next-check suggestions: a selected dimension may be suggested again when qualified and unqualified names differ. This does not affect verification verdicts or metric correctness.

### 19.3. Validation boundary

Coordinator ran `scripts/run_chat_first_backend.py --group gate4` (**57 passed**) and `--group all` (**713 passed**), `ruff check .`, `git diff --check`, and `graphify update .`; wrappers confirmed inherited canaries and checkout `data/`/`outputs/` unchanged. Final live smoke on the exact fingerprint covered DEV-01 and DEV-05 only, 2/2 captured with zero provider errors. All-12 repeat coverage was accumulated on the preceding fingerprint, not rerun on this one. No holdout was read or tuned. `review.json` remains `pending_review` because no automated narrative judge score was produced.

**Kết luận:** approve follow-up remediation cho đúng fingerprint trên. Không mở rộng approval sang full live repeat coverage trên fingerprint cuối, G5/G6, holdout, production, hoặc các nguồn/query ngoài proof coverage đã mô tả.
