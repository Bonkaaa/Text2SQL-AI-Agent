# G6-C03 v7 — Báo cáo chốt nghiệm thu

## Kết luận

**FAIL.** Đã chạy đến cuối lịch ba vòng trên cùng candidate, model và cấu hình đã khóa. Cả 117 chain đều có trạng thái ghi nhận, trong đó 116 chain hoàn tất và một chain không đánh giá được do lỗi nhà cung cấp. Có 150 lượt trong lịch. Gate 6 chưa đủ điều kiện PASS từ C03.

Không sửa runtime, dataset hay oracle trong hai đợt live. Không cộng kết quả v6. Đợt nối tiếp bắt đầu tại `holdout-2-chain-27` và giữ nguyên bằng chứng đợt đầu.

## Kết quả

| Chỉ số | Kết quả |
| --- | --- |
| Lượt COMPLETED | 119 |
| Lượt yêu cầu làm rõ | 22 |
| Lượt PARTIAL | 8 |
| Lượt lỗi worker | 1 |
| Oracle pass | 73 |
| Oracle fail | 2 |
| Oracle chưa đánh giá | 75 |

Verdict oracle tính theo truy vấn chuẩn, có thể có nhiều verdict trong một lượt. Trong 75 verdict chưa đánh giá, 61 không ánh xạ được cột và 14 không có artifact kết quả. Không tính các verdict này là PASS.

## Finding quyết định

- R6-19 vòng 1 và 3 trả PARTIAL, oracle fail `actual_value_invalid`. Thiếu chuỗi thời gian, xếp hạng chưa chứng minh được. Có selector trùng và narrative chưa đối soát.
- R6-20 ở cả ba vòng, R6-08 vòng 2 và 3, R6-02 vòng 2 trả PARTIAL do thiếu chuỗi hoặc phân rã.
- R6-C3-T2 và R6-C4-T2 ở cả ba vòng hỏi lại do draft vừa set vừa clear dimensions. R6-13 hỏi vai trò ngày ở hai vòng. DEV-09 và DEV-10 cũng hỏi vai trò ngày khi kế thừa.
- DEV-06, DEV-11 và R6-26 có hợp đồng yêu cầu làm rõ. R6-25 hỏi lại ở hai vòng dù hợp đồng yêu cầu trả số đếm có thể xác minh và nêu thiếu dữ liệu chỉ tiêu.
- R6-12 vòng 2 gặp RemoteProtocolError ở preflight, không có artifact để đánh giá. Bằng chứng được giữ nguyên, không chọn lại lượt nhằm thay verdict.
- Có 143 finding narrative số liệu, 12 finding thứ hạng, 6 finding narrative chưa đối soát, 6 finding selector trùng và 7 finding ngữ nghĩa SQL chưa chứng minh được. Finding có thể xuất hiện trước bước sửa narrative, nên không đồng nhất với số câu trả lời sai.

Requirement verdict gồm 242 satisfied, 9 missing và 2 unverifiable. Chi tiết từng lượt, lý do và đường dẫn capture nằm trong `case-review.json`.

## Hạ tầng và tính toàn vẹn

Hai đợt ghi 762 request, gồm 735 HTTP 200, 3 HTTP 429 theo phút, 22 HTTP 503 và 2 lỗi transport. Đợt đầu chạm giới hạn cục bộ 500; đợt sau dùng 262. Không ghi nhận 429 theo ngày.

Đã đối chiếu candidate, stage, warehouse, hash từng attempt và 743 artifact trong chỉ mục đợt đầu. Không phát hiện sai lệch. Có 149 lượt qua kiểm tra schema response và persisted response; lượt lỗi worker không có schema để kiểm tra. Quét mẫu secret trong capture mới không phát hiện khóa.

## Hồ sơ

`summary.json` chứa số liệu tổng hợp, `checkpoint.json` lưu trạng thái cuối. Ledger và capture mới nằm ở thư mục cha. `continuation.json` liên kết hồ sơ đợt đầu. `artifact-index.json` ghi hash các artifact của hồ sơ tiếp tục.

Chốt C03 theo yêu cầu. Các finding được giữ để xử lý sau; đợt này không mở candidate mới.
