# Gate 1 — Codex re-review sau sửa R01–R07

**Ngày:** 05/12/2026, Asia/Bangkok.  
**Workspace:** `D:\Text2SQL-AI-Agent`.  
**Branch / HEAD:** `codex/chat-first-baseline` / `82573df39bda285f69027b8fe76e79da55f70290`.  
**Verdict:** **NEEDS CHANGES — chưa approve toàn Gate 1.** Sáu finding cũ đã resolved; R03 mới được xử lý một phần, còn một P2 về dependency RBAC của scope.

Bản review gốc được giữ nguyên ở [gate-1-codex-review.md](gate-1-codex-review.md). Report Antigravity hiện ở trạng thái ready for re-audit, không tự nhận đã được Codex approve. Lượt này chỉ tạo tài liệu review; không sửa source, tests, cấu hình hoặc plan/report nghiệm thu của Antigravity.

## 1. Kết quả đối chiếu từng finding

| Finding | Kết quả re-review | Bằng chứng |
| --- | --- | --- |
| **R01 — native HITL resume** | **RESOLVED** | `hitl_resumed` buộc kiểm provenance; capture được bind vào expectation. Actual MemorySaver/Command flow: snapshot/metric drift → `DB_ERROR`, 0 execution; unchanged → SUCCESS theo independent reviewer và test suite. |
| **R02 — restamp pending identity** | **RESOLVED** | Giữ captured/expected baseline, so với nguồn hiện tại trước save; executor node kiểm lại late drift và routing dừng trước evidence expansion. Agent chính chạy lại 6 initial/continuation × unchanged/source drift/metric drift: drift không tạo pending, unchanged giữ identity A. |
| **R03 — catalog metric RBAC** | **PARTIALLY RESOLVED — P2 còn mở** | Cột/bảng của công thức được kiểm trên exact/alias/default/inheritance; nhưng dependency của date role và JOIN bắt buộc chưa nằm trong tập được kiểm. Chi tiết mục 2. |
| **R04 — orphan sample floor/sort** | **RESOLVED** | Thay metric làm floor/sort mồ côi → clarification; clear tường minh → resolved và reuse tiếp tục resolved. Test có metric được giữ lại, builtin/schema counters, catalog/ad-hoc. |
| **R05 — Decimal top-K** | **RESOLVED** | `copy_negate()` không áp context rounding; precision context cho unit/derived rank. Independent reviewer chạy actual `_run_oracles` với số dương/âm/scaled >28 digits, hai chiều, true/false tie và ratios. |
| **R06 — plain alias provenance** | **RESOLVED** | Spec chứa toàn bộ alias chuẩn hóa; validator chéo cột chặn remove/move/swap/unit/scale changes ở modern và legacy. Repro FAIL→PASS cũ vẫn làm comparator đổi verdict nhưng provenance nay từ chối, không còn được nhận là full-spec không đổi. |
| **R07 — requirement refs** | **RESOLVED** | Alias/default về canonical ID, unknown/out-of-scope bị từ chối; nhiều mục tiêu, ad-hoc label/aggregate expression được kiểm. Agent chính chạy lại `revenue → net_revenue` và unknown ref → unavailable. Evidence status vẫn missing. |

Ba reviewer độc lập read-only `gpt-6.1-sol/xhigh` được giao lại từ đầu theo nhóm T4, intent và evaluator. Verdict scoped: T4 R01/R02 APPROVE; evaluator R05/R06 APPROVE; intent R04/R07 resolved nhưng R03 NEEDS CHANGES. Agent chính chạy lại các repro trọng yếu và suites.

## 2. Finding còn mở: R03 — kiểm thiếu dependency của date role và JOIN

**Mức độ:** P2 — cần sửa trước khi approve G1.  
**Vị trí chính:** [src/agents/analytics/intent.py:1675](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:1675), kiểm date role ở dòng 1684–1690.  
**Vị trí liên quan:** [adapter :349](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:349), [_validate_catalog_metric_rbac :578](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:578).

### Phần sửa đã đúng

`CatalogMetricInfo` đã có `required_tables`/`required_columns` lấy từ registry. `_validate_catalog_metric_rbac` được dùng cho exact ID, alias, default và inherited context. Deny một cột công thức như `partsupp.ps_supplycost` hiện bị chặn đúng.

### Phần còn thiếu

Dependency đó mới mô tả công thức metric. Chosen date role và khóa JOIN bắt buộc để thực hiện metric/scope chưa được thêm vào tập cần kiểm.

Date-role block chỉ kiểm role có trong catalog và có được metric cho phép hay không. Nó chưa kiểm quyền trên bảng/cột của role được chọn. Tương tự, metric gross profit cần JOIN partsupp bằng cả part/supplier key, nhưng validator không kiểm các join key không có trong formula.

### Repro đã được agent chính chạy lại

Dùng pure resolver, kỳ `2031-05-01` đến `2031-06-01`; không gọi warehouse/provider. Mỗi case chạy cả fresh draft và unrestricted context → inheritance dưới chính sách bị siết.

| Draft và chính sách | Fresh / inherited hiện tại | Kỳ vọng |
| --- | --- | --- |
| `net_revenue` + `order_date`, `allowed_tables={"lineitem"}` | `resolved / resolved` | Không được xác nhận scope hợp lệ: phải dùng bảng orders không được phép |
| `net_revenue` + `ship_date`, `allowed_tables={"lineitem"}` | `resolved / resolved` | Hợp lệ — positive control, không cần orders |
| `net_revenue` + `ship_date`, `denied_columns={"lineitem.l_shipdate"}` | `resolved / resolved` | Phải chặn cột ngày đang chọn |
| `gross_profit` + `ship_date`, `denied_columns={"partsupp.ps_suppkey"}` | `resolved / resolved` | Phải chặn khóa JOIN kép bắt buộc |
| `gross_profit` + `ship_date`, `denied_columns={"partsupp.ps_supplycost"}` | `unavailable / unavailable` | Đúng — cột công thức đã được sửa |
| `gross_profit` + `ship_date`, deny `partsupp.ps_comment` không dùng | `resolved / resolved` | Đúng — không được chặn nhầm cột ngoài scope |

Output thực:

~~~text
table_denied fresh resolved inherited resolved []
table_positive fresh resolved inherited resolved []
date_denied fresh resolved inherited resolved []
join_denied fresh resolved inherited resolved []
formula_denied fresh unavailable inherited unavailable ["Access denied to protected column 'partsupp.ps_supplycost'"]
unrelated_denied fresh resolved inherited resolved []
~~~

Mapping `order_date → orders.o_orderdate` lấy từ `src/utils/schema_context.py:289–292`. Gross profit yêu cầu JOIN hai khóa ở `schema_context.py:763–766`. Các dependency này thực sự cần cho scope đã chọn, không phải cột bị deny nhưng không dùng.

**Tác động:** resolver vẫn có thể tạo/reuse normalized context không thể thực hiện dưới quyền hiện tại. **Không khẳng định bypass thực thi SQL**; final Control Pipeline còn RBAC riêng. Đây là phần contract xác thực scope G1 còn thiếu.

### Hướng sửa và acceptance

- Từ registry chung, tính toàn bộ dependency cần cho scope cuối: formula/numerator/denominator, **date role đang chọn**, JOIN path và key bắt buộc.
- Áp dụng cùng kiểm tra cho fresh context và inheritance sau khi merge/set/clear.
- Chỉ kiểm dependency thật sự dùng; không gom mọi date role hoặc mọi bảng vào một metric để làm positive control bị chặn.
- Không vá riêng order_date/gross_profit/các cột trong repro.
- Thêm regression ít nhất cho sáu case trên, qualified/unqualified denied column và đổi quyền trước reuse.
- Không trả resolved khi explicit date role không thể đáp ứng quyền; không âm thầm đổi sang role khác làm thay đổi ý nghĩa câu hỏi.

## 3. Kiểm tra tính tổng quát và các điểm không đưa thành finding

Không phát hiện dispatch mới theo DEV ID, supplier, kỳ demo hoặc expected answer trong các đường sửa được rà. Các fix dùng identity/version, registry dependency, scope refs, Decimal và alias binding tổng quát.

Independent reviewer chạy thêm:

- **489 pure resolver status assertions** trên declared formula/table dependencies, exact/aliases/defaults, inheritance, floor/sort, objective refs — không có unexpected result. Ma trận này chưa bao phủ dependency ngày/JOIN, do đó không phủ nhận repro R03 ở trên.
- **45 evaluator assertions** dùng actual oracle path/synthetic SELECT và alias helpers — pass.
- Native unchanged/drift cùng **11 helper checks** cho captured/expected/null/corrupt/unavailable identity — pass.
- Agent chính chạy lại original native drift, pending initial/continuation matrix, floor clear/reuse, objective refs và comparative R03 probes.

Những kiểm tra trên không phải bằng chứng mọi SQL của mọi metric/dimension đều đúng.

Các điểm đã cân nhắc nhưng không ghi thành lỗi chặn approval:

- Fresh raw `graph.invoke(dict)` trên checkpoint native đã hoàn tất, không reset transient state: có thể giữ expectation cũ. Chưa có contract/docs/tests khẳng định caller được reuse một workflow theo cách reset thiếu này; wrapper ứng dụng đã reset field. Không đưa thành P2.
- Fallback missing captured-key trong helper HITL: actual task adapter luôn đưa key kể cả `None`, và `None` fail-closed. Chưa chứng minh production path hợp lệ nào dùng omission-only fallback; chỉ mock thiếu key chưa đủ để kết luận lỗi.
- Objective ref là raw arithmetic expression không ngoặc có thể cần label/ID. Đây là giới hạn interface đã được report ghi rõ; canonical aliases, labels và aggregate expression được hỗ trợ. Không mở lại R07 chỉ từ trường hợp đó.
- Tích hợp API/Preflight G2, budget G3, facts/completion G4 và UI tổng thể G5 ngoài phạm vi nghiệm thu G1 này.

## 4. Kiểm chứng agent chính chạy lại

| Kiểm chứng | Kết quả mới |
| --- | --- |
| `scripts/run_chat_first_backend.py --group gate1` qua Python venv `-B` | **272 passed in 65.00s** |
| `scripts/run_chat_first_backend.py --group api` | **121 passed in 54.55s**; app/checkpoints/pending/DuckDB/audit/trace verified |
| `scripts/run_chat_first_backend.py --group hitl` | **34 passed in 14.06s** |
| `tests/evals/test_self_service_runner.py` trong cwd/env/storage tạm, dotenv disabled, no cache | **72 passed in 2.07s** |
| `npm --prefix src/frontend run test -- components/workspace/views/ChartView.test.tsx` | **4 passed** |
| `.venv\Scripts\ruff.exe check .` | **All checks passed!** |
| `git diff --check` | **Exit 0**, chỉ warning LF/CRLF |
| R03 comparative probes | Xác nhận các false resolved và positive controls ở mục 2 |

Các wrapper xác nhận canary và checkout data/outputs không đổi. Không cộng số test giữa group vì có node trùng nhau. Không chạy full eval group có holdout, không gọi lại live provider hoặc production warehouse.

## 5. Fingerprint/evidence được đối chiếu

**38/38 hash source/script/test/dataset development** trong report Antigravity khớp worktree. Các file quan trọng của bản sửa:

| File | SHA-256 |
| --- | --- |
| `evals/self_service_runner.py` | `12A7282A5CDDB2B6414CD35845540D159210D5306E71BC6919DB15DB033A6F9A` |
| `src/models/analysis.py` | `6B8875F4DFA0F1D76217358CD351064833AC0ECEC3CACBE70C8CC35C5FE94253` |
| `src/models/state.py` | `4FF50090771804E9BF85743838A6C62C4388B6C9D8E7E6F51E3DF8B10B6A9EF6` |
| `src/agents/analytics/intent.py` | `95F70AEF02EA12FCD3B6598E7701A521C2BC12C2EDCCA89A0907C8A85A5C7C85` |
| `src/agents/analytics/graph.py` | `626A166110B6564DDDEF0DED85C09C266575CCEF673B2A6D461E1F73A99B213A` |
| `src/agents/analytics/nodes.py` | `32AD8AD5344AF9545DDABF7B24EBE13C68D4AEEBAD04BF1F0F8109DD20F9BBD4` |
| `src/agents/analytics/task_executor.py` | `4CA6B0E33855213C1BFF367ED951F58F173819BE3FFACFC916CB8CAA29D7446C` |
| `src/agents/control_pipeline/builder.py` | `4447C61E081DFC6AF6D51C7757780B0782B13CA877BF1596DD973F34D184CE19` |
| `src/agents/control_pipeline/nodes.py` | `E5575D643D22EA941815FDC4B5EA7E6C9F79C49C8A445769D34C65D1D6535BB7` |
| `src/frontend/components/workspace/views/ChartView.tsx` | `E59F0E8CD121692C46A1A20ED56119DF959586BF6DD158EEF392B9770FEAD16C` |

**4/4 hash evidence G1** khớp report:

- `outputs/self-service-analytics/gate-1/t3-provider-smoke.json`.
- `outputs/self-service-analytics/gate-1/20261205T101625Z-f8a1a93b/summary.json`.
- `outputs/self-service-analytics/gate-1/rescore-20261205T101627Z-0a9e710b/rescore-manifest.json`.
- `outputs/self-service-analytics/gate-1/rescore-20261205T101627Z-0a9e710b/rescore-summary.json`.

Đây là đối chiếu artifact lịch sử của Antigravity, không phải live smoke/preflight/rescore mới từ Codex. Không đọc holdout hay raw G0 outputs.

## 6. Điều kiện approve

Cần hoàn thiện dependency RBAC trong R03, kiểm lại các positive/negative cases và re-review fingerprint mới. Các finding R01/R02/R04/R05/R06/R07 không còn là blocker trên snapshot hiện tại. Chưa xác nhận lỗi P1 mới trong phạm vi review.

Không sửa source hoặc tự thay đổi trạng thái nghiệm thu trong plan/report của Antigravity. Kết luận ở file này ghi riêng để giữ lịch sử review chính xác.

