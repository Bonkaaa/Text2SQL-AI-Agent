# Gate 5 · Batch 5 · Astra review vòng 5

**15/12/2026 · 0 Critical, 0 Important, 0 Minor còn mở trong phạm vi review.** Đã đóng R8b và R9 sau khi kiểm lại mã, kết quả thực thi trên dữ liệu tổng hợp, DTO và bằng chứng candidate.

## Candidate và phương pháp

BASE_SHA và HEAD_SHA cùng là `82573df39bda285f69027b8fe76e79da55f70290` trên `codex/chat-first-baseline`. Review theo từng phần trên working tree dirty, bao gồm tệp untracked. Đã dùng Graphify trước khi đọc source, kiểm Git và đối chiếu 16/16 SHA-256 với [manifest cuối](gate-5-evidence/candidate-r8b-final-manifest.json). Trong 15 tệp chung với [vòng 4](gate-5-evidence/candidate-r8-runtime-manifest.json), chỉ `pre_execution.py` thay đổi. Manifest mới bổ sung `saved_analysis_schemas.py`. Chín tệp backend được manifest ghi khớp image `26105bf82aaa…`. Backend healthy, readiness đạt, frontend HTTP 200, app volume riêng, warehouse read-only. Tôi không tự trích xuất image.

Đối chiếu [handoff Luna vòng 2](gate-5-batch-5-luna-round-2.md), [review vòng 4](gate-5-batch-5-code-review-round-4.md), [plan G5 §7–9](../plan/gate-5-implementation-plan.md#L135), [plan tổng](../../plans/self-service-analytics-generalization.md#L232) và [báo cáo G5](gate-5-report.md). Kế thừa các điểm kiểm không đổi ở vòng 4 về G0/G4, các handoff 1–4, review batch 4 và vòng 1–3 của C5. Tôi kiểm riêng phần thay đổi, các đường giao nhau với G4 và bằng chứng của hai persona. Không dùng khoảng commit rỗng làm phạm vi.

## Điểm đạt và đóng hồi quy

### R8b · Important đã đóng

**Vị trí** — `src/agents/analytics/verification_core/pre_execution.py:114–163,702–747`, `sql_scope.py:390–499`, `tests/api/test_gate5_scope_integration.py:129–217`.

**Cách sửa** — Sau khi liên kết vai trò địa lý với cột vật lý qua đường JOIN duy nhất trong catalog, verifier loại lấy mẫu trên bảng hoặc SELECT, OFFSET, DISTINCT và QUALIFY. HAVING phải khớp toàn bộ phép so sánh COUNT(*) theo đơn vị dòng, toán tử và ngưỡng được yêu cầu. Star có modifier và đối số bổ sung không được coi là COUNT(*) thuần. Nhánh ngoài bộ lọc địa lý vẫn giữ kiểm tra G4 cũ. Không thấy thay đổi trong bản sửa này làm giảm yêu cầu về quyền, chi phí, số lần thử hoặc kiểm tra AST.

**Tái hiện độc lập** — Dùng Python `-B` với fixture `scope_for` và `scoped_sql`, chuẩn hóa SQL bằng sanitizer, chạy SELECT tổng hợp trong DuckDB `:memory:` với các CTE tiền tố `mem_` như vòng 4. Đưa SQL catalog và rows tương ứng vào QueryArtifact rồi gọi `verify_post_execution_sync`. Kết quả như sau.

| Trigger | Kỳ vọng | Kết quả vòng 5 |
| --- | --- | --- |
| Hai nước EUROPE, mỗi nước một đơn và một dòng giá 10, chiết khấu 0 | Doanh thu 20 có bằng chứng | `proven_match`, fact 20 `verified` |
| JOIN nation với `TABLESAMPLE RESERVOIR(1 ROWS)` | Không xác nhận 10 là doanh thu toàn vùng | SQL tổng hợp cho 10. Verifier từ chối với `UNREQUESTED_SCOPE_REDUCTION`, không sinh fact |
| `HAVING r.r_name = 'ASIA'` hoặc `OFFSET 1` | Không chứng minh tập mất nhóm EUROPE | Cả hai cho tập rỗng khi thực thi riêng, bị từ chối lần lượt với `UNREQUESTED_HAVING` và `UNREQUESTED_SCOPE_REDUCTION` |
| Thêm supplier cùng khóa nation trong ON hoặc thêm ràng buộc này ở WHERE | Không xác nhận doanh thu của tập hẹp | ON bị từ chối với `UNPROVEN_GEOGRAPHY_LINEAGE`. WHERE được phép thực thi ở mức `unverifiable`, fact 10 cũng `unverifiable` |

Probe tối giản có verdict tổng `unverifiable` kể cả đối chứng 20. So sánh trên kiểm đúng cấp proof SQL và fact đã gây lỗi ở vòng 4. Không suy từ fixture đó sang verdict của cả lượt live.

- **52 phép kiểm HAVING** gồm 13 biểu thức cho mỗi cặp customer/supplier và `gte`/`gt`. Ngưỡng 2 chấp nhận đúng chiều thuận và đảo tương đương. Từ chối sai chiều, sai strictness, ngưỡng 2.9, SUM, COUNT DISTINCT, FILTER, EXCLUDE, OR, điều kiện phụ về vùng hoặc ngưỡng khác.
- **18 đối chứng âm** trên hai vai trò đều bị từ chối, gồm lấy mẫu lineitem/nation, LEFT, OR mở rộng, sai alias, mất filter, CTE, sai vai trò và đổi tên cột. Kiểm thêm USING SAMPLE, DISTINCT, QUALIFY, OFFSET và HAVING không yêu cầu. Cả hai vai trò có `eq` và `neq` đúng đều đạt `proven_match`. `gt` trên tên vùng chỉ đạt `unverifiable`.
- [RED](gate-5-evidence/backend-r8b-r9-red.log) có 13 lỗi, [RED hậu thực thi](gate-5-evidence/backend-r8b-fact-red.log) xác nhận fact lấy mẫu từng được verified. [GREEN](gate-5-evidence/backend-r8b-r9-green-final.log) đạt 35 test.

### R9 · Minor đã đóng

**Vị trí** — `src/models/saved_analysis_schemas.py:11–16,98,122–123`, `tests/api/test_saved_analyses.py:17–71`.

**Trigger, sửa và kết quả** — [Ảnh cũ](gate-5-evidence/candidate-r8-browser.png) từng ghi Saved 08:51 và Source 15:50 do timestamp SQLite không có offset. DTO nay gắn UTC với giờ thiếu múi và chuyển giờ có offset về cùng thời điểm UTC. Tôi kiểm độc lập bốn giá trị 08:51 không offset, 08:51Z, 15:51+07:00, 03:51−05:00. Cả `created_at` và `updated_at` đều serialize về 08:51Z. Test API bao phủ tạo, đọc lại, danh sách, pin và giữ nguyên giờ nguồn. [Chrome UTC+7](gate-5-evidence/candidate-r8b-browser.json) ghi Saved không trước Source, [ảnh mới](gate-5-evidence/candidate-r8b-browser.png) hiển thị cùng 16:13 ở độ chính xác phút.

## Đối chiếu DoD §9

| Điều kiện | Kết quả |
| --- | --- |
| Owner, quyền hiện tại, legacy, replay | Đạt trong phạm vi kiểm. Hash projection, provenance, routes query/conversations/analyses khớp vòng 4. R2b và R7 đã có đối chứng sai status, key và dữ liệu lồng. Không thấy hồi quy R1–R7. |
| Save, open, pin, rerun, CSV và briefing | Đạt. [Lượt mới](gate-5-evidence/candidate-r8b-live.json) hoàn thành EUROPE 1996 với 1 dispatch, 1 explain, 0 retry, giữ snapshot gốc. [Mở lại](gate-5-evidence/candidate-r8b-final-open-turn.json) ghi GET 200, save 201, CSV 200. Browser mở snapshot ghi 0 query POST. Bằng chứng không dispatch phía server dựa trên regression đã kiểm ở vòng trước. |
| Fact, precision, partial, limitations | Đạt với dữ liệu đã kiểm. SQL live, mở lại và [CSV Stakeholder trước](gate-5-evidence/stakeholder-review1.csv) cùng giá trị `616225771.88`. Một finding narrative `NARRATIVE_NUMERIC_MISMATCH` mức error có dấu vết sửa `stripped_ungrounded_insights:1`. Câu trả lời sau sửa hiện đúng số trên ảnh. |
| Analyst, Stakeholder, UI và build | Đạt theo evidence tích lũy. Analyst hoàn thành ca đổi kỳ kèm vùng. Kiểm Stakeholder, Overview, HTML, print, zoom, 360/768/1440 sáng/tối và trạng thái lỗi dựa trên các vòng trước. Image frontend không đổi. [Frontend](gate-5-evidence/frontend-verification-review1.json) đạt 248 test trong 46 suite, type-check, lint và build. |
| Migration, xóa chat nguồn, legacy, rollback | Đạt ở mức tương thích dữ liệu. [Migration](gate-5-evidence/migration-candidate-result.json) init ba lần, [rollback ORM HEAD](gate-5-evidence/rollback-head-result.json) init hai lần, giữ snapshot. Snapshot không gắn FK với chat nguồn, được kiểm bằng regression API. [Restart cuối](gate-5-evidence/restart-r8b-final.json) giữ hash năm snapshot sau [backup](gate-5-evidence/candidate-r8b-final-restart-backup.json). |
| Handoff và tích hợp thật | Đã có bốn handoff và các vòng sửa C5. Quyền, reference, chọn bằng chứng, tải CSV/HTML và presentation đã kiểm ở vòng trước. Không phát hiện callback giả thuộc phạm vi sửa. |

## Issues và khuyến nghị

Không còn Critical, Important hay Minor trong phạm vi đã kiểm. Khi chốt báo cáo nên tách các lần chạy lịch sử khỏi bằng chứng image cuối. Giữ các trường hợp lấy mẫu, HAVING đảo chiều, star modifier và UTC làm regression.

## Giới hạn kiểm chứng

- Provider live chạy trước bổ sung guard star cuối. Tôi so byte SQL live với SQL mở lại, tính SHA-256 khớp [recheck image cuối](gate-5-evidence/candidate-r8b-final-recheck.json) và chạy verifier tại checkout cho `proven_match`. Không chạy provider mới. Kiểm browser và restart thuộc candidate cuối.
- [API/G4/G5](gate-5-evidence/backend-r8b-r9-regression.log) đạt 123/63/74 trước guard cuối. [G4/G5 sau cùng](gate-5-evidence/backend-r8b-final-gates.log) đạt 63/77, canary không đổi. [Ruff](gate-5-evidence/ruff-r8b-final.log) pass, [Graphify](gate-5-evidence/graphify-r8b-final.log) 7112 node. Các nhóm khác và 94 eval chọn lọc dùng log vòng trước. Tôi không chạy lại toàn bộ suite hay trình duyệt.
- Chưa kiểm rollback toàn bộ dịch vụ HEAD. Không có baseline từng byte của hai tệp verifier G4 untracked trước C5. Manifest là tập tệp chọn lọc.
- Hai unit test từng vô tình đọc holdout G6. Chưa xác minh ảnh hưởng tới tính độc lập. Một lần pytest trực tiếp trước đây chạm timestamp pending/checkpoint trong checkout, thiếu backup trước sự cố nên không xác nhận được nội dung cũ. Các lần chạy canary sau không xóa hai giới hạn này. Vòng review này không đọc/chạy holdout, không pytest trực tiếp, không wrapper toàn bộ và không mở DB cũ.

## Declined to judge

- Hỗ trợ thêm CTE, nhiều alias địa lý hoặc HAVING phức tạp chưa chứng minh được. Ngoại lệ §7.4 giới hạn ở đường địa lý có thể xác nhận.
- Thay thuật toán kiểm HAVING ngoài bộ lọc địa lý. Nằm ngoài bản sửa R8.
- Chấm điểm và xử lý tính độc lập của holdout G6. Thuộc quy trình đánh giá tiếp theo.

## Verdict

**APPROVE · Sẵn sàng nghiệm thu Gate 5 trong phạm vi đã review.** R8b đã có đối chứng trước và sau thực thi, R9 đã có xác nhận qua API và Chrome. Không còn lỗi Critical hoặc Important chặn §9. Phê duyệt này áp dụng cho phần Gate 5 trên candidate nêu trên.
