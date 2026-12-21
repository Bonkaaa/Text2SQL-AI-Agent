# G6-C06 — Sửa sau lần review Astra

Astra 6.3 High đã review bản sửa trước, phát hiện ba lỗi Medium. Sau khi sửa, Astra review lại và không thấy lỗi chặn mới trong ba điểm này. Review là kiểm tra tĩnh. Tác nhân chính chạy kiểm thử.

## Kết quả

| Finding | Sửa đổi và kiểm chứng |
| --- | --- |
| Thiếu artifacts | Từ chối snapshot thiếu danh sách trước dispatch. Dùng lại các artifact đã xác thực sau khi chạy. |
| Từ chối với trace hoặc plan hỏng | _trace_approval bỏ qua dữ liệu trace và task không hợp lệ. Test xác nhận HTTP 200, trạng thái REJECTED, budget đóng và 0 dispatch. |
| Slot SQL còn chờ sau lỗi | sql_runs.py đóng mọi slot chưa dispatch khi kết thúc budget. Test xác nhận không còn slot chờ và 0 dispatch. |

Các thay đổi nằm trong resource_approval.py, sql_runs.py và test_gate6_c04.py. Tham số attempt_id của hàm đóng budget hiện chưa được sử dụng. Astra đánh giá đây là điểm dọn mã nhỏ.

## Kiểm chứng

- [Windows](gate-6-c06-evidence/20261217T030849Z-c06-post-review/windows-final.log) có 289 passed. [Probe](gate-6-c06-evidence/20261217T030849Z-c06-post-review/windows-probes/) dùng API, SQLite và DuckDB cô lập.
- [Ruff](gate-6-c06-evidence/20261217T030849Z-c06-post-review/ruff.log), [diff check](gate-6-c06-evidence/20261217T030849Z-c06-post-review/diff-check.log) và [Graphify](gate-6-c06-evidence/20261217T030849Z-c06-post-review/graphify-update.log) thành công.
- [Docker](gate-6-c06-evidence/20261217T030849Z-c06-post-review/docker-check.log) không kết nối được với daemon. Chưa chạy full Linux trên candidate này. [Kết quả Linux trước](gate-6-c06-review-fix-report.md) thuộc candidate trước.
- [Hậu kiểm](gate-6-c06-evidence/20261217T030849Z-c06-post-review/c05-postcheck.json) chưa xác minh được trạng thái container C05. API/UI không kết nối được tại thời điểm kiểm tra. Không khởi động hay thay đổi C05. Hash warehouse gốc và bản sao vẫn khớp.
- Không chạy acceptance live. Candidate chưa đủ điều kiện freeze. Gate 6 chưa PASS.

[Manifest](gate-6-c06-post-review-candidate-manifest.json) · [Index SHA-256](gate-6-c06-evidence/20261217T030849Z-c06-post-review/evidence-index.json)
