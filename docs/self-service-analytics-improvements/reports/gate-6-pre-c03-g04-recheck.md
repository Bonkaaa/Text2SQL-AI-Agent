# Kiểm tra bổ sung trước G6-C03 / T2

**BLOCKED cho freeze.** Docker hoạt động. Chưa chạy C03, provider live hoặc holdout live. Gate 6 chưa PASS.

## Candidate

Runtime SHA-256 `cf0486af52eae9f1678f2219795a711635ca6ce62ba13c5322bea39e2fafa9e5`, 535 entries. [Inventory](gate-6-g04-codex-review-evidence/20261218-g04-review/runtime-inventory.json). Bản sao warehouse dùng trong Linux có SHA-256 `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` theo baseline. C05 giữ nguyên.

## Kết quả

- Windows wrapper: 815 lượt đạt, exit 0. Canary và storage nguyên vẹn.
- Linux Docker mạng tắt: 1.139 passed, 13 failed, 8 skipped, 1 teardown error, exit 1. 13 ID lỗi trùng baseline, 0 ID mới. Full Linux vẫn FAIL. [Đối chiếu](gate-6-pre-c03-evidence/20261218-g04-review/linux-baseline-comparison.json) · [JUnit](gate-6-pre-c03-evidence/20261218-g04-review/linux-pre-c03-results.xml).
- Frontend 47 files / 262 tests, type-check và Ruff đạt. Next production build đạt ở bản cô lập.
- Preflight development offline đạt oracle, integrity và cleanup. Quality pending_review. [Summary](gate-6-pre-c03-evidence/20261218-g04-review/preflight-development-summary.json).
- Computer Use mở được workspace cô lập. Analyst thấy lý do source_snapshot_mismatch ở lượt stale và trạng thái hết hạn ở lượt expired. Browser không cung cấp viewport override nên chưa xác nhận lại vị trí HITL ở 360×800 hoặc zoom desktop 200% trên candidate mới.

## Trước freeze

Đo lại mobile/HITL, xác minh các trạng thái browser còn lại trên candidate mới. Xác định reviewer narrative độc lập và hoàn tất manifest môi trường, source, storage, settings cùng review readiness. Giữ disposition 13 lỗi Linux và teardown theo [baseline](gate-6-pre-c03-evidence/20261217-preparation/linux-disposition.md). Chưa cấp `READY_FOR_C03`.
