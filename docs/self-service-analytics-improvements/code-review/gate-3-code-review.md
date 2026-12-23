# Gate 3 — Code review

**Ngày review:** 07/12/2026  
**Kết luận:** `CHANGES_REQUESTED` — chưa đủ điều kiện APPROVE Gate 3.  
**Base commit:** `82573df39bda285f69027b8fe76e79da55f70290`  
**Python code fingerprint được review:** `4acfba7815002d1e901f8da5c08dbc2ed50fd5acb7328eb5350cf2ed7087b4fb`

## 1. Phạm vi và phương pháp

Review trạng thái code trong working tree, đối chiếu với:

- [Plan tổng — Self-service analytics generalization](../../plans/self-service-analytics-generalization.md), phần G3.
- [Gate 3 implementation plan](../plan/gate-3-implementation-plan.md).
- [Gate 3 implementation report](../reports/gate-3-report.md).

Working tree chứa thay đổi chưa commit của nhiều gate. Phạm vi được xác định theo yêu cầu Gate 3, không coi toàn bộ diff so với base commit là thay đổi riêng của Gate 3. Fingerprint Python thực tế khớp fingerprint cuối trong report.

Áp dụng skill `requesting-code-review`: giao reviewer độc lập với ngữ cảnh yêu cầu riêng, sau đó reviewer chính kiểm tra và tái hiện các finding. Dùng `graphify` để tra luồng liên quan và `ponytail` để đánh giá độ phức tạp. Không sửa mã nguồn ứng dụng trong lượt review.

Các phần đã làm tốt: phân biệt reservation với dispatch, CAS chống duyệt lặp, tính retry trước khi gọi generator, interrupt cursor thuộc execution và quarantine connector khi cleanup không hoàn tất. Telemetry cũng phân biệt việc client dừng chờ với trạng thái hủy compute chưa xác minh được ở provider.

## 2. Findings cần xử lý

### G3-CR-01 — [P1] Supervisor đồng bộ không thực thi deadline đầy đủ

**Vị trí:** `src/agents/supervisor.py:1524–1533`, đặc biệt lời gọi `active_agent.invoke()` tại dòng 1529. Đường preflight đồng bộ cũng cần áp dụng cùng cơ chế deadline.

**Vấn đề:** Code kiểm tra thời gian còn lại trước khi gọi agent, nhưng không giới hạn thời gian thực thi đồng bộ và không loại kết quả về sau deadline. Một lời gọi bắt đầu khi ngân sách còn hợp lệ vẫn có thể vượt trần 120 giây rồi được ghi nhận thành công.

**Bằng chứng tái hiện:** Gọi public entrypoint `run_supervisor()` với budget do backend cấp và fake clock. Agent giả lập đưa thời gian từ 0 lên 121 giây trong `invoke()` rồi trả câu trả lời. Kết quả thực tế:

```text
status = COMPLETED
elapsed_active_seconds = 121.0
terminal_reason = None
final_answer = late answer
```

**Ảnh hưởng:** Đường đồng bộ/CLI không đáp ứng cùng hợp đồng active-time và late-result discard với đường bất đồng bộ; có thể báo hoàn tất dù đã hết ngân sách.

**Hướng sửa:** Dùng adapter thực thi đồng bộ có deadline, truyền execution context và cancellation token; loại kết quả muộn và chuẩn hóa terminal reason. Áp dụng cho cả preflight và agent execution. Không coi việc dừng chờ thread là bằng chứng provider đã dừng compute.

### G3-CR-02 — [P2] Nhiều DIRECT plan dùng trùng task identity, vượt trần 3 task

**Vị trí:** `src/agents/analytics/graph.py:248`; `src/agents/analytics/query_budget.py:518–519` và `545–550`.

**Vấn đề:** Mỗi DIRECT plan mới đều tạo task có ID `task_1`. Budget chỉ dùng raw task ID để xác định task đã được cấp ngân sách, nên các task thuộc những plan khác nhau bị tính thành một task. Mỗi lần executor mới chạy còn được coi là một lần sinh SQL ban đầu.

**Bằng chứng tái hiện:** Gọi analytics runnable bốn lần với bốn câu hỏi DIRECT khác nhau dưới cùng một budget. Repro dùng router, graph, task executor và các transition budget thật; giả lập schema, generator, kết quả warehouse và presentation. Kết quả thực tế:

```text
distinct_plan_ids = 4
task_results = [SUCCESS, SUCCESS, SUCCESS, SUCCESS]
task_ids = [task_1]
task_generation_counts = {task_1: 4}
task_retry_counts = {task_1: 0}
sql_dispatched_count = 4
stopped_reason = None
```

**Ảnh hưởng:** Bốn task phân tích khác nhau đều được thực hiện trong một turn dù trần là ba task. Counter và telemetry báo sai số task đã dùng.

**Hướng sửa:** Cấp task identity từ backend, phân biệt task theo plan và execution. Chỉ cho phép một initial generation đối với cùng logical task; những lần sinh lại phải chịu retry accounting. Thêm regression cho nhiều lần gọi analytics trong cùng turn.

### G3-CR-03 — [P2] Timeout bất đồng bộ làm mất kết quả task đã thành công

**Vị trí:** `src/agents/supervisor.py:1176–1189`; `src/agents/analytics/graph.py:472,567`; `src/agents/analytics/nodes.py:278–279`.

**Vấn đề:** Timeout handler lấy partial evidence từ session analytics. Tuy nhiên, payload này chỉ được lưu sau khi toàn bộ analytics graph trả về. Nếu outer deadline hủy graph trong lúc task sau đang chạy, artifact của task trước vẫn chỉ nằm trong state cục bộ và không tới timeout projection.

**Bằng chứng tái hiện:** Qua public entrypoint `arun_supervisor()`, analytics runnable và executor node thật: task đầu hoàn thành một budgeted dispatch và trả artifact `SUCCESS`; task thứ hai chờ quá deadline. Dùng ngân sách 0,2 giây để kiểm tra nhanh cùng cơ chế timeout. Kết quả thực tế:

```text
sql_dispatched_count = 1
first_task.query_artifact.status = SUCCESS
response.status = TIMEOUT
response.artifacts = None
response.data = None
```

**Ảnh hưởng:** Người dùng không nhận được phần dữ liệu đã chạy thành công. Phản hồi không đáp ứng yêu cầu giữ kết quả hợp lệ và trả `PARTIAL` khi hết ngân sách giữa chừng.

**Hướng sửa:** Lưu hoặc checkpoint evidence ngay khi từng task hoàn tất, gắn đúng turn/execution. Timeout projection phải đọc được phần state đã hoàn thành dù graph chưa kết thúc.

### G3-CR-04 — [P2] Approval timeout giữa lúc chạy lưu ERROR thay vì PARTIAL

**Vị trí:** `src/api/resource_approval.py:918–924`; đường phục hồi tại `src/api/conversation_turns.py:460–476`.

**Vấn đề:** Khi query đã được duyệt trả non-success, `continue_approval()` lưu trạng thái approval `FAILED` rồi thoát trước khi dựng partial continuation. Nếu snapshot có artifact thành công từ task trước, đường reload vẫn rơi vào fallback `ERROR` vì không có `execution_result.turn` đã lưu.

**Bằng chứng tái hiện:** Snapshot gồm task đầu `SUCCESS` và task thứ hai đang chờ duyệt. Pipeline giả lập hủy budget với `active_time_exhausted` rồi trả `TIMEOUT`. Kết quả sau projection:

```text
pending.status = FAILED
execution_result.turn = absent
turn.status = ERROR
turn.is_partial = True
successful_artifacts = 1
budget_terminal_reason = active_time_exhausted
```

**Ảnh hưởng:** Dữ liệu trước đó còn tồn tại nhưng trạng thái turn sai. `ERROR` bị loại khỏi tập context có thể tái sử dụng (`src/api/analysis_context.py:47,265`), nên người dùng không tiếp tục hỏi dựa trên kết quả từng phần này theo contract hiện có.

**Hướng sửa:** Khi còn artifact hợp lệ, dựng và persist partial continuation trước khi thoát nhánh lỗi. Giữ trạng thái thất bại của approval riêng với trạng thái `PARTIAL` của toàn bộ turn, kèm terminal reason và dữ liệu đã thu thập.

## 3. Kết quả kiểm chứng

Chạy lại harness cô lập bằng:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
```

| Nhóm | Kết quả |
| --- | --- |
| API | 121 passed |
| HITL | 35 passed |
| Evals | 95 passed |
| Gate 1 | 305 passed |
| Gate 2 | 53 passed |
| Gate 3 | 41 passed |
| **Tổng** | **650 passed, 0 failed** |
| Ruff | Pass |
| Git diff check | Pass |
| Storage integrity | Harness xác nhận inherited canaries và checkout `data/`, `outputs/` không đổi |

Bốn finding trên đều được tái hiện bằng kiểm tra deterministic riêng. Các repro dùng fake clock hoặc giả lập I/O ở ranh giới phù hợp; không gọi provider và không chạy warehouse live. Những repro này chưa được thêm vào regression suite của repository. Việc 650 test hiện có pass chưa bao phủ các lỗi đã nêu.

## 4. Giới hạn review và kết luận

- Chưa chạy frontend hoặc gọi provider live; chưa xác minh remote compute cancellation thực tế.
- Không đánh giá completeness của G4/G5 hoặc review lại toàn bộ hành vi G1/G2.
- Đường semantic probe bỏ qua Cost Guard/HITL đã tồn tại ở base revision; không tính thành finding hồi quy riêng của G3 trong lượt này.

**Gate 3 cần sửa bốn finding trên và bổ sung regression ở các public execution boundary trước khi APPROVE.** Kết luận này áp dụng cho fingerprint đã ghi ở đầu tài liệu; cần review lại bản sửa sau đó.

---

## 5. Review lần 2 — Sau bản sửa G3-CR-01 đến G3-CR-04

**Ngày review:** 07/12/2026  
**Kết luận lần 2:** `CHANGES_REQUESTED` — còn hai vấn đề P2 đã tái hiện.  
**Python code fingerprint được review:** `c9b1a42953c4ce42e659f62001dad0cf9969a8de5fe2231d973b96e5163e43d4`

Phần 1–4 phía trên giữ lại kết quả lịch sử trên fingerprint `4acfba78…`. Kết quả dưới đây áp dụng cho bản sửa `c9b1a429…`, đã khớp fingerprint trong report Gate 3 cập nhật. Các số dòng trong phần này thuộc bản sửa đó.

### 5.1. Trạng thái bốn finding cũ

| Finding | Kết quả review lần 2 |
| --- | --- |
| G3-CR-01 | Đã xử lý repro cũ. Sync preflight và agent execution có deadline, truyền context sang worker và loại câu trả lời về muộn. Repro fake clock 121 giây nay trả `TIMEOUT`, `active_time_exhausted`, không giữ đáp án muộn. |
| G3-CR-02 | Đã sửa trường hợp DIRECT; chưa xử lý đầy đủ MULTI_STEP. Xem phần 5.2. |
| G3-CR-03 | Đã xử lý repro cũ. Task đầu thành công, task sau timeout trong cùng graph nay trả `PARTIAL`, giữ artifact và dữ liệu task đầu. Cơ chế checkpoint mới còn lỗi ghi từ execution cũ, ghi riêng thành G3-CR-05 ở phần 5.3. |
| G3-CR-04 | Đã xử lý. Regression API xác nhận approval timeout sau task thành công giữ turn `PARTIAL`, reload đúng và tiếp tục xuất hiện trong context có thể tái sử dụng. |

### 5.2. G3-CR-02 còn lại — [P2] MULTI_STEP vẫn có thể vượt trần 3 task

**Vị trí:** `src/agents/analytics/planner.py:73–99`, đặc biệt phần chuẩn hóa tại dòng 93–97; budget gộp identity tại `src/agents/analytics/query_budget.py:553–555`.

**Nguyên nhân:** Canonical key đã chuyển sang dạng `plan_id:task_id`, nhưng `generate_analysis_plan()` vẫn giữ `plan_id` từ structured output của model và gán ID đó vào các task. Các lần lập kế hoạch độc lập có thể trả cùng một cặp ID hợp lệ, chẳng hạn `plan_1/task_1`. Budget coi chúng là cùng logical task, dù mục tiêu và nội dung phân tích khác nhau.

**Bằng chứng tái hiện:** Chạy planner node, `generate_analysis_plan()`, executor node, task executor và các transition reserve/generation/dispatch thật. Giả lập structured model trả bốn plan có mục tiêu khác nhau nhưng cùng `plan_id="plan_1"`, `task_id="task_1"`; schema, SQL generator và warehouse I/O được giả lập. Kết quả:

```text
goals = [Analysis 1, Analysis 2, Analysis 3, Analysis 4]
task_results = [SUCCESS, SUCCESS, SUCCESS, SUCCESS]
task_ids = [plan_1:task_1]
task_generation_counts = {plan_1:task_1: 4}
task_retry_counts = {plan_1:task_1: 3}
sql_dispatched_count = 4
stopped_reason = None
```

Trong hai dòng counter trên, `plan_1:task_1` là một chuỗi key duy nhất. Bốn task độc lập bị tính thành một task và ba retry; vì vậy task thứ tư vẫn được dispatch dù trần task là ba. Trần tổng SQL vẫn được giữ, nhưng trần task bị vượt.

**Yêu cầu sửa:**

- Cấp identity mới từ backend cho mỗi plan mới sinh từ model; không dùng ID do model đề xuất làm identity có thẩm quyền cho budget.
- Bảo đảm task identity duy nhất trong từng plan. Model hiện cũng có thể trả nhiều task trùng ID bắt đầu bằng `task_`; cần chuẩn hóa đồng bộ các tham chiếu phụ thuộc nếu đổi task ID.
- Giữ identity đã cấp khi resume/checkpoint cùng plan để không tính lại task hoặc cấp initial generation mới.
- Giữ nguyên trần 3 task / 5 SQL / 120 giây hoạt động / 3 retry; không tăng giới hạn để xử lý collision.

**Regression cần bổ sung:** Bốn lần lập MULTI_STEP plan với model cố ý trả cùng cặp ID, nội dung task khác nhau và cùng một turn budget. Ba task đầu được thực hiện; task thứ tư phải bị chặn trước generator/warehouse với `task_budget_exhausted`. Bổ sung trường hợp task ID trùng trong một plan và xác nhận resume cùng plan không bị tính thành task mới.

### 5.3. G3-CR-05 — [P2] Checkpoint từ worker cũ có thể ghi đè tiến độ lượt mới

**Vị trí:** `src/utils/session_context.py:180–187,287`; caller cuối executor tại `src/agents/analytics/nodes.py:458–469`. Liên quan cơ chế detached worker trong `run_with_budget_deadline_sync()`.

**Nguyên nhân:** Progress store vẫn dùng một entry theo `session_id`. `same_execution` chỉ quyết định có merge artifact cũ hay không; khi `execution_id` khác, helper vẫn ghi đè entry tại dòng 287. Worker đồng bộ đã timeout có thể tiếp tục chạy hoặc đang cleanup. Khi worker cũ đi tới checkpoint, nó không kiểm tra quyền ghi của execution hiện tại. Outer wrapper chỉ loại giá trị trả về sau khi tác vụ bên trong đã ghi checkpoint.

**Bằng chứng tái hiện:** Dùng `run_with_budget_deadline_sync()`, executor node và checkpoint helper thật; task giả lập chờ `Event` để điều khiển thứ tự worker hoàn tất:

1. Execution A thuộc `old-turn` chạy dưới budget 0,1 giây rồi timeout; worker còn chờ, budget A đã terminal.
2. Execution B thuộc `new-turn` trong cùng session hoàn thành một task và checkpoint dữ liệu `[{"n": 2}]`.
3. Lookup theo execution B tìm thấy dữ liệu đúng.
4. Cho worker A tiếp tục và trả artifact `TIMEOUT`. Trong lúc thoát, executor A ghi checkpoint cuối và thay entry của B bằng entry của A.
5. Lookup theo execution B trả `None`.

```text
before_late_callback:
  new_execution_progress_found = True
  data = [{n: 2}]

after_late_callback:
  old_budget.is_terminal = True
  stored_execution = chat_turn:review-late:old-turn
  requested_execution = chat_turn:review-late:new-turn
  new_execution_progress_found = False
```

**Ảnh hưởng:** Lượt mới mất evidence trong progress store. Nếu lượt mới tiếp tục timeout, timeout projection không lấy được kết quả đã thành công để dựng `PARTIAL`. Đây là lỗi ở checkpoint tiến độ; repro không khẳng định dữ liệu đã persist vào lịch sử bị xóa.

**Yêu cầu sửa:**

- Lưu tiến độ theo cả session và execution, hoặc áp dụng kiểm tra quyền ghi của execution hiện tại một cách atomic trước khi thay entry.
- Checkpoint của execution cũ không được thay, merge hoặc xóa dữ liệu thuộc execution mới trong cùng session, kể cả khi worker cũ đang thoát với `TIMEOUT`.
- Vẫn cho phép timeout handler đọc evidence hợp lệ đã có của chính execution bị dừng; không xóa toàn bộ partial evidence chỉ vì budget đã terminal.
- Ghi nhận việc loại cập nhật muộn; việc loại return value ở outer wrapper không thay thế kiểm soát tại điểm ghi checkpoint.

**Regression cần bổ sung:** Dùng hai execution trong cùng session và worker điều khiển bằng `Event` như trình tự trên. Sau callback muộn của A, lookup B phải vẫn giữ artifact/dữ liệu ban đầu; dựng phản hồi khi B timeout phải trả `PARTIAL` với dữ liệu đó. Bổ sung kiểm tra A không thể sửa trạng thái tiến độ của B.

### 5.4. Kiểm chứng và bàn giao lần 2

Review độc lập tiếp tục áp dụng `requesting-code-review`; reviewer chính đã tái hiện độc lập cả hai finding còn lại. Các repro dùng fake clock/task hoặc model/I/O giả lập ở boundary phù hợp; không gọi provider live và không sửa source.

| Nhóm kiểm chứng | Kết quả lần 2 |
| --- | --- |
| API | 121 passed |
| HITL | 35 passed |
| Evals | 95 passed |
| Gate 1 | 305 passed |
| Gate 2 | 53 passed |
| Gate 3 | 45 passed |
| **Tổng harness cô lập** | **654 passed, 0 failed** |
| Ruff | Pass |
| Git diff check | Pass |
| Storage integrity | Harness xác nhận inherited canaries và checkout `data/`, `outputs/` không đổi |

Các regression đã thêm cho bốn repro cũ đều pass. Hai repro còn lại trong lần review này chưa được thêm vào regression suite. Không đánh giá frontend, remote provider cancellation thực tế hoặc completeness của G4/G5 trong lượt này.

**Bàn giao cho Antigravity:** sửa nhánh MULTI_STEP còn lại của G3-CR-02 và lỗi checkpoint G3-CR-05; bổ sung regression nêu trên, chạy lại harness cô lập/lint, cập nhật fingerprint và report. Cần review lại bản sửa trước khi APPROVE Gate 3. Ba finding G3-CR-01, G3-CR-03 và G3-CR-04 được ghi nhận đã xử lý các repro cũ, không yêu cầu triển khai lại.

---

## 6. Review lần 3 — APPROVE Gate 3

**Ngày review:** 07/12/2026  
**Kết luận:** `APPROVE` — có thể chốt Gate 3 để chuyển sang Gate 4.  
**Python code fingerprint được duyệt:** `5b2de5303406cbcd36838fa562997586ad292acd6ff11f99c8b80e44e71c771b`  
**Finding cần xử lý còn mở trong phạm vi review:** không có.

Kết luận này áp dụng cho snapshot trên, thay thế trạng thái `CHANGES_REQUESTED` của hai lượt review trước. Lịch sử finding và bằng chứng cũ được giữ nguyên ở phần 1–5.

### 6.1. Xác nhận hai bản sửa cuối

| Finding | Kết quả kiểm chứng |
| --- | --- |
| G3-CR-02, nhánh MULTI_STEP | **Đã xử lý.** Planner deep-copy output và cấp UUID backend mới cho mỗi plan mới. Task ID trùng hoặc không chuẩn được chuẩn hóa, dependency được ánh xạ; resume giữ identity đã cấp. Repro bốn plan có cùng ID do model đề xuất nay nhận bốn identity backend khác nhau: ba task đầu `COMPLETED`, task thứ tư `SKIPPED`, tổng ba dispatch, lý do `task_budget_exhausted`. |
| G3-CR-05 | **Đã xử lý.** Progress store tách theo `(session_id, execution_id)`; quyền ghi và trạng thái execution được kiểm tra atomic. Repro worker A timeout, B lưu dữ liệu rồi A thoát muộn nay ghi nhận checkpoint A bị từ chối; dữ liệu B `[{"n": 2}]` và active execution B giữ nguyên. Evidence hợp lệ của execution đã detached vẫn đọc được theo đúng execution. |

Reviewer độc lập theo `requesting-code-review` kiểm tra thêm task ID bất thường/trùng, dependency remap, output model không bị sửa tại chỗ, retry khi tiếp tục cùng task, lookup execution khác và việc giữ partial sau detach. Không phát hiện defect mới có bằng chứng: **0 Critical / 0 Important / 0 Minor** trong phạm vi lượt kiểm tra.

Các finding G3-CR-01, G3-CR-03 và G3-CR-04 đã được xác nhận xử lý ở lượt trước; regression tương ứng tiếp tục pass trong harness lần này.

### 6.2. Kết quả kiểm chứng lần 3

Chạy lại toàn bộ harness cô lập, Ruff và kiểm tra diff:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
```

| Nhóm | Kết quả |
| --- | --- |
| API | 121 passed |
| HITL | 35 passed |
| Evals | 95 passed |
| Gate 1 | 305 passed |
| Gate 2 | 53 passed |
| Gate 3 | 47 passed |
| **Tổng** | **656 passed, 0 failed** |
| Ruff | Pass |
| Git diff check | Pass |
| Storage integrity | Harness xác nhận inherited canaries và checkout `data/`, `outputs/` không đổi |

Reviewer chính cũng chạy lại độc lập hai repro của lượt 2; cả hai cho hành vi đúng như phần 6.1. Hai regression mới đã được đưa vào suite: `test_g3_cr02_multistep_backend_mints_plan_ids_dedupes_tasks_and_preserves_resume` và `test_g3_cr05_detached_old_worker_cannot_overwrite_new_execution_progress`.

### 6.3. Đối chiếu bằng chứng live và phạm vi phê duyệt

Đã đọc trực tiếp `manifest.json`, `summary.json` và `observations.json` của run `outputs/self-service-analytics/gate-3/20261207T040223Z-9ffa9285/`. Fingerprint trong manifest khớp chính xác `5b2de530…`; không gọi lại provider trong lượt review này.

- Capture: `captured`; oracle, integrity và cleanup: `passed`; provider errors và fallback events đều bằng 0.
- DEV-05: `COMPLETED`, ba task / ba SQL dispatch, active elapsed 23.781 ms, task key có UUID backend.
- DEV-11: `CLARIFICATION_REQUIRED`, không dispatch SQL.
- DEV-12: `COMPLETED`, một task / một SQL dispatch, active elapsed 11.157 ms.

Phê duyệt này xác nhận code và các tiêu chí ngân sách/vòng đời thực thi của Gate 3 trong phạm vi đã review. Không thay thế đánh giá completeness của G4/G5, chất lượng phân tích ở các gate sau hoặc xác nhận remote compute cancellation thực tế. Không có thay đổi mã nguồn ứng dụng trong lượt review; chỉ nối kết quả vào tài liệu này.
