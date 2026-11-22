# ADR-0007 · Tùy chọn giao diện sáng, tối và theo hệ thống

| Thuộc tính | Giá trị |
| --- | --- |
| Ngày ghi nhận | 2026-11-18 |
| Trạng thái | Đã chấp thuận và triển khai (Accepted, Implemented) |
| Phạm vi | Tùy chọn giao diện người dùng đồng bộ theo tài khoản trong Settings |
| Tài liệu liên quan | [Settings](../../src/frontend/app/%28app%29/settings/page.tsx) · [User model](../../src/database/models.py) · [Profile API](../../src/api/routes/auth.py) · [Theme tokens](../../src/frontend/app/globals.css) · [Tailwind theme mode](../../src/frontend/tailwind.config.ts) |

## Bối cảnh

Người dùng muốn chuyển giao diện sáng/tối trong Settings. Frontend hiện đã có bộ biến màu cho .dark và Tailwind dùng darkMode: class, nhưng chưa có điều khiển hoặc cơ chế lưu lựa chọn theme. Trang Settings hiện có phần hồ sơ và mật khẩu.

## Đề xuất

### D1 · Cho chọn Sáng, Tối hoặc Theo hệ thống; mặc định Sáng

Thêm mục **Giao diện** vào Settings với ba lựa chọn:

- **Theo hệ thống**: dùng thiết lập sáng/tối của thiết bị.
- **Sáng**: luôn dùng giao diện sáng.
- **Tối**: luôn dùng giao diện tối.

Tài khoản mới mặc định chọn **Sáng**. Việc chọn cập nhật giao diện ngay, không cần lưu form. Trong chế độ Theo hệ thống, thay đổi thiết lập của thiết bị được áp dụng khi ứng dụng đang mở.

### D2 · Đồng bộ lựa chọn theo tài khoản

Thêm giá trị preference (light/dark/system) vào hồ sơ tài khoản, mặc định là light cho tài khoản hiện có và tài khoản mới. Đưa giá trị này qua API đọc/cập nhật profile để cùng một tài khoản dùng chung theme trên các thiết bị và trình duyệt. Khi người dùng đổi lựa chọn, cập nhật giao diện ngay rồi lưu về backend. Có thể dùng local storage làm cache khởi tạo; khóa cache theo user_id và luôn xem backend là nguồn dữ liệu chính.

Áp dụng class .dark trên phần tử gốc theo lựa chọn, tận dụng token CSS hiện có. Nếu chưa đăng nhập hoặc chưa tải được preference, dùng mặc định sáng. Để tránh chớp sáng/tối trước khi ứng dụng khởi tạo, đọc cache của đúng user_id trước rồi đồng bộ với hồ sơ tài khoản. Đây là tùy chọn hiển thị, không ảnh hưởng dữ liệu, truy vấn SQL, quyền truy cập hoặc trạng thái kết nối.

Phần điều khiển chỉ đặt trong **Settings**. Không thêm shortcut ở menu khác trong phạm vi đề xuất này.

### D3 · Nhãn và khả năng tiếp cận

Các lựa chọn dùng chung i18n hiện có, có trạng thái được chọn bằng chữ/biểu tượng và điều khiển bàn phím. Cả hai theme cần giữ độ tương phản và trạng thái màu đủ nhận biết trên các màn hình chính, bao gồm trace, bảng dữ liệu và thông báo lỗi.

## Luồng sử dụng dự kiến

Người dùng vào Settings → **Giao diện** → chọn **Sáng**, **Tối** hoặc **Theo hệ thống**. Giao diện cập nhật tức thì, preference được lưu vào tài khoản và áp dụng khi người dùng đăng nhập trên thiết bị khác.

## Tiêu chuẩn nghiệm thu đề xuất

- Người dùng có thể đổi giao diện ngay trên Settings mà không tải lại trang.
- Tài khoản mới bắt đầu ở giao diện Sáng.
- Lựa chọn Sáng/Tối/Theo hệ thống còn hiệu lực sau khi tải lại và đồng bộ giữa các thiết bị cùng tài khoản.
- Theo hệ thống bám theo prefers-color-scheme.
- Theme được áp dụng trước khi giao diện hiển thị để tránh nháy sai màu đáng kể.
- Các nhãn có bản dịch tiếng Việt/tiếng Anh và điều khiển có thể dùng bằng bàn phím.

## Yêu cầu đã ghi nhận

- Mặc định **Sáng**.
- Đồng bộ preference theo tài khoản.
- Đặt điều khiển trong **Settings**.

## Trạng thái triển khai

Preference `light`, `dark` hoặc `system` được lưu cùng hồ sơ tài khoản qua API; giá trị mặc định là `light`. Settings cập nhật theme ngay khi chọn và đồng bộ lựa chọn theo tài khoản.
