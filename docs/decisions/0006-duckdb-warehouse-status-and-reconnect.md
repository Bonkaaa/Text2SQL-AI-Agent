# ADR-0006 · Trạng thái kết nối DuckDB và luồng thử kết nối lại

| Thuộc tính | Giá trị |
| --- | --- |
| Ngày ghi nhận | 2026-11-18 |
| Trạng thái | Đã chấp thuận và triển khai (Accepted, Implemented) |
| Phạm vi | Trạng thái kho dữ liệu TPC-H DuckDB và thao tác kết nối lại từ thanh điều hướng |
| Tài liệu liên quan | [DatabaseSwitcher](../../src/frontend/components/layout/DatabaseSwitcher.tsx) · [Health checks](../../src/api/main.py) · [DuckDBConnector](../../src/utils/db_connector.py) |

## Bối cảnh

DatabaseSwitcher hiện hiển thị nguồn TPC-H và chữ DuckDB, chưa kiểm tra hay biểu thị tình trạng kết nối thật. Người dùng muốn có chấm trạng thái màu xanh/đỏ; khi nguồn lỗi, bấm vào để xem cách kết nối lại.

Backend đã có /ready, nhưng endpoint này tổng hợp trạng thái của application database, warehouse, checkpointer và pending store. Trạng thái tổng hợp có thể báo chưa sẵn sàng dù DuckDB vẫn hoạt động. Kiểm tra warehouse hiện mở DuckDB, xác nhận các bảng/dữ liệu cần thiết rồi đóng kết nối; đó là phép thử readiness tại thời điểm kiểm tra, không phải trạng thái kết nối luôn tồn tại trong trình duyệt.

## Đề xuất

### D1 · Chỉ báo trạng thái của đúng nguồn dữ liệu

Thêm một phép kiểm tra warehouse riêng để UI hỏi trạng thái DuckDB hiện được cấu hình. Không dùng riêng kết quả /ready làm trạng thái DuckDB. API status trả về trạng thái và thời điểm kiểm tra gần nhất; lý do lỗi hiển thị cho người dùng cần được chuẩn hóa, không trả đường dẫn file hoặc chi tiết nội bộ.

Nhãn đề xuất:

| Trạng thái | Hiển thị |
| --- | --- |
| Đang kiểm tra | Chấm trung tính và **Đang kiểm tra…** |
| DuckDB sẵn sàng | Chấm xanh và **DuckDB · Sẵn sàng** |
| Kiểm tra xác nhận warehouse không khả dụng | Chấm đỏ và **DuckDB · Mất kết nối** |
| API không phản hồi hoặc không xác định được trạng thái | Chấm xám/vàng và **Không thể kiểm tra**; không kết luận sai rằng riêng DuckDB đã ngắt |

Chấm màu luôn đi cùng chữ trạng thái để không phụ thuộc riêng vào màu sắc. Tên nguồn DuckDB vẫn hiện rõ.

### D2 · Cho mọi người dùng thử kết nối lại an toàn

Khi người dùng bấm trạng thái lỗi, mở popover/card nhỏ có tên nguồn, trạng thái, lần kiểm tra gần nhất và thông báo dễ hiểu. Nút chính là **Kết nối lại**. Backend phải thực hiện kiểm tra hoặc quy trình khôi phục thật và chỉ trả **Sẵn sàng** sau khi xác nhận thành công; thao tác không được chỉ đổi trạng thái trên giao diện.

Người dùng xác nhận mọi tài khoản đều được phép bấm **Kết nối lại**, không giới hạn cho Admin. Vì DuckDB là file do backend quản lý và dùng chung, thao tác vẫn phải chạy ở backend; nút không mở kết nối trực tiếp từ trình duyệt. Backend cần làm thao tác idempotent, giới hạn tần suất và phối hợp các lần bấm đồng thời. Không đóng kết nối đang phục vụ truy vấn; chỉ báo **Sẵn sàng** sau khi phép kiểm tra thật thành công.

Trong lúc xử lý, nút bị khóa và có trạng thái **Đang kết nối lại…**. Sau phản hồi, card cho biết **Sẵn sàng** hoặc lỗi có thể hành động và cho phép thử lại. Cần giới hạn tần suất gọi để tránh người dùng bấm liên tục tạo nhiều lần khởi tạo đồng thời.

### D3 · Kiểm tra khi mở app, không polling liên tục

Tải trạng thái DuckDB khi ứng dụng mở. Không chạy polling định kỳ ở phiên bản đầu. Khi người dùng bấm **Kết nối lại**, backend kiểm tra lại và UI cập nhật theo kết quả mới; card có thể hiển thị thời điểm kiểm tra gần nhất để người dùng hiểu trạng thái.

### D4 · Không đánh đồng mất API với mất DuckDB

Nếu frontend không gọi được API, hiển thị **Không thể kiểm tra trạng thái** thay vì chấm đỏ kết luận DuckDB đã ngắt. Khi API còn hoạt động và phép kiểm tra warehouse thất bại, mới hiển thị trạng thái không khả dụng của DuckDB. Cách này giúp người dùng biết nên thử tải lại ứng dụng hay thử kết nối lại nguồn dữ liệu.

## Luồng sử dụng dự kiến

Khi mở ứng dụng, UI kiểm tra nguồn DuckDB. Nếu warehouse sẵn sàng, hiện chấm xanh và chữ **DuckDB · Sẵn sàng**. Nếu warehouse không khả dụng, hiện chấm đỏ; người dùng bấm vào để đọc thông báo đã làm sạch và chọn **Kết nối lại**. Mọi tài khoản đã đăng nhập đều có thể thực hiện thao tác này. UI chỉ đổi sang **Sẵn sàng** sau xác nhận của backend. Nếu API không trả lời, hiện **Không thể kiểm tra**.

## Tiêu chuẩn nghiệm thu đề xuất

- Chấm và nhãn phản ánh trạng thái warehouse được kiểm tra từ backend, không phải giá trị tĩnh trong UI.
- Tình trạng của application database hoặc checkpointer không làm nhãn DuckDB báo sai.
- Mọi tài khoản đã đăng nhập đều có thể yêu cầu kết nối lại; nút có trạng thái đang chạy và kết quả thành công/thất bại, không báo thành công giả.
- Khi API không truy cập được, UI phân biệt được trạng thái không xác định với warehouse đã xác nhận mất kết nối.
- Trạng thái được kiểm tra khi mở app và khi người dùng bấm kết nối lại; không có polling định kỳ ở phiên bản đầu.
- Thông báo không làm lộ đường dẫn database, cấu hình hoặc thông tin nhạy cảm.

## Yêu cầu đã ghi nhận

- Cho mọi tài khoản đã đăng nhập được phép kết nối lại.
- Dùng nhãn **Sẵn sàng** khi phép kiểm tra DuckDB thành công.
- Tự kiểm tra khi mở app; người dùng có thể bấm kết nối lại để kiểm tra lại thủ công.

## Trạng thái triển khai

API được xác thực cho phép mọi người dùng đã đăng nhập kiểm tra và kết nối lại warehouse. DatabaseSwitcher kiểm tra khi mở app, hiển thị trạng thái rõ bằng chữ và màu, và chỉ xác nhận sẵn sàng sau phép kiểm tra backend thành công. Không có polling định kỳ.
