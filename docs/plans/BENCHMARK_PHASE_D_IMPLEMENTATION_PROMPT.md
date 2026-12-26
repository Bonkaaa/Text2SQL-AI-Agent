# Prompt triển khai Phase D — Nâng độ đúng của câu trả lời

Dán khối dưới đây vào phiên Codex mới tại `D:\Text2SQL-AI-Agent`. Nếu phiên mới cùng workspace, có thể yêu cầu Codex đọc và thực hiện trực tiếp tệp này.

```text
Bạn đang làm việc tại D:\Text2SQL-AI-Agent. Hãy triển khai đầy đủ mục D của docs/plans/BENCHMARK_IMPLEMENTATION_PLAN.md. Bắt đầu bằng kiểm tra hiện trạng, sau đó tái hiện lỗi, sửa code, viết test, chạy kiểm chứng, lấy review độc lập và bàn giao bằng tiếng Việt. Dừng sau D để tôi duyệt trước khi chạy E.

Mục tiêu là để Analyst nhận được câu trả lời đúng và đủ sau preflight. BA30 là bộ nghiệp vụ chính. SQL50 dùng để kiểm tra độ đúng của truy vấn. Ưu tiên lỗi tính sai ảnh hưởng nhiều câu. Các nhãn D0–D6 dưới đây là thứ tự triển khai trong phiên này.

1. D0 — Xác nhận mốc đầu vào

Tuân thủ AGENTS.md. Khi graphify-out/graph.json tồn tại, chạy graphify query trước lần grep, tìm kiếm hoặc đọc source đầu tiên. Dùng graphify path/explain để định vị quan hệ và hàm cần đọc. Nếu có graphify-out/wiki/index.md thì dùng để điều hướng. Ghi lại quy tắc Graphify này trong mọi prompt gửi subagent khám phá code.

Kiểm tra git status, log, diff và diff --cached. Mốc bàn giao là commit 32930b7 trên nhánh codex/benchmark-implementation-plan. Nếu HEAD đã tiến thêm, ghi rõ phần khác biệt và làm việc trên hiện trạng. Giữ nguyên thay đổi có sẵn, đặc biệt .gitignore và note.txt. Không reset, tự commit, push hay deploy.

Đọc docs/README.md, mục D và ranh giới E/F trong kế hoạch tổng, cùng PRD, AGENT_ARCHITECTURE, DATA_FLOW_AND_CONTRACTS và DATABASE_SCHEMA trong docs/current/. Đối chiếu các tài liệu liên quan sau khi có trên máy.

- docs/evaluations/benchmark-phase-a/ gồm REMEDIATION_BACKLOG.md, CLARIFICATION_POLICY.md, BENCHMARK_SCORING_SPEC.md, SQL50_EXPECTATIONS.json và BA30_EXPECTATIONS.json.
- docs/evaluations/benchmark-phase-b/ gồm PHASE_B_COMPLETION_REPORT.md, SQL50_RESCORE.json và BA30_EVIDENCE_REVIEW.json.
- docs/evaluations/benchmark-phase-c/20261224T094600Z-offline/ gồm PHASE_C_COMPLETION_REPORT.md, MANIFEST_FINAL.json, SCOPE_REVIEW.md, REPLAY_AFTER.json, BA_SCOPE_SCENARIOS.json, SCORER_COMPARISON.md và REGRESSION_TEST_REPORT.md.
- Hai bộ phát triển hiện hành trong evals/datasets/ là benchmark_vi.json và benchmark_business_analytics_vi.json. Đọc evals/contracts/sql50_phase_a.json để kiểm tra hợp đồng SQL50. Fixture BA30 lịch sử chỉ phục vụ đối chiếu phiên bản.

Các báo cáo cục bộ trong docs/evaluations/ bị Git bỏ qua. Báo cáo C được lập trước các sửa lỗi lúc review commit. Đối chiếu hash và chạy lại đường liên quan trên mã hiện tại trước khi lấy làm mốc D. Nếu thiếu dữ liệu lịch sử, ghi rõ giới hạn, dùng hợp đồng đã commit và fixture tổng hợp để tiếp tục các việc độc lập. Không dựng lại bằng chứng lịch sử từ suy đoán.

2. Giới hạn áp dụng suốt Phase D

- Làm offline. Cho phép kiểm thử API FastAPI trong tiến trình bằng ASGI với provider giả lập. Chặn mạng trước khi import runtime, cô lập .env, credentials, app DB, cache, checkpoint, pending approvals, tracing và warehouse. Không gọi provider thật, không chạy --live hoặc đợt thử nhỏ 15 lượt, không đụng dịch vụ đang chạy. Trường hợp cần mô hình thật để kết luận thì ghi kịch bản tối thiểu chuyển E.
- Giữ SELECT-only, kiểm tra SQLGlot AST, RBAC fail-closed, Cost Guard, HITL và audit tất định. Giữ cách ly user/session/thread/turn, ngân sách và tối đa 3 lần tự sửa SQL. Dừng ngay khi vi phạm chính sách. Khi cần chạy SQL, dùng fixture cô lập hoặc bản sao warehouse chỉ đọc đã xác minh, tắt truy cập ngoài và kiểm tra AST/RBAC trước khi thực thi. Không chạy trên warehouse gốc. Không lưu secrets, token hoặc PII vào bằng chứng.
- Chỉ dùng tập phát triển. Không mở nội dung holdout, không chạy hoặc dùng C03 để điều chỉnh agent. Giữ nguyên dataset, oracle, baseline, bằng chứng A–C và quy tắc tính điểm. Không đưa ID câu, SQL đáp án, giá trị kết quả, nhãn đánh giá hay mẫu câu đặc thù vào runtime hoặc prompt model. Không viết nhánh riêng theo benchmark.
- Tách lỗi agent, lỗi dữ liệu tham chiếu, hạn chế evaluator và thiếu bằng chứng. Scorer C có ca chưa chứng minh được SQL tương đương. Giữ nguyên verdict gốc và ghi kiểm chứng độc lập khi có. Không hạ điều kiện chấm để tăng điểm. Nếu phát hiện lỗi evaluator, lưu ca tái hiện và đề xuất xử lý riêng. Giữ trạng thái đề xuất đối với oracle chưa duyệt, đặc biệt vai trò ngày của q24/q50.

3. D1 — Tái hiện và phân loại trước sửa

Tạo thư mục mới docs/evaluations/benchmark-phase-d/<run-id>/, ghi HEAD, thay đổi chưa commit, hash dữ liệu, phiên bản agent/scorer, ngày tham chiếu, vai trò và mức giả lập. Nếu có đủ trace, dùng evals.benchmark_phase_c với --phase before và --output trỏ tới thư mục con mới chưa tồn tại. Chạy --phase after vào cùng thư mục con sau sửa. Đó là hai mốc của D. Giữ nguyên hồ sơ C.

Replay C cũ có 47/50 ca tới planner, trong đó 19 khớp các trường đã kiểm tra và 28 cần rà thêm. Hai ca bị chặn quyền và một ca cần làm rõ. Đối chiếu lại từng ca review trong SCOPE_REVIEW.md, ghi cả chênh lệch với mã đã commit. Kiểm tra metric, thực thể và khóa, grain, kỳ, vai trò ngày, JOIN, filter, sort, ties, ngưỡng mẫu và mẫu số. Giữ các ca từng đạt làm đối chứng, gồm 10 câu SQL50 từng đúng theo EX lịch sử.

Lập bảng từng ca với yêu cầu, hành vi quan sát, bước đầu tiên sai, bằng chứng, mức ảnh hưởng, cách tái hiện và tình trạng. Bắt đầu từ lỗi có thể tái hiện. Với mỗi thay đổi hành vi, có test tái hiện trước sửa, một biến thể độc lập chưa dùng để thiết kế cách sửa và đối chứng âm phân biệt đáp án sai. Tách phần do mock cung cấp và phần code thực sự tính hoặc xác minh.

4. D2 — Công thức, cấp tổng hợp và thời gian

Theo đường chạy thực tế từ catalog và AnalysisContext qua planner, SQL Generator, validator, executor và verification. Sửa tại nơi làm mất hoặc diễn giải sai yêu cầu. Tái sử dụng helper và hợp đồng hiện có. Chỉ sửa preflight/resolver nếu chứng minh sai từ đó.

- Phân biệt giá trị đơn o_totalprice với doanh thu thuần SUM(l_extendedprice * (1 - l_discount)). Phân biệt số đơn, số dòng, đơn giá, giá trị trung bình mỗi đơn và giá trị cung ứng SUM(ps_availqty * ps_supplycost). Dùng đơn nhiều dòng và nhiều đơn bằng giá để bắt lỗi nhân bản qua JOIN hoặc SUM(DISTINCT giá trị).
- q14 đếm dòng theo phương thức vận chuyển. q30 đếm mỗi đơn có dòng nhận trễ một lần, với điều kiện l_receiptdate > l_commitdate. q41 tính AOV theo phân khúc, dùng doanh thu thuần chia số đơn phân biệt trong đúng phạm vi. Bảo vệ cả các câu hỏi rõ về tổng giá trị đơn.
- q24/q50 phân biệt ngày đặt, ngày xuất và ngày nhận. Kiểm tra biên tháng, quý, năm và trường hợp cùng dòng nằm ở các kỳ khác nhau theo từng vai trò ngày. Dùng cột DATE tự nhiên TPC-H. Tách kỳ lọc khỏi mức nhóm thời gian.
- BA01 kiểm tra tháng 4 và tháng 3/1995, khu vực khách hàng và bình quân ngày. BA14 kiểm tra tháng nhận hàng, tỷ lệ trả theo loại sản phẩm và ngưỡng 30 dòng. BA29 dùng khu vực nhà cung cấp, tổng giá trị và tỷ trọng theo snapshot. Không suy diễn tồn kho lịch sử.

5. D3 — Chuỗi thời gian, xếp hạng và độ đầy đủ

- BA03 cần đủ ba tháng quý I/1996, doanh thu thuần, số đơn và AOV từng tháng. Kết luận tăng đều phải kiểm tra các tháng liên tiếp. Phân biệt kỳ thiếu bằng chứng với giá trị bằng 0.
- BA21 tính tỷ lệ dòng trễ theo phương thức trên số dòng đã nhận, áp ngưỡng ít nhất 100 dòng trước khi xếp hạng và trả cả số dòng trễ. Test các nhóm sát ngưỡng, trường hợp đứng đầu theo số lượng khác đứng đầu theo tỷ lệ và trường hợp đồng hạng.
- q39 trả Top 5 linh kiện riêng lẻ theo giá bán lẻ, giữ khóa thực thể. Kiểm tra tên trùng, giá bằng nhau, thứ tự và quy tắc đồng hạng theo hợp đồng. Không tự đặt quy tắc làm thay đổi đáp án.
- Bảo đảm planner và bước xác minh phát hiện thiếu nhiệm vụ, sai grain, sai cột, sai kỳ, sai mẫu số hoặc kết quả bị cắt. Chỉ sửa SQL khi được phép và còn ngân sách. Không nâng phản hồi thiếu bằng chứng thành hoàn thành.

6. D4 — Hội thoại, phản hồi và giới hạn dữ liệu

- BA01 → BA04 kế thừa đúng hai tháng, phạm vi và cách tính để phân rã thay đổi theo số đơn và AOV. BA21 → BA22 giữ định nghĩa trễ, chuyển sang tháng 3 và tháng 2/1996, kiểm tra thay đổi tỷ lệ và đóng góp cùng chiều vào biến động số dòng trễ. Đối chiếu điều kiện được giữ hoặc thay thế theo từng yêu cầu.
- Kiểm tra qua API giả lập, lưu và tải lại hội thoại. Đối chiếu artifact đúng lượt và lần thực thi, bảng, văn bản, đơn vị, làm tròn, thứ hạng, dấu thay đổi và điểm phần trăm. Thử đổi phiên, đổi tài khoản, reset và xóa bộ lọc. Không tái sử dụng kết quả sai quyền hoặc lần thực thi thất bại.
- BA05 trả doanh thu thực tế và nêu thiếu chỉ tiêu. BA25 trả phần đúng hạn và giải thích thiếu số lượng thực nhận để tính OTIF. BA15 và BA30 báo thiếu nguồn, nêu dữ liệu cần bổ sung, tránh suy luận nhân quả hoặc lượng mất bán. Bảo vệ BA10 hỏi KPI và tiếp tục đúng sau khi người dùng bổ sung.
- Giữ hành vi C cho Analyst. q13/q21 phải có chứng cứ chặn RBAC trước thực thi với 0 truy vấn. q26 hỏi đúng region_role và kiểm tra cả hai lựa chọn. Không tự mở rộng khoảng thời gian chưa phân giải sang toàn bộ dữ liệu.

7. D5 — Kiểm chứng và review bắt buộc

Kiểm thử logic bằng dữ liệu có đáp án tính độc lập và kết quả truy vấn trên fixture. Với đường LLM, mô phỏng đầu ra tốt, sai và thiếu để kiểm tra thông tin đưa vào model, quyết định chấp nhận, sửa lỗi, dừng và phản hồi. Mock trả SQL đúng sẵn chỉ kiểm chứng phần xử lý phía sau. Không suy ra năng lực sinh SQL của model thật từ mock.

Chạy các lệnh sau bằng PowerShell và ghi exit code, số test, lỗi và lệnh tái lập.

.\.venv\Scripts\python.exe -m evals.benchmark_test_phase_c
.\.venv\Scripts\python.exe -m evals.benchmark_test_offline
.\.venv\Scripts\ruff.exe check .
git diff --check
graphify update .

Hai bộ trên có ca trùng nhau. Mốc kiểm tra trên bản xuất sạch 32930b7 lần lượt là 380 và 117 ca đạt. Kiểm tra danh sách test mà wrapper thực sự chạy. Chạy thêm tất cả test D mới và các test liên quan trong tests/agents/, tests/api/, tests/evals/ bằng môi trường cô lập. Bao gồm planner, SQL Generator, verification, tổng hợp phản hồi, history, RBAC, HITL, retry và lỗi provider giả lập khi liên quan. Chỉ dùng Graphify AST offline.

Trước khi cho qua, bắt buộc gọi subagent riêng đúng model gpt-6.1-sol, reasoning_effort xhigh, fork_turns none. Gửi phạm vi Phase D, mốc Git, hướng dẫn Graphify của AGENTS.md, yêu cầu review chỉ đọc, không gọi provider ứng dụng và không đọc holdout. Yêu cầu kiểm tra toàn bộ thay đổi D gồm file mới, test và bằng chứng, đặc biệt phản ví dụ về JOIN, mẫu số, ngày, quyền, hội thoại và nguy cơ học thuộc benchmark.

Nếu reviewer nêu lỗi, tái hiện, xử lý, thêm test hồi quy, chạy lại kiểm chứng và Graphify rồi yêu cầu review lại bản mới nhất. Chỉ coi D qua review khi chính Sol 6.1 xhigh trả APPROVE rõ ràng cho bản cuối. Không dùng approval Phase C hoặc tự duyệt thay. Nếu không gọi được đúng model, hoàn thành phần độc lập rồi báo đang chờ review.

8. D6 — Bàn giao và dừng

Trong thư mục run mới, lưu MANIFEST.json, bảng rà soát scope và nguyên nhân, bằng chứng trước/sau, báo cáo test, kết luận review và PHASE_D_COMPLETION_REPORT.md. Liên kết file thay vì sao chép trace nhạy cảm. Ghi rõ file bị Git bỏ qua và cách tái lập.

Báo cáo bằng tiếng Việt gồm file đã sửa, lý do, ca cải thiện, giữ đúng, hồi quy, còn thiếu bằng chứng, vấn đề evaluator/oracle, kết quả kiểm thử, trạng thái APPROVE và các ca cần xác nhận ở E. Phân biệt độ đúng logic trên fixture với điểm benchmark thật. Các mục tiêu BA30 24/30, số liệu 22/27, SQL50 VSR 43/50 và EX 35/50 dành cho lần đo chính thức ở E. Không công bố điểm live mới từ replay hoặc mock.

Dừng sau Phase D. Không tự chạy E/F, không commit, push hay deploy.
```
