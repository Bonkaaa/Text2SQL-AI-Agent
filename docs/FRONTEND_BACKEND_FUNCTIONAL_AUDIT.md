# Rà soát chức năng frontend và backend QueryPilot

Ngày rà soát 09/11/2026. Báo cáo dựa trên cây làm việc tại `865421f`, gồm các thay đổi sẵn có chưa commit.

Phạm vi gồm đăng nhập, quyền truy cập API, Workspace, lưu hội thoại, duyệt truy vấn, Lịch sử, Dashboard, truy vấn đã lưu, Nguồn dữ liệu, Cài đặt và cấu hình chạy ứng dụng. Phần kiến trúc, prompt, chất lượng sinh SQL và các node kiểm soát của agent nằm ngoài phạm vi. Các điểm chạm với agent được xem từ phía hợp đồng API, dữ liệu và giao diện.

**P0** chặn phát hành có nhiều tài khoản hoặc có dữ liệu riêng tư. **P1** làm hỏng luồng chính, mất đồng bộ hoặc báo sai kết quả. **P2** ảnh hưởng một tính năng hoặc trường hợp cụ thể. Mức ưu tiên là đề xuất dựa trên tác động thấy trong repo. Mục ghi **Tái hiện** có phép thử chạy được. Mục ghi **Đọc mã** có đường dẫn kiểm chứng và ca nghiệm thu đề xuất.

| Hiện tượng | Nơi cần sửa trước |
| --- | --- |
| Đăng ký tự chọn được Admin, dùng được Admin demo ở production, đọc được dữ liệu qua header tự khai | Dependency xác thực và các route auth. Xử lý AUTH-01 đến AUTH-05 trước khi mở cho nhiều người dùng. |
| Bấm tạo chat rồi gửi bị 403, chat cũ đọc được nhưng hỏi tiếp bị 403 | Hợp đồng tạo, mở lại và tiếp tục phiên giữa API hội thoại và Workspace. Xử lý CHAT-01 cùng AUTH-03. |
| Analyst hoặc Business User không hoàn tất được luồng chờ duyệt | Chuẩn hóa role, tách thao tác của người yêu cầu và quản trị viên, lưu kết quả duyệt. Xử lý CHAT-02 và HITL-01 đến HITL-03. |
| Lịch sử và Dashboard đứng yên, bookmark và Cài đặt thay đổi trên màn hình nhưng không phản ánh dữ liệu thật | Nối từng màn hình với nguồn dữ liệu có thẩm quyền và xử lý lỗi ghi. Xem nhóm DATA và UI. |

## Xác thực và quyền truy cập

### AUTH-01 · P0 · Đăng ký công khai có thể tự cấp quyền Admin

**Tái hiện qua API.** Trong cấu hình production thử nghiệm, `POST /auth/register` với `role: "Admin"` trả 201 và JWT có quyền Admin. Dùng JWT đó gọi `GET /audit/logs` nhận 200. Form đăng ký cũng gửi role người dùng chọn, còn backend gán thẳng role từ request vào tài khoản. [Form đăng ký](../src/frontend/app/%28auth%29/login/page.tsx#L66) · [Schema đăng ký](../src/models/auth_schemas.py#L12) · [Route đăng ký](../src/api/routes/auth.py#L43) · [Audit guard](../src/api/routes/audit.py#L30)

**Cần sửa.** Server quyết định role mặc định của đăng ký công khai. Thao tác gán hoặc đổi role cần quyền quản trị được xác thực. Rà lại tài khoản đã có quyền Admin và thu hồi phiên của các tài khoản bị gán sai quyền. Nghiệm thu bằng cách gọi thẳng API với payload tự xin Admin và xác nhận tài khoản không có quyền vào audit hay duyệt truy vấn.

### AUTH-02 · P0 · Admin demo và khóa mặc định có đường vào production

**Tái hiện qua API.** `POST /auth/quick-login` với persona Admin trả 200 và JWT Admin khi `APP_ENV=production`, không cần mật khẩu. Route có thể tự tạo persona nếu chưa có. Startup cũng seed ba tài khoản cố định khi bảng users trống. **Đọc mã.** Có mật khẩu demo trong source, token Admin dự phòng trong client, và giá trị dự phòng cho khóa JWT và khóa Admin trong Compose. Validator production kiểm độ dài khóa Admin, không kiểm JWT secret có còn là giá trị mặc định hay không. [Quick login](../src/api/routes/auth.py#L143) · [Seed persona](../src/database/session.py#L110) · [Token phía client](../src/frontend/lib/api-client.ts#L144) · [Cấu hình bảo mật](../src/config.py#L36) · [Validator](../src/config.py#L124) · [Compose](../docker-compose.yml#L38)

**Cần sửa.** Chỉ bật seed và quick login trong môi trường demo tách riêng. Production cần khóa riêng lấy từ môi trường và không được khởi động với khóa mẫu. Nếu bản dùng chung từng chạy bằng các giá trị mặc định, thay khóa, thu hồi phiên liên quan và vô hiệu hóa tài khoản demo đã seed. Nghiệm thu với cả DB mới và DB đã có persona, gọi quick login trực tiếp ở production phải bị từ chối.

### AUTH-03 · P0 · Có thể giả danh tài khoản và vượt kiểm tra chủ phiên

**Tái hiện qua API.** Cùng một hội thoại, JWT của tài khoản khác nhận 404 nhưng request không có JWT, tự đặt `X-User-Id` bằng ID của chủ hội thoại, nhận 200. `/auth/me` không có thông tin xác thực cũng trả 200 với profile tổng hợp. Ngoài ra, một JWT của tài khoản khác kèm token phiên hợp lệ có thể qua `/query/ask` và tới ranh giới gọi agent. Kho phiên kiểm token khớp trước khi so chủ sở hữu, còn bước ghi tin nhắn mới chặn việc ghi đè ở cuối request. Token phiên xuất hiện trong metadata trả về khi đọc hội thoại. [Dependency xác thực](../src/api/dependencies.py#L57) · [Profile fallback](../src/api/routes/auth.py#L203) · [Đọc hội thoại](../src/api/routes/conversations.py#L122) · [Truy vấn và ownership](../src/api/routes/query.py#L174) · [Lưu metadata](../src/api/routes/query.py#L138) · [Kiểm tra token và chủ phiên](../src/agents/control_pipeline/pending_store.py#L227)

**Cần sửa.** Bắt buộc xác thực ở các route dữ liệu tài khoản, lấy ID từ danh tính server đã xác thực và giới hạn header giả lập trong test hoặc dev cô lập. Kiểm chủ hội thoại trước khi gọi agent, kể cả khi request có token phiên. Nếu vẫn cần token bổ sung, tránh lưu và phát lại nó trong lịch sử hoặc trace. Nghiệm thu với hai tài khoản thật, request ẩn danh, header giả và token phiên hợp lệ của người khác. Request bị chặn không được tới agent.

### AUTH-04 · P1 · Endpoint lịch sử trace cho phép liệt kê metadata ngoài phiên

**Tái hiện qua API.** `GET /query/history?session_id=%21%21%21` không cần JWT và trả tên artifact của trace thử thuộc phiên khác. Sau khi lọc ký tự, ID thành chuỗi rỗng, khớp mọi tên thư mục. ID hợp lệ cũng chỉ được so theo chuỗi con tối đa tám ký tự. Phản hồi gồm tên file, timestamp và trạng thái, chưa trả nội dung file. [Route lịch sử trace](../src/api/routes/query.py#L552)

**Cần sửa.** Nếu API còn dùng, xác thực người gọi, kiểm quyền theo ID đầy đủ và tra bằng metadata phiên thay cho khớp tên thư mục. Nếu dành cho chẩn đoán nội bộ, đưa route về đúng phạm vi đó. Nghiệm thu với ID trống sau chuẩn hóa, hai ID trùng tiền tố và người gọi khác tài khoản.

### AUTH-05 · P1 · Khóa tài khoản hoặc đổi role không có hiệu lực ngay với JWT đang dùng

**Tái hiện qua API.** Sau khi đặt `is_active=False` cho Admin thử nghiệm, JWT đã cấp vẫn đọc được audit và quick login còn cấp JWT mới cho cùng tài khoản. Đăng nhập bằng mật khẩu có kiểm `is_active`, nhưng dependency của API bảo vệ tin role trong JWT mà không đối chiếu tài khoản hiện tại. `/auth/me` có đọc DB, nên role UI đọc được có thể khác quyền API dùng cho cùng JWT sau khi role thay đổi. [Đăng nhập thường](../src/api/routes/auth.py#L103) · [Quick login](../src/api/routes/auth.py#L148) · [JWT guard](../src/api/dependencies.py#L74) · [Hồ sơ](../src/api/routes/auth.py#L203)

**Cần sửa.** Xác định quyền từ tài khoản đang hoạt động hoặc kiểm phiên đã bị thu hồi tại một lớp chung. Dùng cùng quy tắc ở `/auth/me`, audit, truy vấn và các route lưu trữ. Nghiệm thu bằng token cũ sau khi khóa tài khoản hoặc hạ quyền Admin.

### AUTH-06 · P1 · UI vào Workspace dù đăng nhập demo thất bại

**Tái hiện trên frontend với API mock.** Khi quick login báo mất kết nối, form vẫn chuyển tới `/workspace` và client giữ token tự tạo. Lớp điều hướng kiểm sự hiện diện của cookie hoặc token nên UI có thể vào trạng thái đã đăng nhập trong khi API bác token. **Đọc mã.** Khôi phục phiên chỉ xóa token khi chuỗi lỗi chứa `401`, trong khi API client thường chỉ giữ `detail` và bỏ HTTP status. JWT cũng được ghi vào cả cookie do JavaScript tạo và localStorage. [Luồng submit login](../src/frontend/app/%28auth%29/login/page.tsx#L66) · [Khôi phục và demo login](../src/frontend/context/AuthContext.tsx#L94) · [Middleware](../src/frontend/middleware.ts#L4) · [Lưu token và xử lý lỗi](../src/frontend/lib/api-client.ts#L7)

**Cần sửa.** Chờ đăng nhập server thành công rồi mới điều hướng. Thống nhất cách giữ phiên và xử lý 401 theo HTTP status. Hiện lỗi mất kết nối và yêu cầu đăng nhập lại khi hết hạn. Nghiệm thu với quick login lỗi, JWT hết hạn và refresh trang đang mở.

## Workspace và hội thoại

### CHAT-01 · P1 · Hội thoại có lưu nhưng nút tạo mới và hỏi tiếp phiên đã lưu có thể trả 403

**Tái hiện qua API và frontend.** Với JWT Analyst, `POST /conversations` trả 201 và tạo ownership, nhưng response không cấp token phiên. Lượt `/query/ask` đầu tiên trên ID vừa tạo, với payload Workspace gửi, trả 403. Đường gửi ngay trên Workspace trống có thể tạo phiên ngầm. Khi stub kết quả agent, API lưu được hai tin nhắn và đọc lại được. Mở phiên đã lưu chỉ khôi phục tin nhắn, ID và nội dung kết quả. Hook không khôi phục token của phiên đó, cũng không xóa token cũ khi tạo hoặc chuyển hội thoại. Chủ phiên gọi tiếp thiếu token nhận 403. [Tạo hội thoại](../src/api/routes/conversations.py#L84) · [Ownership của phiên đã tồn tại](../src/agents/control_pipeline/pending_store.py#L247) · [Lưu lượt chat](../src/api/routes/query.py#L64) · [Khôi phục và tạo hội thoại trên UI](../src/frontend/hooks/useWorkspace.ts#L66) · [Payload gửi câu hỏi](../src/frontend/hooks/useWorkspace.ts#L186)

**Cần sửa.** Chốt một hợp đồng cho tạo phiên và nối tiếp phiên có danh tính. Sau khi xử lý AUTH-03, dùng chủ hội thoại xác thực làm căn cứ, hoặc cung cấp cơ chế cấp lại token cho đúng chủ sở hữu nếu token vẫn cần. Ràng buộc state phía client với từng ID. Nghiệm thu bằng Analyst đi qua Tạo cuộc trò chuyện → hỏi → tải lại trang → mở chat → hỏi tiếp, rồi chuyển A/B và hỏi ở cả hai.

### CHAT-02 · P1 · Role Business User không nhất quán, Admin bị hạ role trong luồng gửi mặc định

**Tái hiện qua API.** Đăng ký với giá trị `Business_User` mà UI gửi trả 422 vì enum backend dùng `BusinessUser`. Persona Business demo nhận JWT nhưng `/query/ask` với `role: "Analyst"` như Workspace gửi trả 403. **Đọc mã.** Giá trị `BusinessUser` hợp lệ khi đăng ký lại không khớp các alias mà dependency dùng khi đọc JWT. Workspace luôn gửi Analyst theo mặc định, khiến route dùng quyền Analyst cho truy vấn của Admin dù JWT có quyền Admin. [Role phía UI](../src/frontend/types/api.ts#L1) · [Role backend](../src/models/rbac.py#L6) · [Chuẩn hóa JWT](../src/api/dependencies.py#L77) · [Mặc định gửi câu hỏi](../src/frontend/hooks/useWorkspace.ts#L160) · [Role có hiệu lực ở API](../src/api/routes/query.py#L173)

**Cần sửa.** Chuẩn hóa một biểu diễn role ở schema, DB, JWT và frontend, có xử lý dữ liệu lưu theo giá trị cũ. Để `/query/ask` dùng role của người dùng đã xác thực. Xem lại cả default Analyst trong schema request khi bỏ role khỏi client. Nghiệm thu đăng ký và đăng nhập theo chính sách role mới, gửi câu hỏi và kiểm quyền của từng role qua chính Workspace.

### CHAT-03 · P1 · Request cũ có thể ghi đè màn hình của hội thoại mới

**Tái hiện trên frontend với phản hồi được trì hoãn.** Gửi câu hỏi ở A, chuyển sang cuộc trò chuyện B khi A chưa trả lời. B vẫn được chọn và danh sách tin nhắn rỗng, nhưng Canvas hiển thị câu trả lời A. Khi response về, hook cập nhật token, kết quả và ID từ state hiện tại. Tạo, mở, xóa và reset hội thoại cũng không có cơ chế thống nhất để loại phản hồi lỗi thời. [Các thao tác hội thoại](../src/frontend/hooks/useWorkspace.ts#L66) · [Cập nhật kết quả sau ask](../src/frontend/hooks/useWorkspace.ts#L186) · [Reset Workspace](../src/frontend/hooks/useWorkspace.ts#L337)

**Cần sửa.** Gắn request và state nhận kết quả với ID tại lúc gửi. Bỏ cập nhật UI từ request đã cũ hoặc cập nhật đúng state của phiên gốc. Nghiệm thu với ask A trả sau khi mở B, hai lượt mở chat trả ngược thứ tự, và reset trong lúc ask hoặc approve đang chạy.

### CHAT-04 · P1 · Hội thoại đã xóa có thể xuất hiện lại

**Tái hiện qua API với agent stub.** Sau DELETE trả 200, một `/query/ask` dùng lại ID và token cũ được chấp nhận và làm hội thoại xuất hiện lại. Route xóa chỉ cập nhật Application DB. Ownership còn tồn tại, và hàm lưu lượt chat sẽ tạo lại Conversation khi không thấy bản ghi. [Xóa hội thoại](../src/api/routes/conversations.py#L209) · [Tự tạo Conversation khi ghi lượt chat](../src/api/routes/query.py#L95) · [Lưu ownership riêng](../src/agents/control_pipeline/pending_store.py#L186)

**Cần sửa.** Định nghĩa một vòng đời cho session và chặn ghi sau khi phiên bị xóa, kể cả request đang chạy. Quy định rõ checkpoint, approval và trace nào được thu hồi hoặc giữ theo chính sách lưu trữ. Nghiệm thu bằng cách xóa rồi gửi lại ID/token cũ và mô phỏng lượt đang chạy hoàn thành sau DELETE.

### CHAT-05 · P1 · Lỗi lưu và lỗi quản lý hội thoại bị che khỏi người dùng

**Đọc mã.** `record_query_turn` chỉ log warning khi lỗi ghi DB, sau đó `/query/ask` vẫn trả kết quả. Người dùng có thể thấy câu trả lời nhưng mất nó khi tải lại. Hook Workspace nuốt lỗi tải danh sách và giữ lỗi tạo, mở, đổi tên, xóa trong `error`, nhưng trang Workspace không đọc state đó. Drawer đóng ô đổi tên trước khi biết request thành công. Drawer cũng chỉ tải trang đầu với mặc định 50 mục, chưa có thao tác tải tiếp. [Ghi lượt và xử lý lỗi](../src/api/routes/query.py#L138) · [Hook quản lý hội thoại](../src/frontend/hooks/useWorkspace.ts#L48) · [Workspace wiring](../src/frontend/app/%28app%29/workspace/page.tsx#L19) · [Drawer đổi tên](../src/frontend/components/workspace/ConversationDrawer.tsx#L49) · [Giới hạn danh sách](../src/frontend/lib/api-client.ts#L290)

**Cần sửa.** Trả hoặc hiển thị trạng thái lưu rõ ràng, phân biệt lỗi tải với danh sách rỗng và giữ thao tác thất bại ở trạng thái có thể thử lại. Cho tải tiếp danh sách. Nghiệm thu với lỗi ghi DB, 401/403/500 ở CRUD, và tài khoản có hơn 50 hội thoại.

## Phê duyệt truy vấn

### HITL-01 · P1 · Nút duyệt hiện cho người không có quyền và thiếu luồng xử lý cho Admin

**Đọc mã.** Workspace hiển thị duyệt và từ chối dựa trên tin nhắn cuối và trạng thái chờ, không kiểm role. API yêu cầu Admin. Trong khi đó route đọc hội thoại chỉ trả phiên của chính người gọi và giao diện chưa có hàng đợi Admin để tìm yêu cầu của Analyst hoặc Business User. Request approve của Workspace gửi ID phiên mà không gửi `approval_id` hay `task_id`. Khi không có ID cụ thể, backend tra theo phiên. Với nhiều yêu cầu trong cùng phiên, thao tác UI không định danh đúng mục người duyệt đang xem. [Banner trên Workspace](../src/frontend/components/workspace/ConversationPanel.tsx#L133) · [Payload approve](../src/frontend/hooks/useWorkspace.ts#L265) · [Admin guard và tra yêu cầu](../src/api/routes/query.py#L264) · [Phạm vi đọc hội thoại](../src/api/routes/conversations.py#L122) · [Điều hướng ứng dụng](../src/frontend/components/layout/AppSidebar.tsx#L22)

**Cần sửa.** Hiện trạng thái chờ cho người gửi và cấp một luồng được phân quyền để Admin mở từng yêu cầu. API trả ID approval cụ thể và frontend gửi lại đúng ID. Nghiệm thu với hai tài khoản và hai mục chờ trong cùng phiên. Analyst thấy trạng thái chờ, Admin duyệt đúng mục, mục còn lại giữ trạng thái riêng.

### HITL-02 · P1 · Duyệt xong nhưng lịch sử hội thoại vẫn báo chờ

**Tái hiện qua API.** Một lượt chat thử được lưu với `requires_hitl=true`. Admin từ chối, API trả `REJECTED`, nhưng mở lại hội thoại vẫn nhận metadata chờ duyệt. Route quyết định cập nhật kho approval và audit. Workspace cập nhật tin nhắn trong bộ nhớ, còn bản ghi tin nhắn đã lưu từ `/ask` không được đồng bộ. [Lưu lượt chat khi ask](../src/api/routes/query.py#L241) · [Duyệt và trả kết quả](../src/api/routes/query.py#L383) · [Từ chối](../src/api/routes/query.py#L432) · [Cập nhật state frontend](../src/frontend/hooks/useWorkspace.ts#L280)

**Cần sửa.** Liên kết approval với tin nhắn hoặc lượt truy vấn, lưu quyết định và kết quả để khi mở lại hoặc khi Admin thao tác ở nơi khác, chủ hội thoại nhìn thấy trạng thái mới. Nghiệm thu sau approve/reject bằng refresh, mở lại từ một phiên trình duyệt khác và gọi lặp cùng quyết định.

### HITL-03 · P1 · API và UI có thể báo hoàn tất khi truy vấn chưa chạy hoặc đã lỗi

**Tái hiện qua API và frontend.** Admin duyệt một ID phiên không có yêu cầu chờ hay checkpoint nhận HTTP 200 với `SUCCESS`. Trong test frontend, `/approve` trả `DB_ERROR` với `data: []`, nhưng hook vẫn đánh dấu cả tin nhắn lẫn Canvas `COMPLETED`. Hook suy ra trạng thái từ boolean vừa bấm thay vì `res.status`. Lỗi HTTP chỉ vào state `error` mà trang không hiển thị, còn từ chối chỉ cập nhật tin nhắn và có thể để Canvas giữ kết quả chờ cũ. [Fallback không có checkpoint](../src/api/routes/query.py#L464) · [Cập nhật kết quả duyệt](../src/frontend/hooks/useWorkspace.ts#L265) · [Props Workspace](../src/frontend/app/%28app%29/workspace/page.tsx#L93)

**Cần sửa.** API phân biệt yêu cầu không tồn tại, đang xử lý, bị từ chối, thực thi lỗi và hoàn tất. Frontend render đúng trạng thái server trả và đồng bộ cả Canvas lẫn tin nhắn. Nghiệm thu với ID không tồn tại, `PROCESSING`, `DB_ERROR`, `REJECTED`, `ALREADY_APPROVED` và 403.

## Lịch sử, Dashboard và truy vấn đã lưu

### DATA-01 · P1 · Lịch sử và Dashboard đọc dữ liệu mẫu trong trình duyệt

**Đọc mã.** Trang Lịch sử và các KPI, biểu đồ hoạt động của Dashboard dùng `useQueryHistory`. Hook này đọc localStorage và tự tạo các mục mẫu khi trống. Luồng Workspace hiện hành không gọi hàm ghi lịch sử local. Client có hàm gọi `/dashboard/stats` nhưng Dashboard không dùng. Biểu đồ 7 ngày còn cộng mọi dòng có ngày ngoài cửa sổ hoặc không khớp định dạng vào hôm nay. [Trang Lịch sử](../src/frontend/app/%28app%29/history/page.tsx#L22) · [Nguồn KPI](../src/frontend/app/%28app%29/dashboard/page.tsx#L50) · [Hook lịch sử](../src/frontend/hooks/useQueryHistory.ts#L11) · [Dữ liệu mẫu và storage](../src/frontend/lib/storage.ts#L175) · [Gom ngày](../src/frontend/components/dashboard/ActivityChart.tsx#L26) · [Client Dashboard](../src/frontend/lib/api-client.ts#L388)

**Cần sửa.** Phân biệt lịch sử hội thoại với lịch sử thực thi. Nối Lịch sử với dữ liệu theo tài khoản, có định nghĩa rõ trạng thái, thời điểm và số dòng. Dùng dữ liệu vận hành cho Dashboard sau khi xử lý DATA-02 và gom ngày theo cùng múi giờ hiển thị. Nghiệm thu với tài khoản mới, một lượt chạy mới, đăng nhập bằng trình duyệt khác và một dòng cũ hơn 7 ngày.

### DATA-02 · P1 · API Dashboard đếm từ các bảng mà luồng vận hành không ghi

**Tái hiện qua API.** Ghi một sự kiện qua AuditLogger và một mục chờ qua SQLite pending store thật trong thư mục thử. `/dashboard/stats` vẫn trả tổng lượt chạy và mục chờ đều bằng 0. Dashboard đọc hai bảng SQLAlchemy `audit_logs` và `pending_approvals` của Application DB, còn luồng vận hành ghi JSONL và SQLite riêng. Test Dashboard hiện có tự chèn hai loại bản ghi vào đúng bảng mà route đọc. **Đọc mã.** Số pending của API dùng tổng toàn hệ thống kể cả khi gọi bằng Analyst, trong khi log và hoạt động gần đây được lọc theo người dùng. Audit API cũng đặt `total` bằng số bản ghi đã đọc theo `limit + offset`, nên trường này không phản ánh tổng tập kết quả khi còn trang sau. [Nguồn đếm Dashboard](../src/api/routes/dashboard.py#L39) · [AuditLogger](../src/utils/audit_logger.py#L52) · [Kho phê duyệt SQLite](../src/agents/control_pipeline/pending_store.py#L596) · [Fixture Dashboard](../tests/test_saved_queries_and_dashboard.py#L80) · [Phân trang audit](../src/api/routes/audit.py#L30)

**Cần sửa.** Chọn một nguồn đọc và ghi thống nhất cho mỗi chỉ số. Chốt phạm vi Admin toàn hệ thống và phạm vi của người dùng thường cho từng trường. Nghiệm thu bằng sự kiện tạo qua luồng vận hành, gồm chạy thành công, bị chặn, chờ duyệt và được xử lý. Số đếm và phân trang phải đối chiếu được với sự kiện đã ghi.

### DATA-03 · P1 · Bookmark và xóa truy vấn đã lưu bị lệch giữa local và server

**Tái hiện trên frontend với API mock.** Khi DELETE trả thành công chậm, danh sách vẫn giữ mục vừa xóa. Hook gọi GET làm mới trước khi gửi DELETE và không cập nhật lại sau thành công. Bookmark kiểm `isSaved` qua localStorage, nên mục lấy từ server có thể hiện là chưa lưu. **Đọc mã.** POST cũng chạy sau GET, lỗi ghi bị bỏ qua, cache local dùng chung trên trình duyệt, có nguy cơ lẫn mục đã lưu giữa tài khoản khi fallback. Nút bookmark gọi lưu cả khi đã lưu. Với kết quả không có SQL, client có thể gửi `SELECT 1;` thay thế. Nút mở chỉ gửi lại câu hỏi qua `/workspace?q=...`, tức chạy lại câu hỏi và có thể sinh SQL khác. [Hook saved queries](../src/frontend/hooks/useSavedQueries.ts#L17) · [Khóa localStorage](../src/frontend/lib/storage.ts#L22) · [Nút bookmark](../src/frontend/components/workspace/ResultCanvas.tsx#L40) · [Mở truy vấn đã lưu](../src/frontend/app/%28app%29/saved-queries/page.tsx#L50)

**Cần sửa.** Dùng mục server trả về làm căn cứ sau khi ghi hoặc xóa. Nếu giữ cache, phân vùng theo tài khoản và xử lý rollback khi lỗi. Xác định rõ mục là câu hỏi để chạy lại hay snapshot SQL để xem và sao chép. Nghiệm thu thêm, bỏ bookmark, xóa với độ trễ, lỗi API, đổi tài khoản và tải lại trang.

## Nguồn dữ liệu, Cài đặt và màn hình kết quả

### UI-01 · P1 · Nút đồng bộ schema và trạng thái kết nối chỉ mô phỏng

**Đọc mã.** Nút Đồng bộ schema bật spinner trong 600 ms rồi tắt. Schema Explorer và ước lượng số dòng lấy từ catalog tĩnh. Thẻ Nguồn dữ liệu và nút có mũi tên ở Sidebar dùng trạng thái mặc định, còn nút Sidebar không có handler. Ứng dụng chạy với một kho TPC-H có thể hiển thị tên và catalog tĩnh, nhưng trạng thái kết nối và thao tác đồng bộ hiện không dựa trên trạng thái backend. [Trang Nguồn dữ liệu](../src/frontend/app/%28app%29/data-sources/page.tsx#L12) · [Catalog](../src/frontend/data/tpchCatalog.ts#L3) · [Thẻ nguồn dữ liệu](../src/frontend/components/sources/DataSourceCard.tsx#L9) · [Nút Sidebar](../src/frontend/components/layout/DatabaseSwitcher.tsx#L12)

**Cần sửa.** Nếu giữ nút đồng bộ, nối với API đọc metadata và phản ánh thành công hoặc lỗi thật. Nếu chỉ công bố catalog tĩnh, ghi rõ tính chất của số liệu và bỏ hành vi giả lập. Với một nguồn duy nhất, hiển thị nhãn nguồn và trạng thái từ readiness. Nghiệm thu khi kho chạy, khi kho mất kết nối và khi metadata đổi.

### UI-02 · P1 · Cài đặt lưu local nhưng không thay đổi hành vi được mô tả

**Đọc mã.** `readOnly`, `requireHitlApproval`, `defaultRowLimit` và `showTrace` được ghi vào localStorage. Workspace không đọc hook cài đặt. Nút Lưu chỉ đổi trạng thái thông báo, còn cập nhật local đã diễn ra khi người dùng thao tác. Đặt lại dữ liệu chỉ xóa các khóa local được liệt kê. Catalog mẫu có thể được tạo lại ở lần đọc sau. Nút đổi ngôn ngữ có luồng riêng qua LanguageContext. [Các trường cài đặt](../src/frontend/hooks/useSettings.ts#L5) · [Lưu và đặt lại](../src/frontend/app/%28app%29/settings/page.tsx#L18) · [Toggle và giới hạn dòng](../src/frontend/app/%28app%29/settings/page.tsx#L129) · [Canvas luôn render Trace khi được chọn](../src/frontend/components/workspace/ResultCanvas.tsx#L192) · [Khởi tạo dữ liệu mẫu](../src/frontend/lib/storage.ts#L113)

**Cần sửa.** Hiển thị SELECT-only và chính sách HITL do server quản lý dưới dạng thông tin. Nối tùy chọn hiển thị Trace vào Workspace. Chỉ cung cấp tùy chọn giới hạn dòng nếu API có thể áp dụng nó trong ngưỡng server. Đặt tên nút reset theo đúng dữ liệu bị tác động. Nghiệm thu bằng thay đổi thiết lập, mở Workspace, tải lại và đo tác động thực tế của từng trường.

### UI-03 · P2 · Canvas bỏ qua một phần kết quả có cấu trúc và có thể báo sai trạng thái

**Đọc mã.** Hook nhận biết artifact kiểu table khi chọn tab, nhưng tab Bảng chỉ nhận cặp `response.data/columns` dạng cũ. Assembler có điền cặp này từ artifact khi thiếu dữ liệu, nên bảng đơn thường hiển thị được. Với nhiều bảng, UI chỉ có một tập dòng; ChartView cũng chỉ lấy chart artifact đầu tiên. AnswerView mặc định hiện nội dung hoàn tất nếu thiếu văn bản, kể cả khi response mang trạng thái lỗi hoặc chờ và không có câu trả lời. [Chọn tab tự động](../src/frontend/hooks/useWorkspace.ts#L201) · [Tab Bảng](../src/frontend/components/workspace/ResultCanvas.tsx#L199) · [Ánh xạ bảng sang dữ liệu dạng cũ](../src/utils/response_assembler.py#L104) · [Chọn chart artifact](../src/frontend/components/workspace/views/ChartView.tsx#L41) · [Nội dung dự phòng](../src/frontend/components/workspace/views/AnswerView.tsx#L13)

**Cần sửa.** Render theo trạng thái trước, rồi đọc bảng và biểu đồ từ hợp đồng artifact hiện có. Hiển thị các mục có thể chọn nếu một lượt có nhiều kết quả. Nghiệm thu với hai bảng, hai biểu đồ, kết quả rỗng và response chỉ có lỗi hoặc trạng thái chờ.

## Vận hành và triển khai

### OPS-01 · P1 · Địa chỉ API cấu hình trong Compose không khớp client

**Đọc mã.** API client đọc `NEXT_PUBLIC_API_URL`, Compose đặt `NEXT_PUBLIC_API_BASE_URL`. Dockerfile build frontend trước khi biến runtime được đưa vào container và không nhận biến này ở build stage. Địa chỉ fallback `localhost:8000` có thể chạy khi trình duyệt ở máy phát triển. Khi người dùng mở frontend từ máy khác, localhost trỏ về máy người dùng, làm hỏng login và các request API. [URL phía client](../src/frontend/lib/api-client.ts#L1) · [Cấu hình frontend trong Compose](../docker-compose.yml#L64) · [Build stage](../src/frontend/Dockerfile#L7)

**Cần sửa.** Dùng một tên biến và đưa đúng địa chỉ vào lúc build, hoặc dùng đường dẫn cùng origin qua proxy. Nghiệm thu bằng bản build triển khai và trình duyệt ở máy khác, kiểm request đăng nhập và đọc hội thoại đi tới đúng backend.

### OPS-02 · P1 · Healthcheck báo kết nối kể cả khi dịch vụ phụ trợ lỗi

**Đọc mã.** Lifespan có thể bắt lỗi khởi tạo kho hoặc Application DB rồi tiếp tục. `/health` luôn trả `healthy` và `database="connected"`, còn Compose dùng endpoint này để xác nhận backend sẵn sàng. Điều đó giải thích tình huống frontend mở được nhưng API đăng nhập, hội thoại hoặc truy vấn gặp lỗi ở bước sau. [Lifespan](../src/api/main.py#L49) · [Health response](../src/api/main.py#L163) · [Healthcheck Compose](../docker-compose.yml#L55)

**Cần sửa.** Tách trạng thái tiến trình đang chạy với trạng thái sẵn sàng phục vụ. Kiểm tối thiểu Application DB và warehouse ở readiness. Nghiệm thu bằng cách làm từng DB lỗi độc lập, xác nhận readiness báo lỗi và UI không thông báo kết nối thành công.

## Thứ tự triển khai

1. **Khóa ranh giới tài khoản.** Sửa đăng ký, persona demo, khóa mặc định, JWT và dependency chung. Thêm ma trận API cho khách chưa đăng nhập, Analyst, Business User, Admin và tài khoản bị khóa. Dùng hai tài khoản độc lập để kiểm quyền với từng tài nguyên.
2. **Sửa luồng Workspace từ đầu đến cuối.** Thống nhất danh tính, vòng đời hội thoại, lưu lượt chat và trạng thái duyệt. Chạy các ca tạo, mở lại, hỏi tiếp, chuyển phiên giữa request, xóa và nhận kết quả duyệt sau refresh.
3. **Đưa dữ liệu thật lên UI.** Nối Lịch sử, Dashboard và bookmark với API có dữ liệu đúng. Kiểm tra cùng một tài khoản qua hai trình duyệt và hai tài khoản trên cùng trình duyệt. Hoàn thiện hoặc bỏ các thao tác mô phỏng trong Nguồn dữ liệu và Cài đặt.
4. **Xác minh bản triển khai.** Chạy bản build cấu hình production với DB thử riêng, kiểm từ trình duyệt tới API qua địa chỉ triển khai. Bổ sung ca lỗi kết nối, 401, 403, dữ liệu trống và phản hồi trả chậm vào bộ smoke test.

## Kết quả kiểm chứng

- Graphify được dùng để lần theo auth, history, conversation, workspace và approval. Các kết luận trong báo cáo được đối chiếu với source hiện hành. Tài liệu yêu cầu dùng để đối chiếu gồm [PRD](PRD.md), [đề tài lưu tại docs](DETAI_OLD.md) và [tài liệu kiến trúc v2](agent/agent-architecture-v2.md).
- `npm --prefix src/frontend run type-check -- --incremental false` qua. `npm --prefix src/frontend test -- --reporter=dot` qua **94 test trong 26 file**. Có cảnh báo React `act` và kích thước chart bằng 0 trong jsdom.
- `ruff check . --no-cache` qua. Pytest qua **35 test** trong `test_api.py`, `test_auth_and_db.py`, `test_phase2_conversations.py` và `test_saved_queries_and_dashboard.py`. Lượt chạy này dùng cấu hình repo, có fixture ghi bản ghi thử vào SQLite cục bộ. Có cảnh báo cấu hình pytest-asyncio và một lần gửi trace LangSmith thất bại do mạng bị chặn. [Fixture khởi tạo DB](../tests/test_phase2_conversations.py#L22) · [Fixture ghi số liệu](../tests/test_saved_queries_and_dashboard.py#L80)
- Các phép thử bổ sung qua ASGI dùng FastAPI thật, SQLite và file tạm riêng với `APP_ENV=production`. Phần gọi Supervisor được stub ở các ca cần kết quả chat, để kiểm riêng xác thực, hợp đồng API và lưu trữ. Năm phép thử frontend dùng hook và component thật trong Vitest, thay phản hồi HTTP bằng mock có độ trễ hoặc lỗi. Các phép thử này kiểm tra sự hiện diện của lỗi, nên test qua nghĩa là tái hiện được lỗi.
- Chưa chạy bản triển khai Docker từ trình duyệt hoặc đánh giá lại kết quả phân tích do agent tạo. Các mục chỉ đối chiếu qua mã được đánh dấu riêng để lên ca nghiệm thu khi sửa.
