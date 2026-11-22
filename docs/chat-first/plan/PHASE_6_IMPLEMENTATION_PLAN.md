# Kế hoạch triển khai Phase 6 · Thông báo trong ứng dụng

Ngày lập: 2026-11-14. Phase này thực hiện D5 của [ADR-0004](../../decisions/0004-chat-first-self-service-mvp.md#d5--thông-báo-gắn-với-hội-thoại) và [Phase 6 trong kế hoạch tổng](../CHAT_FIRST_IMPLEMENTATION_PLAN.md#phase-6--thông-báo-trong-ứng-dụng). Phạm vi là toast và chấm báo mới khi người dùng đang mở QueryPilot; lịch sử lượt và cảnh báo cần xác nhận tiếp tục lấy từ API hiện có.

## Điểm xuất phát và hợp đồng cần giữ

- `useWorkspace` đã lưu tin nhắn, request đang gửi và quyết định HITL theo ID hội thoại. `submitQuery` nhận `QueryResponse`; `approveHitl` nhận `ApprovalResponse.turn` rồi đọc lại hội thoại. `readConversation` dựng tin nhắn từ `messages[].metadata_json` và có hàng rào chống phản hồi đọc cũ ghi đè kết quả mới. Dùng chính các điểm nhận trạng thái server này để phát sự kiện. [Hook](../../../src/frontend/hooks/useWorkspace.ts) · [API types](../../../src/frontend/types/api.ts).
- `WorkspacePage` đang truyền dữ liệu từ hook cho `ConversationDrawer` và `ConversationPanel`. Chat header chưa có khu vực thông báo; sidebar chưa có chấm báo mới. `ConversationPanel` tự cuộn cuối mỗi khi danh sách tin nhắn đổi, nên điều hướng tới lượt cũ cần ưu tiên vị trí đích. [Trang Workspace](../../../src/frontend/app/(app)/workspace/page.tsx) · [Sidebar](../../../src/frontend/components/workspace/ConversationDrawer.tsx) · [Panel](../../../src/frontend/components/workspace/ConversationPanel.tsx).
- Tin nhắn assistant có `turnId`; cảnh báo kế tiếp trong cùng lượt có `approval.approval_id` mới. `GET /conversations/{id}` trả lịch sử để khôi phục sau refresh. Không cần thêm bảng, endpoint hay thư viện thông báo cho phạm vi này. [MessageItem](../../../src/frontend/components/workspace/MessageItem.tsx) · [Conversation API](../../../src/frontend/lib/api-client.ts).
- Cây làm việc khi lập plan có thay đổi sẵn ở `.vscode/settings.json` và `agent_architecture.mmd`; giữ nguyên. Baseline: `npm.cmd --prefix src/frontend run type-check -- --incremental false` đạt; `npm.cmd --prefix src/frontend test -- --reporter=dot` đạt 106/106 ca. Vitest còn cảnh báo `act(...)` và kích thước biểu đồ ở các test cũ. Khi bắt đầu triển khai, chạy lại baseline trên cây làm việc lúc đó.

## Hợp đồng sự kiện

Một sự kiện chỉ được xét sau khi trạng thái của **đúng lượt** đã được server xác nhận và nhận vào state của hội thoại. So sánh `conversationId` của sự kiện với hội thoại đang xem **tại thời điểm nhận trạng thái**. Nếu đang xem chính hội thoại đó, tin nhắn cập nhật tại chỗ và không hiện toast/chấm. Nếu đang xem chat khác, tạo toast và đánh dấu hội thoại nguồn là chưa xem. Đóng hoặc tự ẩn toast không xóa chấm.

| Trạng thái server vừa nhận | Loại thông báo | Khóa chống lặp |
| --- | --- | --- |
| `COMPLETED`, `SUCCESS`, `PARTIAL` hoặc lượt kết thúc có kết quả từng phần đã chạy | **Có kết quả** | Hội thoại + lượt + loại sự kiện |
| `CLARIFICATION_REQUIRED` | **Cần làm rõ** | Hội thoại + lượt + loại sự kiện |
| `PENDING_APPROVAL` với `approval.approval_id` mới | **Cần xác nhận tài nguyên** | Hội thoại + lượt + `approval_id` |
| `ERROR`, `SECURITY_BLOCKED`, `EXPIRED` và trạng thái lỗi cuối cùng tương ứng | **Có lỗi** | Hội thoại + lượt + loại sự kiện |

`PROCESSING_APPROVAL`, `RUNNING` và lỗi vận chuyển chưa có trạng thái lượt xác nhận không tạo toast. `CANCELLED` do người dùng chọn chỉ phát **Có kết quả** nếu server ghi nhận dữ liệu từng phần; nếu không, trạng thái hủy vẫn hiện trong chat. Với lượt lỗi có dữ liệu từng phần, ưu tiên **Có lỗi** một lần và giữ dữ liệu trong chat. Kết quả rỗng nhưng chạy thành công vẫn là **Có kết quả**. Không đưa SQL, dữ liệu nhạy cảm, văn bản câu hỏi hoặc tiêu đề hội thoại vào toast: backend tự đặt tiêu đề mới từ câu hỏi đầu, nên toast chỉ dùng nhãn loại sự kiện và một nhãn hội thoại chung.

Khóa chống lặp nằm trong bộ nhớ của Workspace cho lần sử dụng trang hiện tại. Việc đọc lịch sử lần đầu, re-render, refresh danh sách hội thoại hoặc mở lại chat chỉ dựng nội dung, không phát lại toast. `readConversation` chỉ có thể phát sự kiện cho một **chuyển trạng thái mới** của lượt đã được theo dõi trong phiên hiện tại, sau khi qua các hàng rào `reads`/`revisions`/`deleted`; không coi ảnh chụp lịch sử là sự kiện mới. Hai `approval_id` khác nhau trong một lượt được thông báo riêng. Nếu API trả ID không khớp request, bỏ sự kiện và giữ luồng xử lý lỗi hiện có.

## Trình tự triển khai

### 6A · Ghi nhận và dọn trạng thái thông báo

1. Thêm cấu trúc sự kiện nhỏ trong `useWorkspace`: `conversationId`, `turnId`, `kind`, khóa duy nhất và `approvalId` khi cần; giữ danh sách toast đang hiển thị và tập ID hội thoại chưa xem trong state/ref của hook. Đặt một hàm nhận **trạng thái server đã được chấp nhận** để phân loại và chống lặp. Gọi nó tại điểm hoàn tất `askQuery`, nhận `ApprovalResponse.turn` và lần đối chiếu server hợp lệ; không phát trong render hoặc effect duyệt toàn bộ `messages`.
2. Chốt ID hội thoại và lượt tại lúc gửi request. Đọc `selected.current` khi phản hồi đến, không dùng `activeConversationId` từ closure cũ. Nếu A và B trả ngược thứ tự, mỗi sự kiện vẫn mang đúng ID nguồn. Nếu người dùng đã xóa hội thoại, response đến muộn không tạo lại tin nhắn hay thông báo.
3. Bấm mở hội thoại hoặc nút trong toast gọi cùng đường `loadConversation(id)` hiện có. Chỉ xóa chấm sau khi tải đúng hội thoại thành công; nếu API lỗi thì giữ chấm và hiện lỗi tại chat. Sau khi xóa hội thoại thành công, dọn toast, chấm và khóa chống lặp của ID đó. Khi đăng xuất hoặc đổi tài khoản, reset state thông báo và bỏ qua callback request cũ; dựa trên vòng đời `AuthGuard` gắn `user.id`, bổ sung kiểm phiên tại điểm nhận response nếu cần.
4. Giữ toast trong bộ nhớ của Workspace; mỗi toast có timeout riêng và nút đóng riêng. Tự ẩn chỉ loại khỏi danh sách toast, không động vào lịch sử chat hoặc chấm. Không tạo thông báo khi chỉ tải lại trang; `GET` vẫn khôi phục tin nhắn và banner xác nhận từ server theo Phase 5.

### 6B · Toast, chấm và điều hướng tới lượt

1. Tạo một vùng toast gọn trong `WorkspacePage` hoặc component nhỏ dùng riêng tại đó. Mỗi toast có nhãn loại sự kiện, nhãn hội thoại chung, nút **Mở hội thoại** và nút đóng. Không dùng `ConversationItem.title`, vì hội thoại mới có thể dùng câu hỏi đầu làm tiêu đề. Dùng `role="status"`/live region phù hợp, không tự lấy focus hoặc tự chuyển màn hình. Giữ các toast đồng thời độc lập để không mất sự kiện khi hai hội thoại trả gần nhau.
2. Truyền tập ID chưa xem vào `ConversationDrawer`; đặt chấm có nhãn hỗ trợ trình đọc màn hình cạnh đúng hội thoại. Khi sidebar thu nhỏ, báo còn thông báo trên nút mở; ở mobile, báo trên nút mở ngăn kéo. Chấm không chỉ dựa vào màu. Khi danh sách tải trang tiếp theo, chấm vẫn gắn theo ID dù hội thoại chưa nằm trong 50 mục đầu.
3. Nút **Mở hội thoại** lưu `turnId` đích, chọn đúng hội thoại, chờ chi tiết được render rồi cuộn tới tin nhắn assistant của lượt đó. Đặt điểm neo ổn định theo `turnId` trên `MessageItem`/vùng bọc và cho focus bằng bàn phím sau khi cuộn. Điều chỉnh effect tự cuộn cuối của `ConversationPanel` để không kéo người dùng khỏi lượt đích; nếu lượt không còn trong dữ liệu trả về, mở chat và thông báo ngắn rằng không tìm thấy lượt.
4. Dùng token màu và component sẵn có, kiểm desktop và màn hình 375 px. Bổ sung nhãn `vi.ts`/`en.ts` cho bốn sự kiện, nút mở/đóng, chấm chưa xem và lỗi không tìm thấy lượt. Giữ SQL, nội dung lịch sử và trạng thái HITL nguyên văn khi đổi locale. Kiểm focus nhìn thấy được, bàn phím và `prefers-reduced-motion` cho chuyển động toast.

### 6C · Tích hợp và rà soát

- Rà mọi caller của `loadConversation`, `select`, `deleteConversation`, `submitQuery`, `approveHitl` trước khi đổi chữ ký. Giữ hợp đồng request và backend Phase 4–5. Dùng `ponytail` mức full: thêm state và component tối thiểu, tái dùng API và locale hiện có.
- Kiểm luồng đăng xuất từ `AuthContext`/`AuthGuard`, hai hội thoại chạy đồng thời, response đến muộn, lần đọc hội thoại cũ, cùng cảnh báo nối tiếp `a1 → a2`. Nếu bước đối chiếu sau duyệt trả cùng trạng thái, không tạo toast thứ hai; nếu trả cảnh báo `a2`, phát sự kiện mới đúng ID.

### Quyết định bổ sung ngày 2026-11-14

- Toast đặt dưới header ở góc phải trên desktop; trên mobile dùng gần hết chiều rộng màn hình. Dùng Inter, token màu và khoảng cách hiện có. Màu chỉ bổ trợ nhãn chữ; không thêm thư viện hoặc thành phần shadcn mới.
- Toast dùng nhãn hội thoại chung; không hiển thị `ConversationItem.title`, vì backend có thể lấy tiêu đề từ câu hỏi đầu và API list không cung cấp cờ tiêu đề do người dùng đặt.
- Toast tự ẩn sau **10 giây**. Tạm dừng bộ đếm khi con trỏ hoặc focus bàn phím ở trong toast; nút đóng chỉ đóng toast, còn chấm báo mới ở sidebar giữ đến khi mở chat tải thành công.
- Khi mở từ toast, tải hội thoại rồi cuộn và focus tin nhắn assistant của đúng `turn_id`. Nếu không tìm được lượt, báo ngắn trong vùng chat. Sidebar thu nhỏ và nút mở drawer mobile cũng báo khi có chat chưa xem.
- Dùng `ponytail` mức full; `frontend-design` rà bố cục theo giao diện QueryPilot; `ui-ux-pro-max` áp dụng hướng dẫn có sẵn về live status, focus và điều hướng vì Python 3 không chạy được trong sandbox; `ui-styling` triển khai bằng Tailwind/token, HTML semantic và kiểm responsive/accessibility.
- Sau kiểm thử, gọi một reviewer subagent chỉ đọc qua `requesting-code-review`, dùng `gpt-6.1-sol` với `xhigh`. Gửi plan, diff thực tế gồm file chưa commit và kết quả test; reviewer chạy Graphify trước khi đọc code và dùng template `code-reviewer.md`. Sửa Critical/Important đã xác minh, chạy lại kiểm tra liên quan và nhờ reviewer rà lại phần sửa.

## Ma trận kiểm thử và cổng nghiệm thu

| Ca kiểm | Kỳ vọng | Cách kiểm |
| --- | --- | --- |
| Gửi ở A, chuyển B trước khi A trả; A trả kết quả | Tin nhắn ở A, toast **Có kết quả**, chấm chỉ ở A; B không nhận nội dung A. | Vitest hook với promise điều khiển thứ tự; smoke trình duyệt. |
| A trả khi vẫn đang xem A | Kết quả hiện tại chỗ, không có toast hay chấm. | Vitest hook + Workspace. |
| Toast tự ẩn hoặc đóng; mở A bằng toast trước khi ẩn | Chấm giữ sau khi toast biến mất; nút mở chọn A, cuộn/focus đúng lượt và xóa chấm sau khi tải thành công. | Vitest fake timers + DOM; kiểm bàn phím trên trình duyệt. |
| Cần làm rõ, cần xác nhận tài nguyên và lỗi | Cả bốn loại có nhãn đúng; banner HITL vẫn dưới đúng lượt; lỗi mạng đơn thuần không bị báo như kết quả server. | Fixture `QueryResponse`/`ApprovalResponse.turn`; smoke API stub. |
| Một lượt có `approval_id` a1 rồi a2 | Mỗi yêu cầu mới thông báo tối đa một lần; đọc lại a1/a2 không phát lặp. | Vitest hook với phản hồi duyệt và GET đảo thứ tự. |
| Hai hội thoại khác cùng trả khi đang xem chat thứ ba | Hai toast độc lập, hai chấm đúng ID; mở một chat không xóa chấm chat còn lại. | Vitest hook + Workspace với promise điều khiển. |
| Đọc lịch sử lần đầu, re-render, refresh trang | Không phát toast cũ; lịch sử và banner chờ vẫn được khôi phục từ API. Chấm trong bộ nhớ bắt đầu lại cho lần tải trang mới. | Vitest + smoke refresh. |
| Xóa chat, đăng xuất hoặc đổi tài khoản khi request cũ còn chạy | Toast/chấm được dọn, callback cũ không tạo thông báo cho phiên mới. | Vitest với response đến muộn; smoke hai tài khoản. |
| Việt/Anh, mobile 375 px, sidebar thu nhỏ | Nhãn dịch đầy đủ; chấm tìm thấy qua nút mở sidebar; thao tác bằng bàn phím và focus đúng lượt. | Vitest locale + kiểm trình duyệt desktop/mobile. |

Trước khi code, chạy lại baseline frontend và giữ diff sẵn có. Sau khi code: chạy type-check, Vitest liên quan rồi toàn bộ frontend; chạy Ruff và runner API/HITL cô lập của Phase 0 để bắt lệch hợp đồng; kiểm `git diff --check`; chạy `graphify update .` vì có sửa code. Ghi rõ ca mock, ca qua API và ca trình duyệt thật. Phase 6 đạt khi toast/chấm/điều hướng đúng ở các ca trên, kể cả phản hồi đảo thứ tự và refresh; dừng sau báo cáo để người dùng giao Phase 7.

```powershell
npm.cmd --prefix src/frontend run type-check -- --incremental false
npm.cmd --prefix src/frontend test -- --reporter=dot
ruff check . --no-cache
python -B scripts/run_chat_first_backend.py
git -c safe.directory=D:/Text2SQL-AI-Agent diff --check
graphify update .
```
