# Kế hoạch triển khai Phase 5 · Cảnh báo tài nguyên và kết quả từng phần trên UI

Ngày lập: 2026-11-13. Phase này nối giao diện chat với hợp đồng xác nhận tài nguyên của Phase 4, hoàn thiện phần UI của HITL-01 đến HITL-03 và D3/D4. [Kế hoạch tổng](../../CHAT_FIRST_IMPLEMENTATION_PLAN.md#phase-5--cảnh-báo-tài-nguyên-và-kết-quả-từng-phần-trên-ui) · [ADR-0004](../../decisions/0004-chat-first-self-service-mvp.md) · [Hợp đồng Phase 4](../plans/PHASE_4_IMPLEMENTATION_PLAN.md#ví-dụ-cho-phase-5).

## Điểm xuất phát và ranh giới

- Phase 3 đã đưa kết quả theo lượt vào `MessageItem`/`TurnResult` và tách state theo hội thoại trong `useWorkspace`. Phase 4 đã trả `QueryResponse.approval`, `is_partial`, `tasks`, `artifacts` và `ApprovalResponse.turn`; lịch sử lưu ảnh chụp lượt trong `messages[].metadata_json`. Dùng các trường này làm căn cứ hiển thị. [Workspace hook](../../../src/frontend/hooks/useWorkspace.ts) · [Kiểu API](../../../src/models/api_schemas.py) · [API hội thoại](../../../src/api/routes/conversations.py).
- Banner hiện nằm cuối luồng chat, chỉ hiện cho Admin, dùng `estimated_cost_bytes`/`sql` dạng cũ và còn nói “quản trị viên phê duyệt”. Hook gửi quyết định cho tin nhắn chờ cuối cùng rồi bỏ qua `ApprovalResponse.turn`. Kiểu TypeScript còn thiếu các trạng thái và trường Phase 4. [ConversationPanel](../../../src/frontend/components/workspace/ConversationPanel.tsx) · [Banner](../../../src/frontend/components/workspace/HITLApprovalBanner.tsx) · [Frontend API types](../../../src/frontend/types/api.ts).
- `MessageItem` chỉ mở kết quả cho trạng thái thành công hoặc `PARTIAL`, nên lượt `CANCELLED`/`EXPIRED`/`ERROR` có dữ liệu đã chạy chưa hiện phần đó. `TurnResult` có thể dùng `response.sql` làm SQL kết quả dù đây là SQL của cảnh báo đang chờ; `TraceView` ghép artifact theo vị trí và đánh dấu mọi task bằng biểu tượng thành công. Cần hiển thị theo bằng chứng thực thi và `task_id`. [MessageItem](../../../src/frontend/components/workspace/MessageItem.tsx) · [TurnResult](../../../src/frontend/components/workspace/TurnResult.tsx) · [TraceView](../../../src/frontend/components/workspace/views/TraceView.tsx).
- Giữ phạm vi trong chat. Toast, chấm báo mới và điều hướng từ thông báo thuộc Phase 6; cấu hình bản demo dùng chung thuộc Phase 7. Không thêm endpoint, kho state hoặc dependency mới nếu hợp đồng Phase 4 đã đủ. Giữ nguyên diff hiện có của người dùng.

Kiểm tra nền trước khi viết plan: `npm.cmd --prefix src/frontend run type-check -- --incremental false` đạt; 11 ca Vitest trong `conversation.test.tsx` và `useWorkspace.test.ts` đạt. Các fixture HITL cũ chưa kiểm hợp đồng Phase 4, vì vậy kết quả này chỉ là baseline. Python của sandbox hiện không khởi chạy được; khi triển khai phải chạy backend bằng interpreter hoạt động của môi trường dự án và ghi kết quả thực tế.

## Hợp đồng hiển thị cần giữ

| Nguồn | Trường dùng | Quy tắc UI |
| --- | --- | --- |
| `/query/ask` và `GET /conversations/{id}` | `session_id`, `turn_id`, `status`, `approval`, `is_partial`, `tasks`, `artifacts`, `response_package` | `approval` chỉ cho phép thao tác khi lượt `PENDING_APPROVAL` và bộ ID khớp hội thoại/tin nhắn đang hiển thị. `metadata_json` của lịch sử đi qua cùng đường render với phản hồi mới. |
| `POST /query/approve` | `approval_id`, `status`, `message`, `turn` | `status` cấp ngoài mô tả **quyết định vừa gửi**; `turn.status` và `turn.approval` mô tả **toàn lượt**. Cảnh báo tiếp theo lấy từ `turn.approval`, không lấy lại `approval_id` cấp ngoài. |
| `GET /conversations/{id}` | `active_turn_id`, `messages[].turn_id`, `messages[].metadata_json` | Đọc lại sau refresh, đổi hội thoại, lỗi mạng hoặc trạng thái `PROCESSING`. `active_turn_id` quyết định khi nào khóa composer; không suy đoán từ nút vừa bấm. |

Trạng thái cần phân biệt trong UI: `PENDING_APPROVAL` có nút **Tiếp tục/Hủy**; `PROCESSING_APPROVAL` chỉ báo đang xử lý và cho **Kiểm tra lại**; `COMPLETED`/`SUCCESS` hiển thị kết quả trọn vẹn; `PARTIAL`, `CANCELLED`, `EXPIRED` hoặc lỗi có `is_partial` giữ phần đã chạy và nêu giới hạn; `SECURITY_BLOCKED`/lỗi không có dữ liệu hiện lý do phù hợp. Không đổi `PROCESSING`, `DB_ERROR`, `TIMEOUT`, `REJECTED` hoặc HTTP 4xx/5xx thành hoàn tất ở client. Với quyết định đã được xử lý trước đó, dùng ảnh chụp `turn` server trả để hòa giải trạng thái.

## Trình tự triển khai

### 5A · Chốt kiểu dữ liệu và phép ghép lượt

1. Cập nhật `ApprovalPreview`, `QueryResponse`, `ApprovalRequest`, `ApprovalResponse`, `AnalysisTask` và artifact TypeScript theo Pydantic Phase 4. `session_id`, `turn_id`, `approval_id` là bắt buộc khi gửi quyết định; `task_id` gửi kèm nếu có. Thêm `approval.reason`, `sql_preview`, `estimated_bytes`, `estimated_rows`, `expires_at`; thêm `turn`, `is_partial`, `skip_reason` và `task_id` tùy chọn của output artifact. Giữ các trường legacy để đọc lượt cũ. [API types](../../../src/frontend/types/api.ts) · [API client](../../../src/frontend/lib/api-client.ts).
2. Trong `useWorkspace`, quyết định nhận định danh cố định của **tin nhắn** (`conversationId`, `turnId`, `approvalId`, `taskId`) tại lúc người dùng bấm. Chỉ gửi khi preview còn khớp state hiện tại; khóa lần bấm lặp cho ID đó. Cập nhật đúng tin nhắn bằng `response.turn` trước, rồi đọc lại đúng hội thoại để đối chiếu dữ liệu bền vững. Nếu người dùng đã chuyển sang hội thoại khác, chỉ sửa state của hội thoại nguồn. Nếu lần đọc lại lỗi, giữ ảnh chụp `turn` đã nhận và hiện cách **Kiểm tra lại**, không báo thành công theo boolean `approved`. [Hook](../../../src/frontend/hooks/useWorkspace.ts).
3. Khi `/approve` trả `PROCESSING`, giữ trạng thái đang xử lý, vô hiệu nút quyết định cũ và cho đọc lại. Khi HTTP lỗi hoặc mất kết nối, giữ ID cảnh báo để kiểm tra lại; không tự gửi một quyết định khác hay tự chạy SQL. `503 TURN_PERSISTENCE_FAILED` cần thông báo riêng. `401` tiếp tục theo luồng xác thực Phase 1. Ảnh chụp cũ từ GET không được ghi đè kết quả mới hoặc tái tạo hội thoại đã xóa.

### 5B · Cảnh báo nằm dưới đúng lượt chờ

1. Đưa `HITLApprovalBanner` vào trong `MessageItem` của assistant đang chờ thay vì dưới tin nhắn cuối trong `ConversationPanel`. Bỏ điều kiện role Admin: Analyst và Admin đều tự quyết định trên hội thoại của mình; backend vẫn kiểm chủ sở hữu. Chỉ hiện nút khi có `approval` đầy đủ và khớp `session_id`/`turn_id`; metadata chờ cũ thiếu preview hiện trạng thái chờ cùng nút **Kiểm tra lại**, không gửi request thiếu ID.
2. Banner hiện lý do server trả, số byte/dòng ước tính **khi có**, thời điểm hết hạn theo locale và SQL xem trước trong `<details>` đóng mặc định. Phân biệt `0` với `null`; không tạo số đo hay nhãn “High cost” khi server không cung cấp. SQL xem trước là dữ liệu của bước **chưa chạy**, tách khỏi SQL trong kết quả. Dùng **Tiếp tục** và **Hủy** đúng ADR; trong lúc request đang gửi, khóa cả hai nút, hiện tiến trình và giữ focus hợp lý.
3. Sau hủy, bỏ cảnh báo hiện hành từ trạng thái server, để composer trống và cho xem dữ liệu đã có. Khi server trả `EXPIRED`, hiện **Đã hết hạn** và hướng dẫn gửi câu hỏi mới để được ước tính lại. Nếu hạn trôi qua khi trang vẫn mở, đọc lại trạng thái server khi người dùng thao tác hoặc bấm **Kiểm tra lại**; không tự kết luận đã hết hạn bằng đồng hồ client. Truy vấn bị chặn bởi chính sách/giới hạn cứng hiện lý do được trả và lời nhắc thu hẹp câu hỏi khi phù hợp. [Banner](../../../src/frontend/components/workspace/HITLApprovalBanner.tsx) · [Panel](../../../src/frontend/components/workspace/ConversationPanel.tsx) · [MessageItem](../../../src/frontend/components/workspace/MessageItem.tsx).

### 5C · Kết quả từng phần và nguồn gốc từng bước

1. Hiện nhãn **Kết quả có thể chưa đầy đủ** khi lượt kết thúc với `is_partial`, kể cả `CANCELLED`/`EXPIRED`/`ERROR`. Với lượt còn chờ mà đã có artifact, nói rõ phần hiện tại đã chạy và bước đang chờ; không gọi là hoàn tất. `MessageItem` hiển thị bảng/biểu đồ đã chạy dựa trên artifact thực tế, không chỉ dựa vào `status === PARTIAL`. Giữ trường hợp không có dòng: task chạy thành công trả 0 dòng vẫn được liệt kê là đã chạy.
2. Liệt kê `tasks` theo thứ tự kế hoạch: `COMPLETED` có bằng chứng thực thi, `BLOCKED_HITL` đang chờ, `SKIPPED`, `FAILED` và các trạng thái trung gian với nhãn Việt/Anh. Dùng `skip_reason`, `artifact.error_message`, `refusal_reason` hoặc `error` đúng nguồn để giải thích bước không chạy/thất bại; không suy diễn nguyên nhân từ vị trí task. Không ghép artifact theo chỉ số khi `task_id` không khớp. [TraceView](../../../src/frontend/components/workspace/views/TraceView.tsx) · [Task model](../../../src/models/artifacts.py).
3. Trong **Xem chi tiết**, nhóm hoặc chọn bảng, biểu đồ và SQL theo `task_id`. `response_package.executed_queries` và `QueryArtifact` có `status === SUCCESS` là căn cứ SQL đã chạy; `approval.sql_preview` chỉ nằm trong banner. Nếu output cũ thiếu `task_id`, ghi nhãn kết quả cấp lượt và giữ fallback legacy, không gán nhầm cho một bước. Lượt chỉ có lỗi/chờ không hiện câu “phân tích hoàn tất” hoặc SQL xem trước như SQL đã thực thi. [TurnResult](../../../src/frontend/components/workspace/TurnResult.tsx) · [SQLViewer](../../../src/frontend/components/workspace/views/SQLViewer.tsx).

### 5D · Ngôn ngữ, khả năng sử dụng và rà soát

- Cập nhật `vi.ts`/`en.ts` cho cảnh báo, trạng thái xử lý, hết hạn, từng bước, lý do thiếu dữ liệu, lỗi duyệt và câu hướng dẫn gửi lại. Bỏ câu chữ “quản trị viên phê duyệt” khỏi luồng chat. Nội dung server/SQL/câu hỏi đã lưu giữ nguyên văn khi đổi ngôn ngữ. [Locales](../../../src/frontend/locales/index.ts).
- Tái dùng token màu, bố cục một cột, `<details>` và nút hiện có. Kiểm cảnh báo dưới đúng câu hỏi ở desktop và 375 px; SQL dài cuộn ngang trong vùng riêng; nút thao tác có nhãn, focus nhìn thấy được, trạng thái chờ/lỗi thông báo qua `role=status`/`alert` phù hợp và không chỉ dựa vào màu. Giữ `prefers-reduced-motion` cho chỉ báo tiến trình.
- Dùng `ponytail` mức full khi viết code. Lần theo luồng chat và các caller trước khi sửa, rồi tái dùng hook, component và API hiện có với thay đổi nhỏ nhất đáp ứng ma trận nghiệm thu.
- Trước khi viết UI, dùng `ui-ux-pro-max` để tra cứu theo từng vấn đề như focus và thông báo trạng thái. Dùng `frontend-design` để phác bố cục cảnh báo dưới lượt chat và rà thứ tự thông tin, nhãn nút, thông báo lỗi. Dùng `ui-styling` để triển khai bằng token, Tailwind và phần tử HTML có sẵn, rồi kiểm trên desktop và ở 375 px.

## Ma trận kiểm thử và cổng nghiệm thu

| Ca kiểm | Kỳ vọng | Cách kiểm |
| --- | --- | --- |
| Analyst nhận cảnh báo, refresh, đổi hội thoại rồi quay lại | Banner nằm dưới đúng lượt, có lý do/ước tính/SQL xem trước/hạn; bấm **Tiếp tục** gửi đủ ID và chỉ một request khi bấm nhanh hai lần. | Vitest component + hook; smoke trình duyệt với API Phase 4. |
| Hai cảnh báo nối tiếp trong một lượt | Sau khi duyệt `a1`, `turn.approval` chứa `a2`; UI chỉ cho quyết định `a2`. Retry `a1` không thay thế `a2`; task chưa tới lượt không bị ghi đã chạy. | Fixture API theo chuỗi và ca API thật với SQL generator stub. |
| Hủy sau khi task đầu chạy; refresh | Lượt kết thúc, composer rỗng và mở được câu hỏi mới. Nhãn chưa đầy đủ, bảng/SQL của task đã chạy và lý do task bỏ qua vẫn còn sau refresh. | Vitest với artifact có `task_id`; smoke đọc lịch sử. |
| Hết hạn, bị chặn, vượt giới hạn cứng | Hết hạn hiện **Đã hết hạn** và hướng dẫn gửi câu hỏi mới; ca bị chặn không có nút tiếp tục, không hiển thị số ước tính giả. | Fixture response và đọc lại qua API. |
| `PROCESSING`, DB error/timeout, 403/404/503 hoặc mất mạng | Không hiện hoàn tất giả; giữ đúng lỗi và nút kiểm tra lại. 403/404 không được quyết định nhầm; 503 không tự chạy lại. | Vitest promise điều khiển thứ tự và lỗi HTTP; backend test hồi quy quyền/ID. |
| Phản hồi đến muộn khi đang xem hội thoại khác | Cập nhật đúng hội thoại/lượt nguồn; không hiện banner hoặc artifact của A trong B. Mở lại A thấy quyết định mới. | Vitest hai hội thoại với response đảo thứ tự. |
| Nhiều bảng, biểu đồ, SQL và trạng thái task | Chọn bước nào thấy dữ liệu/SQL của bước đó; task chưa chạy không mang biểu tượng thành công. Kết quả cũ thiếu `task_id` vẫn đọc được mà không gán sai nguồn. | Test `TurnResult`/`TraceView` và smoke **Xem chi tiết**. |
| Việt/Anh, bàn phím, mobile | Toàn bộ nhãn và hành động được dịch; đổi locale giữ cảnh báo/bản nháp. Tab tới nút, mở SQL và thao tác được ở 375 px. | Vitest locale + kiểm trình duyệt desktop/mobile. |

Trước khi sửa, chạy lại baseline trên cây làm việc và đối chiếu fixture với ví dụ Phase 4. Khi triển khai xong, chạy type-check, Vitest liên quan rồi toàn bộ frontend; chạy Ruff và nhóm backend HITL/API cô lập của Phase 0 để bắt lỗi hợp đồng; kiểm `git diff --check`. Sau khi sửa code, chạy `graphify update .`. Ghi rõ số ca mock, ca qua API/DuckDB thật và ca qua trình duyệt. Chỉ bàn giao Phase 5 khi các trạng thái, định danh, khôi phục sau refresh và kết quả từng phần trong ma trận đạt; lỗi còn mở phải có mức ảnh hưởng và hướng xử lý.

```powershell
npm.cmd --prefix src/frontend run type-check -- --incremental false
npm.cmd --prefix src/frontend test -- --reporter=dot
ruff check . --no-cache
python -B scripts/run_chat_first_backend.py
git diff --check
graphify update .
```

### Review code trước khi bàn giao

1. Sau khi có diff và kết quả kiểm thử, dùng `requesting-code-review` và mẫu `code-reviewer.md` để gọi một subagent chỉ đọc với model `gpt-6.1-sol`, reasoning `xhigh` và `fork_turns="none"`.
2. Gửi reviewer kế hoạch Phase 5, tiêu chí nghiệm thu, diff riêng của Phase 5 và kết quả kiểm thử. Nếu thay đổi chưa commit, dùng trạng thái đầu Phase 5 để xác định phạm vi diff vì working tree có sẵn thay đổi từ các phase trước. Yêu cầu reviewer chạy `graphify query` trước khi tìm hoặc đọc mã nguồn nếu có `graphify-out/graph.json`.
3. Xác minh và sửa các phát hiện Critical và Important. Chạy lại các ca liên quan và gửi phần sửa cho reviewer kiểm lại trước khi bàn giao.
