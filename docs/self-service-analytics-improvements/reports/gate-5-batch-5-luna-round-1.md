# Gate 5 · Batch 5 · Luna vòng 1

**15/12/2026 · Sẵn sàng cho Astra review. Gate 5 chờ nghiệm thu.**

## Phạm vi

R8 từ [review vòng 3](gate-5-batch-5-code-review-round-3.md) tái hiện khi resolver trả `customer_region` và SQL lọc `r.r_name`. Theo yêu cầu tiếp tục hoàn thiện Gate 5, [§7.4](../plan/gate-5-implementation-plan.md) ghi ngoại lệ sửa verifier G4 riêng cho R8. Không đổi prompt, RBAC, AST sanitizer, cost guard hay trần retry.

- `src/agents/analytics/verification_core/sql_scope.py` liên kết các chiều địa lý theo vai trò với cột vật lý. Với các filter này, verifier yêu cầu SELECT trực tiếp, alias và khóa đúng catalog, các JOIN many-to-one và đúng đường từ lineitem đến chiều. Hai vai trò dùng chung một nation, JOIN có điều kiện phụ, khóa thiếu/sai, LEFT và alias đổi cột bị từ chối.
- `src/agents/analytics/verification_core/pre_execution.py` kiểm lineage trước nhánh trả sớm khi đổi tên cột. Các truy vấn ngoài phạm vi filter địa lý giữ hành vi trước đây.
- `tests/api/test_gate5_scope_integration.py` bỏ xfail, thêm đối chứng customer/supplier, sai vai trò/khóa/alias, thiếu/sai filter, OR, LEFT, JOIN giao nhau, điều kiện phụ và non-eq.

## Kiểm chứng

| Kiểm tra | Kết quả |
| --- | --- |
| TDD | RED có 3 lỗi MISSING_SCOPE_FILTER ở customer, supplier và neq. GREEN 14/14 sau sửa nhánh alias đổi cột. |
| Backend | [Lượt an toàn](gate-5-evidence/backend-r8-safe.log) đạt api/hitl/G1/G2/G3/G4 lần lượt 123/35/305/53/47/63 trước chỉnh cuối, G5 có 1 lỗi alias. [Chạy lại G4/G5](gate-5-evidence/backend-r8-final-gates.log) đạt 63/56 sau chỉnh. [Eval chọn theo AST](gate-5-evidence/backend-r8-safe-evals.log) đạt 94, loại hai test có tên holdout. Wrapper báo canary và checkout data/outputs không đổi. |
| Live | [HTTP](gate-5-evidence/candidate-r8-final-live.json) đổi sang năm 1996 và EUROPE, một SQL dispatch, một explain probe, 0 retry, snapshot gốc giữ nguyên. [Mở lại](gate-5-evidence/candidate-r8-final-open-turn.json) kiểm SQL, một dòng 616225771.88, lưu và xuất CSV. |
| Browser | [Chrome](gate-5-evidence/candidate-r8-browser.json) mở snapshot mới, xác nhận phạm vi, giá trị, SQL và 0 query POST. [Ảnh](gate-5-evidence/candidate-r8-browser.png). |
| Docker | [Manifest](gate-5-evidence/candidate-r8-runtime-manifest.json) ghi image backend `068efbe02475…`, hash tệp backend khớp, healthy, warehouse chỉ đọc, app volume riêng. [Backup](gate-5-evidence/candidate-r8-post-live-backup.json) kiểm integrity. [Restart](gate-5-evidence/restart-r8-final.json) giữ nguyên hash 4 snapshot. |
| Khác | [Ruff](gate-5-evidence/ruff-r8-final.log) pass. [Graphify](gate-5-evidence/graphify-r8-handoff.log) cập nhật 7095 node. Frontend không đổi, dùng lại 248/248 test và type-check/lint/build trước đó. |

## Điểm cần review

- Đường địa lý chỉ được chứng minh với SELECT trực tiếp và đường JOIN rõ ràng. CTE, subquery hoặc hai vai trò dùng chung bảng bị từ chối khi không chứng minh được. Cần xem xét giả định quan hệ FK many-to-one của TPC-H khi có nhánh JOIN bổ sung.
- Live ghi hai finding `NARRATIVE_NUMERIC_MISMATCH` mức error. Bộ sửa narrative bỏ một insight và một next check thiếu bằng chứng. Câu trả lời cuối chứa giá trị đã kiểm, SQL và CSV khớp. [Chi tiết](gate-5-evidence/candidate-r8-final-open-turn.json).
- Hai unit test từng vô tình đọc holdout G6. Lần đọc không thể đảo ngược, tác động lên tính độc lập của đánh giá G6 chưa xác minh. Một lần pytest trực tiếp trước đây chạm timestamp pending/checkpoint trong checkout, thiếu backup trước sự cố để xác nhận nội dung. Không chạy holdout hoặc pytest trực tiếp trong vòng này.
- Chưa kiểm rollback toàn bộ service HEAD. Hai tệp verifier vốn untracked trước C5, thiếu baseline byte để đối chiếu toàn tệp trước C5.

## Bàn giao

Đề nghị Astra kiểm độc lập đường bind và các trường hợp JOIN làm hẹp scope, sau đó đối chiếu evidence và các tiêu chí §9. Chưa cấp APPROVE hoặc DONE.
