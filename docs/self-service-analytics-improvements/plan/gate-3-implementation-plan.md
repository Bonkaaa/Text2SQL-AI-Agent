# G3 — Ngân sách và vòng đời thực thi dùng chung

**Trạng thái:** READY_FOR_REVIEW; chỉ lập kế hoạch. **Ngày:** 03/12/2026; bổ sung remediation ngày 04/12/2026.  
**Nguồn chuẩn:** [plan tổng, G3](../../plans/self-service-analytics-generalization.md).  
**Đầu vào:** [G2](gate-2-implementation-plan.md) đã nghiệm thu, G0 có harness cô lập, G1 có context/numeric contract.  
**Report thực hiện:** `docs/self-service-analytics-improvements/reports/gate-3-report.md`.

**Bàn giao sau G0:** G0 đã chốt baseline với lỗi đã biết; plan remediation G1–G4 cũ vẫn SUPERSEDED. G3 chưa triển khai, giữ dependency G2 và scope budget. Theo K05 trong [handoff](../reports/gate-0-known-issues.md), mọi correction/probe phục vụ verification phải dùng cùng ngân sách và execute-once khi resume; không tăng giới hạn để làm xanh DEV-01/02/05.

## 1. Mục tiêu và ranh giới

Mọi đường thực thi phải chịu cùng ngân sách thực sự: DIRECT, MULTI_STEP, retry, semantic probe, diagnostic và approval/resume. G3 không thay công thức G1, không lập lại context G2, không triển khai phép đối soát/completeness G4 hoặc giao diện báo cáo G5.

Giữ 3 task, 5 SQL attempts, 120 giây hoạt động và tối đa 3 retry/task. Đây là trần ban đầu của candidate, không tăng để làm benchmark pass. SQL editor dùng cùng Control Pipeline nhưng có budget riêng cho mỗi SQLRun; không dùng budget của chat khác.

Trước triển khai kiểm report G2, ghi HEAD/model/source/settings thực tế và chạy regression. Không coi file plan là bằng chứng gate trước DONE. Không thay app storage/volume của branch cũ.

## 2. Hợp đồng budget và trạng thái

Thêm `AnalysisQueryBudget` trong `src/models/analysis.py`, logic dùng chung ở `src/agents/analytics/query_budget.py`:

| Trường | Quy tắc |
| --- | --- |
| Identity | owner/session/turn, budget version; SQLRun có execution identity riêng |
| Limits | max tasks/SQL/active seconds/retries, backend cấp; LLM không được tăng |
| Attempts | attempt ID, task ID, loại primary/retry/verification/probe, SQL hash, reservation và dispatch status |
| Active time | elapsed tích lũy, active segment hiện tại, paused waiting approval; không reset khi resume |
| Binding | context/source/role/policy/SQL hash và approval ID/checkpoint version |
| Terminal reason | SQL/task/time/retry exhausted, cancelled, cleanup incomplete, hoặc technical failure |

Lifecycle attempt: `reserved → waiting_approval` hoặc `reserved → dispatched → completed/failed/timed_out`. Reservation không đồng nghĩa SQL đã chạy. Một attempt có nhiều checkpoint/resume vẫn chỉ dispatch một lần. Các attempt bị từ chối trước dispatch được ghi riêng; không tính giả là warehouse query thành công.

Định nghĩa SQL attempt là một truy vấn data thực sự gửi warehouse, gồm retry/probe/verification. Reservation giữ slot khi chờ duyệt, ngăn cấp vượt năm slot; dispatch tăng counter đúng một lần. Slot không dispatch có thể release khi cancelled/expired hoặc bị reject, giữ audit. EXPLAIN/dry-run ghi riêng, có deadline và kiểm soát tài nguyên; không dùng EXPLAIN như đường chạy dữ liệu hoặc né hard cap.

Monotonic clock dùng đo segment trong process; persisted state lưu elapsed và timestamp phục hồi. Process restart không dùng lại monotonic value của process cũ; nếu không chứng minh thời gian active còn lại thì dừng an toàn với lý do recovery, không tự cấp 120 giây mới. Thời gian chờ người dùng duyệt được tách, không tính vào active time.

## 3. Dispatch, retry và đồng thời

1. Khởi tạo budget một lần sau admission của turn; reuse từ checkpoint khi resume, không lấy giá trị LLM/client.
2. Trước model/planner/executor/probe: tính remaining time, kiểm task/retry ceiling. Không tạo task mới vượt ba; DiagnosticAgent chỉ đề xuất trong budget hiện có.
3. Reserve SQL attempt trước dispatch, bind task/SQL/context/source. Kiểm lại tại node warehouse thực sự nhận lệnh; mọi caller bắt buộc mang cùng budget/attempt token.
4. Mỗi vòng sửa/regenerate SQL được chấp nhận tăng retry count ngay **trước khi gọi lại generator**, kể cả SQL sau đó bị lỗi parse hoặc semantic precheck và chưa dispatch. Chỉ initial generation + tối đa ba retry/task. SQL counter chỉ tăng khi thực sự dispatch; reservation vẫn là trạng thái riêng. Retry đã dispatch đồng thời tiêu thụ tổng năm SQL. Probe lồng không khởi tạo budget con độc lập; lỗi safety/RBAC không retry để lách chính sách.
5. Guard reserve/dispatch dùng atomic transition/CAS tại durable state cho approval; lock in-memory chỉ hỗ trợ process hiện tại. Hai concurrent approve không thể cùng chiếm reservation.
6. Late callback không sửa terminal state, không dispatch truy vấn tiếp. Log rejected attempt cùng lý do, không nuốt lỗi.

Giữ AST/RBAC/cost/audit tất định. Budget không được bypass đường manual SQL, CLI hoặc resume; caller legacy thiếu budget phải được adapter backend cấp trong đúng execution scope, không mặc định unlimited.

## 4. Deadline và cancellation thực tế

| Thành phần | Thay đổi bắt buộc |
| --- | --- |
| Provider | Factory `src/services/llm_service.py` nhận timeout từng call; xác minh SDK đang cài, gồm retry/backoff; không mutate client/settings chung |
| Async/thread | `asyncio.wait_for` chỉ dừng chờ không chứng minh sync HTTP/thread đã dừng; bỏ kết quả muộn, giữ cancellation token |
| Warehouse | Query timeout nhỏ hơn remaining, dành cleanup grace; interrupt đúng cursor/connection do execution sở hữu |
| Cleanup | Join worker/cursor và đóng tài nguyên; quá grace thì quarantine connector, chặn dispatch mới trên nó |
| Resume | Deadline dựa remaining active time checkpoint, loại waiting approval; không reset elapsed |

Không hứa đã hủy compute ở provider bên ngoài nếu API không xác nhận cancellation. Report phân biệt client stopped waiting, local worker stopped và remote cancellation unknown. Timeout xong nhưng worker còn chạy là cleanup incomplete, không ghi thành sạch hoặc trả connector đó vào pool. Khi quarantine một connector, session khác không được vô tình dùng lại; reconnect chỉ sau trạng thái nguồn/connection được xác nhận an toàn.

Đo thời gian cả Preflight/LLM/planning/execution/verification trong turn. G2 đã chuẩn hóa scope không được xem là lý do miễn ngân sách cho Preflight hoặc resume synthesis. Nếu hết thời gian trước SQL đầu tiên, không dispatch. Không sử dụng thời gian wall-clock đợi con người như active latency.

## 5. HITL và kết quả hết ngân sách

Pending snapshot giữ budget/reservation/elapsed cùng binding G2. Approve phải revalidate owner/current role/source/context/SQL; SQL thay đổi tạo approval mới, không chuyển `hitl_approved=True` cho SQL khác. Replayed decision trả kết quả persisted qua projection, không chạy lần hai.

Hiệu chỉnh cost policy bằng EXPLAIN/latency trên candidate DuckDB, ghi loại estimate và đơn vị; không suy bytes từ row_count. Giữ hard byte cap/RBAC, tách setting theo warehouse. Chỉ chỉnh threshold khi có bằng chứng workload trong report, không tắt HITL toàn cục hoặc nới cap tùy ca BA.

Hết budget: dừng với reason rõ, giữ dữ liệu đã có và nhãn mức đối soát thực có. Trước G4 chưa có verified facts thì không tự cấp nhãn verified. Có phần hợp lệ trả PARTIAL thích hợp; không có phần dùng được trả lỗi/thiếu dữ liệu đúng contract, không bịa kết luận. Approval đang chờ không tự được coi là dispatched.

## 6. Work packages và file

| Bước | File/chức năng | Bằng chứng |
| --- | --- | --- |
| T0 | Chụp baseline/caller map từ supervisor tới dispatch/probe/manual SQL | Không có đường unlimited bị bỏ sót |
| T1 | `analysis.py`, `query_budget.py` mới, `state.py` | Pure transitions/ceilings/clock tests |
| T2 | `task_executor.py`, analytics `nodes.py`, `semantic_validator.py`, control `nodes.py` | Reserve/dispatch instrumentation thống nhất |
| T3 | `llm_service.py`, `db_connector.py`, `config.py` | Timeout per-call, interrupt/join/quarantine |
| T4 | `pending_store.py`, `resource_approval.py`, query/SQLRun entrypoints | Durable CAS/resume/idempotency, stale binding reject |
| T5 | `turn_trace.py`, response assembler | Counter/elapsed/waiting/reason được giữ khi reload |
| T6 | Regression/live diagnostics/report | Không vượt trần và không claim cancellation quá khả năng |

Tận dụng code reservation của branch `5432980` như tham khảo; không cherry-pick phase/request registry. Không sửa Planner để ép ba task cho mọi câu; G4 sẽ cải thiện sử dụng ngân sách.

## 7. Ma trận kiểm thử

Thêm `tests/agents/test_analysis_budget.py`, mở rộng `tests/test_resource_approval_phase2.py`, control/pending/connector/SQLRun tests. Test clock bằng fake clock deterministic; cancellation có integration local worker thực, không chỉ mock timeout exception.

| Ca | Assertion bắt buộc |
| --- | --- |
| 5 SQL + SQL thứ 6 | Thứ 6 không tới warehouse; trace rejected rõ |
| Primary/retry/probe/verification | Chung counter, retry tối đa ba, không budget mới |
| Pre-dispatch parse/semantic failure liên tiếp | Chặn vòng regenerate thứ tư sau ba retry, graceful failure và audit dù SQL dispatch count vẫn 0 |
| 3 task và task thứ 4 | Backend chặn, diagnostic không reset |
| Pending lâu rồi approve | Waiting không tăng active elapsed; reservation không count đôi |
| Double/concurrent approval, crash/restart/replay | Một dispatch, durable identity; recovery không cấp lại thời gian |
| Còn vài ms, provider retry/backoff chậm | Không SQL sau deadline, timeout per-call đúng |
| Warehouse timeout/interrupt thất bại | Local worker state đúng, quarantine và không dispatch trên connector bận |
| SQL/role/source/context đổi | Approval cũ không execute |
| Session song song/manual SQL | Budget/timeout client không lẫn, SQLRun độc lập |
| Provider remote không hỗ trợ cancel | Báo unknown, không tuyên bố remote stopped |

## 8. Lệnh và nghiệm thu

Lệnh triển khai dự kiến; đăng ký test mới vào wrapper cô lập G0:

```powershell
.venv\Scripts\python.exe scripts/run_chat_first_backend.py
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --live --run-label gate-3-budget
graphify update .
```

- [ ] Mọi data dispatch có budget/attempt identity; counters khớp instrumentation warehouse.
- [ ] Không vượt 3 task/5 SQL/120 active seconds/3 retry; không reset do resume/restart/diagnostic.
- [ ] Provider retry và warehouse cleanup có deadline thực; connector chưa sạch bị quarantine.
- [ ] Pending/concurrent replay execute-once; role/source/SQL/context thay đổi vô hiệu approval.
- [ ] EXPLAIN/estimated bytes/latency/HITL reason có nguồn và đơn vị, không dùng row_count giả chi phí.
- [ ] Regression, integrity/canary và review pass; lỗi provider vẫn hiện trong report.

## 9. Report, rollback và bàn giao G4

Report có timeline attempt/reservation/dispatch, active/wait duration, SDK timeout parameters đã xác minh, cancellation guarantees, quarantine/recovery, cost calibration và kết quả từng test/live. G4 nhận API budget để verification/probe không có đường riêng.

Version budget/pending snapshot; payload legacy thiếu state không tự cho resume unlimited, kết thúc an toàn hoặc yêu cầu chạy turn mới. Rollback giữ dữ liệu và không chạy old worker với pending mới không hiểu version. Không sửa warehouse. Áp dụng ponytail/graphify/requesting-code-review; không thêm framework scheduler hay distributed worker.

## 10. Điều kiện cho remediation DEV-01/05

G3 là dependency bắt buộc trước khi G4 cho phép lấp bằng chứng thiếu, truy vấn kiểm premise, thử dimension khác hoặc replan. Mọi probe/data query phát sinh từ các bước đó dùng cùng task/turn budget; không tạo một ngân sách riêng cho verification. G2 chỉ chuẩn hóa scope trước dependency này.

Bổ sung test nối đường G2 context → G3 reservation → approval/restart → G4 caller stub: scope không đổi, active time không reset, query/probe/retry được đếm đúng, hết budget không SQL mới và không ghi COMPLETED giả. Các số 3 task/5 SQL/120 giây/3 retry là trần, không là yêu cầu phải dùng hết.

Thực hiện theo T0–T6 của gate này và [implementation plan sửa lỗi, mục 7](remediation-implementation-plan.md). Ghi timeline thực và cách xử lý từng finding vào [báo cáo Word](../reports/agent-remediation-report.docx), cùng tham chiếu report G3. Review `gpt-6.1-sol` / `xhigh` read-only đến `APPROVE` fingerprint cuối trước khi bàn giao G4.
