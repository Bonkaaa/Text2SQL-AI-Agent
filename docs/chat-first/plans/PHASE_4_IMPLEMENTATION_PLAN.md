# Kế hoạch triển khai Phase 4 · Xác nhận tài nguyên ở backend

Ngày lập 2026-11-13. Phase 4 cho chủ lượt tự xác nhận truy vấn nặng và khôi phục được trạng thái khi mở lại hội thoại. Phạm vi gồm phần backend của HITL-01 đến HITL-03 và dữ liệu kết quả từng phần cho Phase 5. Phase 5 phụ trách banner, nút thao tác và cách trình bày kết quả. [Kế hoạch tổng](../../CHAT_FIRST_IMPLEMENTATION_PLAN.md#phase-4--xác-nhận-tài-nguyên-ở-backend) · [ADR-0004, D3–D4](../../decisions/0004-chat-first-self-service-mvp.md#d3--kết-quả-gắn-với-từng-lượt-chat) · [Rà soát chức năng](../../FRONTEND_BACKEND_FUNCTIONAL_AUDIT.md#phê-duyệt-truy-vấn)

## Điểm xuất phát

- Phase 2 đã có quyền sở hữu `Conversation`, `turn_id`, khóa một lượt hoạt động và cơ chế phục hồi lịch sử. Phase 3 gửi `session_id`, `turn_id`, `approval_id` khi quyết định rồi đọc lại hội thoại. Dùng lại các hợp đồng này để mở rộng backend và chạy baseline trên cây làm việc hiện tại trước khi sửa. [Quản lý lượt](../../../src/api/conversation_turns.py) · [Workspace](../../../src/frontend/hooks/useWorkspace.ts) · [Baseline Phase 0](../reports/PHASE_0_BASELINE.md) · [Kết quả Phase 3](PHASE_3_IMPLEMENTATION_PLAN.md#kết-quả-triển-khai)
- Gateway vẫn yêu cầu Admin, còn đường pending gọi thẳng DuckDB với SQL lưu trong bản ghi. Kho pending cho phép lấy lại quyền xử lý sau khi lease hết hạn. Cần chạy lại kiểm tra an toàn qua Control Pipeline và ngăn lấy lại quyền chạy khi kết quả của lần trước chưa xác định. [Query API](../../../src/api/routes/query.py) · [Pending store](../../../src/agents/control_pipeline/pending_store.py) · [Control Pipeline](../../../src/agents/control_pipeline/builder.py)
- Analytics executor đang đi qua danh sách `PLANNED` kể cả sau `BLOCKED_HITL`. Gateway gom pending theo phiên và mốc thời gian. Cần dừng tại task đầu tiên cần xác nhận, gắn yêu cầu trực tiếp với lượt và tiếp tục từ kế hoạch đã lưu. [Analytics executor](../../../src/agents/analytics/nodes.py) · [Task executor](../../../src/agents/analytics/task_executor.py) · [Response assembler](../../../src/utils/response_assembler.py)

## 4A · Quy tắc và hợp đồng

### Kiểm tài nguyên trong Control Pipeline

1. Giữ thứ tự **AST SELECT-only và chuẩn hóa SQL/LIMIT → RBAC theo quyền hiện tại → giới hạn tài nguyên cứng → ngưỡng cảnh báo → executor có timeout → audit**. Kiểm tra giới hạn với ngân sách hiệu lực nhỏ nhất giữa cấu hình hệ thống và giới hạn của người dùng. Ước tính vượt trần trả `BLOCKED_COST` và gợi ý thu hẹp câu hỏi. Mọi nhánh bị chặn đều kết thúc trước warehouse executor và trước khi tạo yêu cầu xác nhận. [Nodes kiểm soát](../../../src/agents/control_pipeline/nodes.py) · [Quyền và ngân sách](../../../src/models/rbac.py) · [Cấu hình](../../../src/config.py)
2. Khi HITL bật, dùng ngưỡng hiện có `hitl_budget_ratio_threshold` (mặc định 40% ngân sách hiệu lực) **hoặc** `hitl_rows_threshold` (mặc định 500.000 dòng) trên ước tính hợp lệ. Chạm một ngưỡng là đủ để cảnh báo nếu vẫn trong giới hạn cứng. Bỏ ảnh hưởng quyết định của điểm rủi ro tổng hợp, heuristic về bảng lớn/thiếu lọc thời gian và cờ HITL đầu vào. Kiểm từng caller của evaluator trước khi sửa chữ ký. [Bộ đánh giá hiện tại](../../../src/agents/control_pipeline/hitl_evaluator.py)
3. Dùng preview từ `EXPLAIN` hiện có. Phân biệt kế hoạch hợp lệ có số dòng ước tính bằng 0 với kế hoạch thiếu số liệu, không đọc được hoặc lỗi binder/catalog. Khi dữ liệu ước tính cần cho giới hạn cứng thiếu hoặc không đáng tin, trả lỗi Cost Guard theo hướng fail-closed, không tạo cảnh báo. Khi thiếu một số liệu tùy chọn, để `null` trong hợp đồng. Rà nhánh gán cardinality mặc định và giá trị đại diện vượt budget để lỗi ước tính không xuất hiện như số đo thật. [DuckDB connector](../../../src/utils/db_connector.py)

### Định danh và trạng thái API

- Dùng `QueryResponse.approval` cho cảnh báo hiện hành trong `/query/ask` và `messages[].metadata_json` của `GET /api/v1/conversations/{id}`. Payload có `approval_id`, `session_id`, `turn_id`, `task_id`, `reason`, `sql_preview`, `estimated_bytes`, `estimated_rows` và `expires_at` UTC ISO 8601. `session_id` chính là ID hội thoại. Tiếp tục điền `approval_id`, `requires_hitl` và các trường xem trước tương thích từ cùng bản ghi để Workspace Phase 3 còn đọc được. Dùng riêng `sql_preview` cho SQL chờ và giữ provenance của các truy vấn đã chạy theo task. [Schema API](../../../src/models/api_schemas.py) · [API hội thoại](../../../src/api/routes/conversations.py)
- Giữ `POST /api/v1/query/approve`. Bắt buộc `session_id`, `turn_id`, `approval_id` và `approved`. `task_id` tùy chọn để tương thích với Workspace Phase 3. Nếu gửi thì phải khớp, còn backend luôn lấy task từ bản ghi. Nhận `rejection_reason` tùy chọn. Dùng danh tính JWT và tài khoản đang hoạt động, kiểm chủ `Conversation` rồi mới đọc yêu cầu hay kết quả đã lưu. Analyst và Admin đều quyết định được cho lượt của chính mình. SQL, role và token phiên từ client không cấp quyền thực thi.
- Trả định danh của quyết định vừa gửi, `approved` theo quyết định thực sự đã lưu, `status`, `message` và ảnh chụp lượt dưới `turn` khi có. `turn` dùng cùng cấu trúc `QueryResponse` với lịch sử. Nếu sau quyết định có cảnh báo mới, nó nằm trong `turn.approval` với ID mới. `status` của quyết định phản ánh đúng task vừa xử lý, còn `turn.status` phản ánh cả lượt. Giữ `data` và `columns` hiện có cho caller đang đọc hai trường này.

| Trường hợp | Hợp đồng dự kiến |
| --- | --- |
| Yêu cầu khớp và đang chờ | Lượt `PENDING_APPROVAL`, có `approval` và `active_turn_id`. |
| Quyết định đã được claim, worker vẫn xử lý | Quyết định `PROCESSING`, lượt `PROCESSING_APPROVAL`. Request lặp nhận trạng thái đang xử lý. |
| Task hoàn tất hoặc bị chặn sau khi kiểm lại | Trả `SUCCESS`, `DB_ERROR`, `TIMEOUT`, mã chặn của Control Pipeline hoặc `FAILED` theo kết quả thực. Lượt có thể hoàn tất, dừng với lỗi hoặc chờ xác nhận task tiếp theo. |
| Hủy hoặc hết hạn | Quyết định/lượt lần lượt là `REJECTED`/`CANCELLED` hoặc `EXPIRED`/`EXPIRED`. Lượt kết thúc, bỏ cảnh báo hiện hành và giải phóng `active_turn_id`. |
| Gửi lại ID đã có kết quả | Trả quyết định đã lưu cùng ảnh chụp hiện tại của lượt. Có thể giữ `ALREADY_APPROVED` và `ALREADY_REJECTED` cho kết quả thành công hoặc hủy đã ghi. Lỗi, timeout và hết hạn giữ đúng mã đã ghi. |
| Thiếu định danh, sai định danh hoặc sai chủ | `422` khi thiếu trường bắt buộc, `404` khi bộ ID không khớp hoặc hội thoại thuộc tài khoản khác. `401` khi thiếu phiên xác thực hợp lệ. |
| Ghi lịch sử thất bại | `503 TURN_PERSISTENCE_FAILED`. Đọc lại hoặc retry đối chiếu kho pending trước khi quyết định bước tiếp theo. |

Tính `expires_at` một lần từ `created_at + 900 giây`. Tại `now >= expires_at`, yêu cầu còn `PENDING` chuyển nguyên tử sang `EXPIRED`. Kiểm trong các đường đọc hội thoại, gửi lượt mới và nhận quyết định. Dùng cùng cơ chế khi xóa hội thoại. Claim hợp lệ trước hạn được xử lý tới kết quả. Lease xử lý 60 giây và timeout SQL 30 giây theo mặc định là hai mốc riêng. Dùng đồng hồ giả để kiểm ngay trước và đúng ranh giới hết hạn. [Vòng đời lượt](../../../src/api/conversation_turns.py) · [Cấu hình](../../../src/config.py)

## 4B · Quyết định, thực thi và phục hồi

### 1. Dừng ở đúng task và lưu đủ dữ liệu để tiếp tục

- Truyền `turn_id` từ Gateway qua Supervisor đến Analytics. Lấy SQL sau AST sanitizer từ kết quả có cấu trúc của Control Pipeline. Khi gặp `BLOCKED_HITL`, dừng vòng executor trước task kế tiếp và trả trạng thái chờ qua nhánh riêng của graph. Supervisor chuyển tiếp trạng thái chờ của lượt hiện tại và kết thúc lần gọi, trước khi gọi thêm công cụ cho lượt đó. Lưu `PendingApproval` gồm chủ lượt, `session_id`, `turn_id`, `plan_id`, `task_id`, SQL đã chuẩn hóa, lý do và ước tính. Lưu snapshot tối thiểu của `AnalyticsState` gồm câu hỏi, mode, kế hoạch, vị trí dừng và artifact đã có. Dùng khóa định danh này thay cho tra theo thời gian, thông báo văn bản hoặc tên task trùng giữa các lượt. [Analytics graph](../../../src/agents/analytics/graph.py) · [Kiểu kế hoạch và task](../../../src/models/artifacts.py) · [Supervisor](../../../src/agents/supervisor.py)
- Tái dùng `SQLitePendingApprovalStore` và metadata lượt. Nâng cấp schema SQLite theo hướng bổ sung trường nullable cho dữ liệu cũ. Khi mở lượt cũ, chỉ gắn yêu cầu nếu có thể đối chiếu duy nhất với chủ, lượt, task và SQL đã kiểm tra. Dùng `created_at` gốc để tính hạn. Yêu cầu cũ thiếu dữ liệu để xác minh hoặc tiếp tục được kết thúc với thông báo gửi câu hỏi mới. Lịch sử kết quả cũ vẫn đọc qua hợp đồng Phase 2–3.

### 2. Chốt quyết định nguyên tử và chạy qua pipeline

- Kiểm quyền và liên kết lượt dưới khóa `Conversation`, rồi cập nhật pending bằng compare-and-set với trạng thái, hạn và bộ ID đúng. Quyết định hợp lệ đầu tiên thắng, kể cả hai request đến cùng lúc. Ghi `PROCESSING` cùng định danh worker khi nhận tiếp tục, hoặc ghi trạng thái terminal ngay khi hủy/hết hạn. Chốt kết quả bằng compare-and-set có kiểm định danh worker. Giải phóng giao dịch trước khi gọi warehouse. [Khóa lượt](../../../src/api/conversation_turns.py) · [Claim và resolve](../../../src/agents/control_pipeline/pending_store.py)
- Sau khi claim, dùng role và giới hạn hiện hành của chủ lượt để đưa SQL đã lưu qua AST, RBAC và Cost Guard một lần nữa. Chỉ bỏ bước hỏi xác nhận cho đúng SQL chuẩn hóa đã được claim; nếu SQL chuẩn hóa thay đổi, yêu cầu kiểm lại với cảnh báo mới khi còn cần xác nhận. Nếu quyền hiện tại, giới hạn cứng hoặc khả năng ước tính không còn cho phép thì trả lỗi tương ứng và dừng. Dùng executor, LIMIT, timeout và audit của Control Pipeline. Một quyết định chỉ cấp một lần thử cho task đã xác nhận, còn vòng tự sửa lỗi của lượt thông thường vẫn có trần ba lần.
- Chọn pending record làm đường thực thi của chat. Kết quả đã ghi được nạp vào task hiện hành từ đúng `approval_id`. Tiếp tục Analytics tại bước sau task đó, giữ các artifact đã hoàn tất và dùng lại bước đánh giá bằng chứng/tổng hợp. Nếu task tiếp theo cần xác nhận, tạo ID mới tại lúc chạm ngưỡng. Trước khi bỏ fallback resume của Gateway, chạy lại fixture checkpoint Phase 0 và rà caller nội bộ. Giữ cơ chế `interrupt`/resume cho caller nội bộ đã được xác minh cần dùng. Với checkpoint-only cũ không có bản ghi đủ căn cứ cho hợp đồng mới, kết thúc lượt và hướng dẫn gửi câu hỏi mới. Mỗi yêu cầu chat chỉ có một đường thực thi, kể cả khi cả checkpoint và pending record đều tồn tại. [Baseline hai đường HITL](../reports/PHASE_0_BASELINE.md#các-đường-hitl-cho-phase-4) · [Task executor](../../../src/agents/analytics/task_executor.py)

### 3. Đồng bộ lịch sử từ kết quả bền vững

- Ghi kết quả của task đã claim vào pending store trước khi cập nhật lịch sử. Lưu kết quả tiếp tục của lượt hoặc liên kết tới pending kế tiếp bằng cùng `session_id` và `turn_id`, với `approval_id` nguồn để phục hồi giữa hai lần ghi. Dùng chung đường đồng bộ cho quyết định vừa xử lý, đọc hội thoại và retry. Kiểm cả khi pending đã đổi trạng thái nhưng tin nhắn vẫn ghi `PENDING_APPROVAL` hoặc `PROCESSING_APPROVAL`. Nếu giao dịch dừng trước khi claim và pending còn nguyên, khôi phục chờ hoặc hết hạn theo đồng hồ server. Đồng bộ vào đúng tin nhắn assistant theo `turn_id`. Retry một ID cũ được đọc lại kết quả của ID đó và không chuyển trạng thái cảnh báo mới. [Hoàn tất lượt](../../../src/api/routes/query.py) · [Phục hồi lượt](../../../src/api/conversation_turns.py)
- Khi worker đã mất và task còn `PROCESSING` mà chưa có kết quả bền vững, sau lease chốt `FAILED` với lý do kết quả thực thi chưa xác định và giải phóng lượt. Không reclaim để chạy lại SQL. Nếu task đã có kết quả nhưng tiến trình tiếp tục Analytics bị gián đoạn, nạp phần đã lưu và chỉ tiếp tục khi có bằng chứng bền vững rằng bước kế tiếp chưa bắt đầu. Nếu không xác định được, kết thúc lượt với phần đã lưu và hướng dẫn gửi câu hỏi mới. Kiểm cả mất kết nối client trong lúc worker còn sống và tiến trình dừng sau khi DuckDB đã nhận lệnh.
- Với hủy, hết hạn hoặc lỗi làm dừng lượt, giữ artifact đã chạy và đánh dấu task còn lại theo lý do. Bổ sung `is_partial` khi đã có kết quả nhưng lượt chưa hoàn tất. `tasks` ghi trạng thái từng task. `executed_queries` dựa vào bằng chứng thực thi, còn bảng và biểu đồ lấy từ artifact có dữ liệu tương ứng. Một task chạy thành công và trả 0 dòng vẫn là task đã chạy. Audit ghi danh tính đã xác thực và định danh lượt/task/approval, gồm cả quyết định hủy, hết hạn và kết quả chưa xác định. Dùng lại các view và trường kết quả Phase 3 qua hợp đồng lưu trữ. [Response assembler](../../../src/utils/response_assembler.py) · [Response package](../../../src/models/artifacts.py) · [Audit logger](../../../src/utils/audit_logger.py)

## Nghiệm thu và bàn giao

- Áp dụng `ponytail` mức full và tái sử dụng pipeline, kho pending và runner hiện có.
- Phase 5 áp dụng `ui-ux-pro-max`, `ui-styling` và `frontend-design` cho banner và kết quả theo lượt. Dùng token và locale Việt/Anh hiện có, kiểm desktop và 375 px, bàn phím, focus và độ tương phản. Phase 4 kiểm tương thích hợp đồng với Workspace.
- Sau kiểm thử, dùng `requesting-code-review` để giao diff Phase 4, kế hoạch và kết quả test cho subagent chỉ đọc `gpt-6.1-sol` với reasoning `xhigh`. Reviewer truy vấn Graphify trước khi đọc code. Sửa các phát hiện Critical và Important đã xác minh rồi gửi lại để kiểm.

| Ca kiểm | Kỳ vọng |
| --- | --- |
| Dưới ngưỡng, chạm từng ngưỡng, đúng trần và vượt trần | Dưới cả hai ngưỡng chạy thẳng. Chạm một ngưỡng trong budget tạo đúng một cảnh báo. Vượt trần hoặc ước tính không đáng tin không có pending và không chạy SQL. Heuristic đơn lẻ không kích hoạt HITL. |
| AST, RBAC và kiểm lại lúc xác nhận | Câu lệnh ghi dữ liệu và Analyst truy cập cột bị chặn dừng trước thực thi. Ca role hạ hoặc giới hạn giảm sau khi cảnh báo dừng ở kiểm tra hiện hành. SQL thực thi khớp SQL chuẩn hóa đã xác nhận. |
| Quyền, định danh và cạnh tranh | Analyst và Admin tự xác nhận hoặc hủy trên lượt của mình. Tài khoản khác, kể cả Admin, không thao tác hoặc đọc được kết quả qua ID. ID sai hoặc thiếu không thực thi. Hai lần tiếp tục chạy tối đa một lần. Nếu hủy thắng thì không chạy. Nếu tiếp tục thắng thì lần hủy nhận trạng thái của quyết định đã chốt. Hai hội thoại độc lập giữ đúng task và kết quả khi request về đảo thứ tự. |
| Đồng hồ và đọc lại | Tại `899,999 giây` còn hiệu lực, tại `900 giây` hết hạn. Đọc lại giữ nguyên mốc. Lượt hết hạn nhường chỗ cho lượt mới. Task đã claim trước hạn vẫn có thể hoàn tất. |
| Kết quả từng phần và nhiều task | Một task nhẹ chạy xong trước hai task nặng. Khi task nặng đầu đang chờ, task nặng sau chưa chạy và chưa có cảnh báo. Tiếp tục lần lượt sinh hai ID khác nhau. Hủy/hết hạn giữa lượt giữ kết quả đã có, không đánh dấu task còn lại đã chạy. |
| Lỗi thực thi, lỗi lưu và tiến trình dừng | DB error/timeout có trạng thái đúng và không đổi thành `SUCCESS` khi retry. Lỗi ghi lịch sử sau khi đã lưu kết quả phục hồi đúng lượt. Worker mất sau claim hoặc sau khi DuckDB nhận lệnh không làm lần đọc/retry chạy lại SQL. Kiểm cả dữ liệu cũ và trường hợp checkpoint cùng tồn tại. |

- Mở rộng test hiện có cho Cost Guard/evaluator, pending store, assembler, task executor và hai đường HITL ở baseline. Thêm ca API cạnh tranh và phục hồi nếu bộ hiện có chưa bao phủ. Dùng đồng hồ giả, barrier điều phối request và đếm số lần gọi warehouse executor theo task. Dùng ASGI với JWT thật, SQLite ứng dụng, pending DB và checkpoint tạm. Chạy ít nhất một ca tiếp tục qua Control Pipeline và DuckDB thật trên dữ liệu thử, dùng SQL generator stub để ca kiểm lặp lại được. Giữ các tệp dữ liệu, audit và trace cô lập theo runner Phase 0. [Runner](../../../scripts/run_chat_first_backend.py) · [Test API baseline](../../../tests/test_chat_first_baseline.py) · [Test kho pending](../../../tests/agents/test_pending_store_durable.py)
- Sau khi triển khai, chạy Ruff, runner backend và kiểm hợp đồng hiện tại của Workspace. Thêm các ca Phase 4 vào nhóm test tương ứng của runner. Cập nhật graphify sau khi sửa code. Review diff và kết quả theo skill requesting-code-review trước khi bàn giao.

```powershell
ruff check . --no-cache
python -B scripts/run_chat_first_backend.py
npm.cmd --prefix src/frontend run type-check -- --incremental false
npm.cmd --prefix src/frontend test -- --reporter=dot
graphify update .
```

Bàn giao kèm ví dụ phản hồi khi chờ, đang xử lý, có cảnh báo kế tiếp, hủy, hết hạn và có kết quả từng phần. Ghi lệnh, kết quả thực tế, số lần chạy SQL trong các ca cạnh tranh và phục hồi, cùng giới hạn còn mở. Phân biệt ca mock với ca chạy qua API và DuckDB thật. Bàn giao hợp đồng cho Phase 5 khi ma trận nghiệm thu đạt.

### Ví dụ cho Phase 5

Các đoạn dưới đây trích trường cần cho giao diện. Dùng `turn.status` để render cả lượt và `status` cấp ngoài của `/approve` để phản ánh quyết định vừa gửi.

- Đang chờ qua `/ask` hoặc lịch sử. `{"status":"PENDING_APPROVAL","requires_hitl":true,"approval_id":"a1","approval":{"approval_id":"a1","session_id":"c1","turn_id":"bf7fa462-38c7-4c04-9e8c-a02cfbb54014","task_id":"task_2","reason":"Ước tính tài nguyên chạm ngưỡng cảnh báo.","sql_preview":"SELECT r_name FROM region LIMIT 1000","estimated_bytes":1024,"estimated_rows":5,"expires_at":"2026-11-13T10:15:00+00:00"}}`
- Đang xử lý. `{"approval_id":"a1","approved":true,"status":"PROCESSING","turn":{"status":"PROCESSING_APPROVAL","approval_id":"a1","approval":null}}`
- Task thứ hai thành công, task thứ ba chờ. `{"approval_id":"a1","approved":true,"status":"SUCCESS","turn":{"status":"PENDING_APPROVAL","approval_id":"a2","is_partial":true}}`. `turn.approval` có cùng cấu trúc với cảnh báo đầu.
- Hủy cảnh báo thứ hai. `{"approval_id":"a2","approved":false,"status":"REJECTED","turn":{"status":"CANCELLED","approval":null,"is_partial":true}}`. Lấy dữ liệu đã chạy từ `turn.artifacts` và trạng thái các bước từ `turn.tasks`.
- Hết hạn. `{"approval_id":"a2","approved":false,"status":"EXPIRED","turn":{"status":"EXPIRED","approval":null,"is_partial":true}}`. Đọc hội thoại cũng kết thúc lượt hết hạn và giải phóng `active_turn_id`.

### Biên bản kiểm thử

- Ruff, `git diff --check` và frontend type-check qua. Vitest qua 102 ca. Runner backend qua 78 ca API và 29 ca HITL, xác nhận `data/` và `outputs/` giữ nguyên. Graphify đã cập nhật.
- Runner Phase 0 dùng dữ liệu cô lập. Ca API với SQL generator stub đi qua Control Pipeline và DuckDB thật. Task nhẹ thực thi trước, task nặng thứ nhất thực thi sau xác nhận, cảnh báo thứ hai nhận ID mới. Retry ID đầu và hủy ID thứ hai giữ bộ đếm thực thi ở 2 và giữ hai artifact đã hoàn tất.
- Ca quyết định cạnh tranh dùng worker giả lập có barrier. Hủy nhận `PROCESSING` sau khi tiếp tục đã claim. Ca đồng hồ giả kiểm hủy trước hạn và hết hạn đúng 900 giây. Reviewer cũng kiểm Supervisor thật với mô hình giả lập gọi hai Analytics tool song song.
- Phạm vi chạy kiểm thử là backend một tiến trình với dữ liệu thử. Mô hình thật và giao diện cảnh báo mới thuộc đợt nghiệm thu tiếp theo.
