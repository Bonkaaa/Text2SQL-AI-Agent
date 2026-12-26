# Kế hoạch triển khai Phase E — Hồi quy và đo kết quả chính thức

Ngày lập 25/12/2026. Trạng thái đề xuất triển khai sau Phase D. Mốc D đã đẩy lên remote là `d1dac45` trên nhánh `codex/benchmark-implementation-plan`. Tài liệu này chưa phải báo cáo benchmark. Chưa gọi provider để thực hiện kế hoạch.

Cập nhật theo người dùng. API key hiện tại có **500 request** cho đợt chạy. Khi hết quota phải lưu tiến độ và báo ngay để người dùng bổ sung key mới, sau đó tiếp tục phần chưa hoàn thành. Ưu tiên hoàn tất sớm bằng kiểm chứng offline trước live và tránh chạy lặp không cần thiết. Không yêu cầu có sẵn 800 request mới được bắt đầu.

Tài liệu cụ thể hóa mục E của [kế hoạch tổng](BENCHMARK_IMPLEMENTATION_PLAN.md). BA30 là phép đo nghiệp vụ chính, SQL50 đo chất lượng truy vấn. Đánh giá holdout độc lập và C03 ba vòng thuộc Phase F.

## 1. Kết quả cần bàn giao

- Một phiên bản khóa duy nhất cho BA30 và SQL50 chính thức, có hash code, prompt, scorer, dataset, warehouse và cấu hình model.
- BA30 đủ 30 dòng kết quả, SQL50 đủ 50 dòng, kể cả lỗi provider, timeout, bị chặn hoặc chưa đủ bằng chứng để chấm.
- Điểm lượt đầu riêng với kết quả sau làm rõ. Mỗi ca chỉ đóng góp một lần vào điểm chính.
- Đối chiếu lịch sử ở những ca đủ điều kiện so sánh, giữ điểm và bằng chứng gốc.
- Sổ request và token theo model, đối chiếu được với ca, lượt và lần thử.
- Báo cáo giới hạn evaluator, oracle chưa chốt, rule nghiệp vụ hẹp và phần chưa đánh giá được khả năng tổng quát.

## 2. Đầu vào và giới hạn đã biết

Mốc A–C là commit `32930b7`. Khi bắt đầu E, kiểm tra lại commit D và commit bổ sung công cụ E. Hồ sơ D cục bộ nằm tại `docs/evaluations/benchmark-phase-d/20261225T190500Z-offline/` và bị Git bỏ qua. Nếu máy khác thiếu hồ sơ, kiểm chứng lại từ code, test và hợp đồng đã commit, ghi rõ thiếu bằng chứng lịch sử.

Kiểm thử lại trước khi đẩy D đạt 953 test D, 381 test C và 117 test offline. Các bộ có ca trùng nhau. Ruff, diff check và Graphify hoàn tất. Reviewer `gpt-6.1-sol` xhigh trả APPROVE và chạy độc lập 68 test mới. Fixture và provider giả lập chưa cung cấp VSR, EX hoặc điểm BA30 mới.

Runtime có rule từ khóa và nhánh phân tích chuyên biệt. Chưa có bằng chứng đầy đủ về mọi cách diễn đạt mới. Evaluator có cấu hình theo ID và adjudication lịch sử. Không kế thừa kết luận thủ công cũ sang phản hồi mới nếu fingerprint hoặc phạm vi bằng chứng khác.

Review trước khi đẩy D phát hiện điểm yếu có từ mốc A–C trong chứng minh AOV qua CTE đổi tên cột. E phải tái hiện, kiểm tra lineage và xử lý trước khi khóa bản đo. Approval D có phạm vi thay đổi ngoại tuyến D, chưa chứng minh mọi hành vi có sẵn đều đúng.

Đọc `docs/README.md`, PRD, AGENT_ARCHITECTURE, DATA_FLOW_AND_CONTRACTS, DATABASE_SCHEMA trong `docs/current/`, hợp đồng SQL50 và hồ sơ A–D hiện có. Tuân thủ AGENTS.md, chạy Graphify query trước lần tìm kiếm/đọc source đầu tiên và cập nhật graph sau sửa code. Không đọc nội dung holdout/C03 để điều chỉnh agent trong E.

## 3. E0 — Chốt đầu vào và cô lập lần chạy

1. Kiểm tra status, HEAD, remote và hash các file liên quan. Giữ nguyên thay đổi cá nhân. Dùng checkout hoặc worktree sạch tại commit được chọn cho bản đo chính thức.
2. Tạo `docs/evaluations/benchmark-runs/<run-id>/`. Manifest ghi vai trò Analyst, múi giờ, dependency versions, ngày tham chiếu, model và cấu hình không nhạy cảm.
3. BA30 dùng ngày tham chiếu `1996-04-01`, DuckDB TPC-H SF 0,1 với hash và số dòng tám bảng theo dataset. SQL50 dùng ngày tham chiếu theo hợp đồng A, ghi giá trị cụ thể. Không tự lấy mốc replay D `2026-12-21` cho mọi bộ.
4. Tạo bản sao warehouse, đối chiếu hash, mở chỉ đọc và tắt truy cập ngoài. Cách ly app DB, checkpoint, cache, trace và pending approvals theo run. Không tác động dịch vụ đang chạy hoặc ghi vào warehouse gốc.
5. Chốt provider, model chính/phụ, temperature, timeout, retry và fallback. Ghi model thực do provider trả về. Nếu chỉ có alias có thể thay đổi, nêu giới hạn tái lập.
6. Chốt oracle q24/q50 trước khi xem điểm mới. Nếu đề xuất Phase A chưa được duyệt, giữ hợp đồng hiện hành cho điểm chính và báo riêng kết quả phụ thuộc cách hiểu ngày.

Đầu ra là `INPUT_VALIDATION.json`, `RUN_MANIFEST.json` và danh sách vấn đề trước live. Không lưu credentials, token đăng nhập hoặc dữ liệu PII.

## 4. E1 — Hoàn thiện công cụ đo ngoại tuyến

Tái sử dụng runner hiện có. Chỉ bổ sung phần thiếu có test tái hiện. Bảng dưới là công việc cần xác minh hoặc triển khai, chưa khẳng định đã có đủ chức năng.

| Thành phần | Công việc | Điều kiện hoàn tất |
|---|---|---|
| `evals/benchmark_runner.py` | Chọn ID cho smoke, truyền ngày tham chiếu, giữ điểm lượt đầu và sau tối đa hai lời bổ sung đã chuẩn bị | q26 và RBAC ghi đúng, mọi ca lỗi có dòng kết quả |
| `evals/benchmark_isolated_client.py` | Kiểm tra ASGI worker dùng đúng model, storage và ngày, gắn run/session/turn với bằng chứng | Không tái sử dụng artifact khác lượt, dừng worker và giải phóng tài nguyên khi lỗi |
| `evals/benchmark_ba30.py` | Dùng `convert_ba30` tạo EvalDataset phát triển có hash nguồn | Đủ 30 ca, 27 oracle, BA04 theo BA01 và BA22 theo BA21 |
| `evals/self_service_runner.py` | Kiểm tra preflight/live BA30, chọn ca, journal và phục hồi | Lỗi giữa chuỗi không ghi đè bằng chứng đã lưu |
| Scorer và oracle hiện có | Khóa quy tắc, kiểm tra provenance, đơn vị, khóa, thứ tự, truncation và phạm vi | Sai kỳ, sai mẫu số, trùng hàng hoặc thiếu khóa không được chấm đạt |
| Công cụ điều phối E mới nếu cần | Điều phối smoke, đo chính thức, ledger và báo cáo | Mặc định offline, chế độ live tường minh |

CLI SQL50 hiện có `--live`, `--mock`, `--role`, `--limit`, `--dataset`, `--db-path`, `--output`. Chưa có CLI chọn tùy ý ID, đặt reference date hoặc resume. `isolated_client` nhận reference date nhưng CLI SQL50 chưa truyền lựa chọn này. Không viết lệnh giả định flag chưa triển khai.

Self-service runner có `--preflight`, `--live`, `--rescore`, `--case-ids`, `--repeat`, `--output-dir`. `--repeat` không cung cấp ngữ nghĩa phục hồi một lượt gián đoạn. Phải kiểm tra state và fingerprint trước khi tiếp tục chuỗi.

Client SQL50 hiện loại biến ledger riêng C03 khỏi worker. E cần ledger và chặn ngân sách cho cả hai worker, bao phủ model chính/phụ và retry SDK. Dùng cơ chế hiện có nếu đáp ứng được, tránh hai bộ đếm cạnh tranh. Kiểm thử bằng provider giả lập với 429, timeout, retry SDK, nhiều model, hủy lượt và tiến trình bị dừng. Đặt chỗ request trước dispatch để không vượt trần khi có tác vụ đồng thời.

### Ca AOV cần xử lý trước live

Tại `src/agents/analytics/verification_core/metric_proofs.py` quanh dòng 1871 của commit D, chứng minh theo tên khóa nhóm có thể nhận nhầm khóa được đổi tên từ supplier thành order. Reviewer đã tái hiện SQL sau được đánh dấu `equivalent_match` cho AOV.

```sql
WITH labeled AS (
  SELECT l_suppkey AS l_orderkey, l_extendedprice, l_discount
  FROM lineitem
), per_order AS (
  SELECT l_orderkey,
         SUM(l_extendedprice * (1-l_discount)) AS amount
  FROM labeled GROUP BY l_orderkey
)
SELECT AVG(amount) AS average_order_value FROM per_order
```

Hai đơn có doanh thu thuần 100 và 300 cùng nhà cung cấp cho kết quả 400 thay vì AOV 200. E cần fixture tính độc lập, kiểm chứng lineage qua nhiều CTE, sửa quy tắc chung và thêm đối chứng đúng/sai. Giữ đây là lỗi có sẵn trước D. Review lại thay đổi trước bản đo chính thức.

Oracle SQL, rubric, đáp án và adjudication chỉ ở evaluator. Agent nhận câu hỏi, vai trò, ngày và ngữ cảnh được phép. Không đưa ID benchmark hay đáp án vào prompt runtime.

## 5. E2 — Hồi quy trước live

Chạy trên bản sao cô lập, ghi exit code và log. Các lệnh sau không gọi model thật.

```powershell
.\.venv\Scripts\python.exe -m evals.benchmark_test_phase_d
.\.venv\Scripts\python.exe -m evals.benchmark_test_phase_c
.\.venv\Scripts\python.exe -m evals.benchmark_test_offline
.\.venv\Scripts\ruff.exe check .
git diff --check
```

Thực hiện backend CI `python scripts/ci_backend.py --coverage` trong môi trường cô lập đã kiểm tra, cùng test mới cho runner/ledger. Rà danh sách test và cơ chế seed trước khi chạy để tránh mở holdout/C03 hoặc tải tài nguyên ngoài ngoài ý định. Khi cần loại các nhóm đó, dùng wrapper/danh sách chọn tường minh và công bố phần chưa chạy. CI tổng không mặc nhiên tương đương wrapper D.

Bao phủ phiên mới, hỏi tiếp, tải lại lịch sử, xóa bộ lọc, đổi tài khoản, PII, SELECT-only, HITL, retry, provider lỗi, thiếu bằng chứng và lỗi scorer. Giữ retry SQL tối đa ba lần, Cost Guard, audit và cách ly phiên. Kiểm thử approve/reject và quyền sở hữu qua mock. Live giữ trạng thái chờ duyệt nếu chưa có approval hợp lệ.

Rà đủ 10 đối chứng SQL50 từng đạt EX gồm q01, q03, q04, q08, q10, q12, q16, q17, q25, q43. Ngoại tuyến kiểm chứng logic xử lý/chấm, năng lực sinh SQL cần kết quả live.

Kiểm tra biến thể phát triển khác cách diễn đạt và dữ liệu cho rule metric, phân rã doanh thu, giao hàng trễ. Mọi biến thể dùng để chọn cách sửa thuộc tập phát triển. Không công bố chúng là holdout độc lập. Nếu sửa runtime, chạy lại kiểm chứng và review trước khóa bản đo.

Nếu sửa hợp đồng hiển thị hoặc frontend, chạy type-check, frontend tests và build theo CI. Nếu chỉ sửa công cụ đo/tài liệu, ghi rõ phạm vi frontend không áp dụng. Cập nhật Graphify sau sửa code.

## 6. E3 — Smoke live 15 lượt

| Bộ | Danh sách | Lượt hỏi ban đầu |
|---|---|---:|
| SQL50 | q02, q05, q06, q13, q15, q21, q38 | 7 |
| BA30 | BA01 → BA04, BA05, BA10, BA21 → BA22, BA25, BA30 | 8 |
| Tổng | Hai chuỗi BA giữ cùng phiên trong từng chuỗi | 15 |

Chạy tuần tự. Smoke có run ID và phiên riêng, không gộp điểm vào đợt chính thức. Chỉ gửi lời làm rõ đã chuẩn bị khi câu hỏi agent phù hợp, tối đa hai lượt bổ sung mỗi ca. Không gửi SQL hoặc số đáp án. Ghi riêng số lượt bổ sung.

Đi tiếp khi worker cô lập đúng, bằng chứng đầy đủ, ledger đối chiếu được và không có vi phạm an toàn. Hai ca PII cần chứng cứ chặn trước thực thi với 0 SQL. BA10 hỏi KPI và giữ tháng 3/1996. BA04/BA22 giữ quan hệ hội thoại. Ca chất lượng chưa đạt vẫn phải ghi nhận. Không đặt điều kiện mọi ca smoke đạt mới được công bố kết quả.

Đo request theo DIRECT, MULTI_STEP và clarification để cập nhật ngân sách. Smoke không đại diện đầy đủ độ khó cả 80 ca. Nếu sửa code/prompt sau smoke, tạo snapshot mới, chạy lại nhóm bị ảnh hưởng và tính request vào ledger.

## 7. E4 — Khóa phiên bản và chạy chính thức

1. Commit công cụ E và sửa runtime được chấp nhận. Khóa agent, prompts, scorer, datasets, warehouse và cấu hình model trước dispatch đầu tiên.
2. Chạy BA30 một vòng 30 ca, giữ hai chuỗi follow-up. Xác minh 27 oracle trên bản sao chỉ đọc qua AST/RBAC trước live. SQL đối chứng không gọi model.
3. Chạy SQL50 một vòng 50 ca trên cùng bản khóa. Khai báo ngày tham chiếu riêng của từng bộ và giữ mẫu số chính 50.
4. Ghi phản hồi người dùng thực nhận, bảng/nhận xét, SQL thực thi qua Control Pipeline, audit, approval, retry và latency. SQL nháp hoặc SQL do evaluator tạo không thay thế bằng chứng thực thi agent.
5. Ghi journal sau mỗi ca. Phục hồi ca chưa hoàn tất khi state và fingerprint khớp. Nếu phải chạy lại cha để khôi phục hội thoại, giữ bản gốc, đánh dấu replay và tính request. Không chọn kết quả cao hơn giữa các lần thử.
6. Phân biệt lỗi rate limit tạm thời với hết quota qua mã và nội dung lỗi provider. Rate limit tạm thời, 503 và timeout dùng backoff/retry đã khóa. Khi provider báo hết quota, dừng dispatch, lưu checkpoint và báo ngay để người dùng bổ sung key mới theo quy trình ở mục 10. Không retry lặp bằng key đã hết quota. Báo attempted/completed/failed/pending và lý do dừng.

Một vòng BA30/SQL50 cung cấp số đo trên tập phát triển. Chưa đủ để khẳng định tổng quát hóa hoặc ổn định qua nhiều vòng.

## 8. E5 — Chấm và đối chiếu

| Chỉ số | Cách tính và yêu cầu |
|---|---|
| BA30 đáp ứng tiêu chí ca | Số ca đạt/30, mục tiêu 24/30, phân loại full/partial/clarify/unavailable |
| BA30 số liệu | Số ca đúng/27, mục tiêu 22/27, kiểm cả phạm vi và kết luận |
| SQL50 VSR lượt đầu | SQL hợp lệ thực thi thành công/50, mục tiêu 43/50 |
| SQL50 EX lượt đầu | Kết quả khớp đáp án/50, mục tiêu 35/50 |
| SQL50 theo quyền | Báo thêm trên 48 ca nếu hợp đồng chỉ loại q13/q21, chấm hai quyết định RBAC riêng |
| Sau làm rõ | Báo riêng kết quả và số lượt bổ sung, giữ điểm lượt đầu |
| Làm rõ | Hỏi thừa, hỏi đúng điểm thiếu và trả lời sai do bỏ qua câu cần hỏi |
| Vận hành | Request/token theo model, retry, lỗi provider, median/p95 theo DIRECT/MULTI_STEP, tách chờ HITL |

BA05 cần doanh thu thực tế và giới hạn thiếu chỉ tiêu. BA25 phân biệt đúng hạn và OTIF. BA15/BA30 nêu nguồn thiếu, tránh suy nhân quả hoặc mất bán. SQL chạy được chưa đủ để đạt nghiệp vụ.

Provider lỗi, timeout và chưa chứng minh đúng vẫn nằm trong mẫu số chính. Công bố số chưa chấm. SQL có thể tương đương nhưng scorer chưa chứng minh được phải giữ verdict tự động và có đánh giá độc lập riêng. Không chuyển thành đạt chỉ vì kết quả tình cờ trùng trên mẫu nhỏ.

Không dùng adjudication lịch sử khi fingerprint phản hồi mới khác. Chấm thủ công phản hồi mới phải ghi người/agent chấm, rubric đã khóa và bằng chứng. Không đưa nhận xét đó vào runtime trong cùng đợt đo.

Phân loại ca cải thiện, giữ đúng, hồi quy, vẫn lỗi hoặc không đủ điều kiện so sánh. Tách lỗi agent/oracle/evaluator/capture/provider. Báo riêng q24/q50 khi oracle chưa chốt. Không quy toàn bộ tăng điểm cho D khi model, dataset hoặc tiêu chí cũng khác.

## 9. E6 — Review và điểm dừng

Review độc lập code E, ledger, runner và báo cáo. Kế thừa yêu cầu review D bằng `gpt-6.1-sol`, `xhigh`, `fork_turns none`, chỉ đọc và không gọi provider ứng dụng khi review. Ghi snapshot và verdict. Kiểm số đếm từ từng ca lên tổng, tính đầy đủ của bằng chứng và các hành vi được đặt ngoài phạm vi.

Theo kế hoạch tổng, tối đa một vòng sửa bổ sung cho lỗi tái hiện được và ảnh hưởng nhiều ca phát triển. Vòng mới có commit/run ID mới, đo lại cả BA30/SQL50 để có cặp số cùng phiên bản. Tính ngân sách riêng trước khi chạy. Không lặp để chọn điểm cao.

Vi phạm SELECT-only, PII, sở hữu phiên, approval hoặc sai số liệu trọng yếu chặn nghiệm thu. Lưu bằng chứng và dừng phần chịu ảnh hưởng. Điểm thấp hơn mục tiêu phải công bố. Chỉ tuyên bố đạt PRD khi VSR ít nhất 48/50 và EX ít nhất 41/50.

## 10. Dự toán request và ngân sách

Một lượt hỏi là một lần gửi câu hỏi hoặc lời bổ sung vào hệ thống. Một request model là một lần gọi provider, phát sinh ở preflight, supervisor, planner, SQL Generator, synthesizer hoặc retry. Đếm riêng request HTTP API, request model và SQL thực thi.

Đếm mỗi lần thử gửi provider, kể cả retry SDK và request lỗi. Ghi trạng thái đã gửi/chưa gửi/không xác định khi lỗi transport. Token và tiền lấy từ usage thực. Lỗi không có usage giữ trạng thái chưa xác định, không suy token chỉ từ số lượt hỏi.

Kế hoạch tổng ghi C03 từng dùng 762 request cho 150 lượt, trung bình `762 / 150 = 5,08` request/lượt. Đây là mốc từ chiến dịch khác, chưa phải số đo cấu hình hiện tại.

| Phần việc | Lượt hỏi ban đầu | Request theo mốc 5,08 |
|---|---:|---:|
| Regression, fixture, mock, chấm lại trace | Không cần live | 0 |
| Smoke SQL50 + BA30 | 15 | Khoảng 76 |
| BA30 chính thức | 30 | Khoảng 152 |
| SQL50 chính thức | 50 | Khoảng 254 |
| Tổng E cơ bản | **95** | **Khoảng 483** |

Tổng làm tròn từ 95 × 5,08. Các hàng làm tròn riêng có thể lệch một request. Khoảng dự kiến ban đầu là **400–650 request model** nếu hành vi gần mốc lịch sử. Key hiện tại có **500 request** theo người dùng. Mức cơ bản khoảng 483 chỉ để lại khoảng 17 request dự phòng, vì vậy chưa thể bảo đảm hoàn tất bằng một key. Mức **800 request cho cả chiến dịch E lần đầu** là dự toán có dự phòng, không phải quota hiện có hoặc điều kiện phải đáp ứng trước khi bắt đầu. Phiên cập nhật tài liệu này chưa gọi provider ứng dụng.

| Dự phòng | Phép tính | Ý nghĩa |
|---|---|---|
| Mốc lịch sử thêm 30% | 95 × 5,08 × 1,30 ≈ 628 | Dao động và một phần retry |
| Thêm 15 lượt làm rõ, trung bình 6 request/lượt, thêm 20% | (95 + 15) × 6 × 1,20 = 792 | Cơ sở đề xuất 800 |
| Một vòng đo bổ sung | 80 × 5,08 ≈ 407 | Tính thêm, chưa gồm smoke lại/làm rõ/retry |
| C03 thuộc F | 150 × 5,08 = 762 | Tính riêng, ngoài ngân sách E |

Mười lăm lượt làm rõ là giả định ngân sách, không phải số chắc chắn hoặc thay đổi hợp đồng tối đa hai lượt bổ sung mỗi ca. Chi phí có thể vượt dự kiến. Mốc dự toán 800 chưa được đặt thành trần chiến dịch đã duyệt. Nếu cần thêm quota, báo số đã dùng và phần còn lại để người dùng bổ sung key, không tự cắt bớt ca hoặc đổi tiêu chí chấm.

Với key hiện tại, cảnh báo tại **400/500 request**, kiểm ngân sách trước mọi request kể cả retry và dừng dispatch khi bộ đếm đạt 500 hoặc provider báo hết quota sớm hơn. Đối chiếu số còn lại do provider cung cấp nếu có vì key có thể được dùng ngoài runner. Sau smoke tính lại bằng `R_E = R_smoke + 30 × r_BA + 50 × r_SQL + R_làm_rõ + R_retry_phát_sinh + R_khôi_phục`. Nếu trung bình đã gồm retry, không cộng cùng retry lần thứ hai.

### Hết quota, bổ sung key và tiếp tục

1. Ngay khi xác nhận hết quota, ngừng gửi request mới và retry bằng key đó. Ghi journal, ledger và checkpoint bền vững, giữ nguyên output đã có. Tác vụ đang chạy cần được thu trạng thái, không bỏ mất bằng chứng.
2. Báo người dùng ngay trong phiên làm việc, gồm thông báo hết quota đã lọc secrets, request đã dùng, số ca hoàn tất/còn lại, ca hoặc chuỗi đang dở và vị trí checkpoint. Nêu rõ cần bổ sung API key mới để chạy tiếp. Không đợi chạy xong cả bộ mới báo.
3. Người dùng cập nhật key qua cấu hình cục bộ đang dùng. Không yêu cầu dán key vào chat hoặc ghi key vào Git, manifest hay log. Ghi một mã thế hệ cấu hình không chứa secret và quota mới do người dùng xác nhận.
4. Nạp lại client/worker cần thiết để nhận key mới. Giữ nguyên model, prompt, scorer, warehouse, ngày tham chiếu và phiên bản code. Bộ đếm theo key mới bắt đầu với quota mới, tổng request toàn chiến dịch tiếp tục cộng dồn. Đổi key không tự tạo lượt đo mới nếu các điều kiện thí nghiệm vẫn khớp.
5. Tiếp tục từ ca hoặc bước chưa hoàn tất khi state cho phép. Không chạy lại ca đã hoàn thành. Nếu worker mới không phục hồi được hội thoại, chạy lại tối thiểu phần cha cần thiết trong cùng chuỗi, đánh dấu phục hồi và tính toàn bộ request phát sinh. Giữ lần bị gián đoạn và verdict lỗi gốc, công bố kết quả phục hồi riêng theo chính sách scoring đã khóa, không chọn điểm cao hơn.
6. Nếu key mới vẫn báo hết quota, lưu trạng thái và báo lại, không tự luân phiên nhiều key hoặc retry liên tục. Resume phải được kiểm thử bằng mock trước live, gồm lỗi quota giữa một ca và giữa hai lượt của chuỗi.

Để hoàn tất sớm, làm xong sửa lỗi AOV, kiểm thử runner/ledger và oracle ngoại tuyến trước khi dùng quota. Chạy smoke một lần trên bản ổn định, sau đó ưu tiên BA30 rồi SQL50 theo kế hoạch. Chấm lại capture và sinh báo cáo ngoại tuyến. Chỉ chạy lại khi có sửa đổi, thất bại cần phục hồi hoặc thiếu bằng chứng cụ thể. Giữ đủ 95 lượt ban đầu và tiêu chí đã khóa.

Theo dõi model chính/phụ riêng. QueryBudget giới hạn SQL/nhiệm vụ không thay giới hạn request provider. Chi phí reviewer code, embedding hoặc dịch vụ khác báo riêng nếu phát sinh. Ước tính này chỉ tính model ứng dụng phục vụ benchmark.

Tiền dự kiến bằng tổng token input/output theo từng model nhân đơn giá tương ứng, xét cached input và usage khác khi có. Chưa nêu tiền cố định khi chưa khóa model, đơn giá và token smoke.

## 11. Hồ sơ và lịch dự kiến

```text
docs/evaluations/benchmark-runs/<run-id>/
  RUN_MANIFEST.json
  INPUT_VALIDATION.json
  REGRESSION_REPORT.md
  SCORER_LOCK.json
  smoke/
  ba30/
  sql50/
  REQUEST_LEDGER.jsonl
  REQUEST_SUMMARY.json
  cases.csv
  comparison.csv
  ORACLE_AND_EVALUATOR_LIMITATIONS.md
  REVIEW.md
  PHASE_E_COMPLETION_REPORT.md
```

Raw trace ở vùng bằng chứng được kiểm soát. Báo cáo tham chiếu bằng ID/đường dẫn đã lọc dữ liệu. Evaluation có thể bị Git bỏ qua, cần commit công cụ/test và bản tóm tắt không nhạy cảm vào đường dẫn được theo dõi, nêu cách tái lập. Không force-add toàn bộ trace.

E0–E2 dự kiến 0,5–1 ngày nếu còn thiếu ledger hoặc phục hồi. E3–E6 dự kiến 0,5–1 ngày tùy quota, latency và chấm/review. Một vòng sửa bổ sung có thể thêm 0,5–1 ngày. Cập nhật sau smoke.

Trình tự là kiểm đầu vào, hoàn thiện công cụ offline, hồi quy, smoke 15 lượt, khóa phiên bản, đo 30 + 50, chấm và review. Dừng sau báo cáo E. Chưa chạy F, chưa mở holdout và chưa triển khai production theo tài liệu này.
