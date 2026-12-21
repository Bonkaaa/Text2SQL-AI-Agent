# G6-C03 — Báo cáo đợt 002

## Kết luận

**FAIL, chưa hoàn tất.** Đã dùng 500/500 HTTP request trong đợt 002. Candidate và cấu hình giữ nguyên.

## Tiến độ

- Đã xử lý 101/117 chain theo lịch, gồm cả FAIL và chain chưa đánh giá.
- Còn 16 chain chưa chạy. Chain tiếp theo là holdout-3-chain-17.
- Lượt captured hoặc lỗi kết thúc được đối soát trong summary.json. Các chain quota bị bỏ qua vẫn cần nghiệm thu.
- R3-08 bị lặp 429 theo phút ở vòng 2 và 3. Đã dừng phát lại để tránh tiêu hao request. Cần cơ chế chạy giãn cách được revalidation và freeze trước khi đánh giá lại.
- Các lỗi ngữ nghĩa, yêu cầu làm rõ ngoài mong đợi và lượt phụ thuộc được ghi trong finding-003 đến finding-014 và checkpoint.json.

## Request

[{"count": 475, "status": "200", "quota": ""}, {"count": 13, "status": "429", "quota": "minute"}, {"count": 12, "status": "503", "quota": ""}]

Không phát hiện quota ngày hoặc lỗi key trong đợt này. 503 và 429 theo phút được tính vào ngân sách.

## Tiếp tục

Giữ nguyên candidate và checkpoint. Sau khi người dùng đổi key hoặc quota ngày reset, chạy batch mới. Các chain chưa đánh giá do quota vẫn cần xử lý riêng, chưa được tính PASS. Review chất lượng tổng thể còn chờ.

```powershell
.\.venv\Scripts\python.exe -B scripts/c03_campaign.py --out docs/self-service-analytics-improvements/reports/gate-6-c03-budget-campaign/20261219T071500Z --batch batch-003 --limit 500
```
