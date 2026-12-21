# Điều tra G6-C03 / T2 — kế thừa kỳ sau lỗi provider

## Kết luận

DEV-10 sai do kế thừa ngữ cảnh cũ sau khi DEV-09 lỗi. Đã tái hiện offline với cùng bản nháp ý định xóa bộ lọc, thay ngữ cảnh đầu vào theo hai capture. Lỗi chọn ngữ cảnh có thể tái hiện tất định, dù việc provider thành công hay thất bại có thể thay đổi giữa các lượt.

## Đối chiếu

Nguồn là [lượt live đã dừng](../../gate-6-c03-live-evidence/20261218T141834Z/stop-report.md), cùng `observations.json`, `oracle-results.json` và `runner.log` trong hai thư mục run.

- Development 1 (`20261218T141916Z-23aae6ec`) có DEV-09 thành công với tháng 3. DEV-10 tham chiếu DEV-09, xóa bộ lọc và giữ tháng 3.
- Development 2 (`20261218T142928Z-9dd7b597`) có DEV-09 trả ERROR sau lỗi GoogleAPIError. DEV-10 tham chiếu DEV-08, xóa bộ lọc và giữ tháng 2. Kết quả 1.762 đơn, trong khi oracle tháng 3 là 1.923.
- Worker tiếp tục sau lỗi. Việc chọn ngữ cảnh bỏ qua trạng thái ERROR và chọn lượt hợp lệ gần nhất. `resolve_analysis_intent` với hành động inherit và xóa `customer_segment` cho tháng 3 khi nhận ngữ cảnh DEV-09 và tháng 2 khi nhận ngữ cảnh DEV-08.

## Giới hạn request

Preflight ghi retry sau 5 và 10 giây rồi lỗi GoogleAPIError. Log hiện có không ghi đủ từng HTTP request và mã trạng thái để xác nhận 429, 402 hoặc tổng request/phút. Lượt probe trước trả 200 chỉ xác nhận key hoạt động tại thời điểm probe. Không thể kết luận đã chạm 15 request/phút từ log này.

Preflight có tối đa ba lần thử, SDK và supervisor cũng có cơ chế retry. Chưa thấy bộ giới hạn RPM dùng chung ở đường gọi đã kiểm tra. Vì vậy chỉ giãn thời gian giữa câu hỏi chưa bảo đảm giới hạn 15 request/phút.

## Hướng xử lý trước lượt mới

- Khi lượt tiền nhiệm lỗi, chặn follow-up phụ thuộc hoặc yêu cầu thử lại lượt đó. Worker cần đánh dấu các ca phụ thuộc chưa chạy.
- Đếm và giới hạn request HTTP thực tế, gồm retry, trên cửa sổ 60 giây dùng chung cho các tiến trình sử dụng cùng quota. Ghi thời gian, mã trạng thái và Retry-After khi có, lọc secret.
- Nếu sửa runtime hoặc runner, dừng acceptance hiện tại, chạy regression và Ruff, revalidate và freeze candidate mới trước khi chạy lại theo Gate 6.

Lần điều tra này không gọi API, không đổi key, billing, runtime, dataset hoặc oracle. Evidence và verdict cũ được giữ nguyên.
