# G6-C03 — Freeze trước T2

**READY_FOR_C03** cho candidate `cf0486af52eae9f1678f2219795a711635ca6ce62ba13c5322bea39e2fafa9e5`.
Đây là snapshot theo hash, chưa khóa hệ thống tệp. Chưa chạy C03 hoặc acceptance live. Gate 6 chưa PASS.

- [Freeze manifest](gate-6-pre-c03-evidence/20261218-freeze/freeze-manifest.json) có SHA-256 `2d6e59d81ffa26a1af62bc6e4e5420531d2492afdab3a0be50824774b35eec42`.
- 535 runtime entries, warehouse, scorer, dataset, dependency files và mẫu số đã đối chiếu. Cấu hình provider và giới hạn khớp allowlist. Không ghi giá trị credential.
- Mỗi run development có 10 lượt answer/partial và 5 follow-up. Holdout có 37 và 6. Ba run holdout cần tối thiểu 100/111 và 18/18 tương ứng.
- Codex được giao review narrative ở lượt riêng sau capture. Gemini của ứng dụng sinh đáp án. Điểm hiện là `PENDING_REVIEW`. Review code Sol đã ghi tại G04 và C02.
- Theo quyết định người dùng, hoãn kiểm tra HITL workspace tại đúng 360×800 và zoom Chrome 200% thực. Rủi ro che nút hoặc reflow còn mở.
- Linux có 13 fail trùng baseline, 1 teardown error và 8 skip. Windows wrapper đạt. Full Linux vẫn FAIL.

Danh mục dependency trong manifest C02 có hash requirements cũ khác hash byte hiện tại. Snapshot này dùng hash byte hiện tại, khớp bản pre-C03 trước. Xem [kết quả regression](gate-6-pre-c03-g04-recheck.md) và [chỉ mục freeze](gate-6-pre-c03-evidence/20261218-freeze/evidence-index.json).

Trước mỗi lượt C03, xác minh lại hash và allowlist. Nếu code, nguồn, dữ liệu, dependency, settings hoặc chính sách storage đổi, dừng và revalidate/refreeze.
