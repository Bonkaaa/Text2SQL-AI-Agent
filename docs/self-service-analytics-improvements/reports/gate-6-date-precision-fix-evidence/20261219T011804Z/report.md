**Date-role và precision đã được sửa, review và freeze để chạy C03 mới.**

Date-role có bằng chứng từ tin nhắn hiện tại và được đối chiếu với tên sự kiện trong catalog. Bằng chứng chỉ chứa kỳ thời gian, chỉ sang loại ngày khác hoặc lấy từ lượt không được chọn sẽ yêu cầu làm rõ. Trường ngày còn thiếu được giữ qua các câu trả lời làm rõ chưa giải quyết nó. Mặc định catalog và kế thừa hợp lệ vẫn được giữ.

SQL trả độ chính xác đầy đủ của phép tính. Precision hiển thị được tách riêng trong metadata và prompt. Bộ kiểm AST kiểm kiểu và scale nguồn, các hàm bọc, tỷ số, CTE và cột dẫn xuất. Rounding hoặc ép kiểu làm mất precision bị chặn trước khi dispatch. Các phép đổi kiểu chính xác cho số nguyên lịch vẫn được chấp nhận. Runtime không có nhánh theo case ID, câu hỏi cụ thể, năm dữ liệu hoặc giá trị đáp án.

Reviewer độc lập `gpt-6.1-sol / xhigh` đã approve code và holdout/oracle v3, không còn finding Critical hoặc Important trong phạm vi review. Toàn bộ 38 ca holdout v2 đã chuyển sang development, 38 ca v3 được tạo sau khi khóa runtime. Một quy tắc xếp hạng đồng hạng được làm rõ qua review, giữ nguyên kỳ và dữ liệu có đồng hạng.

Regression trên snapshot cô lập có 1.183 PASS, 16 FAIL và một lỗi teardown. Danh sách failure/error giống candidate đối chứng, không có failure mới. Các test cũ dùng kết quả làm tròn đã được cập nhật theo hợp đồng raw precision mới, giữ các tình huống delta đảo chiều, CTE, tỷ số chưa chứng minh được và dữ liệu sát zero. Không skip test để đạt gate. Ruff, hai preflight và graphify update đạt.

Manifest mới có 546 tệp và SHA-256 `baaef70fe592733026f129071ff3280f694b58d663cd24dd01dfac39177ca414`. Dataset, warehouse, dependencies và cấu hình được khóa trong [manifest](candidate-freeze-manifest.json). Đây là khóa bằng hash, chưa áp dụng quyền chỉ đọc hệ điều hành.

Candidate mới bắt đầu lại từ Development 1. PASS cũ không được cộng vào nghiệm thu. Gate 6 vẫn cần live, oracle verdict và review narrative. Full-suite baseline failures vẫn tồn tại.

[Code review](code-review.md), [dataset review](dataset-review.md), [regression đối chứng](regression-comparison.json), [rotation audit](rotation-audit.json), [inventory](runtime-inventory.json) và [delta](change.diff.txt) cung cấp bằng chứng cho lần sửa này. Evidence và verdict C03 trước được giữ nguyên.
