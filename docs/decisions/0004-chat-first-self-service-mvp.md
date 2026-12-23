# ADR-0004 · QueryPilot ưu tiên chat và cho người gửi tự xác nhận truy vấn nặng

| Thuộc tính | Giá trị |
| --- | --- |
| Ngày chốt | 2026-11-10 |
| Trạng thái | Đã chốt quyết định sản phẩm. Chờ triển khai theo phase. |
| Phạm vi | Bản demo dùng chung cho một nhóm nhỏ, với đăng ký tự phục vụ |
| Tài liệu liên quan | [Kế hoạch triển khai](../chat-first/CHAT_FIRST_IMPLEMENTATION_PLAN.md) · [Rà soát chức năng](../FRONTEND_BACKEND_FUNCTIONAL_AUDIT.md) · [PRD](../PRD.md) |

## Bối cảnh

Người dùng vào QueryPilot để hỏi dữ liệu bằng ngôn ngữ tự nhiên, đọc kết quả và hỏi tiếp. Một số màn hình hiện tại lấy dữ liệu mẫu hoặc có thao tác chưa kết nối với backend. Luồng hội thoại đã có lưu trữ, nhưng việc gửi câu đầu, mở lại hội thoại và xử lý kết quả đến muộn còn lỗi. Đợt triển khai này ưu tiên hoàn chỉnh hành trình chat và giảm số màn hình người dùng phải hiểu.

## Quyết định đã chốt

### D1 · Đăng ký và quyền truy cập

- Bản demo cho đăng ký mở bằng email và mật khẩu. Tài khoản mới dùng được ngay sau khi đăng ký, mặc định có quyền **Analyst** do backend cấp. Quyền **Admin** do người vận hành cấp riêng.
- Xác minh email và hạn mức lượt hỏi theo tài khoản hoặc toàn demo được hoãn. Giới hạn tài nguyên và thời gian thực thi của từng truy vấn vẫn do backend áp dụng.
- Hội thoại, kết quả và thao tác xác nhận tài nguyên thuộc về tài khoản gửi câu hỏi. Người dùng chỉ đọc và thao tác trên hội thoại của mình. Quyền của API lấy từ danh tính do backend xác thực.

### D2 · Chat là màn hình chính

- Sau đăng nhập, người dùng mở thẳng vào Chat. Sidebar có **Cuộc trò chuyện mới**, danh sách hội thoại và nút **Thu nhỏ / Mở rộng**. Lấy câu hỏi đầu làm tiêu đề mặc định. Mỗi hội thoại có menu **Đổi tên** và **Xóa**. Xóa cần xác nhận.
- Bộ chuyển **Tiếng Việt / English** nằm trên thanh đầu trang và dùng i18n hiện có. Đổi ngôn ngữ chỉ đổi giao diện. Nội dung tin nhắn đã lưu giữ nguyên văn.
- Tạm đưa **Bookmark**, **Settings**, **Dashboard** và **Lịch sử truy vấn** riêng ra khỏi menu chính. Lịch sử hội thoại tiếp tục nằm trong sidebar. Dữ liệu và tính năng đang tạm ẩn được giữ lại để đánh giá sau.

### D3 · Kết quả gắn với từng lượt chat

- Mỗi hội thoại xử lý một lượt tại một thời điểm. Người dùng vẫn có thể chuyển sang hội thoại khác và gửi câu hỏi ở đó.
- Kết quả hiện ngay trong chat, với kết luận ngắn và bảng tóm tắt hoặc biểu đồ phù hợp. **Xem chi tiết** mở bảng đầy đủ và SQL của đúng lượt. Mở lại hội thoại hiển thị kết quả đã lưu mà không cần chạy lại truy vấn.
- Nếu lượt phân tích có nhiều bước và chỉ chạy được một phần, giữ phần kết quả đã có. Nêu rõ truy vấn hoặc bước nào đã chạy, bước nào không chạy và lý do. Kết quả kèm nhãn **Kết quả có thể chưa đầy đủ**.

### D4 · HITL là cảnh báo tài nguyên cho chính người gửi

| Trường hợp | Hành vi |
| --- | --- |
| Vi phạm AST, SELECT-only, RBAC hoặc chính sách bảo vệ dữ liệu | Backend chặn theo chính sách. |
| Truy vấn hợp lệ, ước tính dưới ngưỡng cảnh báo | Backend thực thi theo luồng thông thường. |
| Truy vấn hợp lệ, chạm ngưỡng cảnh báo và nằm trong giới hạn cho phép | Tạm dừng đúng truy vấn đó. Hiện lý do và ước tính tài nguyên nếu có. Người gửi chọn **Tiếp tục** hoặc **Hủy** trong chat, áp dụng cho cả Analyst lẫn Admin. |
| Truy vấn vượt giới hạn tài nguyên cứng | Backend dừng và gợi ý người dùng thu hẹp phạm vi câu hỏi. |

- Xác nhận gắn với đúng truy vấn đã được kiểm tra. Với một lượt gồm nhiều truy vấn, chỉ hỏi xác nhận khi từng truy vấn nặng đến lượt chạy.
- Cảnh báo có hiệu lực **15 phút (900 giây)** kể từ lúc backend tạo. Đổi hội thoại hoặc tải lại trang vẫn giữ nguyên mốc hết hạn. Mở lại hội thoại hiển thị trạng thái hiện tại dưới đúng câu hỏi.
- **Hủy** dừng phần chưa chạy của lượt đó, giữ kết quả đã có và để trống ô nhập. Cảnh báo hết hạn hiển thị **Đã hết hạn**. Nếu muốn chạy tiếp sau khi hết hạn, người dùng gửi câu hỏi mới để được ước tính lại.
- Quyết định này thay thế luồng chờ Admin duyệt tài nguyên trong bản demo. Các kiểm soát xác thực, phân quyền và truy vấn an toàn tiếp tục được thực hiện tất định ở backend.

### D5 · Thông báo gắn với hội thoại

- Khi người dùng đang xem hội thoại liên quan, trạng thái và kết quả hiện ngay cạnh câu hỏi.
- Khi người dùng đang mở QueryPilot và xem hội thoại khác, hiện toast cho bốn sự kiện: **Có kết quả**, **Cần làm rõ**, **Cần xác nhận tài nguyên**, **Có lỗi**. Nút **Mở hội thoại** dẫn về đúng hội thoại và lượt phát sinh sự kiện.
- Chấm báo mới ở sidebar giữ đến khi người dùng mở hội thoại trong lần sử dụng ứng dụng hiện tại. Đổi tên và xóa có phản hồi tại nơi thao tác.
- Phạm vi thông báo là trong ứng dụng đang mở. Lịch sử và cảnh báo tài nguyên đang chờ vẫn được khôi phục từ backend sau khi tải lại.

## Tiêu chuẩn nghiệm thu bản demo

Một Analyst có thể đăng ký, gửi câu hỏi, đọc kết quả, hỏi tiếp, tải lại trang rồi mở đúng hội thoại và tiếp tục. Tài khoản thứ hai không thể đọc, sửa, xóa hoặc xác nhận truy vấn trong hội thoại của Analyst đó. Truy vấn hợp lệ cần xác nhận có thể được tiếp tục hoặc hủy ngay trong chat. Nếu phản hồi của hội thoại A về lúc đang xem B, kết quả thuộc A và thông báo dẫn về A.

## Phạm vi triển khai

Đợt này tập trung vào xác thực, API hội thoại, ranh giới xác nhận tài nguyên và giao diện chat. Kế hoạch giữ mô hình DeepAgents và LangGraph hiện tại. Việc đổi cơ sở dữ liệu triển khai, thêm Redis, làm lại Dashboard và mở rộng hạ tầng thông báo là các quyết định riêng.
