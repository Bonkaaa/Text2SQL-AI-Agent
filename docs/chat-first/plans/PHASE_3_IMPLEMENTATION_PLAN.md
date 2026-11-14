# Kế hoạch triển khai Phase 3 · Workspace ưu tiên chat

Ngày lập 2026-11-13. Mục tiêu của Phase 3 là để người dùng vào thẳng Chat, quản lý hội thoại ở sidebar và xem lại kết quả ngay dưới câu trả lời tương ứng. Phase này xử lý CHAT-03, phần giao diện của CHAT-05 và kết quả thông thường trong UI-03. [Kế hoạch tổng](../../CHAT_FIRST_IMPLEMENTATION_PLAN.md#phase-3--workspace-ưu-tiên-chat) · [ADR-0004](../../decisions/0004-chat-first-self-service-mvp.md) · [Rà soát chức năng](../../FRONTEND_BACKEND_FUNCTIONAL_AUDIT.md)

## Điểm xuất phát

- Phase 2 đã có API tạo, đọc, đổi tên, xóa và phân trang hội thoại. Khi gửi câu hỏi, Workspace dùng ID do server cấp làm `session_id` và UUID `turn_id` để nhận diện lượt. API chi tiết trả `messages`, `metadata_json` và `active_turn_id`. Tin nhắn cũ có thể thiếu `turn_id`. Khi bắt đầu triển khai, chạy lại bộ hồi quy Phase 0 trên cây làm việc có Phase 2 và giữ các thay đổi đang có. [Kế hoạch Phase 2](PHASE_2_IMPLEMENTATION_PLAN.md) · [Biên bản Phase 2](../reports/PHASE_2_IMPLEMENTATION_REPORT.md) · [Baseline Phase 0](../reports/PHASE_0_BASELINE.md)
- `useWorkspace` đã có chốt theo lần chọn hội thoại và test phản hồi A đến sau khi mở B. Hook vẫn dùng chung `messages`, `currentResponse`, `activeTab`, `isLoading` và `error` cho màn hình đang xem. Cần kiểm thêm A → B → A khi A còn gửi, lần đọc chi tiết cũ về sau kết quả mới và phản hồi lỗi khi hội thoại gốc đang ẩn. [Hook](../../../src/frontend/hooks/useWorkspace.ts) · [Test nhiều lượt](../../../src/frontend/hooks/__tests__/useWorkspace-multiturn.test.ts)
- Workspace còn hai vùng chat/kết quả song song, nhiều nút tạo hội thoại và hai sidebar. Drawer đã có tải thêm và báo lỗi nhưng chưa xác nhận xóa, thao tác dựa vào hover và còn nhãn tiếng Việt viết trực tiếp. Canvas đang chọn một kết quả toàn cục. [Workspace](../../../src/frontend/app/%28app%29/workspace/page.tsx) · [ConversationDrawer](../../../src/frontend/components/workspace/ConversationDrawer.tsx) · [ResultCanvas](../../../src/frontend/components/workspace/ResultCanvas.tsx)

## 3A · Gắn trạng thái và request với hội thoại

1. Giữ `useWorkspace` làm nơi điều phối. Quản lý danh sách và phân trang riêng. Lưu tin nhắn, lượt đang hoạt động, trạng thái mở chi tiết, gửi, duyệt và lỗi theo ID hội thoại. Màn hình chỉ đọc mục đang được chọn. Tách trạng thái tạo từ màn hình trống, dùng chung request tạo đang chờ cho thao tác gửi đầu tiên và tiếp tục dùng ID do API cấp. Chỉ chặn composer của hội thoại đang tải chi tiết, đang gửi hoặc có `active_turn_id`. Danh sách tải lại và request ở hội thoại khác vẫn cho phép gửi. [Hook](../../../src/frontend/hooks/useWorkspace.ts) · [API client](../../../src/frontend/lib/api-client.ts)
2. Chốt ID hội thoại và lượt trước khi gọi ask hoặc approve. Cập nhật đúng hội thoại và đúng tin nhắn theo `turn_id` cùng vai trò người gửi, dùng `message.id` cho lịch sử cũ. Hợp nhất bản ghi server với tin nhắn tạm của cùng lượt để tránh nhân đôi khi đọc lại. Dùng thứ tự request chi tiết theo hội thoại và bỏ hoặc hòa giải ảnh chụp đã cũ nếu lượt cục bộ vừa đổi trạng thái. Kết quả trả muộn không đổi hội thoại đang chọn. Sau khi xóa thành công, bỏ state của ID đó và bỏ qua callback cũ. Rà cả nhánh tải lại sau approve để giữ quy tắc này. [Hook](../../../src/frontend/hooks/useWorkspace.ts) · [Conversation API](../../../src/api/routes/conversations.py)
3. Với mất kết nối hoặc `TURN_PERSISTENCE_FAILED`, giữ câu hỏi và `turn_id` để người dùng kiểm tra lại hoặc thử gửi lại đúng lượt. Với `TURN_ACTIVE`, đọc lại hội thoại để phân biệt lượt đang gửi với lượt khác đang giữ quyền chạy, rồi hiện trạng thái và nút **Kiểm tra lại**. Tôn trọng `active_turn_id` từ server, kể cả khi tab khác gửi. Khi API trả lỗi nghiệp vụ đã lưu, hiện lỗi dưới đúng câu hỏi và cho phép chủ động gửi lượt mới khi hội thoại đã rảnh. Giữ hành vi 401 hiện có. Tra mã HTTP và `ApiError.code` để dịch lỗi quen thuộc. [Query API](../../../src/api/routes/query.py) · [API client](../../../src/frontend/lib/api-client.ts)
4. Giữ ngữ cảnh thao tác khi lỗi. Lỗi tạo giữ câu hỏi đang soạn. Lỗi đọc có nút thử lại cho đúng ID. Lỗi tải thêm giữ danh sách và offset đã tải. Đổi tên thất bại giữ ô nhập và xóa thất bại giữ hội thoại trong danh sách. Giữ bản nháp đang mở khi đổi ngôn ngữ. Khi nhận kết quả bất đồng bộ, chỉ xóa đúng bản nháp đã gửi thành công.

## 3B · Sắp lại màn hình và đường dẫn

- Giữ `/workspace` là đích mặc định sau đăng nhập hoặc đăng ký. Dùng một sidebar hội thoại trong Workspace với nút **Cuộc trò chuyện mới**, danh sách, tải thêm, thu nhỏ/mở rộng và menu từng hội thoại. Dùng lại `ConversationDrawer`, `ConversationPanel` và `QueryComposer`. Trên màn hình nhỏ, mở danh sách từ thanh đầu trang và trả focus về nút mở khi đóng. Giữ composer và nút mở sidebar trong tầm thao tác. Đổi tên dùng tiêu đề API trả về. Xác nhận xóa nêu rõ tên hội thoại và có nút hủy. Khi hủy, trả focus về nơi mở hộp thoại. Khi xóa thành công, chuyển focus đến mục phù hợp còn hiển thị. [App layout](../../../src/frontend/app/%28app%29/layout.tsx) · [Workspace](../../../src/frontend/app/%28app%29/workspace/page.tsx) · [Drawer](../../../src/frontend/components/workspace/ConversationDrawer.tsx)
- Dùng `AppHeader` cho thanh đầu trang với `LanguageSwitcher` và thao tác tài khoản thật, gồm đăng xuất. Dùng `LanguageContext` cùng `vi.ts` và `en.ts` cho nút, nhãn trợ năng, trạng thái, lỗi thao tác và xác nhận xóa. Nội dung tin nhắn, tiêu đề đã lưu, SQL và câu hỏi đang soạn giữ nguyên khi đổi locale. Đồng bộ thuộc tính `lang` với locale để trình đọc màn hình chọn đúng ngôn ngữ. [AppHeader](../../../src/frontend/components/layout/AppHeader.tsx) · [LanguageContext](../../../src/frontend/context/LanguageContext.tsx) · [Locales](../../../src/frontend/locales/index.ts)
- Đưa Dashboard, Bookmark, Settings và Lịch sử truy vấn riêng ra khỏi menu chính. Giữ các URL trực tiếp đã ghi trong Phase 0 qua `AuthGuard` và giữ luồng đăng nhập quay về URL hợp lệ. Giữ `/workspace?q=...` cho các liên kết chạy lại hiện có. Luồng đó gửi một lần khi vào Workspace, đi qua cùng đường tạo và gửi như composer, và vẫn cho thử lại khi lỗi. Gỡ nút tìm kiếm, chuông và bộ chọn nguồn mô phỏng khỏi chat. Dùng mô tả ngắn về dữ liệu TPC-H và câu hỏi mẫu đúng phạm vi dữ liệu. [Đăng nhập](../../../src/frontend/app/%28auth%29/login/page.tsx) · [AuthGuard](../../../src/frontend/components/auth/AuthGuard.tsx) · [Baseline](../reports/PHASE_0_BASELINE.md#bộ-hồi-quy-sau-mỗi-phase) · [Schema TPC-H](../../DATABASE_SCHEMA.md)

## 3C · Hiển thị kết quả theo lượt

1. Dùng `MessageItem` để hiển thị kết luận và bảng tóm tắt hoặc biểu đồ phù hợp ngay trong chat. Chuyển `ResultCanvas` khỏi cột cố định sang **Xem chi tiết** của từng câu trả lời có dữ liệu chi tiết. Tái sử dụng `DataTableView`, `ChartView` và `SQLViewer` với dữ liệu của tin nhắn đó. Dùng cùng đường render cho phản hồi mới và lịch sử đã lưu. Lượt cũ dùng ID tin nhắn làm khóa. Mở, đóng hoặc đổi mục chi tiết ở một lượt không đổi kết quả của lượt khác và không gọi ask. [MessageItem](../../../src/frontend/components/workspace/MessageItem.tsx) · [ResultCanvas](../../../src/frontend/components/workspace/ResultCanvas.tsx)
2. Ưu tiên bảng/biểu đồ từ `response_package.artifacts` hoặc `output_artifacts` khi thiếu loại tương ứng trong package. Cho chọn từng bảng hoặc biểu đồ khi có nhiều mục. Dùng `task_id` để đối chiếu `QueryArtifact`, `tasks` và `executed_queries` khi hiển thị SQL hoặc dữ liệu theo task. Giữ nhãn riêng cho bảng/biểu đồ cấp lượt thiếu `task_id`. Với kết quả cũ, đọc `data`, `columns`, `recharts_config` và `sql` từ chính lượt đó. Bảng chi tiết hiển thị toàn bộ số dòng đã nhận và dùng `total_row_count` nếu backend cung cấp. [Kiểu phản hồi](../../../src/frontend/types/api.ts) · [Assembler](../../../src/utils/response_assembler.py)
3. Xét trạng thái trước khi chọn view. Lượt có kết quả rỗng hiển thị **Không có dòng phù hợp** khi backend trả tập dòng rỗng hoặc `no_data`. Lượt cần làm rõ hiện câu hỏi và lựa chọn ở đúng tin nhắn. Lượt lỗi hoặc bị chặn hiển thị nội dung tương ứng. Tin nhắn cũ thiếu metadata vẫn hiện văn bản đã lưu. Giữ trạng thái chờ và đường duyệt Admin hiện hành gắn đúng lượt. Phase 4 phụ trách tự xác nhận và hết hạn, Phase 5 phụ trách cảnh báo và kết quả từng phần, Phase 6 phụ trách toast và chấm báo mới. [ConversationPanel](../../../src/frontend/components/workspace/ConversationPanel.tsx) · [Kế hoạch tổng](../../CHAT_FIRST_IMPLEMENTATION_PLAN.md)

## Nghiệm thu

| Ca kiểm | Kỳ vọng | Cách kiểm |
| --- | --- | --- |
| Gửi A rồi gửi B, phản hồi B về trước A | B gửi được khi A đang chạy. Kết quả và lỗi nằm dưới đúng câu hỏi, kể cả khi quay lại A trước lúc A hoàn tất. | Vitest với promise điều khiển thứ tự. Smoke Next.js và FastAPI trên loopback với Supervisor stub. |
| Mở A rồi B nhanh, tải lại A trong lúc A đang gửi | Hai lần đọc trả ngược thứ tự vẫn giữ lựa chọn cuối. Bản đọc cũ không che kết quả mới hoặc tạo tin nhắn trùng. Phản hồi muộn sau khi xóa không khôi phục state của ID đã xóa. | Test hook hiện có, mở rộng bằng promise điều khiển thứ tự cho đọc, ask và tải lại sau approve. |
| Lỗi và phục hồi | Lỗi danh sách khác danh sách rỗng. Tải thêm thử lại đúng trang. Đổi tên lỗi giữ nội dung. Hủy xác nhận xóa không gọi API. `409` hiện lượt đang hoạt động và `503` hoặc mất kết nối có thể kiểm tra hay gửi lại với đúng ID. | Vitest cho lỗi HTTP và mạng. Smoke kiểm refresh và mở lại qua API thật. |
| Kết quả từng lượt | Hai lượt có SQL riêng. Một lượt có hai bảng, hai biểu đồ và nhiều task, chọn mục nào hiện đúng mục đó. Lịch sử cũ, kết quả rỗng, làm rõ, lỗi và chờ đều có hiển thị phù hợp. Mở lại từ dữ liệu đã lưu không chạy lại câu hỏi. | Test view và Workspace với fixture phản hồi mới/cũ. Smoke tải lại rồi mở chi tiết lượt cũ. |
| Bàn phím, màn hình nhỏ và locale | Mở/đóng sidebar, đổi tên, hủy/xác nhận xóa và mở chi tiết được bằng bàn phím. Không tràn ngang trên màn hình nhỏ. Đổi Việt/Anh giữa lúc soạn hoặc đang gửi giữ đúng nội dung và hội thoại. | Test Drawer và locale. Smoke trình duyệt ở desktop và mobile, kiểm focus sau khi đóng và xóa. |
| Đường dẫn và quyền | Đăng ký hoặc đăng nhập thông thường vào `/workspace`. Link `/workspace?q=...` gửi một lần. Truy cập trực tiếp các trang cũ vẫn qua xác thực. Tài khoản B không đọc được chat A. | Test routing và bộ API Phase 0/2. Smoke với hai tài khoản thử. |

Chạy baseline trước khi sửa và chạy lại sau khi tích hợp. Dùng runner Phase 0 cho backend. Smoke dùng SQLite ứng dụng, pending store, checkpoint, DuckDB, audit và trace riêng theo Phase 0. Khi bàn giao, ghi lệnh và kết quả thực tế, phân biệt Vitest mock, API chạy thật với Supervisor stub và smoke có mô hình thật nếu đã chạy.

```powershell
ruff check . --no-cache
python -B scripts/run_chat_first_backend.py
npm.cmd --prefix src/frontend run type-check -- --incremental false
npm.cmd --prefix src/frontend test -- --reporter=dot
graphify update .
```

Cổng bàn giao Phase 3 là ma trận trên đạt, người dùng quản lý được hai hội thoại độc lập trong Workspace và đọc lại kết quả đúng lượt sau refresh. Ghi lại các trường trạng thái và định danh mà Phase 4–6 sẽ dùng tiếp, cùng các lỗi còn mở nếu có.

## Thiết kế và review

- Áp dụng ponytail mức full. Dùng React state, component, API client và token hiện có. Dùng dialog HTML để xác nhận xóa và details cho kết quả từng lượt.
- Áp dụng ui-ux-pro-max, ui-styling và frontend-design. Desktop có sidebar bên trái, luồng chat một cột và composer ở cuối. Mobile dùng ngăn kéo mở từ header. Dùng Inter cho văn bản và monospace cho SQL. Giữ canvas, surface, text, line và primary hiện có cho nền, bề mặt, nội dung, phân cách và thao tác chính. Kiểm ảnh desktop và 375 px, focus và reduced motion.
- Áp dụng requesting-code-review sau kiểm thử. Gửi diff Phase 3 và kết quả kiểm thử cho reviewer chỉ đọc gpt-6-astra với reasoning xhigh. Reviewer truy vấn Graphify trước khi đọc mã. Sửa lỗi Critical và Important đã xác minh rồi gửi lại diff.

## Kết quả triển khai

- Frontend type-check, 102 ca Vitest, Ruff và git diff --check đều qua. Runner Phase 0 qua 75 ca API và 29 ca HITL, đồng thời xác nhận dữ liệu thường ngày giữ nguyên. Graphify đã cập nhật.
- Smoke với Next.js và FastAPI loopback, dữ liệu riêng và Supervisor stub. Hai tài khoản được tạo qua API. Kiểm phản hồi đảo thứ tự, tải lại lịch sử, xem SQL, đổi locale, trang lịch sử cũ và focus khi đóng ngăn kéo hoặc hủy xóa ở 375 px. Smoke chưa dùng mô hình thật.
- Reviewer gpt-6-astra xhigh đã kiểm lại các bản sửa và không còn phát hiện Critical hoặc Important. Có thể bổ sung ca riêng cho lỗi ở chat đang ẩn và lần đọc cũ sau approve.
