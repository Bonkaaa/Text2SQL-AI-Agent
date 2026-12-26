# Bàn giao Phase D đã đẩy lên remote

Commit `d1dac45` trên nhánh `codex/benchmark-implementation-plan` hoàn tất thay đổi Phase D. Đã đẩy tới `origin` theo yêu cầu người dùng ngày 25/12/2026. Hai thay đổi cá nhân có sẵn ở `.gitignore` và `note.txt` được giữ ngoài commit.

Phần sửa gồm phân biệt metric và cấp tổng hợp, kiểm tra JOIN/mẫu số/ngày, phân rã so sánh hai kỳ, kiểm chứng nhận định chuỗi thời gian, liên kết artifact với lượt thực thi và phản hồi thiếu nguồn. Có thêm wrapper test D, công cụ báo cáo và hai suite fixture/answer correctness. Không thay dataset, oracle hoặc quy tắc chấm benchmark trong D.

## Kiểm chứng trước khi đẩy

| Kiểm tra | Kết quả |
|---|---|
| `python -m evals.benchmark_test_phase_d` | 953 passed |
| `python -m evals.benchmark_test_phase_c` | 381 passed |
| `python -m evals.benchmark_test_offline` | 117 passed |
| `ruff check .` | Pass |
| `git diff --check` và kiểm tra staged | Pass |
| `graphify update .` | Exit 0, topology không đổi |

Ba bộ test có ca trùng nhau. Các lệnh dùng Python/Ruff trong `.venv`. Môi trường test cô lập và chặn mạng, chưa có điểm benchmark live mới.

## Review độc lập

Reviewer `gpt-6.1-sol`, reasoning `xhigh`, `fork_turns none` đã trả **APPROVE** cho snapshot code được commit thành `d1dac45`. Review chỉ đọc toàn bộ diff D, module và test mới, prompt triển khai, ranh giới D/E và bằng chứng cục bộ. Reviewer chạy độc lập 68 test D mới, xác minh 22 hash code, 7 hash đầu vào và 86 bằng chứng khớp manifest. Một hash `REVIEW.md` trong manifest cục bộ không khớp do nội dung review đã thay đổi, không dùng mục đó làm bằng chứng toàn vẹn của review mới.

Approval áp dụng cho thay đổi D ngoại tuyến. Những giới hạn được nêu rõ gồm rule từ khóa có phạm vi hẹp, oracle ngày q24/q50 chưa chốt và chưa có bằng chứng khả năng tổng quát của model thật.

Review còn tái hiện một điểm yếu AOV đã có trước D. CTE đổi tên `l_suppkey` thành `l_orderkey` có thể vượt chứng minh grain theo tên và bị chấp nhận nhầm là AOV theo đơn. Hai đơn thuần 100 và 300 cùng supplier có thể cho 400 thay vì 200. Reviewer xác minh logic này có từ `32930b7` và đặt ngoài lỗi chặn mới của D. [Kế hoạch E](BENCHMARK_PHASE_E_IMPLEMENTATION_PLAN.md) ghi ca tái hiện và yêu cầu xử lý lineage trước bản đo chính thức. Không coi approval này là bằng chứng lỗi đó đã được sửa.

## Hồ sơ và bước tiếp theo

Hồ sơ chi tiết D ở `docs/evaluations/benchmark-phase-d/20261225T190500Z-offline/` đang bị Git bỏ qua. Không đưa raw trace hoặc dữ liệu nhạy cảm lên remote. Máy mới có thể chạy lại ba wrapper trên để kiểm chứng logic hiện tại, nhưng cần hồ sơ gốc để tái lập replay lịch sử.

Phase E mới được lập kế hoạch. Chưa gọi provider ứng dụng, chưa mở holdout/C03 và chưa triển khai production trong phiên bàn giao này.
