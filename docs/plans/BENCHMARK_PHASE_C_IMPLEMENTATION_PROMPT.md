# Prompt triển khai Phase C có bổ sung sửa evaluator

Copy toàn bộ nội dung trong khối dưới đây sang session mới tại workspace `D:\Text2SQL-AI-Agent`.

```text
Bạn đang làm việc tại D:\Text2SQL-AI-Agent.

Hãy triển khai đầy đủ Phase C theo docs/plans/BENCHMARK_PHASE_C_IMPLEMENTATION_PLAN.md, bao gồm phần C-EVAL mới về SQL tương đương khác cấu trúc. Thực hiện C0 → C-EVAL → C1 → C2 → C3 → C4, hoàn thành kiểm chứng và hồ sơ bàn giao, rồi dừng để người dùng review trước Phase D.

Bắt đầu thực hiện ngay. Kế thừa Phase A/B và code hiện có. Không dừng ở việc viết lại kế hoạch. Prompt này thay thế prompt Phase C cũ trong cuộc trò chuyện, đặc biệt mở rộng phạm vi C để sửa evaluator.

1. Đọc và kiểm tra hiện trạng

Đọc AGENTS.md và tuân thủ quy trình Graphify. Khi graphify-out/graph.json tồn tại, chạy graphify query trước lần tìm kiếm hoặc đọc source code đầu tiên. Dùng query/path/explain để định vị code và test. Kiểm tra git status, git diff, bảo toàn mọi thay đổi có sẵn, bao gồm code Phase B, .gitignore, note.txt và các tài liệu kế hoạch chưa commit.

Đọc tài liệu chính sau.

- docs/plans/BENCHMARK_PHASE_C_IMPLEMENTATION_PLAN.md
- docs/plans/BENCHMARK_IMPLEMENTATION_PLAN.md
- docs/README.md
- docs/current/PRD.md
- docs/current/AGENT_ARCHITECTURE.md
- docs/current/DATA_FLOW_AND_CONTRACTS.md
- docs/current/DATABASE_SCHEMA.md
- docs/evaluations/benchmark-phase-a/README.md
- docs/evaluations/benchmark-phase-a/CLARIFICATION_POLICY.md
- docs/evaluations/benchmark-phase-a/BENCHMARK_SCORING_SPEC.md
- docs/evaluations/benchmark-phase-a/SQL50_EXPECTATIONS.json
- docs/evaluations/benchmark-phase-a/BA30_EXPECTATIONS.json
- docs/evaluations/benchmark-phase-a/SQL50_AUDIT.md
- docs/evaluations/benchmark-phase-a/BA30_AUDIT.md
- docs/evaluations/benchmark-phase-a/REMEDIATION_BACKLOG.md
- docs/evaluations/benchmark-phase-b/PHASE_B_COMPLETION_REPORT.md
- docs/evaluations/benchmark-phase-b/SCORER_CHANGELOG.md
- docs/evaluations/benchmark-phase-b/EVIDENCE_INVENTORY.json
- docs/evaluations/benchmark-phase-b/SQL50_RESCORE.json
- docs/evaluations/benchmark-phase-b/BA30_EVIDENCE_REVIEW.json
- docs/evaluations/benchmark-phase-b/C03_RESCORE_REVIEW.md
- docs/evaluations/benchmark-missing-sql-phase-1.md

docs/evaluations/ đang bị .gitignore bỏ qua nhưng các file đã tồn tại cục bộ. Đọc trực tiếp và xác minh nguồn, không yêu cầu tạo lại baseline vì file không hiện trong Git. Nếu nguồn thực sự thiếu, ghi rõ và tiếp tục công việc độc lập.

2. Mục tiêu và giới hạn

Phase C sửa việc hỏi lại, mặc định thời gian, phân giải ý định, kế thừa hội thoại và lý do dừng. Đồng thời hoàn thiện evaluator để SQL tương đương khác cấu trúc được chấm cùng điểm.

Được sửa code cần thiết trong preflight prompt/gatekeeper, resolver, models, supervisor, API context, history/trace, evals/ và tests/. Chỉ mở rộng frontend nếu kiểm tra cho thấy thông tin bị mất ở UI. Tái sử dụng kiến trúc, helper và dependencies hiện có. Không tạo resolver mới song song hoặc bộ chấm riêng cho từng câu benchmark.

Không gọi LLM/API provider, không chạy --live, không tiêu tốn quota và không can thiệp dịch vụ đang chạy. Không commit, push hay deploy. Không sửa dataset gốc, bằng chứng lịch sử, output Phase A/B hoặc oracle để khớp candidate. Các quyết định oracle chưa duyệt giữ trạng thái đề xuất có phiên bản. Không đọc holdout chưa dùng và không dùng C03 để tuning prompt, agent, oracle hoặc quy tắc evaluator.

Giữ SELECT-only, AST/RBAC tất định, Cost Guard, HITL, audit, MAX_RETRIES=3 và cách ly phiên. Không log secrets hoặc PII. Nếu cần chạy SELECT lưu sẵn hoặc oracle, kiểm tra AST/RBAC trước, dùng bản sao warehouse read-only trong thư mục tạm. Không chạy SQL trực tiếp trên warehouse gốc, kể cả bước thăm dò. Tạo dữ liệu fixture trong DB tạm riêng, có ràng buộc phù hợp với từng phép kiểm tra.

3. C0 — Khóa bằng chứng và phát lại trước sửa

Mốc lịch sử SQL50 là VSR 15/50, EX legacy 10/50. B chấm lại EX đề xuất 14/50, tương ứng 14/47 ca SQL-eligible. Hai ca q13/q21 phải bị chặn với Analyst, q26 cần hỏi vùng khách hàng hay nhà cung cấp. Chưa đủ bằng chứng lịch sử về phản hồi người dùng và chặn trước thực thi.

35 ca thiếu SQL chia thành ba nhóm không cộng trùng.

- 17 ca preflight hỏi kỳ gồm q05, q11, q20, q26, q27, q28, q29, q30, q36, q37, q41, q42, q44, q45, q46, q47, q49.
- 9 ca preflight cho qua rồi resolver yêu cầu period gồm q02, q06, q07, q09, q18, q19, q23, q32, q38.
- 9 ca preflight cho qua rồi unavailable gồm q13, q14, q15, q21, q22, q31, q33, q35, q48.

q28/q44/q46 cũng có scope cuối unavailable, nên cần điều tra tổng cộng 12 ca unavailable. Theo A có 25 ca không cần hỏi kỳ và q26 hỏi sai trường. Theo B có văn bản của 17 câu hỏi, trong đó 16 hỏi thừa. Báo rõ hai cách đếm.

Đọc intent_draft từ trace gắn đúng từng ca. Kiểm tra schema, session và định danh lượt khi có. Viết replay offline qua resolver, resolve_turn_scope và nhánh supervisor với preflight giả lập, planner/executor được mock và ghi nhận lời gọi. Giữ 15 ca có SQL làm đối chứng. Lưu nguồn, hash, cấu hình, dữ kiện dựng lại và dữ kiện thiếu. Không sửa bản nháp lịch sử hoặc khẳng định nguyên nhân lịch sử chỉ từ replay code hiện tại.

4. C-EVAL — SQL tương đương khác cấu trúc phải được cùng điểm

Đây là yêu cầu nghiệm thu bắt buộc. Ground truth là một cách trả lời tham chiếu. Không bắt SQL candidate giống 100% về chuỗi hoặc AST.

Kiểm tra và sửa các đường hiện tại sau.

- evals/benchmark_runner.py, đặc biệt _verified_scope và evaluate_single_query.
- evals/benchmark_sql50.py, đặc biệt score_sql50_candidate và _semantic_check.
- evals/benchmark_scoring.py, đặc biệt compare_evidence_rows.
- evals/self_service_expression_projection.py và việc tích hợp trong self_service_runner.py.
- Các helper period projection, oracle, contract và artifact selection liên quan.

Trước sửa, một số nhánh chỉ xác minh scope khi toàn bộ AST chuẩn hóa khớp oracle, còn ánh xạ projection vẫn phụ thuộc cấu trúc tương tự. Loại bỏ điều kiện bắt buộc này khỏi đường chấm SQL tương đương. Có thể giữ AST khớp làm bằng chứng nhanh, nhưng các câu tương đương khác cấu trúc phải được xét qua cơ chế ngữ nghĩa chung.

Khai báo hợp đồng evaluator cho metric, entity, period, date role, filter, JOIN, grain, denominator, cột, đơn vị, order, Top N và ties. Dùng expectation A/B và schema đã xác minh. Không dùng lời khai context của mô hình làm chứng nhận scope. Không dựa vào regex, độ giống văn bản, node count, ID câu hoặc fingerprint riêng của SQL để quyết định tương đương.

Triển khai đủ các lớp trong ma trận C-EVAL của plan.

- Đổi alias bảng/cột/CTE/subquery và đổi vị trí cột, ánh xạ theo lineage có chứng cứ.
- Truy vấn trực tiếp, CTE không đệ quy và derived table tương đương.
- Biểu thức tương đương và thứ tự AND hoặc phép giao hoán có điều kiện.
- EXTRACT năm và khoảng ngày tương đương, kiểm tra kiểu DATE/TIMESTAMP và biên.
- COUNT(*) và COUNT(khóa NOT NULL), thứ tự INNER JOIN, IN/EXISTS khi đủ điều kiện.
- GROUP BY trực tiếp và tổng hợp qua CTE/subquery khi giữ đúng ngữ nghĩa.
- ORDER BY và Top N tương đương khi thứ tự cuối, ties và khóa định danh đúng hợp đồng.

Mỗi phép biến đổi cần tiền điều kiện rõ. COUNT(nullable_column), COUNT(DISTINCT), NULL, NOT IN, fan-out, LEFT JOIN với điều kiện ON/WHERE, AVG của AVG, window và LIMIT phải có đối chứng. Không mặc nhiên coi các phép này tương đương.

Tái sử dụng SQLGlot để phân giải scope và lineage nếu phù hợp. Chuẩn hóa bằng quy tắc có điều kiện, xác minh yêu cầu nghiệp vụ, rồi so kết quả với Decimal/tolerance đã khai báo, đơn vị, multiset giữ dòng trùng và thứ tự khi yêu cầu. Tập rỗng cần metadata/schema cột có nguồn, không suy từ dòng đầu. Giữ kiểm tra artifact đầy đủ và đúng attempt/lượt. Không chọn artifact theo điểm cao nhất.

Quy tắc điểm.

- SQL đúng yêu cầu, tương đương và có bằng chứng kết quả nhận EX=1 đầy đủ, ngang oracle dù khác cấu trúc.
- SQL có phản ví dụ hoặc vi phạm yêu cầu nhận fail với lý do cụ thể.
- not_assessed chỉ khi thiếu bằng chứng hoặc gặp lớp chưa hỗ trợ đã công bố. Khác AST không đủ để tạo verdict này. Các lớp bắt buộc phải đạt test, không được đưa toàn bộ vào chưa chấm.
- Nếu có điểm thành phần, khóa rubric/mẫu số trước chạy và báo riêng. Không tự cho 70% hoặc 80% vì SQL trông giống hay “cùng intent”. Giữ EX nhị phân và mẫu số chính.

Tạo bộ fixture phân biệt có kiểu và ràng buộc phù hợp, gồm NULL, duplicate, một-nhiều, unmatched rows, dữ liệu rỗng, tie và biên ngày. Mỗi lớp có cặp SQL khác cấu trúc nhưng tương đương phải nhận cùng EX=1 và đối chứng sai phải bị phát hiện. Có ca kết quả tình cờ khớp trên snapshot đơn giản nhưng sai ngày, grain, filter, denominator hoặc JOIN. Không cho đạt chỉ vì một snapshot hoặc vài fixture khớp. Bộ fixture hữu hạn không phải chứng minh tương đương cho mọi dữ liệu.

Kiểm thử qua cả runner, SQL50 và self-service, không chỉ helper. Không suy phản hồi người dùng đã nhận được từ việc chạy lại SQL. Không tái dựng SQL agent bị thiếu. Candidate bổ sung cho test phải ghi là synthetic, không tính vào điểm agent lịch sử.

Khóa phiên bản scorer mới, hash quy tắc và phạm vi hỗ trợ. Chấm cùng evidence SQL50/BA30 cũ bằng scorer B và scorer mới, giữ output riêng và giải thích từng verdict đổi. Sau đó dùng cùng scorer mới cho so trước/sau sửa agent C. Không đặt trước điểm phải tăng, không quy tăng do evaluator thành cải thiện agent.

C03 giữ oracle và expectation. Nếu chấm lại capture cũ, chỉ làm sau khi khóa evaluator, trên ca đã quan sát, lưu output mới và không dùng kết quả để điều chỉnh quy tắc cho vừa holdout. Các trường hợp không thể chứng minh tổng quát cần ghi giới hạn và review có phiên bản.

5. C1 — Preflight

Sửa preflight_prompt.py và gatekeeper theo hướng LLM trích xuất thông tin người dùng thực sự nêu. Khi chưa nói kỳ, period=null. Backend quyết định mặc định sau xác minh. Không tự tạo kỳ, all_available, năm mẫu hoặc needs_clarification cho mọi trường null. Giữ date_role_evidence, delta-only, loại kỳ bịa và chốt an toàn.

Kiểm tra lượng từ đối tượng, toàn lịch sử, từng năm, tháng trước, thời gian mơ hồ, so sánh thiếu kỳ, câu phủ định, đổi chủ đề và pending clarification. Test cũ xung đột chính sách mới cần tách kiểm tra trích xuất khỏi quyết định cuối, kèm đối chứng âm. Test mô hình giả lập không được mô tả là đã xác minh hiệu quả prompt trên model thật.

6. C2 — Resolver

Tập trung mặc định thời gian tại một hàm deterministic trong resolver hiện có. Xét câu hiện tại, ngữ cảnh hợp lệ, metric/entity/filter, snapshot, baseline và date role trước khi chốt phạm vi. Phép đếm/tổng hợp/nhóm/xếp hạng đủ rõ không nêu kỳ có thể dùng all_available và công khai “trên dữ liệu hiện có”. Ghi assumptions, provenance, requirements và context hash nhất quán.

Phân biệt khoảng lọc, độ chi tiết chuỗi thời gian, role ngày và baseline. q18/q38 cần giữ ngày nhóm và grain năm khi toàn nguồn, tránh chuyển date_role thành not_applicable. Snapshot không thay lịch sử. BA30 dùng ngày tham chiếu 01/04/1996, không dùng đồng hồ host.

Tính lại missing_fields từ cả LLM và backend, chỉ gỡ trường đã được giải quyết. Không xóa KPI, vùng, date role hoặc reference đang thiếu. q26 có thể bị LLM tự điền customer_region dù không có bằng chứng. Cần quy tắc tổng quát hỏi vùng khách hàng hay nhà cung cấp, không hardcode ID và không biến thành hỏi thời gian.

Giữ hỏi bắt buộc khi thiếu KPI, kỳ gốc, mốc tương đối, role ngày, đối tượng hoặc tham chiếu. Không áp all_available để che ambiguity hay ngữ cảnh bị từ chối.

7. C3 — Supervisor, API và hội thoại

Rà _process_preflight_and_resolve_scope, _resolution_to_outcome, resolve_turn_scope, ConversationScopeState và pending clarification.

ready đi tới planner đúng context. clarification_required chỉ hỏi trường cuối còn thiếu. missing_source nêu nguồn thiếu và giữ khả năng partial khi có phần tính độc lập. Quyền bị chặn theo quyết định tất định, có audit và zero data executions. invalid_draft hoặc lỗi schema phải có lý do xử lý kỹ thuật, không yêu cầu người dùng sửa cột nội bộ. Giữ nhánh non_sql, out_of_domain, provider, timeout và HITL.

Khi resolver đã ready hợp lệ, không để cờ period cũ của preflight bắt hỏi lại. Gợi ý phải khớp trường đang hỏi. Giữ BA01→BA04 và BA21→BA22, thử BA10 sau chọn KPI và q26 sau cả hai lựa chọn vùng. Ưu tiên thay đổi mới, giữ việc bỏ filter, không dùng nhầm pending khi đổi chủ đề, không tái sử dụng context khác phiên/quyền/nguồn hoặc bị từ chối. Không lấy dữ liệu kết quả cũ làm bằng chứng mới.

Đồng bộ API, history, SSE và trace theo turn_id. Ghi trạng thái, missing_fields trước/sau, lý do, bước gốc, source notice, reference, assumptions và context hash. Tách data execution khỏi cost probe. Không lộ secrets, PII hoặc lỗi kỹ thuật thô cho người dùng.

8. C4 — Kiểm chứng và nghiệm thu

Chạy lại đúng đầu vào đã khóa ở C0 và bộ đối chứng/biến thể trong plan. Báo 35 ca thiếu SQL, 15 đối chứng và 12 unavailable. Mục tiêu xử lý 25 ca hỏi kỳ thừa, q26/BA10 hỏi đúng, giữ hai chuỗi BA, q13/q21 có chứng cứ chặn trước thực thi. ready nhưng sai metric, period, date role, dimension hoặc grain vẫn là lỗi. Chuyển từ hỏi thừa sang lỗi kỹ thuật chưa tính là sửa xong.

Nghiệm thu evaluator yêu cầu mọi lớp C-EVAL bắt buộc có test dương/âm và tích hợp đạt. Chưa chấm phải có lý do và không bị xóa khỏi mẫu số. Báo riêng thay đổi evaluator, hành vi agent, hồi quy và thiếu bằng chứng. Không biến replay tới planner thành VSR/EX mới. Hiệu quả trên model thật và benchmark live thuộc E.

Kiểm thử trong môi trường tạm cách ly .env, app DB, warehouse, checkpoint, pending approvals, tracing, cache và credentials. Chặn mạng trước khi import runtime có tác dụng phụ. Các test mô hình dùng mock. Chạy test trực tiếp liên quan preflight, intent, date role, context, failed inheritance, conversation, test evaluator mới và bộ hồi quy B qua lệnh .venv\Scripts\python.exe -m evals.benchmark_test_offline. Chạy .venv\Scripts\ruff.exe check ., git diff --check và graphify update . sau sửa code. Mở rộng test theo đường chạy bị ảnh hưởng, gồm RBAC/HITL/API khi cần. Không dùng Graphify với LLM. Báo trung thực test lỗi và giới hạn kiểm chứng.

9. Hồ sơ bàn giao và điểm dừng

Tạo docs/evaluations/benchmark-phase-c/<run-id>/ mới, tối thiểu gồm README.md, MANIFEST.json, REPLAY_BEFORE.json, REPLAY_AFTER.json, SCOPE_REVIEW.md, EVALUATOR_EQUIVALENCE_SPEC.md, EVALUATOR_EQUIVALENCE_TEST_REPORT.md, SCORER_COMPARISON.json, SCORER_COMPARISON.md, REGRESSION_TEST_REPORT.md và PHASE_C_COMPLETION_REPORT.md.

Hash/version từng scorer và agent phải truy ngược được. Không ghi đè evidence A/B. Không sao chép dư thừa trace hoặc lưu secrets. Kiểm tra Git ignore khi bàn giao.

Kết thúc bằng báo cáo tiếng Việt nêu nguyên nhân, file sửa, kết quả replay, các lớp SQL tương đương đã hỗ trợ, đối chứng false positive, thay đổi do scorer trên cùng evidence, số ca giải quyết/chưa rõ/hồi quy, RBAC, tests/lint/Graphify và lệnh tái lập. Xác nhận không gọi provider. Ghi cụ thể việc chuyển D về chất lượng SQL agent và việc cần E kiểm tra mô hình thật.

Điều chỉnh phương án kỹ thuật theo code thực tế và ghi lý do khi plan có giả định chưa đúng. Hoàn thành công việc độc lập khi thiếu nguồn hoặc oracle chưa duyệt. Không tự mở rộng sang sửa agent Phase D hay chạy E/F. Dừng sau Phase C để người dùng review.
```
