# G6-C03 / T2 — Nghiệm thu lại

**FAIL ở preflight. Dừng trước live.** Candidate hiện có hồi quy scope và chưa xác minh được holdout rotation. Gate 6 chưa PASS. Verdict C03 cũ được giữ nguyên.

## Kết quả

| Hạng mục | Kết quả |
| --- | --- |
| Ruff | PASS, exit 0 |
| Backend Windows cô lập | FAIL, 790 pass, 33 fail, exit 1 |
| Gate 5 scope | 50 pass, 33 fail |
| Storage | Canary và checkout không đổi theo wrapper |
| Holdout rotation | Chưa xác minh, hash development và holdout vẫn như freeze cũ |
| Ba vòng live | 0/3, 0/150 lượt thử |
| Oracle và narrative live | Chưa chạy, chưa có điểm |

Snapshot 536 tệp có digest canonical `e2f1845903eeaaf88e39fdb7edf23f3446b2f61782708020884d00abea36d39e`. Có 13 tệp thay đổi và một test mới so với inventory C03. Warehouse giữ hash `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`. Cả hai tier cấu hình `gemini-3.5-flash-lite`, Analyst, UTC, ngày 1995-07-01. Đây là snapshot bị từ chối, chưa phải candidate được freeze để chạy live.

## Finding và điều kiện mở lại

- **C03R-01** — Regression lineage vùng thất bại. Cần sửa theo gate sở hữu, kiểm tra vai trò địa lý và chạy lại toàn bộ regression liên quan.
- **C03R-02** — Các ca holdout đã được dùng để xác định lỗi. Cần ghi provenance, chuyển ca dùng phát triển sang development, bổ sung holdout độc lập và chốt oracle, mẫu số mới theo kế hoạch Gate 6.
- Sau sửa cần review và revalidate, chốt manifest và hash của candidate mới. Chỉ chạy ba vòng trên cùng candidate đã freeze, giữ mọi lỗi và không cộng PASS từ C03 cũ.

Không gọi API live, đổi key hoặc bật billing. Chưa kiểm tra tính hợp lệ của key qua provider. Không có kết quả live mới cho completeness, narrative, reload hoặc oracle.

## Evidence

[Checkpoint](gate-6-c03-revalidation-evidence/20261218T123007Z/checkpoint.json) · [Review](gate-6-c03-revalidation-evidence/20261218T123007Z/review.md) · [Snapshot](gate-6-c03-revalidation-evidence/20261218T123007Z/candidate-snapshot.json) · [Regression log](gate-6-c03-revalidation-evidence/20261218T123007Z/backend-regression.log) · [Ruff log](gate-6-c03-revalidation-evidence/20261218T123007Z/ruff.log) · [Verdict](gate-6-c03-revalidation-evidence/20261218T123007Z/offline-verdict.json) · [Hash index](gate-6-c03-revalidation-evidence/20261218T123007Z/artifact-index.json).

Đối chiếu SHA-256 của các artifact theo index C03 cũ và session index đều khớp, bao gồm báo cáo cũ. Log mới đã được chuẩn hóa và kiểm lọc giá trị secret cấu hình cùng mẫu key thông dụng.
