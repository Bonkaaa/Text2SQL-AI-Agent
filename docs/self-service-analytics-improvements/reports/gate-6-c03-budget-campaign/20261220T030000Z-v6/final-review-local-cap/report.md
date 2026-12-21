# G6-C03 v6 — Báo cáo live đến giới hạn request

## Kết luận

**FAIL, chưa hoàn tất.** Đã xử lý 71/117 chain, còn 46 chain. Candidate v6 giữ nguyên. Không cộng kết quả candidate cũ. Checkpoint tiếp theo là `holdout-2-chain-19`.

Batch ghi 500 request, gồm 489 HTTP 200, 8 HTTP 503, 2 HTTP 429 theo phút và 1 request chưa nhận phản hồi khi tạm dừng. Không có 429 theo ngày trong ledger. Đã dừng ở giới hạn 500 request của batch. Có 411 request ngày UTC 20/12 và 89 ngày UTC 21/12. Cần kiểm tra cửa sổ quota trước khi chạy tiếp.

## Kết quả

Trong 92 lượt được đối soát, 65 hoàn tất, 19 yêu cầu làm rõ, 6 trả một phần, 1 lỗi worker và 1 bị bỏ qua do phụ thuộc. Oracle ghi 52 pass, 39 chưa đánh giá, 2 cần review và 1 fail. Các verdict tính theo oracle, không đồng nhất với số lượt.

12 lượt yêu cầu làm rõ có oracle kết quả. Cần phân biệt việc hỏi lại đúng với việc mất scope. Các lượt không có oracle và yêu cầu làm rõ được kiểm tra theo hợp đồng từng ca. Có 6 lượt trả một phần, trong đó thiếu chuỗi thời gian hoặc thiếu bằng chứng liên quan.

## Các phần cần xử lý

| Phần | Bằng chứng và đánh giá |
| --- | --- |
| Scope địa lý | R5-02, R5-14, R5-10 dừng vì cột địa lý dùng chung có nhiều vai trò. Có cả trường hợp chỉ rõ khách hoặc nhà cung cấp. |
| Vai trò ngày | DEV-02 có hai lần hỏi lại. R5-13 cũng yêu cầu làm rõ ngày. Cần phân biệt ngày của kỳ với ngày trong định nghĩa hoặc điều kiện so sánh. Giữ trạng thái câu hỏi làm rõ đang chờ. |
| Chuỗi thời gian | R5-08, R5-20 và R5-01 thiếu chuỗi; R5-19 có dữ liệu quý nhưng bằng chứng chuỗi không được công nhận. Oracle R5-19 fail `actual_value_invalid`. Cần kiểm tra SQL thực thi và lineage của bucket. |
| Chuỗi hội thoại | R5-C3-T2 báo vừa set vừa clear dimensions. R5-C6-T1 có grain không khớp biên kỳ, khiến T2 bị bỏ qua. DEV-10 có một lượt yêu cầu làm rõ khi xóa filter. |
| So sánh và đóng góp | DEV-01 có một lượt lỗi worker tại `CONTRIBUTION_SORT_UNPROVEN`. DEV-05 có một lượt partial dù comparison và contribution được xác nhận. Cần đối chiếu task và nguồn facts. |
| Narrative | 78 finding `NARRATIVE_NUMERIC_MISMATCH`, 7 `NARRATIVE_RANK_MISMATCH`, 1 `UNRESOLVED_NARRATIVE_MISMATCH`, 1 cảnh báo `INVALID_FACT_REF_CITATION`. Nhiều finding đã được sửa hoặc loại nội dung trước khi trả lời. Cần review nội dung cuối, không coi mọi finding là lỗi hiển thị. |
| Hạ tầng | Hai lần 429 theo phút đã được chờ; 8 lần 503 được ledger ghi nhận. Một attempt bị người dùng tạm dừng, đã giữ bằng chứng và chạy lại chain. |

Chi tiết từng lượt, oracle, findings và requirement verdict nằm trong `case-review.json`. Hash từng attempt được đối chiếu, không phát hiện sai lệch. Review ngữ nghĩa cuối cùng vẫn cần hoàn tất.

## Hướng xử lý

Xem `implementation-plan.md`. Các sửa đổi tiếp theo cần review, rotate holdout và freeze candidate mới trước acceptance. Không sửa runtime hoặc oracle trong lượt acceptance đang chạy.
