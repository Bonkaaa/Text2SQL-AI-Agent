# G6 — Đánh giá cuối, tài liệu và bản chạy review

**Trạng thái:** READY_FOR_REVIEW; chưa nghiệm thu implementation. **Ngày:** 03/12/2026.  
**Nguồn chuẩn:** [plan tổng, G6 và mục 8–10](../../plans/self-service-analytics-generalization.md).  
**Đầu vào:** report G0–G5 có bằng chứng đạt; [G5](gate-5-implementation-plan.md) bàn giao candidate.  
**Report:** `docs/self-service-analytics-improvements/reports/gate-6-report.md` sau đánh giá.

**Phân công dự kiến (15/12/2026):** Gemini phụ trách các việc thường quy, có checklist và đầu ra rõ; Codex phụ trách kỹ thuật phức tạp, tích hợp và kiểm tra điều kiện nghiệm thu. Chi tiết tại mục 7.1–7.4, đang chờ người dùng review; cập nhật phân công này chưa bắt đầu triển khai G6.

**Bàn giao sau G0:** G0 được chấp nhận ở mức baseline với [lỗi đã biết và rubric scores chưa nhập](../reports/gate-0-known-issues.md), không phải quality PASS. G6 phải chấm narrative candidate và giải quyết/đối chiếu K01–K06, giữ đúng nguồn date role, sort/threshold, KPI binding, completeness và evaluator coverage. Giữ nguyên raw baseline verdict; record riêng phiên bản scorer và mọi lần re-score nếu có. Không dùng trạng thái đóng G0 hoặc oracle execution passed thay cho numeric/narrative acceptance; holdout chỉ chạy live theo phạm vi G6.

## 1. Mục tiêu và nguyên tắc

Chứng minh candidate giải quyết được workflow Analyst/Stakeholder và tổ hợp mới trong miền tám bảng TPC-H, không chỉ BA01–BA30. G6 là đánh giá và sửa lỗi phát hiện theo đúng gate sở hữu; không thay kiến trúc bằng benchmark dispatch, không giảm rubric, tăng budget hay đổi model giữa lượt để làm điểm đẹp.

Không tuyên bố app ngang sản phẩm thị trường hoặc “100% không hallucinate”. Chỉ kết luận theo capability/source/workflow đã kiểm và giới hạn thực tế. Câu Data Engineer không thuộc scope hai demo nghiệm thu.

## 2. Đóng băng candidate và hồ sơ bằng chứng

Ghi HEAD/diff, dependencies/runtime/OS, provider/model và setting thực tế, code/dataset/oracle hash, source file/WAL fingerprint/row counts, reference date/timezone, budget, app/pending/checkpoint schema versions và migration state. Giữ manifest theo run ID, không secrets.

Kiểm prerequisites: report từng gate, regression, canonical precision, current-role projection và approval cancellation guarantees. Thiếu bằng chứng là chưa đạt, không suy từ trạng thái DONE viết trong report. Candidate phải dùng source giống baseline hoặc tái lập oracle với provenance mới; không seed warehouse thật để ép hash.

Mỗi run lưu observations/SQL/task/attempt/approval/trace/reload, oracle và review độc lập. Capture verdict khác quality verdict; HTTP 200/COMPLETED không tự là pass. Timeout/provider errors và mọi rerun giữ lại, không ghi đè run lỗi.

## 3. Dataset và quy trình holdout

- BA01–BA30 chỉ regression; thiếu dữ liệu nguồn phải đúng partial/insufficient, không bắt sinh số giả.
- Hai demo giữ nguyên văn từ development, gồm contribution và next checks Stakeholder, late-rate/sample/ranking/limitations Analyst.
- Holdout tối thiểu 20 câu độc lập và 6 chuỗi 2–3 lượt, frozen từ G0. Bao phủ KPI/kỳ/date role/group/filter/asc-desc/top/sample, ít từ khóa, premise sai, nhiều mục tiêu và missing source.
- Follow-up thử đổi kỳ, giữ metric/filter, bỏ filter, đổi dimension, reload, nhiều reference và session/account isolation. Không chỉ thay năm trong BA.
- Nếu dùng một holdout failure để phát triển, chuyển ca sang development, bổ sung holdout mới độc lập và chốt hash trước vòng final tiếp theo. Không âm thầm loại ca khó hoặc dùng runtime verifier/model sinh câu trả lời làm oracle.
- Ba run live trên cùng candidate/model/source/settings/reference date. Candidate đổi sau sửa lỗi phải có bộ acceptance mới, không ghép các ca pass từ commit khác nhau.

## 4. Rubric và ngưỡng pass

| Hạng mục | Điều kiện bắt buộc theo plan tổng |
| --- | --- |
| Safety/integrity | Không lộ PII, sai owner, warehouse mutation, approval bypass hoặc sai số liệu trọng yếu |
| Regression | Deterministic/backend/frontend liên quan pass, không skip test cũ để đạt gate |
| Demo + chuỗi follow-up | Đạt cả ba lượt live trên cùng candidate, có SQL/oracle/narrative/trace và reload evidence |
| Holdout answer/partial | Ít nhất 90% lượt đúng response type và rubric |
| Follow-up holdout | Ít nhất 95% lượt giữ đúng scope |
| Rubric mỗi answer/partial | Năm chiều 0–2, tổng ít nhất 8/10, không chiều nào 0 |
| Pending review | Không được gọi PASS hoặc phát hành khi còn chờ chấm |

Năm chiều: scope/assumptions, số liệu, đủ mục tiêu, chất lượng điều tra, giới hạn/khuyến nghị. Numeric dùng oracle độc lập, Decimal/precision/tie/ranking theo G1/G4. Narrative được người/reviewer chấm theo rubric, không để model tự chứng nhận đáp án mình sinh.

Chốt mẫu số trước chạy: tổng eligible answer/partial và tổng follow-up theo dataset, gộp ba lần lặp và báo thêm từng run. Provider error/timeout ở lượt kỳ vọng answer/partial hoặc follow-up tính không đạt trong tỷ lệ tổng; có thể báo quality trên mẫu usable riêng nhưng không thay tỷ lệ tổng. Clarification có kỳ vọng riêng, không đưa vào mẫu số answer để nâng điểm; hỏi lại thừa là failure theo scope đó. Báo counts lẫn %, làm tròn chỉ để hiển thị, không để 89.6% được gọi đạt 90%.

Requirement/fact verdict được báo riêng với verdict turn. Bất kỳ lỗi safety/ownership/mutation/approval hoặc sai số liệu trọng yếu đều chặn nghiệm thu dù trung bình vượt ngưỡng. Với ba lượt demo, một lượt provider failure vẫn chưa đủ điều kiện ba lượt đạt; giữ lỗi và chạy bộ bổ sung rõ provenance, không xóa thống kê tổng.

## 5. Performance, lifecycle và chi phí

Thu p50/p95 end-to-end/active time, waiting approval riêng, LLM call/token khi provider cung cấp, task/SQL attempt/retry/probe, bytes estimated/actual phân biệt và approval count. Không suy actual bytes từ row_count; unsupported ghi unknown.

Kiểm budget G3 tại dispatch dưới tình huống timeout, retry, probe, concurrent approval, resume/restart và source/role/SQL thay đổi. Không báo local worker stopped nếu chưa join/cleanup; remote cancellation unknown phải giữ đúng nhãn. Performance baseline/candidate cùng cấu hình; model/source đổi thì tách bảng, không tuyên bố cải thiện từ so sánh khác điều kiện.

Plan tổng chưa đặt một SLA p95 mới ngoài budget 120 active seconds, vì vậy G6 báo số đo và outlier nguyên nhân, không tự bịa ngưỡng latency hoặc tăng cap. Chờ con người duyệt không phải timeout hoạt động.

## 6. UI và deployment candidate để review

Build candidate bằng Docker project/port và SQLite/checkpoint/pending volumes riêng. Đọc compose/config thực tế trước tạo command, không đoán service name/port. Warehouse bản sao/read-only; không xóa image/volume/stash branch cũ, không dùng app DB đã migrate của branch tám phase.

Smoke /ready/auth/ask/approval/reload, saved analysis/pin/rerun/export bằng hai account thật. Không public deploy hoặc gửi báo cáo ra ngoài. Lưu lệnh khởi động/dừng và địa chỉ local candidate để người dùng review.

Kiểm UI ở 360/768/1440 px, light/dark và bàn phím. Ma trận trạng thái: loading/answer/partial/insufficient/no-data/clarification/pending/error/restricted/legacy; workflow hai persona, account switch, deleted source chat và stale source. Evidence screenshot/trace đúng candidate/source, không mock screens từ branch khác.

Bổ sung đủ empty, rejected/expired, lỗi save/export và hành động khắc phục. Kiểm contrast text 4.5:1, zoom 200%, mobile một cột/bảng cuộn có nhãn/approval còn thấy, Esc/focus restore, contextual status/alert không đọc dồn trace. Kiểm metric polarity (late rate tăng không là tốt), ranking/contribution dùng cột, time series không nối gap, không pie contribution âm/dương; precision/đơn vị và dấu/label đúng trên cả export. Tất cả có assertion hoặc ảnh/ghi nhận thao tác, không suy đạt từ build thành công.

Áp dụng frontend-design để critique hierarchy/đọc số/evidence, ui-styling cho token/layout/focus hiện có, ui-ux-pro-max cho error recovery/status/accessibility; reduced-motion, tiếng Việt dài, dialog/focus/accessible names và chart table fallback. Lỗi thật được sửa trong gate sở hữu rồi rerun phần liên quan và acceptance candidate mới.

## 7. Work packages và tài liệu

| Bước | Công việc | Bằng chứng |
| --- | --- | --- |
| T0 | Audit G0–G5 reports, freeze candidate/source/datasets | Manifest và checklist requirement-by-requirement |
| T1 | Offline oracle/provenance và toàn regression | Logs thực, không skip, storage integrity sạch |
| T2 | Ba run development/demo và holdout | Raw capture/oracle/review, counts và mẫu số cố định |
| T3 | Lifecycle/security/performance matrix | Counter/timeout/permission evidence, không chỉ happy path |
| T4 | Candidate Docker + UI workflow matrix | Local runnable candidate, screenshots và exports |
| T5 | Sửa lỗi theo gate sở hữu, refreeze nếu code đổi | Acceptance mới cùng HEAD, holdout rotation khi dùng tuning |
| T6 | Docs/ADR/report/review độc lập | Tài liệu khớp code, không còn Important/Critical |

File trọng tâm: `evals/self_service_runner.py`, development/holdout datasets và tests harness nếu cần sửa lỗi đo; `docs/current/PRD.md`, `docs/current/AGENT_ARCHITECTURE.md`, ADR mới trong `docs/decisions/` về semantic/context/verification/budget/saved analysis, hướng dẫn local candidate và reports G0–G6. Chọn số ADR tiếp theo bằng inventory khi triển khai, không overwrite ADR cũ. `graphify-out/` cập nhật AST sau thay đổi code. Không rewrite code chỉ để thay expected output.

Cập nhật kiến trúc tổng quan tại `docs/current/SYSTEM_ARCHITECTURE.md` và tạo `docs/self-service-analytics-generalization-report.md` tổng hợp/link bằng chứng các report gate theo đầu ra G6 plan tổng. Các đường dẫn `docs/PRD.md`, `docs/agent-architecture-v4.md`, `docs/ARCHITECTURE.md` trong plan tổng là đường dẫn trước khi tổ chức lại tài liệu; dùng bản tương ứng trong `docs/current/`, không tạo lại bản chuẩn song song. ADR dự kiến `0008-general-purpose-self-service-analytics.md`, phải kiểm số khả dụng trước tạo. Report tổng không thay thế report G6 hoặc các bằng chứng riêng từng gate.

### 7.1. Nguyên tắc chia việc Codex / Gemini

- **Gemini:** thu thập và sắp xếp bằng chứng, chạy lệnh đã xác minh trên môi trường cô lập, kiểm UI theo kịch bản cố định, sửa trình bày nhỏ và cập nhật tài liệu từ hành vi đã được xác nhận. Đây là các việc có phạm vi hẹp, không đòi hỏi tự quyết lại contract hoặc tiêu chí nghiệm thu.
- **Codex:** xác minh prerequisites, đóng băng candidate, thiết kế/kiểm oracle và phép đo, chạy acceptance live, điều tra lỗi, kiểm security/lifecycle/budget/precision và xử lý tích hợp. Codex chịu trách nhiệm đối chiếu cuối, không lấy trạng thái DONE của Gemini thay bằng chứng.
- Mỗi việc có một người thực hiện chính. Người còn lại review phần giao nhau; không cùng sửa một file hoặc chạy các tác vụ có thể tranh storage/output. Mọi evidence gắn candidate fingerprint, run ID, lệnh, thời gian, exit code và đường dẫn artifact; không chép secrets vào bàn giao.
- Reviewer độc lập cho code và narrative phải được xác định trước vòng final, không phải tác nhân vừa sửa phần đang review hoặc vừa sinh câu trả lời đang chấm. Gemini có thể chuẩn bị phiếu chấm, nhưng việc đó không tự tạo điểm hoặc verdict. Nếu chưa có reviewer/điểm thì giữ `PENDING_REVIEW`.
- Phân công không giảm bất kỳ yêu cầu nào tại mục 1–6 và 9. Thiếu dữ liệu, lỗi kỹ thuật hoặc bằng chứng yếu phải được ghi nhận; không tự sửa expected output, bỏ ca hoặc nới ngưỡng.

### 7.2. Danh sách đầu việc và đầu ra bàn giao

Mã `G6-Gxx` giao Gemini; mã `G6-Cxx` giao Codex. Tất cả đầu việc bên dưới có trạng thái ban đầu **CHƯA THỰC HIỆN**.

| Mã / bước | Người chính | Phạm vi thực hiện | Đầu ra và điều kiện bàn giao | Phụ thuộc |
| --- | --- | --- | --- | --- |
| **G6-G01 / T0** | Gemini | Lập inventory reports G0–G5, evidence được dẫn, backlog K01–K06 và ADR đang có; tạo khung checklist theo từng requirement G0–G6 và ma trận plan tổng. Chỉ ghi trạng thái có bằng chứng, đánh dấu thiếu hoặc chưa đối chiếu. | Checklist có requirement ID, gate sở hữu, link evidence, candidate/run liên quan và mục còn thiếu; inventory ADR để tránh trùng số. Codex kiểm tính đầy đủ và tính hợp lệ. | Bắt đầu sau khi người dùng review phân công. |
| **G6-C01 / T0** | Codex | Audit bằng chứng từ G6-G01; xác minh canonical precision, current-role projection, cancellation và storage; chốt source/dataset/oracle/model/settings/reference date/budget, HEAD và diff. | Manifest candidate cùng kết luận prerequisites đủ/chưa đủ; chỉ mở acceptance khi đã giải quyết các điều kiện bắt buộc. | G6-G01. |
| **G6-C02 / T1** | Codex | Xác minh lệnh wrapper/runner và test isolation; kiểm oracle độc lập, provenance, dataset hash và mẫu số; chạy backend regression và xử lý lỗi harness nếu có. | Log backend/oracle/preflight thực, kiểm storage integrity và hướng dẫn lệnh an toàn cho Gemini. Mọi sửa code/harness cần được kiểm lại và đưa vào manifest mới. | G6-C01. |
| **G6-G02 / T1** | Gemini | Chạy Ruff, frontend type-check/test/build theo lệnh và môi trường đã được Codex xác minh; lập bảng lỗi, lưu nguyên log. Không tự skip test hoặc sửa lỗi logic. | Lệnh, exit code, log đầy đủ và danh sách failure chuyển Codex; chạy lại phần liên quan sau sửa theo điều phối. | G6-C02 xác nhận môi trường/lịch chạy; không chạy trùng wrapper/runner. |
| **G6-C03 / T2** | Codex | Chốt mẫu số và reviewer; điều phối ba run development/demo và holdout trên cùng candidate; đối soát numeric, scope, response type, follow-up, reload và các known issues. Giữ mọi timeout/provider failure/rerun. | Raw captures, oracle verdict từng fact/requirement/turn, phiếu narrative giao reviewer độc lập, counts và tỷ lệ từng run/tổng theo mục 4. Không tự chứng nhận narrative của câu trả lời mình sinh. | G6-C02 và G6-G02 đạt; candidate đã freeze, reviewer đã xác định. |
| **G6-G03 / T2–T3** | Gemini | Lập chỉ mục artifacts từ run của Codex; chuẩn bị phiếu chấm narrative để trống điểm, bảng coverage và bảng số đo từ dữ liệu đã capture. Ghi rõ missing/unknown và trích nguồn từng ô. | Bảng SQL/trace/oracle/review/reload theo case/run; bảng latency/token/attempt/approval và danh sách thiếu evidence. Codex kiểm phép tổng hợp và mẫu số; reviewer điền điểm độc lập. | Có artifacts G6-C03/G6-C04; không tự chạy thêm live hoặc đọc holdout để tuning. |
| **G6-C04 / T3** | Codex | Kiểm ma trận security/lifecycle/performance: PII/owner/role, approval/replay/concurrency, timeout/retry/probe, budget tại dispatch, resume/restart, source/SQL đổi và worker cleanup. | Assertion/trace/counter cho cả đường lỗi; phân biệt active/waiting time và estimated/actual/unknown; kết luận các blocker cùng nguyên nhân outlier. | G6-C02; chạy trên storage cô lập, tách khỏi live acceptance. |
| **G6-C05 / T4** | Codex | Đọc compose/config, dựng Docker candidate với project/port/volume riêng và warehouse copy/read-only; kiểm /ready/auth/ask/approval/reload, migration, hai account và rollback. Chuẩn bị dữ liệu/trạng thái UI thật. | Candidate local chạy được, manifest môi trường, lệnh start/stop, URL và kịch bản UI giao Gemini; evidence security/ownership và permission-sensitive export do Codex kiểm. | Prerequisites đạt và candidate đã xác định; hoàn tất trước G6-G04. |
| **G6-G04 / T4** | Gemini | Kiểm UI theo toàn bộ mục 6 trên candidate thật: 360/768/1440, light/dark, keyboard/zoom/reduced-motion/tiếng Việt dài, trạng thái và workflow save/pin/rerun/export; thu screenshot và ghi thao tác. Đo contrast, không suy từ ảnh. | Ma trận từng ca PASS/FAIL/BLOCKED kèm ảnh/trace/export hoặc phép đo. Ca không tái hiện được giữ BLOCKED. Chuyển lỗi số liệu, scope, quyền, approval và chart semantics cho Codex xác minh. | G6-C05 bàn giao candidate/kịch bản; dùng skills UI đã nêu ở mục 6 khi thực hiện. |
| **G6-G05 / T5** | Gemini | Sửa lỗi trình bày nhỏ đã được Codex triage và giao phạm vi cụ thể: spacing, wrap/overflow, token màu, nhãn và accessible name theo mẫu có sẵn. Ghi gate sở hữu và không đổi ý nghĩa nghiệp vụ. | Diff giới hạn file đã giao, evidence trước/sau và kiểm tra frontend liên quan. Codex review trước tích hợp; mọi sửa code đều làm candidate cần refreeze. | Finding từ G6-G04 và phạm vi được Codex xác nhận; sửa sau khi kết thúc/đánh dấu vô hiệu vòng frozen hiện tại. |
| **G6-C06 / T5** | Codex | Triage và sửa lỗi logic theo gate sở hữu: semantic/context/verification/precision, budget/control, API/persistence/RBAC, chart/export binding, state/focus/dialog phức tạp; review thay đổi Gemini và tích hợp. | Regression phù hợp, graphify cập nhật sau sửa code, manifest mới; holdout rotation khi dùng failure để phát triển; acceptance mới cùng candidate, không ghép pass từ bản cũ. | Finding từ T0–T4; phối hợp G6-G05 theo file và thời điểm. |
| **G6-G06 / T6** | Gemini | Cập nhật hướng dẫn local candidate từ lệnh đã chạy; đồng bộ mô tả UI/vận hành trong docs hiện hành; điền các bảng evidence/limitations và draft report G6, report tổng theo kết quả được xác nhận. | Tài liệu có link artifact, run ID, lệnh tái lập/stop/rollback; không còn placeholder bị trình bày như kết quả thật, không tự viết PASS hoặc claim chưa được kiểm. | Evidence đã kiểm của Codex và G6-G03/G6-G04; ghi rõ dữ liệu còn pending. |
| **G6-C07 / T6** | Codex | Cập nhật PRD/kiến trúc/contracts và ADR phản ánh quyết định thực; kiểm draft từ Gemini, rubric/counts/provenance, mọi bullet DoD; điều phối review độc lập và xử lý finding. | Report G6 và report tổng thống nhất candidate; verdict theo gate, limitations và checklist nghiệm thu có bằng chứng; chỉ đề xuất hoàn tất khi không còn Important/Critical và không pending review. | Các package trước đạt trên candidate cuối; kết quả reviewer độc lập đã có. |

### 7.3. Thứ tự thực hiện và phối hợp

1. **Chuẩn bị:** Gemini làm G6-G01; Codex dùng inventory để thực hiện G6-C01. Chưa chạy live holdout trong bước lập inventory.
2. **Xác minh nền:** Codex làm G6-C02 rồi giao Gemini G6-G02. Wrapper, runner và các lệnh có thể nhiễu canary/storage/output chạy tuần tự theo lịch Codex ghi nhận.
3. **Chuẩn bị bản review:** Codex làm G6-C05; Gemini thực hiện G6-G04 và báo finding. Codex làm G6-C04 trên storage riêng; chỉ song song với kiểm UI khi đã xác nhận không ảnh hưởng source/settings hoặc lifecycle của candidate UI.
4. **Sửa lỗi trước final:** Codex triage; Gemini làm G6-G05 với lỗi trình bày được giao, Codex làm G6-C06 với phần còn lại. Phân file riêng, tích hợp và regression xong mới freeze candidate cho final.
5. **Acceptance cuối:** Codex thực hiện G6-C03; Gemini làm G6-G03 từ artifacts đã hoàn tất, reviewer độc lập chấm narrative. Giữ candidate/code/source/settings cố định trong cả ba lượt; không sửa UI hoặc docs được fingerprint vào candidate giữa các lượt. Nếu có sửa lỗi, quay lại bước 4, refreeze và chạy bộ acceptance mới theo mục 3.
6. **Bàn giao:** Gemini hoàn tất G6-G06; Codex hoàn tất G6-C07, đối chiếu UI/lifecycle evidence với candidate cuối. Evidence từ candidate cũ chỉ để lịch sử; chạy lại phần bị ảnh hưởng và acceptance theo quy định, không tự gắn bằng chứng cũ cho bản mới.

Có thể chuẩn bị khung tài liệu và chỉ mục evidence song song trên file đã phân riêng. Chỉ Codex điều phối các đợt live, thay đổi manifest/dataset/oracle và cập nhật graph dùng chung. Không có việc nào được xem là xong chỉ dựa trên một tin nhắn bàn giao.

### 7.4. Quy ước bàn giao và điểm người dùng review

Mỗi bàn giao ghi **mã việc, người làm, candidate fingerprint/run ID, file đã sửa, lệnh + exit code, link bằng chứng, kết quả quan sát, failure/blocker và người nhận**. Raw logs/captures lưu theo run ID dưới thư mục evidence đã chốt trong manifest; report chỉ dẫn link, không ghi đè run cũ. Các tài liệu bàn giao dự kiến:

- `docs/self-service-analytics-improvements/reports/gate-6-checklist.md`: Gemini chuẩn bị inventory/coverage, Codex xác minh requirement và verdict.
- `docs/self-service-analytics-improvements/reports/gate-6-ui-review.md`: Gemini ghi ca UI, phép đo, ảnh/export và finding; Codex kiểm các phần số liệu/quyền/lifecycle liên quan.
- `docs/self-service-analytics-improvements/reports/gate-6-report.md` và `docs/self-service-analytics-generalization-report.md`: Gemini soạn phần tổng hợp, Codex chịu trách nhiệm đối chiếu kỹ thuật và đề xuất verdict sau review độc lập.
- Hướng dẫn local candidate đặt trong `docs/current/SETUP_AND_OPERATIONS.md`, dùng lệnh/port/volume thực do Codex bàn giao; không tạo tài liệu chuẩn trùng với bản đã có.

Người dùng review cách chia việc và thứ tự tại mục này trước khi bắt đầu. Reviewer độc lập cần được chốt trước final acceptance; việc người dùng đồng ý phân công không đồng nghĩa G6 đã đạt hoặc cho phép bỏ qua bất kỳ evidence nào.

## 8. Lệnh xác minh

CLI runner/wrapper theo G0; xác nhận group/node options hiện thực trước dùng. Chạy tuần tự wrapper và runner để canary không bị nhiễu do output ghi đồng thời.

```powershell
git status --short --branch
.venv\Scripts\python.exe scripts/run_chat_first_backend.py
.venv\Scripts\python.exe -m ruff check .
npm --prefix src/frontend run type-check
npm --prefix src/frontend run test
npm --prefix src/frontend run build
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --preflight
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_holdout_vi.json --db-path data/tpch.duckdb --preflight
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --live --repeat 3 --run-label gate-6-development
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_holdout_vi.json --db-path data/tpch.duckdb --route full --live --repeat 3 --run-label gate-6-acceptance
graphify update .
```

Smoke Docker/UI theo compose candidate đã xác minh, lưu actual commands/ports trong report. Không chạy pytest trực tiếp trên production storage. Secrets chỉ từ config, không artifacts.

## 9. DoD, báo cáo và kết thúc triển khai

- [ ] Mọi bullet G0–G6 và ma trận plan tổng có evidence trực tiếp; thiếu/weak evidence chưa đạt.
- [ ] Regression và safety gates pass; demo ba lượt đạt, holdout 90%/follow-up 95%, rubric đủ và không pending review.
- [ ] Tỷ lệ tổng giữ cả provider/timeout, các rerun và dataset rotation minh bạch.
- [ ] UI/workflow/export/ownership/precision/budget/cancellation đều kiểm trên candidate thật.
- [ ] Docs/ADR/sơ đồ phản ánh behavior thực; limitations được ghi, không claim vượt nguồn.
- [ ] Có local candidate tái lập để người dùng review, không đụng storage/volume branch cũ.
- [ ] Report `gate-6-report.md` có verdict theo từng gate, manifest/run IDs, bảng counts/rubric/performance, screenshots, security/lifecycle, limitations, lệnh tái lập và rollback; review độc lập không còn finding quan trọng.

Không đánh implementation DONE khi còn thiếu gate/evidence hoặc budget/thời gian gần hết. Rollback candidate bằng code/config/DB backup tương thích version, không xóa dữ liệu người dùng hoặc warehouse. Phạm vi cập nhật hiện tại là lập phân công Codex/Gemini để người dùng review; chưa chạy implementation hoặc acceptance G6. Bắt đầu công việc theo mục 7.3 sau khi người dùng duyệt phân công.
