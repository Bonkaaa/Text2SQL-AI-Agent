# G6-C03 / T2 — Rotation và freeze

**Đã khóa hash candidate mới.** Trạng thái `BYTES_FROZEN_REVIEW_PENDING`. Chưa chạy live hoặc kết luận PASS cho C03.

## Rotation

Toàn bộ 38 ca holdout cũ được lưu nguyên nội dung trong `evals/datasets/self_service_retired_holdout_development_v2_vi.json` với split development. File gốc và evidence C03 giữ nguyên. Bộ nghiệm thu mới là `evals/datasets/self_service_holdout_v2_vi.json` gồm 26 ca độc lập và 6 chuỗi hai lượt.

Tôi tạo câu hỏi và SQL oracle mới sau khi khóa runtime đã sửa. Tôi cũng là tác nhân đã sửa runtime. Bộ mới chưa được dùng để điều chỉnh runtime hoặc chạy model. Tính độc lập về người biên soạn và review chưa được xác nhận. Cần review độc lập trước khi dùng làm holdout cuối. Nếu dùng ca mới để sửa runtime, phải chuyển ca đó sang development và thay thế trước lượt tiếp theo.

## Xác minh

- Preflight development và holdout mới đạt, không gọi model.
- 37/37 truy vấn oracle mới qua kiểm tra kiểu, số dòng, ranking khi có, kiểm tra tỷ lệ và số kỳ. Warehouse mở chỉ đọc.
- Mẫu số mỗi vòng giữ 12 development, 38 holdout, 37 answer/partial và 6 follow-up ở holdout. Ba vòng cần 100/111 answer/partial và 18/18 follow-up, cùng hai demo đạt cả ba vòng.
- Ruff và regression evals đạt. Backend trước khi thêm dataset đạt 823/823. Runtime không đổi sau lượt đó.
- Manifest ghi hash inventory, dataset, oracle, warehouse, dependencies và cấu hình. Đây là khóa bằng hash, chưa áp dụng quyền chỉ đọc ở hệ điều hành.

## Ngân sách request

Theo giả định người dùng cung cấp, 4 tài khoản × 500 request/ngày cho tối đa 2.000 request khi quota độc lập và còn nguyên. 150 lượt tương ứng 600 / 1.200 / 2.250 model call nếu trung bình 4 / 8 / 15 call mỗi lượt. Mức tối đa trung bình trước phần dự phòng là 13,33 call/lượt. Kịch bản cao vượt 250 request.

Chưa xác minh quota còn lại, tính độc lập giữa tài khoản hoặc số call thực. Khi live cần theo dõi và dừng nếu quota hết hoặc telemetry không đủ để tiếp tục trong giới hạn. Chỉ người dùng đổi key. Không thay đổi billing.

## Giới hạn

Chưa có review độc lập cho bộ mới và chưa có kết quả live. Không cộng PASS từ candidate cũ. Các file preflight chứa dữ liệu holdout mới, chỉ dùng cho kiểm định và review.
