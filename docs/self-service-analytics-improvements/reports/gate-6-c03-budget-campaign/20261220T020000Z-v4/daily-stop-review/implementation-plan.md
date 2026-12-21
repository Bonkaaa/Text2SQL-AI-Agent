# Kế hoạch xử lý sau khi dừng quota

Candidate v4 giữ nguyên để bảo toàn bằng chứng. Các bước dưới đây dành cho candidate kế tiếp sau khi kết thúc acceptance v4.

## 1. Kiểm tra và sửa phạm vi lọc

- R4-11 dùng `p.p_name = 'SMALL POLISHED COPPER'`, trả 0 dòng. Oracle lọc `p.p_type`, có 25 nước. Kiểm tra cách catalog biểu diễn tên và loại sản phẩm và cách giải quyết filter từ câu hỏi.
- Đưa bằng chứng về chiều dữ liệu vào bước phân giải và kiểm tra SQL. Khi không xác định được duy nhất, yêu cầu làm rõ. Không ánh xạ theo giá trị cụ thể.
- Thêm test với nhiều cột phân loại có giá trị trùng hoặc khác nhau, bao gồm kết quả rỗng hợp lệ.

## 2. Kiểm tra vai trò ngày

- R4-13 dùng `o_orderdate` và trả 25 dòng khác oracle dùng `l_shipdate`. Câu hỏi nói hàng xuất bằng phương thức vận chuyển. Xem lại quy tắc suy luận vai trò ngày và giả định mặc định.
- Kiểm tra ngày gắn với sự kiện được hỏi và bộ lọc liên quan. Khi câu hỏi thực sự mơ hồ, yêu cầu làm rõ hoặc công bố giả định theo hợp đồng hiện hành. Bổ sung test cho ngày đặt hàng, giao hàng và nhận hàng khác nhau.
- DEV-02 có SQL lọc ngày nhận hàng nhưng thiếu bằng chứng công bố vai trò ngày theo oracle. Kiểm tra đường truyền giả định vào câu trả lời và tiêu chí thu thập bằng chứng.

## 3. Phân tích lỗi chuỗi

- R4-02 kết thúc `SEMANTIC_ERROR`, `retry_budget_exhausted`, không dispatch SQL. Kiểm tra các trace xác minh và lý do từ chối từng lần thử trước khi sửa. Chưa đủ bằng chứng để khẳng định nguyên nhân gốc.
- Bổ sung test hồi quy tái hiện từng lý do từ chối đã xác nhận. Giữ giới hạn self-correction và kiểm soát an toàn.

## 4. Xác minh candidate mới

- Chạy Ruff và các test liên quan, đối chiếu lỗi bộ test rộng với baseline. Gọi Sol 6.1 xhigh review; xử lý các finding quan trọng trước khi freeze.
- Rotate các ca đã dùng để phát triển, kiểm tra oracle và khóa dataset, cấu hình, hash, manifest mới. Không chuyển PASS từ v4.
- Khi có quota, chạy các vòng acceptance độc lập, lưu capture đã lọc secret, verdict, checkpoint, log, metrics, review và hash. Dừng khi có 429 theo ngày hoặc cần đổi key.
