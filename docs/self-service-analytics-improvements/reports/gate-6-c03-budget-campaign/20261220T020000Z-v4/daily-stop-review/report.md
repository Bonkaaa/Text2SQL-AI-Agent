# G6-C03 v4 — Báo cáo dừng quota ngày

## Kết luận
**FAIL — chưa hoàn tất.** Candidate v4 đã được Sol 6.1 xhigh duyệt và freeze. Không cộng PASS từ v3.

## Tiến độ
Đã xử lý 45/117 chain. Còn 72 chain, 90 lượt. Checkpoint tiếp theo holdout-1-chain-25 (R4-25). Các lượt dở không được tính PASS.

Capture theo trạng thái {'captured': 59, 'worker_error': 1}. Oracle theo verdict {'pass': 43, 'not_assessed': 17, 'needs_review': 1, 'fail': 2}. Review nội dung toàn bộ còn chờ. Chi tiết từng ca và finding trong case-review.json và summary.json.

## Quota
HTTP [(376, '200', ''), (1, '429', 'day'), (1, '429', 'minute'), (16, '503', '')]. Đã dùng tổng cộng 488 request của key hiện tại theo ledger hai candidate. Gemini trả 429 theo ngày, vì vậy đã dừng. Bộ chạy giãn 14 request trong 60 giây và giới hạn replay.

## Tiếp tục
Sau khi người dùng đổi key hoặc quota ngày reset, chạy tiếp cùng freeze và checkpoint bằng batch mới. Giữ nguyên runtime, dataset và oracle trong acceptance. Rà soát đầy đủ nội dung và các finding trước khi kết luận Gate 6.
