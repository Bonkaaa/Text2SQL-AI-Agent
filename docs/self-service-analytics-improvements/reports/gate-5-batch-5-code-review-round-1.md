# Gate 5, batch 5 — Review độc lập vòng 1

Ngày 15/12/2026, nhánh `codex/chat-first-baseline`, HEAD `82573df39bda285f69027b8fe76e79da55f70290`. Đối tượng review là working tree trước sửa vòng 1. HEAD dùng làm mốc tra cứu. Các tệp tracked lẫn untracked chứa nhiều batch, gồm cả thay đổi trước Gate 5.

## Phạm vi và phương pháp

Đã đối chiếu [kế hoạch G5, mục 2–5 và 7–9](../plan/gate-5-implementation-plan.md), [plan tổng](../../plans/self-service-analytics-generalization.md), [backlog G0](gate-0-known-issues.md), handoff [1](gate-5-batch-1-handoff.md), [2](gate-5-batch-2-handoff.md), [3](gate-5-batch-3-handoff.md), [4](gate-5-batch-4-handoff.md), [review batch 4 vòng 5](gate-5-batch-4-code-review-round-5.md), [báo cáo dự thảo](gate-5-report.md) và các bằng chứng bên dưới. Đã dùng Graphify, git status/diff và đọc trực tiếp code, test theo từng luồng.

Tôi kiểm tra riêng bằng Python và Node trong bộ nhớ với payload giả. Không chạy pytest trực tiếp, không khởi động dịch vụ, không chạy migration và không chạm storage ứng dụng. Các kết quả wrapper, Docker, Chrome và workflow thực là bằng chứng của người triển khai. Dưới đây, “tái hiện” chỉ áp dụng cho phần đã chạy riêng.

## Điểm đạt

- Auth đọc lại vai trò từ user record. Route analyses lọc owner. PATCH giới hạn trường, snapshot không phụ thuộc khóa ngoại tới chat. Query kiểm tra tham chiếu và source/version trước khi gọi supervisor. History chiếu quyền trước khi lọc và đếm. Các test có bao phủ downgrade, PARTIAL, replay và source stale.
- [Bằng chứng live](gate-5-evidence/saved-snapshot-evidence.json) ghi Analyst 1 dispatch, Stakeholder 2, có attempt và SQL hash. [Rerun](gate-5-evidence/final-live-rerun-scope.json) có lượt mới, 2 dispatch và snapshot cũ không đổi. Số POST khi đọc bằng 0 có thêm đối chứng chặn `DuckDBConnector.execute_query` tại `tests/api/test_saved_analyses.py:103–109,602–604`. [CSV](gate-5-evidence/analyst-analysis.csv) và [HTML](gate-5-evidence/analyst-analysis.html) khớp 5 dòng, gồm EUROPE 634777681.19. [Briefing](gate-5-evidence/stakeholder-briefing.html) ghi cả hai kỳ.
- Đã đối chiếu [Docker](gate-5-evidence/docker-smoke.json), [migration](gate-5-evidence/migration-candidate-result.json), [rollback](gate-5-evidence/rollback-head-result.json) và script rollback. Migration lặp trên bản sao, HEAD ORM đọc/ghi thử, hai snapshot không đổi. [Backend](gate-5-evidence/backend-verification.txt) cộng đủ 750 test, gồm 27 test G5. [Frontend](gate-5-evidence/frontend-verification.json) ghi 240 test và có cảnh báo lint. [Ma trận UI](gate-5-evidence/ui-matrix.json) bao phủ 6 tổ hợp, [zoom](gate-5-evidence/chrome-zoom.json) ghi DPR 1 → 2. [Chín trạng thái](gate-5-evidence/browser-state-fixtures.json) dùng fixture có chặn request.

## Critical

Không xác nhận lỗi Critical. Các lỗi quyền dưới đây dùng sentinel hoặc suy ra từ nhánh mã. Chưa có bằng chứng về rò rỉ dữ liệu thật.

## Important

### R1. Replay trả lại trace đã được projection loại bỏ

**Vị trí** — `src/utils/response_projection.py:675–713`, `src/api/routes/query.py:216–221,681,732–737`, `tests/api/test_stored_result_projection.py:208–233`.

**Tái hiện bằng helper thật** — Tạo `QueryResponse` có status `CLARIFICATION_REQUIRED`, response_type `clarify`, `is_ambiguous=True`, câu hỏi làm rõ và một TraceEvent hợp lệ có message `DO-NOT-LEAK-TRACE`. Với Analyst, `project_stored_payload_for_user` trả `trace_events=[]`, restricted false. `project_query_response_for_user` trả lại event có sentinel. Hàm dựng response từ `dumped` trong nhánh được phép, bỏ qua bản đã lọc. Replay đúng turn ID gọi nhánh này. Test hiện tại chỉ kiểm helper đọc stored.

**Đóng khi** — Dùng bản đã projection cho response thành công, giữ field hợp lệ như turn ID. Test cùng bản ghi qua đọc conversation và replay ask, kể cả trace lồng trong metadata, kiểm cả turn lồng trong approval. Giữ nội dung làm rõ và gợi ý, không trả trace bị ẩn, không phát sinh dispatch.

### R2. Fact thiếu nguồn vẫn đi qua projection

**Vị trí** — `src/utils/response_projection.py:228–257,342–410,459–500,533–558`, `src/api/routes/analyses.py:105–143,193–206`, `src/frontend/components/analyses/analysis-contract.ts:593–604`.

**Tái hiện bằng helper thật** — Tạo `VerifiedFact` hợp lệ về kiểu, `metric_or_measure="unknown"`, `numeric_type="text"`, canonical/display cùng là sentinel, task `task_x`, key `task_x:att_x`, hash `missing`. Đưa vào `verification.facts` trong payload `PARTIAL/insufficient_data` thiếu toàn bộ SQL và artifact. Lặp lại với `COMPLETED/answer` chỉ có `SELECT 1` không liên quan. Cả hai trả `restricted=False` và nguyên sentinel cho Analyst. Helper chỉ dò tên measure/entity bị cấm và kiểm binding của artifact hiển thị. Fact độc lập không bị kiểm nguồn. Lưu và export còn chấp nhận `lineage_valid` bị thiếu qua `is not False`, trong khi UI đòi `=== true`.

**Đóng khi** — Kiểm nguồn của fact ở top-level, metadata và package, gồm cả fact text, đối chiếu task/attempt/key/hash với nguồn đã kiểm quyền. Thiếu proof thì ẩn toàn protected result theo mục 3. Thống nhất cách xử lý lineage thiếu / sai / status không thành công giữa lưu, xuất và UI. Bổ sung hai fixture trên, trường hợp hash khác và đối chứng payload đa kỳ hợp lệ có fact dẫn xuất. Kiểm chat, history, replay, saved và export, đồng thời giữ được clarification/insufficient thực sự không có dữ liệu.

### R3. Snapshot của lượt an toàn có thể trả tiêu đề lấy từ lượt bị giới hạn

**Vị trí** — `src/api/routes/query.py:372–379`, `src/api/routes/conversations.py:86–103,191–206`, `src/api/routes/analyses.py:333,415–429,545–550,638–655`. Test hiện tại `tests/api/test_saved_analyses.py:310–400` dùng cùng lượt bị chặn.

**Kiểm tra luồng mã** — Trong chat Admin, lượt A đầu tiên có câu hỏi chứa sentinel và kết quả thuộc diện hạn chế. Tên chat tự lấy 60 ký tự đầu câu hỏi. Lượt B có kết quả được phép cho Analyst, lưu B với tiêu đề báo cáo trung tính. Sau hạ quyền, route chat ẩn tên khi bất kỳ lượt nào bị hạn chế. SavedAnalysis chỉ chiếu B nên vẫn đưa `conversation.title` của A vào `snapshot.source_title` và dòng đầu CSV. Lưu B sau khi hạ quyền cũng đọc raw title.

**Đóng khi** — Không sao chép hoặc trả tên chat chưa chứng minh an toàn. Có thể dùng tiêu đề báo cáo đã chiếu quyền cho CSV và để source_title trống khi thiếu provenance. Áp dụng với snapshot cũ, kể cả khi chat gốc đã xóa. Test hai lượt cùng chat, JWT cũ, lưu trước/sau hạ quyền, GET/PATCH/CSV. B vẫn đọc được, sentinel A không xuất hiện.

### R4. SQL hiển thị và sao chép có thể khác SQL thực thi

**Vị trí** — `src/frontend/lib/sql-formatter.ts:30–64,100–106`, `src/frontend/components/workspace/views/SQLViewer.tsx:85–95,210`, `src/frontend/lib/__tests__/sql-formatter.test.ts:43–51`.

**Tái hiện bằng Node, transpile tệp TypeScript hiện hành** — Chạy format, tách dòng, tokenize rồi ghép token.value. Với `SELECT 'north and south' AS label`, formatter chèn xuống dòng trước AND và đổi hoa chữ trong literal. Clipboard ghi chính chuỗi đã đổi. Với `SELECT o_orderdate::DATE AS "Ngày" FROM orders`, dòng đầu hiển thị `SELECT o_orderdateDATE AS Ngy`. Phép nối `'a' || 'b'` cũng mất toán tử. Bản sửa dấu chấm và dấu trừ chưa bảo đảm hiển thị đúng bằng chứng.

**Đóng khi** — Copy nguyên SQL nguồn. Bảo toàn literal, quoted identifier, comment và ký tự lạ trong trình bày, hoặc hiển thị raw khi không chắc. Test formatter, token round-trip và DOM/clipboard với ba ca trên, chuỗi có hai dấu cách, dấu nháy escape và comment cuối dòng.

### R5. Hai lần lưu đồng thời có thể lỗi ở nhánh phục hồi unique constraint

**Vị trí** — `src/api/routes/analyses.py:532–540,561–574`, `src/database/models.py:366–371`, `tests/api/test_saved_analyses.py:143–146,180–182`.

**Kiểm tra luồng mã và trạng thái ORM** — Hai POST cùng source đi qua precheck trước khi một bên commit. Bên thua nhận IntegrityError và rollback, sau đó truy cập `conversation.id` để tìm bản ghi thắng. Dùng SQLAlchemy Session không kết nối DB, `expire_on_commit=False`, Conversation persistent và rollback, đã xác nhận `id` chuyển từ không expired sang expired. Đọc thuộc tính này buộc ORM nạp lại ngầm trong async, có thể phát sinh MissingGreenlet thay vì trả bản ghi hiện có. Chưa chạy hai request đồng thời. Test và [live save](gate-5-evidence/live-save-validation.json) mới chứng minh gửi lặp với bản ghi đã tồn tại.

**Đóng khi** — Dùng `request.conversation_id` hoặc giá trị scalar đã giữ trước rollback. Test cô lập ép cả hai precheck thấy rỗng, hoặc ép nhánh IntegrityError có record thắng. Hai response trả cùng ID, chỉ một snapshot bất biến, không lỗi 500, không dispatch.

### R6. Overview kẹt loading khi bỏ ghim giữa lần refresh

**Vị trí** — `src/frontend/app/(app)/overview/page.tsx:108–143,231–249,300,379,491–494,660`, `overview/__tests__/overview.test.tsx:382,426,468`.

**Kiểm tra luồng mã** — Khi đã có một thẻ, nhấn refresh và giữ promise chưa trả. `loading=true` nhưng thẻ cũ vẫn hiện, nút unpin vẫn hoạt động. Bỏ ghim làm abort controller và tăng request ID. Hàm chỉ reset loadingMore, còn finally của refresh không thể chạy `setLoading(false)` vì đã abort. Nếu bỏ ghim thẻ cuối, trang hiện spinner vô hạn và vô hiệu hóa refresh. Các test giao nhau với load-more chưa chạm trường hợp refresh toàn danh sách.

**Đóng khi** — Đồng bộ loading khi hủy refresh hoặc ngăn thao tác xung đột, bảo đảm response cũ không khôi phục thẻ. Test deferred refresh → unpin thẻ cuối → trả response cũ, xác nhận empty state và refresh khả dụng. Thêm ca unpin lỗi còn nút thử lại.

## Minor và rủi ro vận hành

Không mở Minor riêng. [Mục sự cố cô lập](gate-5-report.md#sự-cố-cô-lập-kiểm-thử) ghi nhận lần pytest trực tiếp làm thay đổi timestamp của `data/pending_approvals.sqlite` và `data/checkpoints.sqlite-shm`. Không có baseline trước lần đó để kết luận đã thay đổi bản ghi nào, cũng không đủ cơ sở chứng nhận dữ liệu cũ nguyên vẹn. Fixture `tests/api/test_saved_analyses.py:16–28` chuyển pending/checkpoint sang thư mục tạm. Canary xanh chỉ có giá trị cho lần wrapper cuối. Giữ mô tả sự cố và giới hạn này khi bàn giao.

## Hành vi chưa xác minh và ngoài phạm vi

- Chưa chạy lại nguyên suite, Chrome, LLM, Docker hay in PDF trong vòng review. Đã đọc code và đối chiếu bằng chứng lưu, phân biệt fixture với live.
- Chưa tái hiện qua HTTP/browser các nhánh R3, R5, R6. R1, R2 đã chạy ở mức helper. R4 đã chạy formatter và tokenizer, thao tác clipboard được xác định từ source.
- Không kiểm rollback toàn dịch vụ HEAD. Bằng chứng hiện tại chỉ cho lớp dữ liệu trên bản sao.
- Không truy cập hoặc chạy holdout G6, không chấm lại chất lượng nghiệp vụ G6.

## Verdict

**Chưa đạt DoD Gate 5. Cần sửa trước khi đóng gate.** Có 6 Important và 0 Critical được xác nhận trong phạm vi trên. Sau khi khắc phục, chạy regression bằng wrapper cô lập và test UI liên quan, cập nhật bằng chứng theo candidate mới rồi review lại các điều kiện đóng.
