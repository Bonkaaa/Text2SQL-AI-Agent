# Gate 5, batch 5 — Review độc lập vòng 3

**15/12/2026 · 0 Critical, 1 Important, 0 Minor.** R2b và R7 đã đóng với các tình huống của vòng 2. R8 còn chặn nghiệm thu vì Analyst không lấy được kết quả cho yêu cầu đổi kỳ kết hợp lọc khu vực.

## Candidate và phương pháp

Nhánh `codex/chat-first-baseline`, HEAD `82573df39bda285f69027b8fe76e79da55f70290`. Đối tượng review là working tree có cả tệp tracked và untracked của nhiều đợt. Tôi kiểm tra bằng Graphify, Git status/diff, đọc trực tiếp các tệp liên quan và đối chiếu SHA-256 của **15/15** tệp với [manifest cuối](gate-5-evidence/candidate-runtime-final.json). Manifest ghi nhận tám tệp backend khớp image. Tôi không tự trích tệp từ image. Git diff riêng từ HEAD không bao gồm thư mục `verification_core`, route analyses và hai helper projection/provenance chưa được track.

Đối chiếu [plan tổng](../../plans/self-service-analytics-generalization.md#L232), [kế hoạch G5 §7–9](../plan/gate-5-implementation-plan.md#L84), [lỗi G0](gate-0-known-issues.md), [phạm vi G4](gate-4-report.md), handoff [1](gate-5-batch-1-handoff.md), [2](gate-5-batch-2-handoff.md), [3](gate-5-batch-3-handoff.md), [4](gate-5-batch-4-handoff.md), [review cuối batch 4](gate-5-batch-4-code-review-round-5.md) và các review C5 [vòng 1](gate-5-batch-5-code-review-round-1.md), [vòng 2](gate-5-batch-5-code-review-round-2.md). Tôi kiểm tra riêng từng phần về quyền đọc, binding, lưu và xuất, giao diện, verifier và bằng chứng triển khai. Các probe độc lập chỉ dùng hàm Python trong bộ nhớ với dữ liệu tổng hợp.

## Điểm đạt và kết quả kiểm lại

| Hạng mục | Bằng chứng |
| --- | --- |
| **R2b đã đóng** | `src/utils/verification_provenance.py:11–71` đối chiếu status của hai phía, cờ và lý do vô hiệu, task, attempt, key và hash SQL. Key nhận dạng theo cặp task/attempt hoặc chính ID artifact như selector tại `src/frontend/components/analyses/analysis-contract.ts:215–231`. Projection ở `src/utils/response_projection.py:318–329,570–571`, điều kiện lưu và chọn bảng xuất tại `src/api/routes/analyses.py:109–136,154–198` dùng chung quy tắc này. |
| **Probe R2b** | Dùng một artifact thành công, một fact và bảng, lần lượt đặt verification tại gốc, package và metadata. Cả ba đối chứng hợp lệ đều đọc được với Analyst và qua điều kiện dữ liệu để lưu. Cả 12 biến thể thiếu status, status ERROR, fact và lineage cùng sai key hoặc có lý do vô hiệu đều bị hạn chế, không đạt điều kiện lưu và không có bảng xuất. Trường hợp hợp lệ chỉ có verification trong metadata không cung cấp CSV vì selector xuất chỉ tìm tại gốc hoặc package. Các snapshot thật đều có bảng xuất. Regression tại `tests/api/test_stored_result_projection.py:267–343` và `tests/api/test_saved_analyses.py:742–784`. |
| **R7 đã đóng** | `src/utils/response_projection.py:126–134,400–421` thu SQL lồng, yêu cầu task trùng và đúng một bản sao artifact ngoài, kiểm hash khai báo, trạng thái và attempt khi có dữ liệu. Probe độc lập cho phép bản khớp, hạn chế ba bản thiếu SQL, lệch task hoặc lệch attempt. `tests/api/test_stored_result_projection.py:346–363` và `tests/api/test_saved_analyses.py:787–829` bao phủ cả hạ quyền với JWT cũ trên conversation, history, saved detail, CSV và replay ask. |
| **Các ranh giới khác** | Các điểm gọi projection tại `src/api/routes/query.py:219,269,347,681,737,835–843,954`, `conversations.py:89,165,242,280`, `history.py:334,360`, `sql_runs.py:94` và `analyses.py:401,497,622` vẫn hiện diện. Hash ChartView khớp review batch 4. Formatter, SQLViewer, Overview trùng manifest vòng 1. [Kiểm Chrome](gate-5-evidence/browser-review1.json) ghi copy SQL chính xác và refresh sau unpin hoạt động. Không mở lại R1, R3–R6. |

## Important — R8 còn lỗi tích hợp G4 với lượt hỏi tiếp của Analyst

**Vị trí** — `tests/api/test_gate5_scope_integration.py:20–48`, `src/agents/analytics/verification_core/pre_execution.py:491–559`, `src/agents/analytics/verification_core/sql_scope.py:2195–2220`, [§1](../plan/gate-5-implementation-plan.md#L17), [§7.4](../plan/gate-5-implementation-plan.md#L144) và [§9](../plan/gate-5-implementation-plan.md#L194).

**Tái hiện** — Từ báo cáo doanh thu thuần theo khu vực khách hàng 1995, tạo lượt hỏi mới qua `reference_analysis_id`, đổi sang năm 1996 và chỉ lấy EUROPE như [kịch bản candidate](gate-5-evidence/candidate-review2-check.py). Trong probe độc lập, tôi đưa chính phần khai báo intent và SQL của fixture G5 qua resolver và verifier, không thực thi SQL. Resolver trả `customer_region eq EUROPE`. Truy vấn có đường customer → nation → region và điều kiện `r.r_name = 'EUROPE'`.

**Mong đợi** — Verifier chứng minh được điều kiện đúng trên đường khách hàng. Lượt hỏi mới đi qua các bước kiểm soát, trả kết quả đúng kỳ và vùng, giữ snapshot cũ.

**Thực tế** — Probe trả `is_accepted=False`, `proven_contradiction`, `MISSING_SCOPE_FILTER`. Tên chiều logic và tên cột vật lý chưa được liên kết. [Lần chạy live trước lần rebuild cuối](gate-5-evidence/candidate-review2-validation.json) nhận HTTP 200 nhưng trạng thái nghiệp vụ `ERROR`, 4 lần sinh SQL, 3 retry, **0 dispatch**, snapshot không đổi. JSON live có findings rỗng nên mã lỗi cụ thể ở trên chỉ đến từ probe. [Lần chạy thành công trước đó](gate-5-evidence/final-live-rerun-scope.json) thuộc bản đã sửa verifier và không còn đại diện cho candidate cuối.

**Hoàn nguyên §7.4** — Đã kiểm hai tệp và các điểm gọi tại vòng 2. Không còn helper và import ánh xạ chiều theo đường JOIN. Nhánh eq/in dùng tên từ `_effective_value_filters_by_col`, nhánh toán tử còn lại lấy tên ngắn trực tiếp từ `flt.column`, và tập cột kỳ vọng của `_active_scope_predicate_status` cũng lấy trực tiếp từ filter. SHA-256 hiện tại của sql_scope và pre_execution lần lượt bắt đầu bằng `7eafc47e` và `e1dc57b9`, khác [bản vòng 1](gate-5-evidence/candidate-runtime-review1.json). Đã xác nhận loại bỏ thay đổi hành vi được mô tả ở vòng 2. Không có bản gốc theo từng tệp trước C5 để xác nhận đồng nhất từng byte, vì cả hai tệp chưa được track và G4 có đợt [tách module](codebase-refactor-report.md) sau phê duyệt.

**Cách sửa và điều kiện đóng** — Tách sửa verifier thành việc G4 được phép riêng theo §7.4. Chứng minh quan hệ giữa chiều, cột và đường JOIN, từ chối cấp proof khi có đường phụ làm hẹp kết quả. Thêm đối chứng customer và supplier hợp lệ, hai đường cùng nối một nation, sai vùng, mất filter, OR mở rộng, JOIN sai khóa và phép lọc ngoài nhóm eq. Không sửa prompt, thay đổi ý định hoặc bỏ filter để né lỗi. Bỏ `xfail(strict=True)` sau khi regression chạy xanh, chạy lại hai nhóm G4/G5 qua wrapper cô lập. Xác nhận lại workflow Analyst trên đúng candidate với kết quả đúng scope, số dispatch đo được, snapshot bất biến và review độc lập trước khi đóng.

## Bằng chứng nghiệm thu

- [Các nhóm backend](gate-5-evidence/backend-verification-review2.txt) cộng được 762 pass và 1 xfail, loại hai test đọc holdout theo thông tin người triển khai. [Sau rebuild](gate-5-evidence/backend-gate4-gate5-final.txt), G4 đạt 63 pass, G5 đạt 42 pass và 1 xfail. Đây là kiểm lại hai nhóm, không cộng thêm vào 762. Wrapper ghi nhận canary và các thư mục dữ liệu không đổi. [Ruff](gate-5-evidence/ruff-review2-final.txt) pass, [Graphify](gate-5-evidence/graphify-review2.txt) dựng lại 7.064 node.
- [Frontend](gate-5-evidence/frontend-verification-review1.json) đạt 248/248 trong 46 suite, type-check, lint và build trả mã 0, còn cảnh báo hook và kích thước chart. [Ma trận UI](gate-5-evidence/ui-matrix-review1.json) có ba độ rộng ở hai theme. [Zoom 200%](gate-5-evidence/chrome-zoom.json) không tràn chiều ngang. [Print](gate-5-evidence/print-review1.json) ghi một lần gọi và 0 POST query. Số POST không thay thế bộ đếm dispatch.
- [Docker cuối](gate-5-evidence/docker-smoke-final.json) ghi backend `ff806b64938e…`, frontend `97affbc2253a…`, app volume riêng, warehouse chỉ đọc, readiness đạt và HTTP frontend 200. [Restart](gate-5-evidence/restart-final.json) giữ hash hai snapshot. [Migration](gate-5-evidence/migration-candidate-result.json) khởi tạo ba lần trên bản sao. [Rollback](gate-5-evidence/rollback-head-result.json) kiểm đọc, ghi và khởi tạo hai lần bằng ORM HEAD.
- Tôi tính lại SHA-256 của bốn tệp CSV/HTML `*-review1`, cả bốn khớp [lần kiểm API gần nhất](gate-5-evidence/candidate-review2-validation.json). Mỗi CSV có 5 dòng dữ liệu. EUROPE 1995 là 634777681.19 ở cả hai bảng. [CSV so sánh](gate-5-evidence/stakeholder-review1.csv) ghi 1996 là 616225771.88, delta -18551909.32 và giới hạn diễn giải đóng góp.
- Báo cáo tổng cần phân biệt bằng chứng theo từng candidate, nêu lần đọc holdout vô tình của hai test trước đây và lần pytest trực tiếp từng chạm timestamp pending/checkpoint như [review vòng 2](gate-5-batch-5-code-review-round-2.md) đã ghi nhận. Canary của lần chạy sau không chứng minh nội dung trước sự cố.

## Hành vi chưa xác minh hoặc không đánh giá

- Không đọc, chạy hay chấm holdout trong vòng này. Việc đánh giá tác động của lần đọc trước thuộc quy trình G6.
- Không gọi LLM, chạy lại Chrome, Docker, migration hay rollback dịch vụ. Các kết quả tương ứng dựa trên log và artifact đã lưu. Chưa có live xác nhận thành công trên image cuối.
- Chưa chạy từng biến thể R2b qua HTTP hoặc chứng minh tất cả dạng SQL ngoài fixture. Đường kiểm tra metadata-only ở trên là probe helper, chưa xác nhận có snapshot thực tế cần xuất theo dạng đó.
- Không kết luận về những thay đổi ngoài G5 có sẵn trong working tree, khả năng thu hồi dữ liệu đã tải trước khi đổi quyền hay tính đồng nhất từng byte của G4 trước C5.

## Verdict

**Chưa sẵn sàng nghiệm thu G5-C5.** Luồng đổi kỳ kèm lọc EUROPE còn thất bại. Việc đã khôi phục ranh giới G4 và ghi nhận xfail giúp xác định đúng lỗi nhưng chưa đáp ứng workflow hai persona theo §9.
