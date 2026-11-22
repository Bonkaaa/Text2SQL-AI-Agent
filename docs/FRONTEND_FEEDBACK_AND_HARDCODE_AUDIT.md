# Frontend feedback, decisions, and hardcode audit

**Ngày ghi nhận:** 2026-11-17  
**Trạng thái:** Chỉ ghi nhận yêu cầu và kiểm kê hiện trạng; chưa sửa frontend/backend.

## Feedback và quyết định của người dùng

1. Các khu vực hiện trông như hai ứng dụng khác nhau cần nằm trong cùng một app shell/tab. Giữ giao diện template hiện tại ở trang dữ liệu làm khung chính, đưa không gian làm việc chatbot vào khung đó.
2. Giữ nút đổi ngôn ngữ ở góc trên bên phải; bỏ mục chọn ngôn ngữ trùng lặp trong Settings.
3. Bỏ tính năng truy vấn đã lưu khỏi sản phẩm vì không cần dùng.
4. Bổ sung một tab riêng cho SQL viết tay. Người dùng nhập SQL, chạy trên DuckDB và xem kết quả.
5. Lịch sử truy vấn phải thuộc về tài khoản đang đăng nhập; không dùng dữ liệu mẫu hoặc lịch sử chung của template.
6. Trước khi làm tiếp, cần nói rõ dữ liệu/nội dung nào trên UI hiện là hardcode và Settings nào thật sự có tác dụng.

Với SQL viết tay, tiếp tục tuân thủ quy tắc của repo: chỉ cho phép `SELECT`, kiểm tra AST và giữ các bước kiểm soát ở backend.

## Vì sao giao diện hiện không đồng bộ

`src/frontend/app/(app)/layout.tsx` bỏ qua toàn bộ app shell khi pathname là `/workspace`. Các trang còn lại dùng sidebar, header và khung nội dung chung; `/workspace` tự dựng header chat và conversation drawer riêng. Đây là nguyên nhân trực tiếp khiến trang chatbot khác bố cục với template ở trang dữ liệu. Quyết định là đưa chatbot vào shell chung, không mở một giao diện/app riêng.

## Kiểm kê hardcode và dữ liệu thật

| Khu vực | Nội dung cố định hoặc mẫu | Nội dung lấy từ API/runtime |
|---|---|---|
| Khung điều hướng | Tên QueryPilot, tagline, route, nhãn dịch, loại mục điều hướng. Badge `3` cạnh Truy vấn đã lưu được ghi thẳng trong `AppSidebar`, không phải số đếm. | Tên, email, vai trò và chữ viết tắt avatar lấy từ hồ sơ tài khoản sau đăng nhập. |
| Chọn database | `DatabaseSwitcher` mặc định hiển thị “TPC-H Analytics”, “DuckDB TPC-H (8 tables)” và trạng thái connected. Nút không có handler và không được truyền props trong sidebar nên hiện chỉ mang tính trang trí, chưa chuyển database hay kiểm tra kết nối. | Trang Nguồn dữ liệu gọi API schema; trạng thái đồng bộ/lỗi ở trang đó dựa trên kết quả gọi API. |
| Nguồn dữ liệu | `tpchCatalog.ts` cố định 8 tên bảng TPC-H, tên hiển thị, nhóm, mô tả nghiệp vụ, quan hệ khóa và câu hỏi gợi ý. Các mô tả và câu hỏi trên trang không lấy từ DuckDB. | API cung cấp các cột của những bảng đã có trong catalog, kiểu dữ liệu, nullable, cờ restricted; số bảng/cột và trạng thái trang được tính từ lần tải schema. Vì frontend duyệt catalog cố định trước, bảng mới ngoài 8 tên này sẽ không xuất hiện dù backend trả về. |
| Chat mới | Ba câu hỏi bắt đầu cố định bằng tiếng Việt và ba câu hỏi tương ứng bằng tiếng Anh trong `ConversationPanel`; nhãn TPC-H và placeholder cũng là nội dung tĩnh. | Danh sách hội thoại, tin nhắn, kết quả truy vấn và lựa chọn làm rõ trong một lượt đã có dữ liệu API. API hội thoại lọc theo `user_id`. |
| Lịch sử truy vấn | `PRESET_HISTORY_ITEMS` trong `lib/storage.ts` tạo sẵn 4 dòng mẫu, gồm SQL, trạng thái, số dòng, thời gian, ngày và vai trò giả. Một mục mẫu hiển thị `DROP TABLE customer;` với trạng thái BLOCKED. Dữ liệu được nạp vào localStorage theo một key chung trên trình duyệt, không theo user. Trang `/history` chỉ đọc hook localStorage; không gọi API và luồng gửi câu hỏi hiện không ghi vào hook này. Trạng thái SUCCESS/BLOCKED/ERROR/PENDING cũng render dưới dạng mã tiếng Anh cố định. | Không có dữ liệu lịch sử truy vấn thật trên trang `/history` hiện tại. Lịch sử hội thoại trong workspace là luồng riêng và đang lưu qua API theo user. |
| Truy vấn đã lưu | `PRESET_SAVED_QUERIES` có 3 câu mẫu với chủ sở hữu Alex Chen/Sarah Data Lead và thời gian cố định. Hook hiển thị bản local trước; nếu gọi API thành công, danh sách server thay thế bản local. Badge `3` ở sidebar luôn cố định. Nếu item không có owner, UI dùng chữ `Analyst` làm fallback. | Backend có API danh sách/tạo/xóa truy vấn đã lưu theo user, nhưng frontend vẫn có fixture và fallback localStorage. |
| Settings | Mặc định read-only, yêu cầu HITL, row limit 100 và show trace được ghi cứng; các lựa chọn row limit `50/100/250/500` cũng ghi cứng. | Bốn giá trị Settings nói trên chỉ đổi state và lưu vào localStorage. Tìm toàn `src` không thấy chúng được truyền vào query request/control pipeline. Vì vậy các toggle/selector này không điều khiển quyền SELECT, duyệt HITL, giới hạn dòng hay hiển thị trace thực tế. Quy tắc an toàn phải do backend áp dụng độc lập; trạng thái của toggle không phải bằng chứng thực thi. |
| Ngôn ngữ | Bản dịch VI/EN và nội dung giao diện nằm trong hai file locale; đây là copy tĩnh có chủ đích. | Nút đổi ngôn ngữ góc trên bên phải hoạt động qua `LanguageContext` và lưu lựa chọn vào localStorage. Mục ngôn ngữ trong Settings đang lặp lại cùng chức năng. |
| Thông tin tài khoản | Tên nhãn/role prefix và danh sách role là copy/cấu hình cố định. | Hồ sơ, đổi tên và đổi mật khẩu gọi API. Tên người dùng đang thấy trong sidebar không phải fixture của `AppSidebar`. |
| Dashboard Admin | Nhãn KPI, mô tả và tập loại KPI được định nghĩa trong frontend. | Số liệu, trạng thái, hoạt động biểu đồ được nạp từ `fetchDashboardStats`; trang giới hạn cho Admin. |
| SQL trong chatbot | `QueryComposer` là ô nhập câu hỏi ngôn ngữ tự nhiên. `SQLViewer` chỉ trình bày SQL sinh ra và cho sao chép; nhãn fallback “Primary Query” và dialect mặc định DuckDB là giá trị cố định. | SQL, bảng kết quả và số liệu thực thi hiển thị khi response có dữ liệu. |
| Đăng nhập | Copy marketing, số liệu `8 bảng`, nhãn `100% Verified` và version TPC-H/DuckDB trong panel đăng nhập là chuỗi cố định. Danh sách persona Analyst/Admin/Business được khai báo trong frontend và chỉ hiện quick-login khi `NEXT_PUBLIC_ENABLE_DEMO_AUTH=true` ở môi trường development. | Đăng nhập, đăng ký và hồ sơ sau đăng nhập gọi API. `Analyst` trong guest context chỉ là giá trị fallback trước khi có session. |

### Settings đang làm gì chính xác?

Các control trong ảnh 3 có thể đổi hình thức bật/tắt và giữ giá trị sau khi tải lại cùng trình duyệt, nhưng hiện chỉ là preference localStorage. Chúng không thay đổi hành vi truy vấn. Riêng read-only: việc bảo vệ SELECT phải do control pipeline/backend quyết định; toggle này không bật/tắt cơ chế đó. Nút reset ở cuối trang chỉ reset settings và xóa một số key localStorage. Dòng báo thành công hiện được hardcode và không xác nhận rằng dữ liệu server đã được xóa.

Mục ngôn ngữ là ngoại lệ: nó thực sự đổi locale qua context; theo quyết định ở trên, chỉ giữ nút góc phải.

## SQL viết tay và lịch sử theo user

- Chưa thấy route/tab editor SQL viết tay trong frontend. Ô nhập hiện có là ô hỏi chatbot; SQL tab hiện tại là viewer chỉ đọc. Vì vậy feature người dùng yêu cầu vẫn chưa có.
- Conversation list/chat đã có API và lọc theo user. Trang “Lịch sử truy vấn” là local fixture riêng, không kế thừa bảo đảm user scope đó. Khi làm lịch sử thật, dữ liệu phải được lưu/truy xuất theo authenticated user ID.

## Giới hạn xác minh

Đã thử mở cửa sổ Brave đang có để kiểm tra runtime, nhưng công cụ điều khiển trình duyệt không xác minh được URL hiện tại và dừng thao tác. Kiểm kê trên được đối chiếu từ ảnh người dùng gửi và source hiện có; không khẳng định đã quan sát trực tiếp các trạng thái sau đăng nhập trên trình duyệt. Working tree đang có nhiều thay đổi trước đó; lượt này chỉ thêm tài liệu này, không chỉnh source và không chạy test.

## File đã đối chiếu

- `src/frontend/app/(app)/layout.tsx`
- `src/frontend/app/(app)/workspace/page.tsx`
- `src/frontend/app/(app)/data-sources/page.tsx`
- `src/frontend/app/(app)/settings/page.tsx`
- `src/frontend/app/(app)/history/page.tsx`
- `src/frontend/app/(app)/saved-queries/page.tsx`
- `src/frontend/components/layout/AppSidebar.tsx`
- `src/frontend/components/layout/AppHeader.tsx`
- `src/frontend/components/layout/DatabaseSwitcher.tsx`
- `src/frontend/components/sources/DataSourceCard.tsx`
- `src/frontend/components/sources/SchemaExplorer.tsx`
- `src/frontend/components/sources/TableDetailView.tsx`
- `src/frontend/components/workspace/ConversationPanel.tsx`
- `src/frontend/components/workspace/QueryComposer.tsx`
- `src/frontend/components/workspace/ResultCanvas.tsx`
- `src/frontend/components/workspace/views/SQLViewer.tsx`
- `src/frontend/app/(auth)/login/page.tsx`
- `src/frontend/context/AuthContext.tsx`
- `src/frontend/context/LanguageContext.tsx`
- `src/frontend/hooks/useSettings.ts`
- `src/frontend/hooks/useQueryHistory.ts`
- `src/frontend/hooks/useSavedQueries.ts`
- `src/frontend/lib/storage.ts`
- `src/frontend/data/tpchCatalog.ts`
- `src/frontend/locales/vi.ts`
- `src/frontend/locales/en.ts`
- `src/api/routes/conversations.py`
