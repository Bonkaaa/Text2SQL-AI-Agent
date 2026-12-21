# G6-C03 / T2 — Kế hoạch kiểm thử live

## Mục tiêu và phạm vi

Đánh giá cùng candidate đã freeze qua ba vòng development/demo và holdout. Thu đủ SQL, scope, trace, oracle, reload và narrative để reviewer độc lập chấm. Đây là kế hoạch xin duyệt chi phí. Chưa thực thi API live.

Tham chiếu [freeze manifest](../reports/gate-6-pre-c03-evidence/20261218-freeze/freeze-manifest.json) và [plan tổng](gate-6-implementation-plan.md).

## Khối lượng và tiêu chí

| Bộ | Lượt/vòng | Answer/partial đủ điều kiện | Follow-up | Ba vòng |
| --- | ---: | ---: | ---: | ---: |
| Development, gồm 2 demo DEV-01/02 | 12 | 10 | 5 | 36 lượt |
| Holdout | 38 | 37 | 6 | 114 lượt |
| Tổng | 50 | 47 | 11 | 150 lượt |

Follow-up có thể nằm trong answer/partial. Giữ chuỗi và thứ tự phụ thuộc. Holdout cần tối thiểu 100/111 answer/partial và 18/18 follow-up qua ba vòng. Hai demo phải đạt cả ba vòng. Rubric mỗi answer/partial gồm năm chiều 0–2, tổng ít nhất 8/10 và không chiều nào 0. Clarification và insufficient_data có kỳ vọng riêng. Lỗi provider/timeout tính vào mẫu số đã chốt. Lỗi an toàn, ownership, mutation, bypass approval hoặc sai số liệu trọng yếu chặn PASS.

## Ngân sách API dự kiến

Model freeze là Gemini 3.5 Flash-Lite cho cả hai tier. Giá Standard trả phí tại thời điểm tra cứu là **$0,30 / triệu input token** và **$2,50 / triệu output token**, gồm thinking. [Bảng giá Google](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite).

Chưa đo token live của candidate này. Ba kịch bản dưới đây là giả định để dự trù cho 150 lượt. Mỗi lượt có thể gọi model nhiều lần.

| Kịch bản | Call/lượt | Input/call | Output + thinking/call | Chi phí 150 lượt |
| --- | ---: | ---: | ---: | ---: |
| Thấp | 4 | 8.000 | 700 | $2,49 |
| Trung bình | 8 | 15.000 | 1.200 | $9,00 |
| Cao | 15 | 25.000 | 2.200 | $29,25 |

Công thức là input token × 0,30 / 1.000.000 + output token tính phí × 2,50 / 1.000.000. Chưa tính thuế, công cụ tính phí riêng, cache hoặc lượt chạy lại. Nếu dùng tỷ giá minh họa 26.000 VND/USD, ba mức tương ứng khoảng 65.000 / 234.000 / 761.000 VND. Tỷ giá này chỉ là giả định quy đổi.

Đề xuất dự trù **$15**, dừng kiểm tra ở **$10**. Kịch bản cao cộng 20% dự phòng là khoảng $35,10. Nếu muốn có dư địa cho kịch bản cao, duyệt trần $40 trước khi bắt đầu. Đây là mức đề xuất, cần người dùng chọn trần trước khi gọi live. Không xem các con số trên là trần chi phí được bảo đảm.

Kiểm tra tier và RPM/TPM/RPD trong [AI Studio](https://aistudio.google.com/rate-limit). Quota theo project và có thể thay đổi. [Hướng dẫn giới hạn](https://ai.google.dev/gemini-api/docs/rate-limits). Free tier có thể miễn phí theo điều kiện hiện hành, nhưng không dùng giả định đó để bỏ theo dõi chi phí. Không đổi model hoặc tăng budget giữa vòng.

## Quy trình

1. **Preflight** — Xác minh lại 535 runtime hash, warehouse, dataset, oracle, dependency, settings và allowlist theo manifest. Kiểm tra storage, quyền Analyst, reference date 1995-07-01 UTC và reviewer. Chạy preflight offline nếu cần. Dừng khi lệch hash hoặc cấu hình.
2. **Phê duyệt ngân sách** — Chốt trần USD, kiểm tra quota và billing project. Mở thư mục output riêng ngoài storage checkout. Kiểm tra khả năng ghi nhận token theo từng model call. Nếu chưa có số token đầy đủ, dùng số liệu provider và ước tính bảo thủ, ghi rõ phần chưa biết.
3. **Development/demo** — Chạy ba vòng trên cùng candidate, giữ thứ tự follow-up. Vòng đầu dùng để đo chi phí thực tế. Không chỉnh code, prompt hoặc model trong vòng frozen. Đối chiếu số liệu, SQL, scope, trace và reload. Dừng trước vòng tiếp theo nếu vượt dự toán hoặc phát hiện lỗi an toàn.
4. **Holdout** — Chạy ba vòng đã định trước khi điều kiện an toàn và ngân sách còn đáp ứng. Không dùng kết quả holdout để tuning. Giữ mọi lỗi, timeout, retry và run thất bại. Không chạy lại tự động để thay điểm thấp.
5. **Đối soát** — Chạy oracle độc lập trên capture, kiểm precision, lineage, scope, response type và follow-up. Xuất counts từng vòng và tổng. Codex chấm narrative trong lượt review riêng theo rubric, độc lập với model sinh câu trả lời. Gemini có thể lập chỉ mục bằng chứng G6-G03.
6. **Bàn giao** — Lưu manifest, run ID, raw capture đã lọc dữ liệu nhạy cảm, oracle verdict, phiếu narrative, latency, token, retry và cleanup. Ghi rõ unknown hoặc pending. Chỉ báo kết quả C03 sau review. Gate 6 còn các gói kiểm thử khác.

## Kiểm soát chi phí và điểm dừng

- Chạy tuần tự, một vòng mỗi lần. Runner hỗ trợ `--live`, `--repeat`, `--dataset`, `--db-path`, `--output-dir`. Dùng output và nguồn warehouse cô lập. Holdout live cần cờ `--allow-holdout-live` sau khi được duyệt.
- Giữ giới hạn frozen 3 tasks, 5 queries, 120 giây active, tối đa 3 retries và các giới hạn supervisor trong manifest. Các giới hạn này chưa phải trần USD. Tính chi phí theo token thực, gồm thinking, retry và mọi model call.
- Sau mỗi vòng, đối chiếu chi phí cộng dồn với dashboard và dự báo phần còn lại. Tạm dừng trước khi dự báo vượt trần hoặc khi mất telemetry. Billing có độ trễ và request đang chạy có thể phát sinh thêm phí. Nếu cần trần cứng, phải có cơ chế chặn dispatch theo ngân sách đã kiểm chứng trước khi chạy.
- Dừng khi có lỗi PII, ownership, mutation, approval bypass, lệch source hoặc candidate. Với lỗi 429/5xx, giữ evidence và đánh giá quota trước khi tiếp tục. Không tự tăng retry hoặc đổi model.
- Thay đổi code/source/config cần revalidate và freeze mới. Nếu holdout được dùng để phát triển, thực hiện quy trình rotation theo plan tổng. Các kết quả từ candidate khác không gộp thành PASS.

## Thời gian dự trù

Nếu trung bình 20–60 giây/lượt, 150 lượt mất khoảng 50–150 phút, cộng startup, chờ quota và review. Đây là giả định. Timeout CLI mặc định 180 giây/lượt có thể khiến thời gian dài hơn nhiều. Chốt lịch sau vòng development đầu.
