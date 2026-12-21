# Gate 5 · Batch 5 · Luna vòng 2

**15/12/2026 · Sẵn sàng cho Astra review vòng 5. Gate 5 chờ nghiệm thu.**

## R8b và R9

- `src/agents/analytics/verification_core/pre_execution.py` giới hạn kiểm mới ở đường bind bộ lọc địa lý theo vai trò. Từ chối lấy mẫu ở bảng hoặc SELECT, OFFSET, DISTINCT và QUALIFY. HAVING phải là toàn bộ phép so sánh COUNT(*) với đúng ngưỡng và chiều đã yêu cầu. Chấp nhận chiều đảo tương đương, từ chối COUNT DISTINCT, SUM, điều kiện phụ và ngưỡng khác. COUNT(*) chỉ áp dụng cho bộ đếm dòng tương thích.
- `src/models/saved_analysis_schemas.py` chuẩn hóa thời điểm nguồn, tạo và cập nhật về UTC. SQLite trả datetime không có múi giờ được hiểu là UTC; datetime có offset được chuyển theo cùng thời điểm.
- `tests/api/test_gate5_scope_integration.py` kiểm lấy mẫu tại FROM/JOIN/SELECT, HAVING sai, OFFSET, bộ đếm sai và đối chứng hợp lệ. Kiểm hậu thực thi bảo đảm kết quả lấy mẫu 10 không nhận fact verified, đối chứng 20 có fact verified.
- `tests/api/test_saved_analyses.py` kiểm POST/GET/list/PATCH với timestamp SQLite, nguồn giữ nguyên và offset có sẵn giữ đúng thời điểm.

## Bằng chứng

| Kiểm tra | Kết quả |
| --- | --- |
| RED/GREEN | [RED](gate-5-evidence/backend-r8b-r9-red.log) 13 fail đúng nhóm R8b/R9. [Fact RED](gate-5-evidence/backend-r8b-fact-red.log) tái hiện fact 10 được verified. [GREEN](gate-5-evidence/backend-r8b-r9-green-final.log) 35 pass. |
| Backend | [API/G4/G5](gate-5-evidence/backend-r8b-r9-regression.log) 123/63/74 pass trước kiểm bổ sung star modifier. [G4/G5 cuối](gate-5-evidence/backend-r8b-final-gates.log) 63/77 pass. Wrapper giữ nguyên canary và checkout data/outputs. |
| Candidate | [Manifest cuối](gate-5-evidence/candidate-r8b-final-manifest.json) ghi image `26105bf82aaa…`, hash backend khớp, healthy, warehouse chỉ đọc, volume riêng. [Backup](gate-5-evidence/candidate-r8b-final-prebuild-backup.json) kiểm integrity trước rebuild. |
| Live và mở lại | [Live](gate-5-evidence/candidate-r8b-live.json) có 1 dispatch, 0 retry, kết quả 616225771.88, snapshot gốc nguyên. Live chạy trước bổ sung kiểm star modifier. [Recheck trên image cuối](gate-5-evidence/candidate-r8b-final-recheck.json) xác nhận SQL live được proven_match. [Mở lại](gate-5-evidence/candidate-r8b-final-open-turn.json) kiểm scope, lưu và CSV 200. |
| Chrome | [Asia/Bangkok](gate-5-evidence/candidate-r8b-browser.json) xác nhận scope, SQL, giá trị, offset UTC, giờ Saved/Source và 0 query POST khi mở. [Ảnh](gate-5-evidence/candidate-r8b-browser.png). |
| Restart | [Kết quả](gate-5-evidence/restart-r8b-final.json) giữ hash 5 snapshot sau [backup](gate-5-evidence/candidate-r8b-final-restart-backup.json). |
| Khác | [Ruff](gate-5-evidence/ruff-r8b-final.log) pass. [Graphify](gate-5-evidence/graphify-r8b-final.log) cập nhật sau sửa. Frontend không đổi. |

## Giới hạn và bàn giao

- Chỉ chứng minh HAVING đơn với COUNT(*) cho bộ đếm dòng trong đường địa lý trực tiếp. Biểu thức phức tạp bị từ chối khi chưa chứng minh được. Các đường ngoài phạm vi địa lý giữ hành vi trước.
- Live ghi finding narrative mức error đã được bộ sửa bỏ insight thiếu bằng chứng. Câu trả lời cuối chứa giá trị đã kiểm. [Chi tiết](gate-5-evidence/candidate-r8b-final-open-turn.json).
- Hai unit test từng vô tình đọc holdout G6. Ảnh hưởng đến tính độc lập G6 chưa xác minh. Lần pytest trực tiếp trước từng chạm timestamp pending/checkpoint trong checkout, thiếu backup trước sự cố. Vòng này chỉ dùng wrapper cô lập, không chạy holdout hay pytest trực tiếp.
- Đề nghị Astra kiểm độc lập toàn bộ HAVING, lấy mẫu và fact sau thực thi, cùng UTC roundtrip. Chưa cấp APPROVE hoặc DONE.
