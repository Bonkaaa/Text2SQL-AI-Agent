# G6-C03 — Báo cáo đợt 001

## Kết luận

**FAIL**. Chiến dịch chưa hoàn tất. Giữ nguyên candidate đã freeze và checkpoint để tiếp tục.

## Kết quả

- Kế hoạch 150 lượt, 117 chain độc lập.
- Đã ghi nhận 55 lượt trong 40 chain, gồm 54 lượt captured và 1 lỗi kết thúc R3-02.
- Development hoàn tất 36 lượt. Holdout đã ghi nhận 19 lượt.
- Oracle số học có 37 pass, 1 fail, 1 cần review và 19 chưa đánh giá. Các verdict này tính theo oracle, chưa có review tổng thể.
- DEV-01 vòng 3 có `segment_contribution` sai thứ tự. SQL xếp theo tổng doanh thu thay vì mức thay đổi. Giá trị từng phân khúc khớp khi đối chiếu theo tên.
- DEV-02 vòng 1 cần review do vai trò ngày chưa rõ.
- R3-02 vòng 1 kết thúc SEMANTIC_ERROR sau 3 lần tự sửa, chưa gửi SQL. Ghi nhận FAIL, tiếp tục chain độc lập.

## Ngân sách

Đã gửi 489 HTTP request trong đợt, gồm 379 HTTP 200, 14 HTTP 429 theo phút và 96 HTTP 503. Cộng 10 request của candidate trước và 1 probe, tổng 500. Không phát hiện 429 theo ngày. Lượt phát lại và retry đều tính vào ngân sách.

## Tiếp tục

Chain kế tiếp là holdout-1-chain-20 (R3-20). Các lượt dở được phát lại toàn chain. Còn 77 chain. Người dùng đổi key hoặc chờ quota ngày reset rồi mới chạy tiếp với batch mới.

Giữ nguyên freeze.json, inventory.json và checkpoint.json. Lệnh tiếp tục từ thư mục repository

```powershell
.\.venv\Scripts\python.exe -B scripts/c03_campaign.py --out docs/self-service-analytics-improvements/reports/gate-6-c03-budget-campaign/20261219T071500Z --batch batch-002 --limit 500
```

Các lượt bị gián đoạn do 503 hoặc 429 được giữ làm evidence và không cộng vào kết quả acceptance. Review chất lượng còn chờ đối soát cuối chiến dịch. Không thay đổi runtime, dataset hoặc oracle trong acceptance.
