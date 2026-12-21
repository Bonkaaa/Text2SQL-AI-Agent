# Gate 1 — Re-review bản sửa structural dimension path

**Ngày:** 05/12/2026 (Asia/Bangkok).  
**Repo / branch / HEAD:** `D:\Text2SQL-AI-Agent` / `codex/chat-first-baseline` / `82573df39bda285f69027b8fe76e79da55f70290`.  
**Verdict:** **NEEDS CHANGES — một P2 về ad-hoc metric anchor còn mở trong nhóm R03.**

Repro custom dimension ở [review trước](gate-1-codex-r03-review.md) đã được sửa đúng. Không mở lại sáu finding R01/R02/R04–R07 đã đóng. Tuy nhiên, cách nối anchor vào fact prefix hiện tạo regression với biểu thức ad-hoc an toàn và dimension dựng sẵn của TPC-H.

## 1. Finding — P2: nối anchor vào đầu fact path gây vòng thừa và sai dependency

**Vị trí:** [src/agents/analytics/intent.py:292](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:292), dòng 292–293 của `_resolve_dimension_join_path`.

Khi metric anchor không nằm trong `raw_path`, helper tìm đường từ anchor đến `raw_path[0]` rồi ghép toàn bộ phần còn lại. Việc này có thể đi qua chính entity đích trước, vòng vào lineitem, rồi quay lại entity đó; hoặc chọn nhầm nhánh supplier geography.

### Ví dụ nghiệp vụ trực tiếp

~~~python
AnalysisIntentDraft(
    metrics=[MetricDraft(expression="COUNT(DISTINCT c_custkey)")],
    period=PeriodDraft(kind="all_available"),
    dimensions=["order_priority"],
)
~~~

Đây là đếm khách hàng khác nhau theo độ ưu tiên đơn hàng. Đường cần thiết là customer → orders:

~~~sql
SELECT o_orderpriority, COUNT(DISTINCT c_custkey)
FROM customer
JOIN orders ON o_custkey = c_custkey
GROUP BY o_orderpriority
~~~

Nhưng helper tạo `customer → orders → lineitem → orders`. Với `allowed_tables={"customer", "orders"}`, named dimension bị `unavailable` do bảng lineitem không cần thiết. Đổi duy nhất dimension thành cột tương đương `orders.o_orderpriority` thì `resolved`.

Đây là default catalog, biểu thức COUNT DISTINCT được hỗ trợ, không đổi metadata/warehouse và không cần triển khai G2 để tái hiện.

### Ma trận agent chính đã chạy lại

Tất cả dùng `period=all_available`, default TPC-H catalog. Mỗi hàng chạy fresh và inherited cùng policy chỉ cấp các bảng đủ dùng.

| Ad-hoc COUNT DISTINCT / dimension | Đường helper thực sự tạo | Bảng đủ dùng | Named / inherited / physical-column control |
| --- | --- | --- | --- |
| `n_nationkey` / `customer_segment` | nation → supplier → lineitem → orders → customer | nation, customer | unavailable / unavailable / resolved |
| `r_regionkey` / `customer_segment` | region → nation → supplier → lineitem → orders → customer | region, nation, customer | unavailable / unavailable / resolved |
| `n_nationkey` / `supplier` | nation → supplier → lineitem → supplier | nation, supplier | unavailable / unavailable / resolved |
| `c_custkey` / `order_priority` | customer → orders → lineitem → orders | customer, orders | unavailable / unavailable / resolved |

Các physical controls lần lượt là `customer.c_mktsegment`, `customer.c_mktsegment`, `supplier.s_name` và `orders.o_orderpriority`.

Agent chính cũng tái hiện trực tiếp với nation/customer case:

- Cấm dependency đúng `customer.c_nationkey` → named dimension vẫn resolved, fresh và inherited.
- Cấm `supplier.s_nationkey` không cần dùng → named dimension bị chặn.
- Chỉ cấp nation/customer → named dimension bị chặn vì supplier.
- Cùng draft dùng `customer.c_mktsegment` → resolved với chỉ nation/customer.

Hai reviewer độc lập xác nhận cùng một P2. Không tách các hàng trên thành nhiều finding. Đây là lỗi scope dependency/alias consistency; không khẳng định bypass final SQL Control Pipeline.

## 2. Hướng sửa và acceptance

- Xác định vị trí gắn metric anchor phù hợp với đường metadata; không mặc định nối vào đầu fact prefix.
- Tránh detour/vòng quay lại entity chỉ để chạm lineitem rồi tiếp tục path.
- Giữ đường customer/supplier được khai báo thật sự cần thiết trong custom dimension; không sửa bằng cách bỏ toàn bộ path hoặc luôn chọn đường ngắn nhất bất kể role.
- Không vá riêng nation/customer_segment/c_custkey hoặc một expression cụ thể.
- Giữ ID của dimension cần path đặc biệt xuyên normalization/inheritance.
- Bổ sung alias/canonical-column parity cho bốn ca trong bảng, cả fresh/inherited.
- Thêm kiểm deny key cần thiết và allow unused key; giữ toàn bộ R03 date-role/composite-key/custom-path regressions đang pass.
- Giữ hỗ trợ JOIN một-nhiều hợp lệ khi COUNT DISTINCT hoặc aggregation thích hợp bảo toàn mục tiêu, theo plan G1.

## 3. Những phần đã pass trong lần review này

- Repro `ordering_customer_nation` / `order_customer` / customer join_path cũ: nay chặn đúng customer key và thiếu bảng, không chặn supplier key ngoài scope.
- Sáu comparative probes về date role/composite key trước đó: đúng cả fresh và inherited.
- Agent chính chạy lại **211 date-role dependency assertions**, pass.
- Reviewer path chạy **7.352 + 3.320 policy assertions** cho catalog metric anchors và custom declared routes, pass.
- Reviewer regression chạy **4.740 bounded assertions** trên declared paths, nhiều reference channel, anchors order/revenue/inventory, edge đảo chiều và composite keys, pass.
- Các ma trận catalog-anchor không bao phủ nhánh ad-hoc anchor ở mục 1. Vì vậy số check xanh không phải bằng chứng phủ hết. Sau khi đối chiếu counterexample, cả hai reviewer chốt NEEDS CHANGES.

Không phát hiện branch mới theo DEV ID, tên supplier, kỳ demo, ID repro hoặc expected answer trong production logic đã đọc. Vấn đề còn lại là thuật toán attach path chưa đủ tổng quát, không phải literal demo fix.

## 4. Kiểm chứng chạy lại

| Lệnh / phạm vi | Kết quả |
| --- | --- |
| Python venv `-B scripts/run_chat_first_backend.py --group gate1` | **296 passed in 66.86s** |
| `--group api` | **121 passed in 52.43s**, application storage probes verified |
| `--group hitl` | **34 passed in 13.21s** |
| `.venv\Scripts\ruff.exe check .` | **All checks passed!** |
| `git diff --check` | **Exit 0**, chỉ warning LF/CRLF |
| Probes ở mục 1 | Agent chính tự tái hiện; không sửa source/test |

Wrapper xác nhận canaries và checkout data/outputs không đổi. Các group có node trùng, không cộng thành số test duy nhất.

Evaluator và frontend giữ nguyên fingerprint so với lần review trước; không chạy lại các suite đó chỉ để tăng số test. Không gọi live provider/warehouse production, không mở holdout.

## 5. Snapshot review

**38/38 hash source/script/test/development dataset khớp report Antigravity.** Chỉ ba file dưới khác snapshot lần R03 trước; các implementation khác đã được review giữ nguyên:

| File | SHA-256 |
| --- | --- |
| `src/models/analysis.py` | `51407DD7572770A813DC9350D09C169895ACABE3555405812F7B6DF37511179B` |
| `src/agents/analytics/intent.py` | `9C66C03DA1702140C1D718C7117D9DC3499E5267655627C0CEF7B1FCF11FE28E` |
| `tests/agents/test_analysis_intent.py` | `F95791E55B27A45052CDAC3823A543FE1CA165FC0105217040A191EBEB461A90` |

**4/4 hash evidence G1** (smoke, development preflight summary, rescore manifest/summary) khớp report. Đây là kiểm artifact đã có, không phải smoke/preflight/rescore mới từ Codex.

Scope review không bao gồm G2–G5 integration, mọi SQL execution semantics hoặc warehouse đổi tên toàn bộ. Finding ở đây dùng default schema/catalog hiện tại và contract safe ad-hoc expression của G1.

Chỉ tạo báo cáo này; không sửa source, tests, config, plan hoặc report nghiệm thu cũ. Chưa approve toàn G1 cho tới khi phần ad-hoc anchor routing được sửa và re-review trên fingerprint mới.

