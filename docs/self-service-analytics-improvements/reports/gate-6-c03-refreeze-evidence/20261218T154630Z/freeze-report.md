# G6-C03 / T2 — Candidate mới

Freeze 540 tệp sau sửa scope và runner. Hash manifest được ghi trong `candidate-freeze-manifest.json`. Dataset, oracle SQL và warehouse giữ nguyên. Runner và worker đổi hash theo sửa lỗi đã review.

Preflight development, holdout và Ruff đạt. Regression trên bản sao cô lập còn 16 FAIL và một lỗi teardown. Cả 17 xuất hiện trên candidate đối chứng trước đó, không có failure mới. Xem `regression-comparison.json` và hai log regression. Đây là ngoại lệ còn tồn tại, chưa phải PASS toàn dự án.

Review code trong phạm vi sửa đã được approve. Narrative cần review độc lập sau live. Candidate được khóa bằng hash, chưa đặt quyền chỉ đọc ở hệ điều hành.
