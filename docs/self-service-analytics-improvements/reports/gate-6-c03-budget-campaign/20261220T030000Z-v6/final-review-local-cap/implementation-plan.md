# Kế hoạch sửa sau v6

1. Phân giải cột địa lý dùng chung theo vai trò được nêu rõ trong câu hỏi. Khi có cả hai vai trò hoặc bằng chứng mâu thuẫn, giữ yêu cầu làm rõ. Kiểm tra RBAC và đường JOIN như hiện hành.
2. Phân biệt ngày dùng cho kỳ với phép so sánh ngày trong định nghĩa chỉ số. Giữ yêu cầu làm rõ đã tồn tại qua các lượt hội thoại.
3. Kiểm tra SQL chuỗi thời gian trước thực thi. Chứng minh bucket, vai trò ngày và toàn bộ chiều nhóm. Hướng dẫn sửa SQL theo biểu thức lịch có thể kiểm chứng. Kiểm tra lại trường hợp ngày bị nhóm chi tiết ngoài yêu cầu.
4. Điều tra xung đột set/clear trong lượt kế thừa và biên kỳ nửa năm. Giữ kiểm tra grain và hợp đồng kế thừa; bổ sung test cho trường hợp phân giải đúng.
5. Đối soát narrative cuối cùng, đặc biệt các lượt đã sửa số hoặc thứ hạng. Kiểm tra nguyên nhân `CONTRIBUTION_SORT_UNPROVEN` và các requirement thiếu. Giữ nguyên kiểm tra fail-closed.
6. Chạy test liên quan, Ruff và review Sol 6.1 xhigh. Rotate holdout đã dùng, kiểm tra oracle offline và freeze candidate mới. Chỉ chạy live khi còn ngân sách key trong cửa sổ quota. Giữ v6 và toàn bộ evidence.
