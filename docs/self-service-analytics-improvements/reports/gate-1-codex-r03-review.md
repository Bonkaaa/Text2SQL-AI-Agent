# Gate 1 — Review bản sửa cuối của R03

**Ngày:** 05/12/2026, Asia/Bangkok.  
**Workspace:** `D:\Text2SQL-AI-Agent`.  
**Branch / HEAD:** `codex/chat-first-baseline` / `82573df39bda285f69027b8fe76e79da55f70290`.  
**Verdict:** **NEEDS CHANGES — chưa approve toàn G1; R03 còn một P2 về đường JOIN của dimension hợp lệ.**

Các repro date role/JOIN cũ đã được sửa đúng. Tuy nhiên, dependency validation vẫn bỏ qua đường JOIN khai báo trong một nhánh dimension extension hợp lệ của chính schema TPC-H. Đây không phải yêu cầu hỗ trợ warehouse mới hoặc đổi tên bảng.

R01/R02/R04/R05/R06/R07 vẫn đã resolved ở [lần re-review trước](gate-1-codex-rereview.md). Chỉ ba file thay đổi so với snapshot đó: model catalog, resolver và test resolver; các file khác trong fingerprint giữ nguyên.

## 1. Finding còn mở — P2: suy bảng từ entity_role làm mất đường JOIN đã khai báo

**Vị trí:** [src/agents/analytics/intent.py:1398](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:1398), nhất là fallback dòng 1404–1409. Cùng giả định xuất hiện ở [intent.py:246](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:246).

`_scope_ref_endpoint` lấy tiền tố `entity_role.split("_", 1)[0]` làm tên bảng. Nếu tiền tố đó không nằm trong `join_path`, code thay đường đã khai báo bằng một phần tử `[spec.table]`. Validation sau đó tìm một đường ngắn nhất khác tới bảng đích.

`entity_role` là nhãn vai trò, không có contract bắt buộc tiền tố phải bằng tên bảng vật lý. Canonical registry validator chỉ yêu cầu role không rỗng và join_path đi qua các cạnh hợp lệ tới bảng đích. Vì vậy nhãn role hợp lệ vẫn có thể bị suy sai.

### Repro dùng nguyên schema tám bảng TPC-H

Thêm một dimension vào metadata, không sửa source và không đổi tên bảng:

~~~python
dimension_id = "ordering_customer_nation"
table = "nation"
column = "n_name"
entity_role = "order_customer"
join_path = ("lineitem", "orders", "customer", "nation")
~~~

`validate_schema_registry(dimensions={**get_dimensions(), added_id: added_dimension})` **chấp nhận** metadata này. `order_customer` cũng là một role quan hệ có sẵn giữa orders và customer.

Dùng metric `net_revenue`, `date_role="ship_date"`, kỳ tháng 05/2031 và dimension mới. Tiền tố `order` không trùng tên bảng vật lý trong path nên path bị rút xuống nation. Từ lineitem, BFS chọn tuyến supplier → nation.

Agent chính đã chạy lại bằng pure resolver, trong cwd/env/storage tạm, cho cả fresh draft và context kế thừa:

| Chính sách quyền | Actual fresh / inherited | Expected |
| --- | --- | --- |
| Cấm `customer.c_nationkey`, bắt buộc trong path đã khai báo | `resolved / resolved` | Phải chặn |
| Chỉ cho `lineitem, supplier, nation`, thiếu orders/customer | `resolved / resolved` | Phải chặn |
| Cấm `supplier.s_nationkey`, không dùng trong path đã khai báo | `unavailable / unavailable` | Phải cho phép |

Output thực:

~~~text
REGISTRY_VALID ordering_customer_nation order_customer ('lineitem', 'orders', 'customer', 'nation')
required_customer_key_denied fresh resolved inherited resolved []
required_path_tables_denied fresh resolved inherited resolved []
unrelated_supplier_key_denied fresh unavailable inherited unavailable ["Access denied to protected column 'supplier.s_nationkey'"]
~~~

**Tác động:** scope được xác nhận theo sai vai trò địa lý/đường JOIN: bỏ sót dependency bị cấm và chặn nhầm cột không dùng. Đây là lỗi contract validation G1; không khẳng định bypass final SQL Control Pipeline.

### Hướng sửa và acceptance

- Dùng `join_path` và các metric anchor thực tế làm nguồn quyết định đường cần kiểm; không dùng nhãn `entity_role` để đoán tên bảng rồi bỏ metadata.
- Dùng chung logic cho dimension resolution và scope dependency closure, tránh hai nhánh đều có cùng giả định.
- Khi loại tiền tố không cần thiết của path, phải dựa vào vị trí anchor/cấu trúc đường hợp lệ. Giữ positive control: scope từ orders không bị bắt buộc dùng lineitem nếu không cần.
- Không vá riêng `ordering_customer_nation` hoặc role `order_customer`.
- Regression gồm cả ba policy ở bảng trên, fresh/inherited, role name độc lập với tên bảng vật lý, và các dimension customer/supplier mặc định.
- Giữ các ca date role, composite key và unused-column cũ tiếp tục pass.

## 2. Những phần đã xác nhận sửa đúng

Agent chính chạy lại sáu comparative case của [R03 lần trước](gate-1-codex-rereview.md):

- net_revenue/order_date nhưng không được đọc orders: bị chặn đúng.
- net_revenue/ship_date với chỉ lineitem: resolved đúng.
- Cấm l_shipdate khi chọn ship_date: bị chặn đúng.
- Cấm ps_suppkey bắt buộc của gross_profit: bị chặn đúng.
- Cấm ps_supplycost trong formula: bị chặn đúng.
- Cấm ps_comment không dùng: resolved đúng.

Cả fresh và inherited đều đạt kỳ vọng. Ma trận bổ sung của agent chính **211 date-role dependency checks** trên 11 metric cũng pass, gồm qualified/unqualified/uppercase denial và inheritance.

Hai reviewer read-only độc lập đã rà metadata, path finding, composite keys, bridge tables, fresh/inherited scope và tính tổng quát. Reviewer dependency có 264 assertion pass nhưng nhánh synthetic dimension extension chưa nằm trong các probe ban đầu; sau khi đối chiếu counterexample, cả hai reviewer đều xác nhận **NEEDS CHANGES cho R03**. Không dùng số check xanh để phủ nhận ca lỗi đã tái hiện.

## 3. Kết quả test chạy lại trên bản này

| Kiểm chứng | Kết quả |
| --- | --- |
| `scripts/run_chat_first_backend.py --group gate1` qua Python venv `-B` | **290 passed in 54.14s** |
| `scripts/run_chat_first_backend.py --group api` | **121 passed in 43.55s**; storage probes verified |
| `scripts/run_chat_first_backend.py --group hitl` | **34 passed in 10.51s** |
| `.venv\Scripts\ruff.exe check .` | **All checks passed!** |
| `git diff --check` | **Exit 0**, chỉ warning LF/CRLF |
| 211 date-role dependency assertions và comparative controls | Pass |
| Dimension extension/path repro ở mục 1 | Tái hiện lỗi P2 |

Các wrapper xác nhận inherited canaries và checkout data/outputs không đổi. Không cộng số test giữa group vì có node trùng.

Evaluator và frontend không đổi hash so với lần review trước (72 evaluator / 4 ChartView đã pass ở lần đó); không chạy lại chỉ để tăng số kiểm chứng. Không gọi live provider/warehouse production hoặc mở holdout.

## 4. Fingerprint và giới hạn review

**38/38 source/script/test/development-dataset hashes** khớp report Antigravity hiện tại. Chỉ ba file dưới đây khác snapshot review trước:

| File | SHA-256 của bản đang review |
| --- | --- |
| `src/models/analysis.py` | `3299F5ED6332124858497C9D739DBA67710787F7B38A309EADF9D29505826A4A` |
| `src/agents/analytics/intent.py` | `06A6183CA8F9FC2CE36A718D8D2AAC49A0814E4D036BC3B848DE769FAE99E64E` |
| `tests/agents/test_analysis_intent.py` | `0F0D2AC2EFA2EDD293613B64CFB6B6627A12856BF4D8B567C99241B6A58F538E` |

Không phát hiện dispatch mới theo DEV ID, supplier cụ thể, năm demo hoặc expected answer trong các đường sửa đã đọc. Lỗi còn mở là giả định naming convention của metadata, không phải literal demo answer.

Không đưa các điểm sau thành finding:

- Whole-context rejection trước set/clear khi context cũ không còn quyền: policy đã tồn tại, không phải regression mới.
- Warehouse đổi tên toàn bộ bảng: ngoài phạm vi TPC-H; counterexample được báo ở đây giữ nguyên tám bảng.
- G2 API/Preflight integration, budget G3, facts G4 và UI tổng thể G5: không thuộc G1.
- Không chứng minh mọi SQL trên mọi tổ hợp metric/dimension đúng từ các pure resolver checks.

Lượt này không sửa source/test/config, không thay trạng thái các report cũ. Chỉ tạo file review này. Cần xử lý dependency path của dimension theo metadata rồi re-review fingerprint mới trước khi approve G1.

