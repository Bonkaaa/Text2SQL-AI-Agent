# G6-C03 v4 — Đối soát finding

| Ca | Bằng chứng | Đánh giá |
| --- | --- | --- |
| R4-11 | SQL lọc `p_name`, oracle lọc `p_type`. Kết quả 0 so với 25 dòng. | Sai cột lọc, cần kiểm tra bước phân giải chiều dữ liệu. |
| R4-13 | SQL lọc `o_orderdate`, oracle lọc `l_shipdate`. Cả hai có 25 dòng nhưng giá trị khác nhau. | Sai phạm vi ngày so với oracle. Cần xác minh quy tắc diễn giải câu hỏi và giả định. |
| R4-02 | Phản hồi `SEMANTIC_ERROR`, hết ngân sách sửa, không dispatch SQL. | Lỗi kết thúc chuỗi. Nguyên nhân gốc cần truy vết các lần từ chối. |
| DEV-02 | SQL dùng ngày nhận hàng, nhưng bằng chứng công bố vai trò ngày rỗng. | Cần review nội dung và đường truyền giả định. |

Số liệu và SQL gốc nằm trong `attempts/` tương ứng. Review nội dung các ca còn lại chưa hoàn tất. Các verdict `not_assessed` không được tính là PASS.

## Xác minh trước khi chạy

Candidate đã được Sol 6.1 xhigh duyệt trước khi freeze. Ruff và 228 test liên quan đã qua, 13 test mục tiêu qua sau thay đổi cuối. Bộ test rộng có 738 pass và 14 fail. Chạy baseline riêng tái hiện 13 lỗi, lỗi supervisor qua khi chạy riêng trên baseline nên chưa xác định nguyên nhân lỗi đó trong bộ test rộng.
