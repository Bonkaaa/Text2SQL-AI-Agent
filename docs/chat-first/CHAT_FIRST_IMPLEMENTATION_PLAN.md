# Kế hoạch triển khai QueryPilot ưu tiên chat

Ngày lập 2026-11-10. Kế hoạch áp dụng [ADR-0004](decisions/0004-chat-first-self-service-mvp.md) và dùng [báo cáo rà soát chức năng](FRONTEND_BACKEND_FUNCTIONAL_AUDIT.md) để chọn các lỗi cần sửa. ADR ghi hành vi sản phẩm đã chốt. Các lựa chọn kỹ thuật dưới đây là phương án triển khai cần đối chiếu lại với cây làm việc khi bắt đầu từng phase.

## Quy trình làm từng phase

1. Mỗi lần giao việc chỉ nêu **một phase hoặc một tiểu mục**. Bắt đầu bằng việc đọc ADR, kiểm tra diff có sẵn và chạy các kiểm tra nền liên quan. Giữ các thay đổi đang làm của người dùng. Nếu phát hiện điều kiện tiên quyết chưa đạt, báo điều kiện còn thiếu và xử lý trong phase sở hữu nó.
2. Chỉ thay đổi code cần cho tiêu chí nghiệm thu của phase đang làm. Trước khi đổi API hoặc schema, liệt kê caller, fixture và dữ liệu cũ bị ảnh hưởng. Giữ tương thích cần thiết trong quá trình chuyển đổi, với điều kiện các ràng buộc an toàn vẫn được áp dụng.
3. Kết thúc phase bằng danh sách file đã đổi, hành vi đã kiểm thử, lệnh và kết quả thực tế, cùng giới hạn hoặc lỗi còn mở. Đánh dấu riêng ca chạy với mock và ca chạy qua API hoặc trình duyệt thật. Dừng sau phần báo cáo để người dùng kiểm tra và giao phase kế tiếp. Một phase chưa đạt tiêu chí nghiệm thu vẫn là phase đang làm.
4. Cấu hình demo dùng chung được nghiệm thu ở Phase 7. Trong thời gian chuyển đổi, dùng môi trường phát triển hoặc kiểm thử có dữ liệu riêng. Sao lưu dữ liệu trước mọi thay đổi schema ở môi trường đã có người dùng. Kiểm thử việc đọc dữ liệu cũ và kịch bản quay về bản phát hành trước.

Ví dụ giao việc:

> Chỉ triển khai Phase 1 trong kế hoạch này. Giữ diff hiện có, chạy các ca nghiệm thu của Phase 1 trên dữ liệu thử, báo kết quả rồi dừng.

## Thứ tự và sản phẩm bàn giao

| Phase | Phụ thuộc | Sản phẩm để kiểm tra |
| --- | --- | --- |
| 0 · Môi trường kiểm thử và đường cơ sở | Hiện trạng repo | Chạy kiểm thử với dữ liệu riêng, ghi nhận kết quả nền và các lỗi tái hiện. |
| 1 · Đăng ký và xác thực | 0 | Người dùng đăng ký rồi dùng được với quyền Analyst. API kiểm danh tính thật. |
| 2 · Vòng đời hội thoại và lượt chat | 1 | Tạo, gửi, đọc lại, đổi tên, xóa và kiểm soát truy cập qua API thật. |
| 3 · Workspace ưu tiên chat | 2 | Màn hình chat gọn, sidebar, Việt/Anh, kết quả theo lượt và đổi hội thoại an toàn. |
| 4 · Xác nhận tài nguyên ở backend | 2 và hợp đồng kết quả của 3 | Người gửi xác nhận đúng truy vấn, có hết hạn, chạy tối đa một lần khi request được gửi lại. |
| 5 · Cảnh báo tài nguyên và kết quả từng phần trên UI | 3, 4 | Tiếp tục, hủy và khôi phục cảnh báo ngay trong chat. Giải thích phần kết quả đã chạy. |
| 6 · Thông báo trong ứng dụng | 3, 5 | Toast và chấm báo mới dẫn về đúng lượt chat, hoạt động khi hai hội thoại chạy đồng thời. |
| 7 · Nghiệm thu bản demo dùng chung | 1–6 | Hai tài khoản đi qua luồng thật trên bản build triển khai, có kịch bản chạy lại và phục hồi. |

## Phase 0 · Môi trường kiểm thử và đường cơ sở

**Phạm vi.** Chuẩn bị cách kiểm chứng đáng tin cậy trước khi đổi chức năng.

- Chốt lệnh chạy backend và frontend từ checkout thực tế. Kiểm tra cấu hình database ứng dụng mà không in thông tin kết nối nhạy cảm. Repo hiện dùng SQLite mặc định và Compose trỏ backend vào SQLite dù có profile PostgreSQL. Mặc định của kế hoạch là một instance FastAPI cho demo. Ghi rõ loại database thực tế ở buổi nghiệm thu. Chuyển sang PostgreSQL là phase riêng nếu được giao. [Cấu hình](../src/config.py#L146) · [Compose](../docker-compose.yml#L38)
- Dùng thư mục tạm hoặc fixture riêng cho database ứng dụng, checkpoint, pending store, DuckDB nếu test tạo dữ liệu, audit log và trace. Chặn trace ra dịch vụ ngoài trong test. Các ca kiểm hợp đồng API dùng Supervisor stub với dữ liệu giả xác định. Ca smoke có gọi mô hình thật chỉ chạy với môi trường demo đã cấu hình.
- Chạy Ruff, nhóm pytest API/auth/hội thoại/HITL và type-check/Vitest frontend. Ghi riêng lỗi đã có. Tái hiện tối thiểu đăng ký tự xin Admin, đọc hội thoại bằng header tự khai, tạo chat rồi hỏi bị 403 và phản hồi A xuất hiện trong B.
- Đối chiếu các đường tạo và tiếp tục HITL đang được app dùng. Gateway có nhánh xử lý pending record và nhánh resume checkpoint, còn task executor có đường đọc kết quả đã duyệt. Ghi lại đường nào cần giữ cho từng caller để Phase 4 có thể kiểm thử thực thi đúng một lần. [Query API](../src/api/routes/query.py#L264) · [Task executor](../src/agents/analytics/task_executor.py#L97)

**Cổng nghiệm thu.** Có kết quả baseline lặp lại được trên dữ liệu thử. Xác nhận test không ghi vào database, checkpoint, audit và trace dùng thường ngày. Chốt bộ ca cần chạy lại sau mỗi phase rồi dừng.

## Phase 1 · Đăng ký và xác thực

**Phạm vi.** Bịt đường nâng quyền và giữ luồng đăng ký công khai đơn giản. Xử lý AUTH-01 đến AUTH-06 và phần role trong CHAT-02. [Routes auth](../src/api/routes/auth.py#L43) · [Dependency xác thực](../src/api/dependencies.py#L57) · [AuthContext](../src/frontend/context/AuthContext.tsx#L94)

- Dùng API đăng ký và đăng nhập có sẵn. Server cấp Analyst cho tài khoản mới và không chấp nhận yêu cầu tự cấp Admin. Bỏ ô chọn role ở form đăng ký. Trả lỗi dễ hiểu khi thông tin đăng ký không hợp lệ, email đã dùng hoặc đăng nhập sai. Tài khoản tạo thành công dùng được ngay.
- Các API tài khoản, truy vấn và dữ liệu riêng dùng danh tính từ JWT hợp lệ cùng trạng thái và role hiện tại của tài khoản. Chuẩn hóa role cũ trong DB/JWT khi cần. Xử lý 401 ở frontend theo mã HTTP, xóa trạng thái phiên hết hạn và đưa người dùng về đăng nhập.
- Gỡ đường tạo token demo ở client khỏi bản dùng chung. Gate quick login, seed persona và header giả lập bằng cấu hình phát triển hoặc fixture cô lập. Kiểm tra khóa cấu hình của bản dùng chung và xử lý tài khoản demo đã seed nếu database đang được dùng. Phạm vi cấp Admin dùng quy trình vận hành có kiểm soát.
- Truyền role có hiệu lực từ server cho luồng ask. Client không quyết định danh tính bằng body, header hay localStorage. Bảo vệ API audit và endpoint trace cũ. Nếu giữ API lịch sử trace, tra đúng ID đầy đủ và kiểm phạm vi trước khi trả metadata.

**Cổng nghiệm thu.** Analyst tự đăng ký, vào được Workspace và gọi API theo đúng role. Tự gửi role Admin, dùng header giả, gọi quick login ngoài môi trường demo, hoặc gửi JWT đã hết hạn đều thất bại đúng cách. JWT cũ của tài khoản bị khóa hoặc hạ quyền mất quyền tương ứng. Kiểm cả API trực tiếp và luồng đăng nhập frontend, gồm trường hợp backend mất kết nối.

## Phase 2 · Vòng đời hội thoại và lượt chat

**Phạm vi.** Hoàn thiện tạo, đọc lại, hỏi tiếp, đổi tên, xóa và lưu trạng thái lượt qua API. Xử lý CHAT-01, CHAT-04 và phần lưu trữ của CHAT-05. [Conversation API](../src/api/routes/conversations.py#L39) · [Lưu lượt chat](../src/api/routes/query.py#L64) · [Models ứng dụng](../src/database/models.py#L86)

- Dùng Conversation trong database ứng dụng làm căn cứ kiểm chủ sở hữu. Workspace lấy ID từ API tạo hội thoại trước lần gửi đầu. Kiểm tài khoản sở hữu ID ngay trước khi gọi agent. Thống nhất cách phối hợp với ownership của checkpoint và pending store hiện có. Session token cũ không tự cấp quyền và không làm chủ hội thoại đã xác thực bị 403 sau khi tải lại. Rà các CLI/test còn dùng đường tự tạo phiên trước khi đổi hành vi API.
- Gắn ID ổn định cho từng lượt, tái sử dụng ID tin nhắn người dùng nếu hợp đồng cho phép. Ghi lượt và trạng thái chạy trước khi gọi agent. Từ chối lượt thứ hai trong cùng hội thoại khi còn lượt đang chạy hoặc đang chờ xác nhận tài nguyên. Phản hồi yêu cầu làm rõ kết thúc lượt hiện tại và cho phép người dùng nhắn tiếp trong cùng phiên. Kiểm tra và ghi nhận quyền chạy theo cách nguyên tử ở backend, kể cả hai tab gửi cùng lúc. Hai hội thoại khác nhau vẫn nhận được request riêng.
- Lưu kết quả và trạng thái vào đúng lượt. API đọc lại trả metadata đủ để hiển thị kết quả hoặc lỗi. Khi lưu thất bại, phản ánh rõ tình trạng lưu, giải phóng quyền chạy theo hợp đồng retry và tránh nhân đôi lượt. Mô phỏng tiến trình bị dừng để kiểm lượt cũ không khóa hội thoại vô thời hạn. Khi kết quả thực thi chưa xác định, báo lỗi hoặc cần gửi lại, tránh tự chạy lại âm thầm.
- Đặt tên tự động từ câu hỏi đầu tiên cho hội thoại chưa có tên do người dùng đặt. Đổi tên và xóa chỉ tác động hội thoại của người gọi. Với hội thoại đang chạy hoặc chờ xác nhận, yêu cầu người dùng đợi lượt kết thúc hoặc hủy cảnh báo trước khi xóa. Xử lý xóa và bắt đầu lượt mới sao cho kết quả đến muộn hoặc ID cũ không thể tạo lại chat đã xóa. Danh sách có thể tải tiếp khi vượt giới hạn mặc định.
- Kiểm dữ liệu hội thoại đã tồn tại từ trước. Bổ sung trường theo hướng tương thích hoặc có bước nâng cấp rõ ràng. Trạng thái và metadata cũ được đọc an toàn. Loại thông tin xác thực phiên khỏi phản hồi lịch sử và tránh ghi thêm vào metadata mới.

**Cổng nghiệm thu.** Với hai tài khoản A/B, A tạo hội thoại, hỏi, mở lại và hỏi tiếp thành công. B không thể đọc, nối tiếp, đổi tên hoặc xóa hội thoại của A. Hai request cạnh tranh trong cùng hội thoại chỉ có một lượt được nhận, còn request trên hai hội thoại riêng không bị trộn. Câu trả lời làm rõ đi tiếp đúng phiên. Xóa rồi gửi lại ID cũ không làm hội thoại tái xuất hiện. Kiểm thêm lỗi lưu, request đến muộn và hội thoại từ dữ liệu cũ.

## Phase 3 · Workspace ưu tiên chat

**Phạm vi.** Sắp lại màn hình chính, tách trạng thái theo hội thoại và hiển thị kết quả thường. Xử lý CHAT-03, phần UI của CHAT-05 và UI-03. [Workspace](../src/frontend/app/%28app%29/workspace/page.tsx) · [useWorkspace](../src/frontend/hooks/useWorkspace.ts#L28) · [ConversationDrawer](../src/frontend/components/workspace/ConversationDrawer.tsx#L29) · [ResultCanvas](../src/frontend/components/workspace/ResultCanvas.tsx#L33)

- Mở thẳng vào Workspace sau đăng nhập. Dùng lại ConversationPanel và ConversationDrawer. Đưa **Cuộc trò chuyện mới**, danh sách, đổi tên, xóa có xác nhận và thu nhỏ/mở rộng vào sidebar. Giữ các lối mở sidebar và các điều khiển dùng được trên màn hình nhỏ và bằng bàn phím.
- Gắn request và state theo ID hội thoại và ID lượt tại lúc gửi. Tách trạng thái tải danh sách, mở hội thoại và gửi câu hỏi. Response đến muộn chỉ cập nhật nơi phát sinh. Khi đổi hội thoại, người dùng vẫn có thể gửi ở hội thoại khác theo hợp đồng Phase 2. Hiện lỗi và cách phục hồi ngay tại thao tác.
- Dùng lại các view bảng, biểu đồ và SQL trong **Xem chi tiết** của từng câu trả lời. Với phản hồi có cấu trúc, ưu tiên artifact theo đúng lượt và đúng task. Giữ fallback cho kết quả đã lưu theo định dạng cũ. Hiện riêng trường hợp không có dòng, cần làm rõ và truy vấn lỗi. Người dùng có thể xem lại lượt cũ từ dữ liệu đã lưu.
- Đưa bộ chuyển Việt/Anh lên thanh đầu trang, dùng `LanguageContext`, `LanguageSwitcher` và locale sẵn có. Dịch các nút, trạng thái và lỗi thuộc luồng mới. Đổi locale giữ nguyên ID hội thoại, câu hỏi đang soạn và nội dung đã lưu.
- Tạm đưa Bookmark, Settings, Dashboard và trang Lịch sử truy vấn riêng ra khỏi menu chính. Rà các đường vào Workspace còn gắn với dữ liệu mẫu hoặc nút đồng bộ mô phỏng. Nếu cần giới thiệu phạm vi dữ liệu, dùng một mô tả ngắn về TPC-H trong chat. Các route cũ được giữ tương thích theo nhu cầu đã xác định, với quyền API vẫn do backend kiểm tra.

**Cổng nghiệm thu.** Chạy UI với hai request trả ngược thứ tự và mở hai hội thoại nhanh liên tiếp. Câu trả lời A không xuất hiện trong B. Từ màn hình chat có thể đổi tên, xác nhận xóa, thu nhỏ/mở rộng, đổi locale, mở chi tiết đúng lượt và tải lại để xem kết quả đã lưu. Kiểm đường dẫn cũ còn được giữ theo hợp đồng Phase 0.

## Phase 4 · Xác nhận tài nguyên ở backend

**Phạm vi.** Thay quyền duyệt theo vai trò Admin bằng quyền tự xác nhận của chủ lượt. Xử lý phần API của HITL-01 đến HITL-03. Dùng kho pending, Cost Guard và đường thực thi an toàn sẵn có. [Cost Guard](../src/agents/control_pipeline/nodes.py#L79) · [Pending store](../src/agents/control_pipeline/pending_store.py#L48) · [Approval API](../src/api/routes/query.py#L258) · [Response assembler](../src/utils/response_assembler.py#L184)

### 4A · Quy tắc và hợp đồng

- Dùng preview/ước tính hiện có làm căn cứ. Đặt rõ thứ tự **AST và RBAC → kiểm giới hạn tài nguyên cứng → kiểm ngưỡng cảnh báo → thực thi**. Chỉ tạo yêu cầu xác nhận khi truy vấn hợp lệ và còn trong giới hạn cho phép. Kiểm tiêu chí cảnh báo hiện tại để phù hợp với ADR, đặc biệt các nhánh có thể bật HITL chỉ dựa trên heuristic. Khi ước tính không đáng tin, dùng đường báo lỗi hoặc chặn của Cost Guard và tránh hiển thị số liệu suy đoán.
- Phản hồi đang chờ cần định danh hội thoại, lượt, task và `approval_id` cụ thể, cùng lý do, SQL xem trước, ước tính nếu có và thời điểm hết hạn do server tính. Một quyết định phải khớp với đúng yêu cầu đang chờ và người gửi đã xác thực. Client chỉ gửi quyết định và định danh, còn server dùng SQL đã được kiểm tra và lưu trong yêu cầu đó.
- Hết hạn sau **900 giây** kể từ lúc tạo cảnh báo. Kiểm hết hạn khi đọc hội thoại, nhận lượt mới hoặc claim cảnh báo trước khi chạy. Trạng thái hết hạn kết thúc lượt đang chờ để hội thoại nhận câu hỏi mới. 60 giây của lease xử lý và 30 giây timeout SQL theo cấu hình mặc định là hai cơ chế riêng. [Cấu hình timeout SQL](../src/config.py#L183) · [Cấu hình lease](../src/config.py#L228)

### 4B · Quyết định, thực thi và ghi kết quả

- Dùng quyền sở hữu, `approval_id` và chuyển trạng thái nguyên tử để tránh thực thi lặp khi người dùng bấm hai lần hoặc retry. Xử lý approve/hủy cạnh tranh theo quyết định được chấp nhận trước. Kiểm quyền và an toàn hiện hành trước khi chạy SQL đã lưu. Nếu SQL, quyền hoặc điều kiện an toàn thay đổi, yêu cầu kiểm lại trước khi thực thi.
- Lần theo cả nhánh resume checkpoint và nhánh pending record đã xác định ở Phase 0. Chọn một đường tiếp tục cho mỗi yêu cầu để tránh chạy SQL rồi để graph chạy lại. Cập nhật đúng task trong lượt. Khi có thêm truy vấn nặng, trả yêu cầu chờ mới với ID riêng. Khi hủy hoặc hết hạn, kết thúc phần chưa chạy của lượt và giữ kết quả các task đã hoàn thành.
- API phân biệt đang chờ, đang xử lý, chạy thành công, lỗi thực thi, bị hủy, hết hạn và không tìm thấy. Phản hồi theo kết quả server. Gắn trạng thái và kết quả cuối vào lịch sử của đúng lượt. Phân biệt kết quả từng phần với kết quả hoàn chỉnh và chỉ liệt kê các task đã chạy dựa trên dữ liệu thực thi.
- Pending store và database ứng dụng có thể là hai file hoặc hai hệ lưu trữ riêng. Chọn dữ liệu quyết định bền vững làm căn cứ để đọc lại và đối chiếu. Nếu ghi lịch sử thất bại sau khi đã có kết quả, lần đọc hoặc retry phục hồi trạng thái từ kết quả đã lưu thay vì thực thi lại. Kiểm trường hợp worker chết trong lúc thực thi và trạng thái kết quả chưa rõ, tránh tự nhận lại rồi chạy lặp một cách âm thầm.

**Cổng nghiệm thu.** Ca kiểm thử bắt buộc gồm truy vấn hợp lệ dưới ngưỡng, hợp lệ cần xác nhận, vượt giới hạn, SQL ghi dữ liệu và Analyst truy cập cột bị chặn. Với yêu cầu hợp lệ cần xác nhận, kiểm chủ lượt Analyst hoặc Admin đều dùng được trên phiên của mình, người khác bị chặn, ID sai không báo thành công, hết hạn 900 giây, quyết định gửi hai lần, approve/hủy cạnh tranh, lỗi thực thi và ghi lịch sử lỗi. Kiểm một lượt có hai task cần xác nhận lần lượt và một lượt có task đã chạy trước khi hủy. Dùng đồng hồ giả cho ranh giới hết hạn.

## Phase 5 · Cảnh báo tài nguyên và kết quả từng phần trên UI

**Phạm vi.** Nối hợp đồng Phase 4 vào chat. Xử lý phần UI của HITL-01 đến HITL-03 và hoàn thiện D3/D4. [Banner xác nhận hiện có](../src/frontend/components/workspace/HITLApprovalBanner.tsx) · [ConversationPanel](../src/frontend/components/workspace/ConversationPanel.tsx#L133) · [MessageItem](../src/frontend/components/workspace/MessageItem.tsx#L52)

- Dùng lại banner ngay dưới lượt chờ xác nhận. Hiện lý do, tài nguyên ước tính khi có số liệu và tùy chọn xem SQL. Gửi đúng ID khi bấm **Tiếp tục** hoặc **Hủy**. Chặn bấm lặp khi request đang xử lý và hiển thị trạng thái API trả.
- Khi tải lại hoặc mở lại hội thoại, khôi phục cảnh báo từ trạng thái server. Cảnh báo hết hạn hiện hướng dẫn gửi lại câu hỏi. Hủy để trống ô nhập, kết thúc phần chưa chạy và vẫn cho xem kết quả đã có. Truy vấn bị chặn bởi chính sách hoặc giới hạn cứng hiện lý do và hướng điều chỉnh câu hỏi.
- Hiện rõ **Kết quả có thể chưa đầy đủ** cho lượt kết thúc với dữ liệu từng phần. Liệt kê các bước đã chạy và các bước không chạy, kèm lý do như bị chặn, người dùng hủy hoặc lỗi thực thi. Bảng, biểu đồ và SQL trong phần chi tiết trỏ đúng dữ liệu hoặc SQL tương ứng của từng bước. Ưu tiên mô tả tác động tới câu trả lời, tránh dùng trạng thái `COMPLETED` cho một yêu cầu còn chờ hoặc đã lỗi.

**Cổng nghiệm thu.** Analyst đang chờ xác nhận có thể refresh rồi bấm tiếp tục đúng lượt. Sau khi duyệt/hủy, refresh hiển thị kết quả đã lưu. Kiểm cả hết hạn, hai cảnh báo nối tiếp trong một lượt, hủy khi đã có một phần kết quả và API báo lỗi lúc thực thi. Toàn bộ trạng thái và hành động trong luồng này có nhãn Việt/Anh.

## Phase 6 · Thông báo trong ứng dụng

**Phạm vi.** Thông báo cho người dùng đang mở QueryPilot. Dùng kết quả request và state theo hội thoại từ Phase 3 và Phase 5.

- Từ trạng thái server, chỉ phát toast khi hội thoại phát sinh sự kiện khác hội thoại đang xem. Bốn sự kiện gồm có kết quả, cần làm rõ, cần xác nhận tài nguyên và lỗi. Trạng thái tại chat luôn cập nhật, kể cả khi người dùng đóng toast.
- Gắn sự kiện với ID hội thoại và ID lượt. Nút **Mở hội thoại** mở đúng chat rồi đưa người dùng tới lượt liên quan. Chấm báo mới tồn tại trong phiên ứng dụng hiện tại, biến mất khi người dùng mở hội thoại. Dọn chấm và toast của hội thoại bị xóa hoặc khi đăng xuất.
- Chống thông báo lặp khi re-render, đọc lại lịch sử hoặc nhận lại cùng một trạng thái của cùng lượt. Một lượt có nhiều lần cần xác nhận vẫn có thể thông báo cho từng yêu cầu mới dựa trên ID riêng. Thông báo có nhãn rõ, hỗ trợ bàn phím và không tự chuyển màn hình.

**Cổng nghiệm thu.** Gửi ở A, chuyển sang B và nhận đúng toast. Toast tự ẩn hoặc bị đóng nhưng chấm báo vẫn còn. Bấm **Mở hội thoại** đến đúng A và đúng lượt, rồi chấm biến mất. Kiểm bốn loại sự kiện, kết quả đến khi đang xem A, nhiều request đồng thời, đăng xuất và xóa chat. Tải lại trang vẫn đọc lại đúng lịch sử và trạng thái xác nhận từ API.

## Phase 7 · Nghiệm thu bản demo dùng chung

**Phạm vi.** Kiểm hệ thống trên bản build triển khai. Sửa phần cấu hình cần để luồng chat hoạt động, gồm OPS-01 và OPS-02 nếu hiện trạng vẫn gặp. [URL API phía client](../src/frontend/lib/api-client.ts#L1) · [Docker Compose](../docker-compose.yml#L32) · [Khởi tạo và health](../src/api/main.py#L49)

- Xác nhận frontend gọi đúng API từ trình duyệt người dùng. Kiểm địa chỉ API lúc build, cấu hình môi trường backend, kết nối database và đường lưu file bền vững. Kiểm readiness có phân biệt backend lên với database chưa sẵn sàng. Dùng database ứng dụng, checkpoint và pending store riêng cho buổi nghiệm thu. Diễn tập sao lưu và phục hồi dữ liệu cần giữ nếu demo sẽ tái triển khai.
- Chạy từ trình duyệt với hai tài khoản độc lập. Đăng ký A, hỏi, đọc bảng hoặc biểu đồ, hỏi tiếp, tải lại và mở kết quả cũ. Đăng nhập B và kiểm B không truy cập được ID của A qua API. Kiểm Việt/Anh, sidebar và đăng xuất rồi đăng nhập lại.
- Chạy nhánh chi phí thấp, cần xác nhận, hủy, hết hạn, vượt giới hạn cứng và truy vấn nhiều bước chỉ có kết quả từng phần. Dùng fixture cho các ranh giới cần kiểm soát. Chạy ít nhất một lượt phân tích TPC-H thật trong môi trường demo đã cấu hình và ghi rõ những ca mô phỏng.
- Mở hai hội thoại. Cho A và B trả kết quả theo thứ tự đảo ngược, kiểm kết quả và toast ở đúng nơi. Kiểm lỗi timeout ở một lượt không hủy nhầm lượt khác tại kết nối DuckDB hoặc gây lẫn checkpoint. Nếu kho chưa hỗ trợ chạy đồng thời an toàn, cô lập hoặc tuần tự hóa phần thực thi SQL trong lớp connector và giữ khả năng điều hướng, gửi và theo dõi từng hội thoại.
- Đối chiếu [ADR-0004](decisions/0004-chat-first-self-service-mvp.md) và báo cáo kết quả từng tiêu chí. Chỉ đánh dấu sẵn sàng dùng chung khi quyền truy cập, lưu hội thoại, xác nhận tài nguyên và các ca lỗi quan trọng đều đạt.

**Cổng nghiệm thu.** Có bản build đã thử từ trình duyệt, kết quả lint/type-check và các ca kiểm thử tự động liên quan, cùng biên bản chạy hai tài khoản. Mọi lỗi còn mở có mức ảnh hưởng và quyết định rõ về phát hành.

## Kiểm tra dùng trong các phase có sửa code

Chạy pytest sau khi đã đặt môi trường test cô lập theo Phase 0. Ưu tiên nhóm test trực tiếp. Chạy bộ rộng hơn ở cổng tích hợp nếu thời gian và cấu hình cho phép.

```powershell
# Chạy từ thư mục gốc với Python môi trường dự án
ruff check .
python -m pytest tests/test_auth_and_db.py tests/test_phase2_conversations.py tests/test_api.py -q
python -m pytest tests/agents/test_pending_store_durable.py tests/agents/test_control_pipeline.py tests/test_response_assembler.py -q
npm --prefix src/frontend run type-check
npm --prefix src/frontend test
graphify update .
```

Các ca hồi quy cần giữ trong test tự động gồm danh tính giả, người khác truy cập hoặc xác nhận, mở lại phiên bị 403, phản hồi đến muộn, xác nhận lặp và hết hạn, và UI báo thành công khi backend trả lỗi. Dùng test hiện có và bổ sung ca trực tiếp còn thiếu cho phase đang làm. Lệnh `graphify update .` áp dụng khi có sửa code.

## Phân loại các phần còn lại trong báo cáo rà soát

| Phát hiện | Cách xử lý trong kế hoạch |
| --- | --- |
| AUTH-01–06, CHAT-01–05 | Sửa trong Phase 1–3. Kiểm hồi quy ở Phase 7. |
| HITL-01–03 | Đổi sang xác nhận của chủ lượt ở Phase 4–5. |
| DATA-01–03, UI-01–02 | Đưa màn hình phụ và thao tác mô phỏng ra khỏi luồng chính ở Phase 3. Sửa dữ liệu của Dashboard, lịch sử truy vấn riêng hoặc bookmark khi các tính năng đó được đưa lại vào phạm vi. |
| UI-03 | Sửa phần trình bày kết quả thường ở Phase 3 và kết quả từng phần ở Phase 5. |
| OPS-01–02 | Kiểm và sửa phần cản trở bản demo dùng chung ở Phase 7. |

Các phần được hoãn gồm xác minh email, hạn mức lượt hỏi của demo, chuyển Application DB sang PostgreSQL, Redis, thông báo ngoài ứng dụng và hoàn thiện Dashboard quản trị. Dữ liệu đã lưu của các tính năng tạm ẩn tiếp tục được giữ. Kế hoạch này không thay thế đợt đánh giá kiến trúc hoặc chất lượng sinh SQL của agent.
