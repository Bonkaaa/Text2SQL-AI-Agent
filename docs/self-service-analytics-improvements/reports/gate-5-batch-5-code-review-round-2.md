# Gate 5, batch 5 — Review độc lập vòng 2

**15/12/2026 · Chưa đạt DoD Gate 5**. Có 0 Critical, 3 Important và 0 Minor. Năm lỗi vòng 1 đã được xử lý ở phạm vi nêu dưới đây. R2 còn mở. Cần giải quyết thêm đường đọc kết quả lồng trong task và phạm vi thay đổi verifier G4.

## Candidate và cách kiểm

Nhánh `codex/chat-first-baseline`, HEAD `82573df39bda285f69027b8fe76e79da55f70290`. Đối tượng review là working tree sau sửa vòng 1. Cả 11 tệp trong [manifest runtime](gate-5-evidence/candidate-runtime-review1.json) khớp SHA-256 tại lúc đối chiếu. HEAD chỉ là mốc tham chiếu vì có thay đổi tracked và untracked từ nhiều batch. Ví dụ, formatter là tracked, helper projection và route analyses là untracked. Không quy mọi thay đổi kể từ HEAD cho C5.

Đã dùng Graphify, git status/diff, đọc mã và test liên quan, đối chiếu [kế hoạch §2–9](../plan/gate-5-implementation-plan.md), các handoff [1](gate-5-batch-1-handoff.md), [2](gate-5-batch-2-handoff.md), [3](gate-5-batch-3-handoff.md), [4](gate-5-batch-4-handoff.md), [B4 vòng 5](gate-5-batch-4-code-review-round-5.md), [B5 vòng 1](gate-5-batch-5-code-review-round-1.md) và [dự thảo nghiệm thu](gate-5-report.md). Các tình huống bất lợi bên dưới là kết quả phân tích đường đi của mã. Không chạy pytest, dịch vụ, migration hay truy vấn warehouse trong vòng review này.

## Đối chiếu sáu phát hiện vòng 1

| Mã | Kết luận | Bằng chứng và giới hạn |
| --- | --- | --- |
| R1 | Đóng lỗi replay | `src/utils/response_projection.py:694–727,737–741` dùng bản đã lọc khi dựng lại response và turn trong approval. `src/api/routes/query.py:216–221` khôi phục turn ID trước khi trả replay. `tests/api/test_stored_result_projection.py:209–264` kiểm trace ngoài và trong metadata, không sửa bản gốc. Đây là test helper, chưa chứng minh một HTTP replay clarification cụ thể. |
| R2 | Đóng ca fact không có SQL, còn lỗi R2b | `tests/api/test_stored_result_projection.py:267–313` bao phủ fact text ở cả ba vị trí, sai hash, sai attempt, artifact lỗi và cờ lineage sai/thiếu. Trạng thái của chính dòng lineage vẫn bị bỏ qua. |
| R3 | Đóng | `src/api/routes/analyses.py:322,415,535,642` bỏ source title cả khi tạo lẫn khi đọc snapshot cũ, CSV dùng tên báo cáo. `MessageItem.tsx:161` mặc định dùng câu hỏi của lượt đang lưu. `tests/api/test_saved_analyses.py:794–842` đặt sentinel ở tên chat và snapshot cũ, kiểm JWT sau hạ quyền, GET/PATCH/CSV, lưu lại và xóa chat. Fixture đặt trực tiếp tiêu đề, không tạo hai lượt thực. |
| R4 | Đóng các ca vòng 1 | `src/frontend/lib/sql-formatter.ts:30–41,104–115` bảo toàn phần trích dẫn, comment, toán tử và ký tự ngoài nhóm đã biết. `SQLViewer.tsx:85–95,209–230` copy SQL nguồn. Test formatter dòng 53–68 và `views/__tests__/sql-viewer.test.tsx:100–130` kiểm khoảng trắng, nháy escape, dấu trừ, Unicode, cast, nối chuỗi, DOM và clipboard. [Chrome](gate-5-evidence/browser-review1.json) ghi copy chính xác. |
| R5 | Đóng nhánh phục hồi | `src/api/routes/analyses.py:548–561` dùng scalar của request sau rollback. `tests/api/test_saved_analyses.py:764–790` ép bỏ qua lần tìm bản ghi thắng, gây xung đột unique thật và so ID, snapshot. Không phải stress test nhiều kết nối. |
| R6 | Đóng | `src/frontend/app/(app)/overview/page.tsx:68–74,132–149,239–255` hủy request, vô hiệu phản hồi muộn và reset cả hai cờ loading. `overview/__tests__/overview.test.tsx:501–520` kiểm unpin thành công và thất bại. [Chrome](gate-5-evidence/browser-review1.json) xác nhận refresh khả dụng và thẻ cũ không quay lại. |

## Critical

Không xác nhận lỗi Critical. Không có bằng chứng rò rỉ dữ liệu thật hoặc mất bản ghi trong phạm vi kiểm tra này.

## Important

### R2b. Dòng lineage lỗi vẫn đủ để cho phép đọc, lưu và xuất

**Vị trí** — `src/utils/verification_provenance.py:27–56`, `src/api/routes/analyses.py:106–132,155–199`, `src/models/analysis.py:696–707`, `src/frontend/components/analyses/analysis-contract.ts:215–231,602–604,648–656,748–789`.

**Kích hoạt và thực tế** — Dùng fixture dương ở `tests/api/test_stored_result_projection.py:294–304`. Giữ QueryArtifact thành công, hash đúng, fact trùng task/attempt/key và `lineage_valid=true`. Đặt riêng `artifact_lineage[0].status` thành `ERROR` hoặc bỏ trường này. Backend vẫn tạo tuple hợp lệ. Fixture dương hiện bỏ hẳn trường status. Với bảng có rows, nhánh xuất cũng bỏ qua status của lineage. Trong khi đó UI cần trạng thái SUCCESS để chọn bằng chứng nhưng vẫn có thể hiển thị KPI theo verdict của fact. Trường hợp fact và lineage cùng khai một key khác nguồn cũng lọt vì bộ query chỉ lưu task, attempt và hash. G4 tạo key chuẩn ở `artifact_processing.py:456`.

**Mong đợi và điều kiện đóng** — Dùng cùng quy tắc cho projection, lưu và xuất. Cả artifact và lineage phải thành công, có cờ hợp lệ, không có lý do vô hiệu và khớp key của nguồn. Nếu artifact công bố hash thì kiểm với SQL đã chuẩn hóa. Ẩn toàn protected result với Analyst khi bằng chứng mâu thuẫn. Bổ sung regression cho status thiếu/lỗi, key đồng loạt sai, hash khai báo lệch, kiểm cả ba vị trí verification và API lưu/đọc/xuất. Cập nhật fixture dương có đủ status. Giữ đối chứng fact dẫn xuất và snapshot hai kỳ thật.

### R7. Projection bỏ sót QueryArtifact trong task

**Vị trí** — `src/models/artifacts.py:155–158,238–247`, `src/models/api_schemas.py:234–240`, `src/utils/response_assembler.py:286–298`, `src/utils/response_projection.py:125–130,396–404,548–573,705–710`, `src/models/saved_analysis_schemas.py:36–39`.

**Kích hoạt và thực tế** — Bản ghi legacy có SQL ngoài `SELECT 1` và `tasks[0].query_artifact` chứa rows không có nguồn hoặc SQL tham chiếu cột bị hạn chế cùng dữ liệu. Mã chỉ đọc SQL và rows ở cấp task. SQL ngoài qua kiểm quyền, dữ liệu lồng được sao chép vào bản trả về. Trường này có trong AnalysisTask và frontend đọc nó tại `analysis-contract.ts:976–985`. Nhánh assembler có plan chỉ lưu tóm tắt, nhưng nhánh fallback lấy nguyên tasks. SavedAnalysisTurnResponse cho phép trường bổ sung. Chưa tìm thấy ca này trong hai snapshot live.

**Mong đợi và điều kiện đóng** — Chỉ giữ task tóm tắt an toàn hoặc kiểm riêng từng query artifact lồng bằng cùng chính sách nguồn và quyền. Khi có protected result không chứng minh được, ẩn toàn lượt theo §3. Thêm regression cho Analyst sau hạ quyền, với SQL ngoài hợp lệ và hai dạng task lồng trên, trên conversation, replay và saved. Đối chứng task tóm tắt hợp lệ vẫn hiển thị.

### R8. Bản sửa filter chạm verifier G4 và chưa chứng minh được đường JOIN duy nhất

**Vị trí** — [Kế hoạch §7.4 dòng 144](../plan/gate-5-implementation-plan.md#L144), `src/agents/analytics/verification_core/sql_scope.py:1144–1194,2277–2290`, `pre_execution.py:229–251,492–503,559–563`, `tests/agents/verification/test_sql_scope.py:8–39`.

**Điểm đạt** — Có lỗi tích hợp thực. [Trước sửa](gate-5-evidence/before-fix-live-rerun-scope.json) ghi `ERROR`, 0 dispatch cho EUROPE 1996. [Sau sửa](gate-5-evidence/final-live-rerun-scope.json) ghi 1 dispatch, đúng điều kiện, giữ cảnh báo narrative. Helper kiểm một SELECT, INNER JOIN, bảng duy nhất và các cặp khóa catalog. Test loại sai vùng, mất filter, OR mở rộng, JOIN điều kiện luôn đúng, LEFT JOIN và chỉ dùng đường supplier.

**Giới hạn và trigger** — §7.4 ghi giữ nguyên verifier. Thay đổi này tác động quyết định chấp nhận SQL cho mọi chiều có trong catalog. Với fixture dương, thêm JOIN supplier theo khóa của lineitem rồi nối cùng một nation bằng cả `c.c_nationkey = n.n_nationkey` và `s.s_nationkey = n.n_nationkey`. Kết quả bị thu hẹp còn khách hàng và nhà cung cấp cùng quốc gia. Helper vẫn nhận đủ cạnh customer, bảng không lặp, mỗi FK đều hợp lệ. Kiểm tra địa lý chỉ chặn supplier khi không có khóa customer. Chưa có test chứng minh verdict cuối cho trường hợp hai đường cùng tồn tại.

**Điều kiện đóng** — Tách rõ sửa lỗi G4 khỏi thay đổi UI và ghi nhận ngoại lệ phạm vi nếu có căn cứ cho phép. Nếu không có ngoại lệ, giữ nguyên ranh giới §7.4 và báo blocker cho luồng này. Về kỹ thuật, có thể giữ giải pháp kiểm JOIN theo catalog nếu ngăn cấp proof khi đường phụ áp thêm điều kiện ngoài scope. Thêm regression hai đường dùng chung nation, đối chứng đường supplier đúng và kiểm proof của ca hợp lệ, chạy lại nhóm G4 và G5 cô lập. Không hạ tiêu chuẩn verifier hoặc đổi prompt để qua bài kiểm.

## Bằng chứng nghiệm thu và việc còn lại

- [Backend](gate-5-evidence/backend-verification-review1.txt) cộng đủ 759 test, gồm 38 G5 và 94 eval sau loại hai ca đọc holdout. Wrapper đăng ký cả hai tệp tại `scripts/run_chat_first_backend.py:65–67`. [Frontend](gate-5-evidence/frontend-verification-review1.json) đạt 248/248 trong 46 suite, type-check, lint và build trả 0, còn cảnh báo hook và kích thước chart. Ruff và Graphify update do người triển khai ghi nhận.
- [Docker](gate-5-evidence/docker-smoke-review1.json) ghi backend `458be38a2d13…`, frontend `97affbc2253a…`, readiness, HTTP 200, app volume riêng và warehouse read-only. [Restart](gate-5-evidence/restart-review1.json) giữ hash hai snapshot. [Migration](gate-5-evidence/migration-candidate-result.json) có ba lần init trên bản sao, [rollback](gate-5-evidence/rollback-head-result.json) có hai lần init HEAD ORM và kiểm đọc/ghi.
- SHA-256 của cả bốn CSV/HTML khớp [kết quả API](gate-5-evidence/live-review1-validation.json). Số 15 là tổng dòng CSV kể cả metadata và header. Mỗi bảng có 5 dòng dữ liệu. EUROPE 1995 là 634777681.19, 1996 là 616225771.88, chênh lệch -18551909.32. API ghi cùng ID, snapshot không đổi, tiêu đề nguồn đã ẩn. [In](gate-5-evidence/print-review1.json) ghi một lần gọi và 0 POST query. [Số dispatch](gate-5-evidence/saved-snapshot-evidence.json) và [rerun](gate-5-evidence/final-live-rerun-scope.json) có từ workflow trước, không suy dispatch từ số POST.
- [UI matrix](gate-5-evidence/ui-matrix.json), [zoom](gate-5-evidence/chrome-zoom.json) và [contrast](gate-5-evidence/sql-contrast.json) là bằng chứng lần trước. Sau sửa có kiểm Chrome cho SQL, Overview và print. Không coi toàn bộ ma trận đã chạy lại trên image mới.
- Dự thảo dòng 74–89 còn dùng 750 test và khẳng định chưa đọc holdout. Phải cập nhật số liệu và công khai hai unit test trước đã vô tình đọc holdout theo thông tin người triển khai. Chưa có đánh giá live trên holdout. Việc loại test ở lần sau không đảo ngược lần đọc trước. Giữ thông báo pytest trực tiếp từng chạm timestamp pending/checkpoint trong checkout. Không có backup trước sự cố để xác nhận nội dung cũ nguyên vẹn. Canary chỉ xác minh lần wrapper cuối.

## Hành vi chưa xác minh hoặc ngoài phạm vi

- Không truy cập hoặc chạy holdout G6 trong vòng review này. Không đánh giá mức độ ảnh hưởng lên phép đo G6.
- Chưa tái hiện qua HTTP/browser các tình huống R2b, R7 hoặc chạy verifier cho trường hợp hai đường ở R8. Cần regression trên candidate sửa tiếp.
- Không tự chạy lại LLM, Docker, Chrome, in PDF hay rollback dịch vụ HEAD. Bằng chứng rollback hiện giới hạn ở ORM trên bản sao.
- Không đánh giá toàn bộ thay đổi tồn từ trước Gate 5, không kết luận khả năng thu hồi nội dung đã tải trước khi hạ quyền.

**Kết luận** — Chưa đủ căn cứ đóng Gate 5 theo §9. Cần sửa hoặc giải quyết ba Important, cập nhật báo cáo và đối chiếu lại candidate sau sửa.
