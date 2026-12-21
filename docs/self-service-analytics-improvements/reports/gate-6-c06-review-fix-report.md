# G6-C06 / T5 — Rà soát Astra và sửa lỗi

Candidate $run có runtime SHA-256 38492507b2707d9d15960b831ccfdaca40952ef92c7cb9f75efdbe966ae9ec4e. **Chưa đủ điều kiện freeze.** Gate 6 chưa PASS.

[Astra 6.3 High](gate-6-c06-evidence/20261216T164544Z-c06-review/review-summary.md) rà soát tĩnh code và bằng chứng. Các sửa đổi được kiểm thử lại bằng API, SQLite và DuckDB cô lập. [Manifest mới](gate-6-c06-review-fix-candidate-manifest.json) và [index bằng chứng](gate-6-c06-evidence/20261216T164544Z-c06-review/evidence-index.json) giữ riêng với bàn giao C06 trước.

## Finding và kết quả

| Finding | Sửa đổi | Kiểm chứng |
| --- | --- | --- |
| High — SQL hết hạn trong lúc xác minh | sql_runs.py kiểm TTL ngay khi claim, từ chối TTL null, dùng cập nhật có điều kiện cho expiry và recovery. | Probe null và hết hạn trong validation có 0 dispatch. |
| High — attempt không có ràng buộc độc lập | query_budget.py và analysis.py lưu reserved_attempt_id khi pause, kiểm đúng một slot chờ và đối chiếu trước dispatch. | Probe đổi ID và nhân đôi slot có 0 dispatch. |
| Chat snapshot hỏng hoặc trùng task | resource_approval.py kiểm schema, task, hash phạm vi và nguồn. query.py đóng budget và ghi trace khi preflight thất bại. | Probe artifact, trace, task và context hỏng có 0 dispatch. |
| Chat phê duyệt nối tiếp | Gắn lại approval ID và hash vào slot chưa dispatch, giữ context hash. | Hai lần xác nhận qua API có tổng 1 dispatch. Kiểm thêm nhánh nguồn thay đổi. |
| KPI và nhãn kỳ | analysis-contract.ts yêu cầu baseline, focal, lineage và provenance khớp. Nhãn tổng nhiều kỳ dùng khoảng ngày thực. | Test frontend cho hash/task/lineage thiếu hoặc sai và group delta. Test Python cho tháng, quý và khoảng nhiều kỳ. |
| HTML tiếng Việt | analyses.py bản địa hóa nhãn phạm vi. | Test phạm vi vi/en. |
| DuckDB trong Linux | Test dataset dùng cấu hình kết nối warehouse chung. Giữ nguyên SQL và oracle. | Dataset qua trong full regression, gồm truy vấn ground truth. |

[Diff 17 đường dẫn runtime](gate-6-c06-evidence/20261216T164544Z-c06-review/runtime-diff-c06.json) · [Inventory](gate-6-c06-evidence/20261216T164544Z-c06-review/runtime-inventory.json) · [Review và giới hạn](gate-6-c06-evidence/20261216T164544Z-c06-review/review-summary.md)

## Kiểm thử

- [Windows](gate-6-c06-evidence/20261216T164544Z-c06-review/windows-final.log) 283 passed. [Chat boundaries](gate-6-c06-evidence/20261216T164544Z-c06-review/context-boundaries.log) 10 passed. [Chained approval](gate-6-c06-evidence/20261216T164544Z-c06-review/chained-final.log) 1 passed. [Nhãn kỳ và locale](gate-6-c06-evidence/20261216T164544Z-c06-review/labels-final.log) 2 passed.
- [Linux full](gate-6-c06-evidence/20261216T164544Z-c06-review/linux-candidate.log) 1.128 passed, 13 failed, 8 skipped và 1 error teardown, exit 1. [Đối chiếu](gate-6-c06-evidence/20261216T164544Z-c06-review/linux-baseline-comparison.json) cho thấy 13 test ID lỗi trùng C05; error thuộc cùng test lifecycle. Chưa có full regression PASS.
- Frontend [256 passed](gate-6-c06-evidence/20261216T164544Z-c06-review/frontend-test.log), [type-check](gate-6-c06-evidence/20261216T164544Z-c06-review/frontend-type-check.log) và [build](gate-6-c06-evidence/20261216T164544Z-c06-review/frontend-build.log) thành công. Không chạy lại browser cho thay đổi logic KPI.
- [Ruff](gate-6-c06-evidence/20261216T164544Z-c06-review/ruff-final-rerun.log), [diff check](gate-6-c06-evidence/20261216T164544Z-c06-review/git-diff-check.log) và [graphify](gate-6-c06-evidence/20261216T164544Z-c06-review/graphify-update-last.log) thành công. Log các lần thất bại và chạy lại được giữ trong index.

## Môi trường và giới hạn

- [C05 hậu kiểm](gate-6-c06-evidence/20261216T164544Z-c06-review/c05-postcheck.json) ghi hai container đang chạy, restart 0, API/UI trả 200. Warehouse gốc và bản sao có SHA-256 c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3. C05 không được restart hay rebuild.
- [Linux](gate-6-c06-evidence/20261216T164544Z-c06-review/linux-candidate-command.json) dùng image ghim, mạng tắt, RAM tối đa 6 GiB, tmpfs 3 GiB, warehouse riêng chỉ đọc. [Cleanup](gate-6-c06-evidence/20261216T164544Z-c06-review/linux-candidate-cleanup.json) xóa đúng container kiểm thử. Storage và image giữ để tái lập.
- [Dependency Windows](gate-6-c06-evidence/20261216T164544Z-c06-review/windows-dependencies.json) và Linux ghi phiên bản import và metadata. [Schema cô lập](gate-6-c06-evidence/20261216T164544Z-c06-review/isolated-schemas.json) gồm checkpoint và pending. Schema SQLAlchemy app chưa được chụp lại trong lượt này.
- Không gọi provider hoặc chạy acceptance live. Các ca UI chưa tái hiện và handoff G05 giữ trạng thái theo [báo cáo C06 trước](gate-6-c06-report.md). Các lỗi Linux nền và đánh giá độc lập scorer/narrative còn mở. Chưa thực hiện các package tiếp theo.
