# G6-C03 v7 — Báo cáo chốt đợt live

## Kết luận

**FAIL / INCOMPLETE.** Candidate v7 giữ nguyên trong toàn bộ đợt chạy. Đã hoàn tất 79/117 chain theo lịch, còn 38 chain. Checkpoint kế tiếp là `holdout-2-chain-27`. Kết quả v6 không được cộng vào v7.

Đợt dừng ở giới hạn cục bộ 500 request. Ledger ghi 487 HTTP 200, 1 HTTP 429 theo phút, 10 HTTP 503 và 2 lỗi transport. Không ghi nhận 429 theo ngày. Ngân sách 500 của đợt đã dùng hết, chưa có bằng chứng nhà cung cấp xác nhận hết quota ngày.

## Kết quả đã đối soát

Trong 99 lượt thuộc các chain hoàn tất, 79 lượt trả COMPLETED, 15 yêu cầu làm rõ và 5 trả PARTIAL. Verdict oracle gồm 58 pass, 1 fail và 41 chưa đánh giá. Một lượt có thể có nhiều oracle. Các attempt bị ngắt được giữ trong thư mục attempts và không tính vào kết quả hoàn tất.

| Vấn đề | Bằng chứng |
| --- | --- |
| Chuỗi thời gian và xếp hạng | R6-19 vòng 1 có oracle fail `actual_value_invalid`, thiếu bằng chứng các kỳ và chưa xác minh được xếp hạng. Có cảnh báo trùng selector và narrative chưa đối soát. |
| Thiếu phân rã | R6-20 vòng 1 và 2, R6-08 vòng 2 thiếu chuỗi thời gian. R6-02 vòng 2 thiếu chuỗi và phân rã. Các lượt trả PARTIAL. |
| Hội thoại | R6-C3-T2 và R6-C4-T2 yêu cầu làm rõ do draft vừa set vừa clear dimensions. DEV-09 và DEV-10 hỏi vai trò ngày trong lượt kế thừa. |
| Scope và làm rõ | R6-13 hỏi vai trò ngày. DEV-06, DEV-11 và R6-26 có yêu cầu làm rõ theo hợp đồng. R6-25 yêu cầu làm rõ dù hợp đồng đòi trả phần số liệu có thể xác minh. |
| Narrative | 95 finding số liệu, 8 finding thứ hạng và 3 finding chưa đối soát được narrative. Finding có thể xuất hiện trước khi nội dung được sửa; số finding không bằng số câu trả lời sai. |
| Bằng chứng | 4 finding SQL chưa chứng minh được ngữ nghĩa, 3 finding selector trùng. Requirement có 160 satisfied, 6 missing, 1 unverifiable. |

Chi tiết từng lượt và lý do oracle nằm trong `case-review.json`. 41 verdict chưa đánh giá gồm 34 trường hợp không ánh xạ được cột và 7 trường hợp không có artifact kết quả. Các verdict này không được tính là pass. Chưa có kết luận ngữ nghĩa đầy đủ cho các lượt chưa đánh giá.

## Tính toàn vẹn

Đã kiểm tra hash inventory, candidate, warehouse, preflight và hash từng attempt. Không phát hiện sai lệch hash. Quét mẫu khóa và giá trị khóa hiện tại trong capture dạng văn bản không phát hiện kết quả. Kết quả quét không bảo đảm phát hiện mọi dạng secret.

Manifest, checkpoint, ledger, raw capture đã lọc và log nằm trong thư mục v7. `artifact-index.json` ghi SHA-256 từng artifact. Báo cáo này chốt trạng thái hiện tại theo yêu cầu, không sửa runtime, dataset hoặc oracle và không chạy thêm candidate.
