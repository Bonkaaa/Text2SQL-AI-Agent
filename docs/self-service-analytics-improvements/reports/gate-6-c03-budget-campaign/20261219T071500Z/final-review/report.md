# G6-C03 — Báo cáo tổng hợp candidate cũ

## Kết luận
FAIL. Đã đi hết 117 chain theo lịch 150 lượt. Có 130 capture, 7 worker_error, 9 lượt phụ thuộc bị bỏ qua và 3 lượt chưa đánh giá vì quota. Capture gồm cả phản hồi hỏi lại sai. Không tính capture là PASS. Các lượt bị gián đoạn được lưu riêng và loại khỏi kết quả. Số học và review nội dung còn phải đối soát theo case-review.json.

## Findings
- DEV-01 có lỗi provenance khi bảng tổng hợp theo kỳ mang task rollup. Một lượt khác xếp theo tổng doanh thu thay vì delta. Oracle ghi result_values_mismatch.
- R3-02 và R3-C1 bị từ chối lineage địa lý trước SQL dispatch. Đường nối hợp lệ bắt đầu ở orders bị so với đường cố định bắt đầu ở lineitem.
- R3-C4/C6 hỏi lại loại ngày khi câu hỏi đã có kỳ hoặc yêu cầu snapshot. Bộ kiểm tra bằng chứng ngày thiếu alias thông dụng và không diễn giải snapshot từ catalog.
- R3-26 có ERROR bị chiếu thành blocked. Chưa đủ traceback để xác định exception ban đầu.
- R3-08/R3-20 lặp 429 theo phút. Replay cả chain không có pacing hoặc giới hạn vòng lặp. Ba lượt chưa đánh giá cần xử lý trong candidate mới.
- Các lỗi kết thúc, skipped_dependency và numeric verdict chi tiết nằm trong summary.json và case-review.json. Raw capture, oracle, review và log nằm ở attempts.

## Review độc lập
Sol 6.1 xhigh từ chối nghiệm thu. Không có Critical. Có Important về geography, derived provenance, date evidence, contribution ordering, quota pacing và lỗi kỹ thuật bị che. Review tái hiện ngoại tuyến các lỗi chính. Chưa xác định được exception gốc R3-26. Review nội dung toàn bộ còn chờ.

## Ngân sách
Đợt 003 dùng 94/500 HTTP, gồm 90 HTTP 200, 2 HTTP 429 theo phút và 2 HTTP 503. Không có quota ngày. Không cộng kết quả này vào candidate sau khi sửa.
