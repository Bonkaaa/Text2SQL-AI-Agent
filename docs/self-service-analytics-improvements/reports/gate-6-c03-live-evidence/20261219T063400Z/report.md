G6-C03 / T2 **FAIL**. Đã đi hết lịch ba vòng development và ba vòng holdout trên cùng candidate. Trong 150 lượt dự kiến chỉ 6 lượt có capture hoàn chỉnh, 113 lượt lỗi và 31 lượt follow-up thiếu dependency. Không có lượt holdout nào có capture hoàn chỉnh.

| Vòng | Capture | Lỗi | Follow-up bị bỏ qua |
| --- | ---: | ---: | ---: |
| Development 1 | 6 | 3 | 3 |
| Development 2 | 0 | 7 | 5 |
| Development 3 | 0 | 7 | 5 |
| Holdout 1 | 0 | 32 | 6 |
| Holdout 2 | 0 | 32 | 6 |
| Holdout 3 | 0 | 32 | 6 |

Số lỗi tập trung ở `GoogleRateLimitError` sau retry hiện có. Có thêm hai lỗi kết nối `RemoteProtocolError` và `ConnectError` ở R3-13 và R3-21. Các log ghi 336 sự kiện rate limit loại provider_error. Chưa có dữ liệu quota từ provider để kết luận giới hạn ngày hay phút. Không ghi nhận 402 hoặc yêu cầu đổi key. Không đổi key, billing, model hay runtime.

Các capture DEV-01, DEV-02, DEV-03, DEV-04, DEV-06 và DEV-11 cần chấm narrative riêng. DEV-01 bị projection ẩn kết quả, cần xem `projection_reason` trong capture trước khi đánh giá nội dung. DEV-02 cần review vì date role chưa được đối soát. DEV-03/04 có numeric pass. DEV-06/11 là clarification. Capture thành công chưa đồng nghĩa đạt rubric. Oracle ghi 3 pass, 3 needs_review và 144 not_assessed, gồm 143 không có artifact và 1 không ánh xạ được cột. Không đạt ngưỡng holdout 100/111 và follow-up 18/18.

Điều phối chạy từng chuỗi độc lập một lần để lỗi chất lượng không chặn toàn bộ lịch. Follow-up không có ngữ cảnh hợp lệ được ghi `skipped_dependency`. Runner vẫn giữ guard an toàn, toàn vẹn và credential. 117 chuỗi được lên lịch, 4 exit thành công và 113 exit lỗi. Số exit không phải điểm chất lượng. Không chạy lại ca lỗi để thay điểm. Kết quả cũ không được cộng vào candidate này.

Freeze v2 khóa 548 tệp, warehouse và cấu hình. Đã xác minh hash nguồn và warehouse cuối lượt. Freeze v1 được lưu vì điều chỉnh bootstrap trước khi gọi live. Candidate và evidence cũ giữ nguyên. Stage tạm được giữ để đối chiếu. Chưa có review narrative độc lập cho sáu capture nên chưa thể chứng nhận PASS, kể cả khi bỏ qua lỗi provider.

[Freeze v2](freeze-v2.json), [ledger](execution-ledger.json), [kết quả từng lượt](case-results.json), [đối soát](assessment.json), [log provider](provider-events.jsonl), [index SHA-256](artifact-index.json). Các run chứa capture, oracle, checkpoint và log nằm trong `runs/`.
