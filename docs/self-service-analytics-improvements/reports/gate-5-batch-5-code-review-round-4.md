# Gate 5 · Batch 5 · Astra review vòng 4

**15/12/2026 · 0 Critical, 1 Important, 1 Minor.** Luồng EUROPE 1996 đã chạy đúng. Trường hợp lấy mẫu một phần của bảng JOIN vẫn có thể tạo fact sai được gắn `verified`. Cần sửa trước khi nghiệm thu.

## Phạm vi và phương pháp

BASE_SHA và HEAD_SHA cùng là `82573df39bda285f69027b8fe76e79da55f70290` trên `codex/chat-first-baseline`. Tôi đọc theo từng phần trên working tree gồm tệp tracked và untracked, dùng Graphify trước khi tìm mã và đối chiếu Git diff với HEAD. Đã so SHA-256 của 15/15 tệp với [manifest](gate-5-evidence/candidate-r8-runtime-manifest.json). Chỉ `sql_scope.py` và `pre_execution.py` trong 15 tệp này khác [manifest vòng 3](gate-5-evidence/candidate-runtime-final.json). Manifest ghi 8 tệp backend khớp image `068efbe02475…`, readiness đạt, volume riêng, warehouse read-only, frontend HTTP 200. Tôi không tự trích xuất image.

Đối chiếu [plan tổng](../../plans/self-service-analytics-generalization.md#L232), [G5 §7–9](../plan/gate-5-implementation-plan.md#L84), [G0](gate-0-known-issues.md), [G4](gate-4-report.md), các bàn giao [1](gate-5-batch-1-handoff.md), [2](gate-5-batch-2-handoff.md), [3](gate-5-batch-3-handoff.md), [4](gate-5-batch-4-handoff.md), [review cuối batch 4](gate-5-batch-4-code-review-round-5.md), review C5 [1](gate-5-batch-5-code-review-round-1.md), [2](gate-5-batch-5-code-review-round-2.md), [3](gate-5-batch-5-code-review-round-3.md), [handoff Luna](gate-5-batch-5-luna-round-1.md) và [báo cáo G5](gate-5-report.md). §7.4 đã ghi ngoại lệ riêng cho liên kết địa lý. Tôi dùng Python với `-B`, hàm thuần và dữ liệu tổng hợp trong DuckDB `:memory:` để kiểm độc lập, không gọi provider hay mở DB cũ.

## Điểm đạt và hồi quy

- **R8 gốc**. `sql_scope.py:390–499` kiểm bảng duy nhất, alias, chủ sở hữu cột, tập khóa đầy đủ, cạnh many-to-one và đường có hướng theo catalog. `pre_execution.py:114–161` kiểm trước nhánh đổi tên cột. Probe customer và supplier đều cho `proven_match` với `eq` và `neq` đúng. Đổi vai trò, sai alias, LEFT hoặc bọc CTE đều bị từ chối. `gt` cho `unverifiable`. Các đối chứng thiếu/sai điều kiện, OR, đổi tên, chung nation trong ON và thêm điều kiện phụ đã nằm trong `tests/api/test_gate5_scope_integration.py`, đăng ký qua `scripts/run_chat_first_backend.py:66–68`. Chuyển điều kiện thứ hai `s.s_nationkey = n.n_nationkey` sang WHERE sau khi JOIN supplier theo lineitem cho `accepted/unverifiable`, fact cũng `unverifiable`. Nhánh này không cấp proof. Nên có regression để giữ giới hạn đó.
- **R2b/R7 vẫn đóng**. Kiểm `src/utils/verification_provenance.py:11–71`, `src/utils/response_projection.py:400–421`, `src/api/routes/analyses.py:109–194`, selector `analysis-contract.ts:215–231` và các ca tại `tests/api/test_stored_result_projection.py:267–363`. Hai payload Analyst chuẩn đều đọc được. Bốn thay đổi ở lineage gồm status null, ERROR, lý do vô hiệu hoặc key khác, cùng bốn thay đổi ở artifact lồng gồm thiếu SQL, sai task, attempt hoặc data đều bị hạn chế.
- **Quyền và snapshot**. `src/api/routes/analyses.py:390–448,462–556,609–676` dùng owner, projection, snapshot từ turn server, title nguồn bị loại và có xử lý xung đột lưu. `query.py:244–322` kiểm owner, quyền và source/version khi tham chiếu lại. Các điểm projection của replay/approve vẫn có mặt. `useWorkspace.ts:145–252,514–614` dùng thế hệ tài khoản và gửi reference cho lượt mới. Không thấy dấu hiệu tái mở R1, R3–R6 trong các điểm đã kiểm.
- **Số và xuất**. `analyses.py:292–353` bảo toàn chuỗi số âm có kiểu số, bảo vệ công thức, ghi thông tin giới hạn và escape HTML. Đọc [CSV Analyst](gate-5-evidence/analyst-review1.csv) và [CSV Stakeholder](gate-5-evidence/stakeholder-review1.csv) thấy mỗi file có năm dòng. EUROPE 1996 là `616225771.88`, khớp lượt mới. [Kiểm Chrome vòng 1](gate-5-evidence/browser-review1.json) ghi copy SQL chính xác và refresh sau bỏ ghim hoạt động.

## Critical

Không phát hiện trong phạm vi kiểm.

## Important · R8b · Verifier xác nhận doanh thu của tập bị thu hẹp

**Vị trí** — `src/agents/analytics/verification_core/sql_scope.py:403–425,447–499`, `pre_execution.py:114–161,700–743,825–886`, `tests/api/test_gate5_scope_integration.py:20–54`. Đối chiếu [§7.4](../plan/gate-5-implementation-plan.md#L146) và [§9](../plan/gate-5-implementation-plan.md#L211).

**Tái hiện** — Lấy `ctx = scope_for("customer")`, `sql = scoped_sql("customer")`. Mỗi dòng dưới đây là một thay đổi riêng. Với ba nhóm đầu, `sanitize_and_validate_sql(..., restrict_external_functions=True, reject_row_references=True)` giữ nguyên điều kiện và DuckDB phân tích được SELECT. Gọi `verify_sql_pre_execution` trên SQL đã chuẩn hóa. Nhóm cuối kiểm thẳng trên SQL fixture với `ResolvedSampleFloor(metric_or_column="lineitem", operator="gte", min_count=2)`.

| Biến thể | Thực tế | Mong đợi |
| --- | --- | --- |
| Đổi `JOIN nation n` thành `JOIN nation n TABLESAMPLE RESERVOIR(1 ROWS)` hoặc lấy mẫu tương tự trên lineitem | `True/proven_match`, không finding. Mẫu nation chỉ giữ một nước. | Từ chối JOIN lấy mẫu ngoài yêu cầu. Bảng được lấy mẫu không còn bảo toàn các dòng theo FK. |
| Nối `HAVING r.r_name = 'ASIA'` sau GROUP BY | `True/proven_match` dù loại cả nhóm EUROPE | Không cấp proof cho HAVING trái phạm vi. |
| Nối `OFFSET 1` | `True/proven_match` dù bỏ dòng EUROPE duy nhất | Không cấp proof cho tập mất nhóm. |
| Với ngưỡng 2, thêm `HAVING COUNT(*) >= 2 AND r.r_name = 'ASIA'`, `HAVING COUNT(*) >= 2 AND COUNT(*) > 30`, `HAVING 2 >= COUNT(*)` hoặc `HAVING SUM(l.l_extendedprice) >= 2` | Cả bốn đều `True/proven_match`, giống đối chứng đúng `HAVING COUNT(*) >= 2` | Chỉ chứng minh khi đúng đại lượng, chiều so sánh, ngưỡng và toàn bộ biểu thức. |

**Tác động đã đo** — Dùng hai quốc gia cùng EUROPE, mỗi nước một khách, một đơn trong tháng 5/1996, một dòng giá 10, chiết khấu 0. Tôi dùng CTE SELECT tổng hợp tiền tố `mem_` thay các tên bảng khi chạy trên DuckDB trong bộ nhớ để tránh trùng tên catalog. SQL gốc cho 20, lấy mẫu một nation cho 10, HAVING trái vùng và OFFSET đều trả rỗng. Khi ghép SQL catalog tương ứng và rows vào QueryArtifact tổng hợp rồi gọi `verify_post_execution_sync`, fact 10 nhận `verified`, không có finding. Verdict tổng trong probe tối giản là `unverifiable` ở cả đối chứng 20 và mẫu 10. Kết luận lỗi ở proof và fact, chưa chứng minh toàn lượt live sai được gắn verified.

**Nguyên nhân và hướng sửa** — Helper chỉ xét tên và khóa bảng, chưa phát hiện `exp.TableSample` trên quan hệ hoặc cả SELECT. Nhánh giới hạn xét LIMIT nhưng bỏ qua OFFSET. Kiểm ngưỡng chỉ tìm một comparator trùng loại và số, bỏ qua phần còn lại của HAVING. Giới hạn sửa trong đường bind geography theo §7.4. Từ chối lấy mẫu ngoài yêu cầu, loại proof cho OFFSET hoặc HAVING chưa chứng minh đầy đủ, giữ nguyên đối chứng ngưỡng hợp lệ. Không đổi prompt, bỏ filter hoặc hạ chuẩn kiểm toán.

**Điều kiện đóng** — Bổ sung test đỏ rồi xanh cho các biến thể trên, cả `USING SAMPLE` ở SELECT, đối chứng đúng customer/supplier, ngưỡng hợp lệ và đối chứng fact sau thực thi. Không để fact từ tập bị cắt nhận verified. Chạy lại G4/G5 cô lập, Ruff, Graphify, đối chiếu bản build và xác nhận đường EUROPE 1996 vẫn trả đúng, snapshot bất biến. Không cần lặp provider cho từng biến thể âm.

## Minor · R9 · Thời điểm lưu hiển thị sớm hơn thời điểm nguồn

[Ảnh candidate](gate-5-evidence/candidate-r8-browser.png) ghi Saved/Updated 08:51 và Source time 15:50 cùng ngày 15/12. `src/api/routes/analyses.py:435–436` trả thẳng hai mốc SQLite, trong khi `:526–528` gắn UTC cho mốc nguồn thiếu múi giờ. `src/frontend/components/analyses/analysis-contract.ts:291–299` dùng `new Date(value)`, chuỗi thiếu offset được hiểu theo giờ máy. Trên máy UTC+7, báo cáo trông như được lưu trước khi có kết quả. Nên chuẩn hóa mốc UTC thiếu timezone ở DTO và kiểm save → reload trong múi giờ khác UTC, giữ nguyên mốc đã có offset. Lỗi trình bày này không làm thay đổi con số và không tự chặn phê duyệt.

## Bằng chứng DoD và giới hạn

- [Live Analyst](gate-5-evidence/candidate-r8-final-live.json) trả COMPLETED, 1 dispatch, 1 explain, 0 retry, snapshot cũ không đổi. [Mở lại](gate-5-evidence/candidate-r8-final-open-turn.json) ghi lưu 201, CSV 200, cùng SQL và số. Hai finding `NARRATIVE_NUMERIC_MISMATCH` mức error đi kèm việc loại một insight và một next check. Ảnh hiện kết quả đúng. [Browser](gate-5-evidence/candidate-r8-browser.json) ghi 0 query POST khi mở, chỉ là bằng chứng UI. Kiểm zero dispatch phía server dựa trên regression API đã bàn giao. Workflow Stakeholder, ảnh các kích thước, in, accessibility và [zoom](gate-5-evidence/chrome-zoom.json) dựa trên các vòng trước. Tôi không chạy lại trình duyệt hoặc provider.
- [Migration](gate-5-evidence/migration-candidate-result.json) ghi 3 lần init và giữ dữ liệu legacy. [Rollback](gate-5-evidence/rollback-head-result.json) kiểm ORM HEAD, chưa kiểm toàn dịch vụ. [Restart](gate-5-evidence/restart-r8-final.json) giữ hash của 4 snapshot. Không có bản gốc từng byte hai tệp verifier untracked trước C5.
- Đọc [log các nhóm trước](gate-5-evidence/backend-r8-safe.log) đạt 123/35/305/53/47, lúc đó G5 còn lỗi alias. [G4/G5 sau sửa](gate-5-evidence/backend-r8-final-gates.log) đạt 63/56, [eval chọn lọc](gate-5-evidence/backend-r8-safe-evals.log) 94, canary không đổi. [Ruff](gate-5-evidence/ruff-r8-final.log), [Graphify](gate-5-evidence/graphify-r8-handoff.log) 7095 node và [frontend trước đó](gate-5-evidence/frontend-verification-review1.json) 248/46 cùng type-check, lint, build. Đây là log bàn giao, tôi không chạy lại suite.
- Hai unit test trước đó vô tình đọc holdout G6. Chưa xác minh ảnh hưởng đến tính độc lập. Lần pytest trực tiếp trước đó chạm timestamp pending/checkpoint cũ, thiếu backup trước sự cố để xác minh nội dung. Canary của các lần sau không thể xác nhận trạng thái trước lần chạm. Tôi không đọc/chạy holdout, không gọi pytest trực tiếp hay wrapper toàn bộ.

## Declined to judge

- Mở rộng hỗ trợ truy vấn CTE, nhiều alias địa lý hoặc các đường hợp lệ ngoài mẫu trực tiếp. §7.4 cho phép từ chối khi chưa chứng minh được lineage.
- Sửa thuật toán HAVING, sampling và phân trang cho mọi truy vấn ngoài bộ lọc địa lý. Ngoại lệ §7.4 chỉ bao gồm đường R8.
- Tính độc lập hoặc điểm số đánh giá G6. Nằm ngoài Gate 5 và có sự cố đọc dữ liệu đã nêu.

## Verdict

**CHANGES REQUESTED.** Chưa sẵn sàng nghiệm thu Gate 5. R8b vi phạm yêu cầu chứng minh phạm vi và có thể tạo fact sai được xác nhận. R9 là khuyến nghị sửa riêng.
