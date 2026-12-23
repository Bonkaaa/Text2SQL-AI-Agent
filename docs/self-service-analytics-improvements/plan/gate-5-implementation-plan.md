# G5 — Trải nghiệm phân tích, lưu kết quả và briefing

**Trạng thái:** Năm đợt đã hoàn tất. Gate 5 DONE / APPROVE theo [review C5 vòng 5](../reports/gate-5-batch-5-code-review-round-5.md) và [báo cáo nghiệm thu](../reports/gate-5-report.md), trong phạm vi và giới hạn đã ghi. **Cập nhật 15/12/2026.**

**Nguồn chuẩn:** [plan tổng, G5 và mục 6/4.4](../../plans/self-service-analytics-generalization.md).

**Đầu vào:** [G4](gate-4-implementation-plan.md) đạt, có facts/verification/response types; G2 context và G3 budget.

**Report:** `docs/self-service-analytics-improvements/reports/gate-5-report.md` sau thực hiện.

**Cập nhật phân công — 13/12/2026:** chia G5 thành các gói Gemini/Codex tại mục 7, giữ nguyên phạm vi và tiêu chí nghiệm thu. Codex đã hoàn thành đợt 1 (C0–C2, [handoff đợt 1](../reports/gate-5-batch-1-handoff.md)) và đợt 3 (C3–C4, [handoff đợt 3](../reports/gate-5-batch-3-handoff.md)); Gemini đã hoàn thành đợt 2 (G5-G1 → G5-G2, [handoff đợt 2](../reports/gate-5-batch-2-handoff.md)) và đợt 4 (G5-G3 → G5-G4, [handoff đợt 4](../reports/gate-5-batch-4-handoff.md)). Plan chỉ ghi trạng thái từng batch; chưa kết luận toàn Gate 5 đạt.

**Bàn giao sau G0:** acceptance K01/K06 trong [handoff](../reports/gate-0-known-issues.md) yêu cầu chat/KPI/chart/table/saved/reload/export cùng dùng source binding và scope/provenance từ G4. Không tạo KPI bằng dòng đầu hoặc giá trị số bất kỳ; nhãn kỳ/rank/đơn vị phải khớp giá trị nguồn, không dựa riêng vào title LLM. Dữ liệu thiếu/mơ hồ hiển thị giới hạn hoặc partial. DEV-01/02 là regression evidence; có biến thể thứ tự dòng/cột, nhiều kỳ/filter và stale artifact. G5 đã nghiệm thu trong phạm vi báo cáo, ngoại lệ integration R8 ghi tại §7.4.

## 1. Mục tiêu và phạm vi

Analyst hoàn thành hỏi → kiểm SQL → đổi scope → CSV; Stakeholder hoàn thành so sánh → contribution → next checks → lưu → mở lại → briefing. Số liệu/cảnh báo thống nhất giữa chat, report, KPI và export. Trang `/dashboard` tiếp tục là telemetry Admin; `/overview` là KPI cá nhân đã ghim.

Không dashboard builder, public link, chia sẻ chéo tài khoản, lịch gửi báo cáo, background refresh hoặc warehouse mới. Không redesign toàn app. Mở report/export không chạy SQL; rerun là turn mới có chủ đích qua pipeline/budget.

Kiểm report G4 và baseline UI/package scripts trước triển khai; candidate dùng app storage riêng. Không gọi report G4 DONE chỉ vì đã có plan.

## 2. Contract SavedAnalysis và API

Thêm một bảng `SavedAnalysis`: ID, owner, title, source conversation/turn, schema version, canonical snapshot đã projection lúc lưu, pinned, created/updated timestamps. Snapshot giữ facts/context/verification/assumptions/limitations/source timestamp và artifact lineage; không lấy rows từ browser. Giữ SavedQuery legacy.

Snapshot bất biến; PATCH không sửa fact/rows/scope. Source conversation/turn nullable hoặc ID lưu vết, không cascade xóa snapshot khi xóa chat. Migration bổ sung nullable/default, lặp lại an toàn; backup candidate app storage trước upgrade, không migrate DB branch cũ.

| Endpoint | Input và hành vi |
| --- | --- |
| POST `/api/v1/analyses` | conversation_id, turn_id, title; backend kiểm owner, đọc terminal answer/partial có dữ liệu hợp lệ và current-role projection rồi tạo snapshot |
| GET `/analyses` | Chỉ danh sách owner, pagination và pinned filter; không chạy warehouse |
| GET `/analyses/{id}` | Current-role projection, version/source label; không tự refresh |
| PATCH `/analyses/{id}` | Chỉ title/pinned, validate length/type; không mutate snapshot |
| DELETE `/analyses/{id}` | Owner-only, không xóa chat hoặc warehouse |
| POST `/query/ask` mở rộng | reference_analysis_id optional; không nhận đồng thời turn reference và analysis reference mâu thuẫn |

Admin không mặc nhiên là owner report người khác. In-flight/pending/error turn không được lưu như báo cáo hoàn chỉnh. Partial được lưu nếu phần dữ liệu hợp lệ, giữ warning và requirement chưa đáp ứng; không nâng verification lúc lưu.

Rerun: backend đọc scope đã kiểm owner/role/source/catalog version như G2, tạo turn mới qua ask và Control Pipeline. Nguồn đổi phải báo stale/revalidation, không dùng fact cũ làm evidence mới. Snapshot cũ vẫn được xem/in khi quyền hiện tại cho phép dù source đã thay đổi, có nhãn nguồn/thời điểm cũ; rerun không ghi đè nó.

## 3. Projection quyền trên toàn bộ persisted results

Hoàn thiện/hợp nhất `src/utils/response_projection.py` theo mục 4.4 plan tổng, tái sử dụng phần tối thiểu G2 đã có. Không chỉ bảo vệ SavedAnalysis. Áp dụng cho conversation/message, history list/detail/Admin views, ask/approve idempotent replay, pending snapshots, SQLRun detail/decision, saved report, export và trace có nội dung kết quả.

Backend provenance lấy từ AST/Control Pipeline và owner/source/policy/artifact/SQL hash, không tin columns do model/client khai. Revalidate bằng role hiện tại từ auth user record. Một phần không chứng minh an toàn → từ chối toàn protected result gồm narrative, SQL, legacy flat fields, package/chart/table, facts/context và trace liên quan; không trả raw Message.content. Legacy thiếu provenance fail-closed với thông báo hạn chế, không đoán PII bằng regex.

Projection khi đọc/export là bản sao, không rewrite snapshot gốc hoặc làm mất canonical Decimal G1. Dữ liệu đã tải trước khi role đổi không thể thu hồi từ máy người dùng; kiểm lại ở request tiếp theo, clear state trên logout/account switch và không claim khả năng thu hồi đó.

## 4. Workspace và hỏi tiếp

Thêm `AnalysisScopeBar` và `VerificationSummary` dùng lại: KPI, period/baseline/date role, groups/filters, assumptions, source/as-of, phần đã trả lời/phần thiếu. Business label là chính; SQL/IDs nằm trong chi tiết. Không dùng màu xanh “verified” chỉ từ COMPLETED.

Action “Đổi kỳ”, “Lọc thêm”, “Phân rã theo…” tạo ask turn mới có server reference hợp lệ, không chỉ lọc dữ liệu browser. Search/sort DataTable ghi rõ chỉ tác động rows đã tải. Nút bằng chứng mở đúng artifact/SQL/attempt của fact, không SQL lượt gần nhất.

Giữ composer, draft và vị trí đọc khi loading; không tự dịch focus. Disable lặp request đúng lúc, giữ server idempotency. Trace/progress chỉ mô tả stage thực tế, không phần trăm giả. Pending/partial/no-data/insufficient/restricted/error có thông điệp và hành động khắc phục, không chỉ hiện trong trace.

Hiện trạng trước G5 là history adapter đổi PARTIAL thành ERROR. Yêu cầu sửa đã hoàn tất, giữ operation status, response_type và verification; compatible legacy fields, không coi partial hợp lệ là technical failure. Kiểm history/chat/report đều render cùng nghĩa.

## 5. Analyses, overview và export

- `/analyses`: list/filter/pin/title/delete; loading/empty/restricted states và owner isolation.
- `/analyses/[id]`: snapshot briefing, nguồn/thời điểm/giới hạn, evidence refs, rerun có chủ đích. Xóa chat nguồn không làm report mất khả năng đọc.
- `/overview`: KPI từ report cá nhân đã pin, thời điểm chạy, link nguồn/rerun. Không cộng KPI khác scope để tạo tổng và không auto-query khi mở trang.
- Briefing dùng ResultCanvas/ChartView, thêm print CSS/print-to-PDF browser; có câu trả lời, KPI, bảng/chart được chọn, contribution, assumptions, missing requirements và next checks.
- HTML export escape nội dung; CSV artifact cụ thể có encoding, header/quoting và bảo vệ spreadsheet formula injection cho ô bắt đầu `=`, `+`, `-`, `@` hoặc ký tự điều khiển liên quan. Phân biệt số typed thực với chuỗi không tin cậy; không phá số âm hợp lệ. Export chỉ lấy snapshot được current-role projection.
- Ghi số dòng/truncation/filter và source timestamp, số export khớp canonical precision G1; HTML/CSV không query bổ sung. Link trong bản xuất vẫn cần auth; không cấp public token.

## 6. Thiết kế và accessibility

Dùng frontend-design giữ bố cục theo công việc phân tích: scope → kết luận → giới hạn/thiếu → evidence, không biến thành dashboard mẫu. Dùng ui-styling giữ Tailwind/token/component hiện có, Inter/tabular numerals, số căn phải, tên nhóm căn trái; không cài shadcn hoặc font/chart library chỉ vì skill gợi ý.

Áp dụng ui-ux-pro-max cho status/error/accessibility: focus visible, thao tác bàn phím, dialog có tên/focus trap/restore, thông báo error bằng aria-live/role phù hợp, icon button có accessible name, chart có bảng/mô tả thay thế. Hỗ trợ tiếng Việt dài, locale vi/en, dark/light và reduced-motion. Critique screenshot trên dữ liệu candidate, sửa phân cấp/đọc số/contrast trước bàn giao.

Checklist cụ thể theo mục 6 plan tổng:

- Giữ token canvas/surface/text/primary/amber/green và biến dark hiện có, không hardcode màu trong component. Red chỉ lỗi/mâu thuẫn; tăng/giảm có dấu và label độc lập tốt/xấu. Late rate tăng không được tô là tốt chỉ vì dương.
- Cột cho ranking/contribution; đường cho thời gian có thứ tự; bảng cho numerator/denominator/giá trị gốc. Không nối qua kỳ thiếu dữ liệu, không pie cho contribution âm/dương. Precision/đơn vị thống nhất KPI/chart/table/export, prose khoảng 60–80 ký tự mỗi dòng.
- Mobile một cột với navigation hiện có; bảng cuộn trong vùng có nhãn, trang không tràn ngang; approval và phần thiếu vẫn nhìn thấy. Không thu nhỏ nguyên desktop.
- Đủ trạng thái empty/loading/complete/partial/insufficient/no-data/clarification/pending/rejected/expired/technical error/stale source/save failure/export failure; mỗi trạng thái có mô tả và hành động cụ thể, giữ draft/kết quả khi retry thích hợp.
- Text contrast tối thiểu 4.5:1, zoom 200%, tiếng Việt dài, reduced-motion, tabs/sort/dialog bằng bàn phím, Esc đóng và focus về trigger. Dùng dialog primitive/native đúng chuẩn, không tự viết focus trap sơ sài.
- Async dùng contextual role=status, lỗi role=alert khi phù hợp; không nhiều live regions cạnh tranh và không đọc từng event trace ra screen reader. Không thêm GSAP/font/design system hoặc API Next 16 vào app Next 14.

## 7. Work packages, phân công Gemini/Codex và bàn giao

T0–T6 giữ nguyên để đối chiếu plan tổng. `G5-C0`–`G5-C5` là gói Codex; `G5-G1`–`G5-G4` là gói Gemini. Tên gói chỉ dùng quản lý công việc, không đưa vào runtime hoặc tạo registry mới.

| Bước gốc | Thay đổi | Gói phụ trách | Bằng chứng |
| --- | --- | --- | --- |
| T0 | Kiểm G4 contracts và UI baseline, source/version fixtures | Codex C0 | Không suy runtime verified từ text |
| T1 | SavedAnalysis model/migration/API + current-role projection nền | Codex C1 | CRUD owner-only, upgrade twice, snapshot immutable |
| T2 | Hợp nhất projection mọi read/replay/trace và history statuses | Codex C2 | Downgrade/legacy không leak, PARTIAL giữ đúng |
| T3 | Scope/verification/evidence/follow-up workspace | Gemini G1 hiển thị; Codex C3 nối luồng thật | Action tạo turn/reference thật, không browser-only filter |
| T4 | Analyses detail/list, pin/overview/rerun | Gemini G2 pages/CRUD UI; Codex C3 reference/rerun | View không SQL; rerun qua G2/G3/G4 |
| T5 | Briefing/print/HTML/CSV | Codex C4 dữ liệu/export; Gemini G3 bố cục/print/nút tải | Escape/formula protection, precision/limitations nhất quán |
| T6 | Integration/UI/a11y/regression/review/report | Gemini G4 kiểm UI; Codex C5 tích hợp/nghiệm thu | Hai persona hoàn tất vòng công việc |

Backend files: `src/database/models.py`, `session.py`, `src/api/routes/analyses.py` mới, `main.py`, `src/models/analysis.py`, `src/utils/response_projection.py`, `response_assembler.py`, routes query/conversations/history/sql_runs và `resource_approval.py`.

Frontend files: app routes analyses/list/detail/overview mới, workspace/history, ResultCanvas/TurnResult/AnswerView/DataTableView/ChartView, AnalysisScopeBar/VerificationSummary mới, AppSidebar, useWorkspace, api-client, types, locales vi/en, globals.css. Không đổi thuật toán verification G4 để che lỗi UI.

### 7.1. Cơ sở phân chia theo hiện trạng trước G5

- `response_projection.py` đã có helper từ G2/G4, nhưng docstring còn để consolidation history/SQLRun/export/SavedAnalysis cho G5. Phần này cần audit toàn luồng, Codex giữ; không viết lớp RBAC riêng cho từng trang.
- `src/api/routes/history.py` hiện gộp `PARTIAL` vào `ERROR`. Sửa cả backend contract, frontend adapter/filter/count và tương thích legacy thuộc C2/C3; Gemini chỉ render trạng thái đã chuẩn hóa.
- `DataTableView.tsx` hiện tự tạo CSV từ rows trên browser, sort số chỉ nhận JavaScript `number`. Đường export và xử lý decimal string không phải việc thuần UI; Codex xử lý C3/C4 để giữ quyền, precision và artifact binding.
- Đã có ResultCanvas, AnswerView, ChartView, DataTableView, AppSidebar, token, locale và Vitest/Testing Library. Gemini tái sử dụng các phần này; không dựng dashboard/design system hoặc thêm dependency. Scripts `type-check`, `test`, `build` đã có trong package.json.

Đây là khảo sát để chia việc, không phải kết luận các đường đọc đã an toàn hoặc G5 đã đạt. C0 xác nhận lại trên checkout bắt đầu implementation.

### 7.2. Gói khó hoặc ảnh hưởng nhiều luồng — Codex

| Gói | Đầu vào | Công việc và phạm vi file chính | Điều kiện bàn giao |
| --- | --- | --- | --- |
| **G5-C0 — Chốt contract và baseline** | Người dùng duyệt plan; report G4 và code hiện hành | Kiểm dependency G4, UI baseline, candidate storage và scripts. Chốt DTO SavedAnalysis, response/error states, numeric/source/evidence selectors, props/callback cho component và typed API client. Files: models/API schemas, `types/api.ts`, `lib/api-client.ts`; fixture contract trong test hiện có hoặc test G5. | Có payload mẫu answer/partial/restricted/legacy/stale với nhiều kỳ/artifact và decimal string; liệt kê field/endpoint/props cùng hành vi lỗi. Fixture từ hợp đồng G1–G4, không hardcode DEV IDs vào runtime; ghi rõ phần nào mới là contract, phần nào đã chạy được. |
| **G5-C1 — Snapshot, migration và API** | C0 | SavedAnalysis model/migration/CRUD; server đọc terminal turn, kiểm owner/current role, giữ snapshot bất biến và precision. Files: `database/models.py`, `session.py`, route `analyses.py`, `main.py`, schemas; `tests/api/test_saved_analyses.py`. | Upgrade hai lần an toàn; save answer/partial đúng, reject pending/error/client rows giả; PATCH chỉ title/pin; Admin không vượt owner; xóa chat không mất snapshot; view/pin/delete không dispatch warehouse. API client CRUD hoạt động với backend thật trước khi giao G2. |
| **G5-C2 — Projection và history contract** | C0/C1 | Hợp nhất helper quyền cho toàn ma trận mục 3: conversation/message, history/Admin, replay ask/approve, pending, SQLRun, saved/export/trace. Sửa backend PARTIAL semantics, filter/count và response fields; bổ sung `tests/api/test_stored_result_projection.py`. | Admin→Analyst với JWT cũ và legacy thiếu provenance không lộ protected result ở bất kỳ đường đọc nào; projection không mutate snapshot; history truyền đúng operation status/response_type/verification. C4 dùng lại helper này cho export. |
| **G5-C3 — Tích hợp workspace, evidence, numeric và rerun** | C1/C2, G1/G2 | Nối component vào workspace/history/analyses; chọn đúng fact/artifact/SQL/attempt và format/sort canonical numeric. Nối follow-up/rerun qua `reference_analysis_id`, kiểm reference mâu thuẫn, role/source/catalog version, tạo turn mới qua G2/G3/G4. Files: query/context API khi cần, `useWorkspace`, workspace/history pages, result views, types/client. | Save/open/reload hiển thị đúng scope/facts/partial; đổi kỳ/filter/group là ask thật; stale rerun revalidate, snapshot cũ giữ nguyên. Account switch không giữ state cũ; request lặp không tạo double execution; không lấy KPI từ dòng đầu hoặc tính lại fact bằng float. |
| **G5-C4 — Export an toàn** | C1/C2; selectors C0, tích hợp với C3 | Chốt và thực hiện đường HTML/CSV từ snapshot/artifact được server current-role projection; escape, formula protection, encoding/quoting, typed negative numbers/Decimal, truncation/source labels. Thay/bịt đường CSV browser cũ có thể bỏ qua contract. Backend route/helper và download callback trong typed client. | Attack strings, ký tự điều khiển/header, số âm, Decimal đều có kiểm tra; auth/owner/role áp dụng tại request export; số và artifact đúng nguồn; view/export không SQL. Có callback tải thật để Gemini nối UI, không để browser tự serialize rows thành export thay thế. |
| **G5-C5 — Tích hợp, regression và nghiệm thu** | C0–C4, G1–G4 và evidence từng đợt | Rà soát diff theo contract, kiểm backend/frontend/workflow hai persona, migration/legacy/current-role, dispatch và canonical precision. Đăng ký test vào wrapper storage cô lập, candidate Docker smoke, review độc lập theo workflow repo, tổng hợp report G5 và gaps G6. | Đạt toàn bộ mục 8–9; không còn Critical/Important; report dùng logs/screenshots/export thật. Chỉ đóng G5 sau integration/review, không coi component mock pass hoặc build pass là nghiệm thu. |

C1 là CRUD có thêm snapshot/provenance/migration nên vẫn giao Codex. C3/C4 có giao diện nhưng quyết định số liệu, quyền và query dispatch nên cũng giữ ở Codex. Không phân công chỉ dựa trên đuôi `.py` hay `.tsx`.

### 7.3. Gói nhẹ đến trung bình, có ranh giới rõ — Gemini

| Gói | Đầu vào bắt buộc | Công việc và phạm vi file chính | Điều kiện bàn giao |
| --- | --- | --- | --- |
| **G5-G1 — Component scope/verification** — nhẹ–trung bình | C0 đã chốt props và fixture | Tạo `AnalysisScopeBar`, `VerificationSummary`, phần hiển thị assumptions/missing requirements/source/as-of và nút evidence nhận callback. Component chỉ render contract, không tự suy verification hoặc parse SQL. Files mới trong `components/workspace/` và component tests; locale keys liên quan. | Answer/partial/insufficient/restricted/legacy hiển thị đúng fixture; thiếu proof không hiện verified; hỗ trợ nhãn Việt dài, bàn phím, dark/light. Bàn giao component độc lập, C3 gắn vào workspace thật. |
| **G5-G2 — Analyses/overview và CRUD UI** — trung bình | C1/C2 đã pass backend liên quan; C0 typed client/selector và G1 | Làm `/analyses`, `/analyses/[id]`, `/overview`, list/pagination/filter/pin/title/delete, navigation và empty/loading/error/restricted/stale states. Save dialog dùng callback C0 để C3 gắn vào turn. Rerun/evidence gọi callback/link đã chốt; KPI render selector có sẵn. Files: các route mới, component analyses, AppSidebar, locale keys, UI tests. | Dùng API client thật, không lưu snapshot/rows vào localStorage hay tạo API giả trong production. CRUD lỗi có recovery; KPI khác scope không cộng chung; page open không gọi ask. Snapshot vẫn xem được khi chat nguồn bị xóa; kiểm endpoint bằng candidate thật bên cạnh component tests. |
| **G5-G3 — Briefing, print và nút export** — nhẹ–trung bình | C3 binding đúng; C4 callback/download contract đã chạy được | Dàn trang briefing bằng result views hiện có, print CSS và browser print-to-PDF; hiển thị contribution/assumptions/missing/next checks/source; nối nút HTML/CSV tới callback đã duyệt. Files: briefing component, analyses detail presentation, `globals.css`, locale keys, UI tests. | Nội dung in không cắt mất giới hạn/số liệu; print/export failure có hành động; giữ nhãn kỳ/đơn vị/precision từ contract. Không viết lại serializer/escape/formula protection, không tạo Blob từ browser rows hoặc tính fact mới. |
| **G5-G4 — UI, accessibility và evidence bàn giao** — nhẹ–trung bình | C3/C4 và G1–G3 tích hợp trên candidate | Kiểm/sửa layout, contrast, keyboard, labels, focus dialog, chart table fallback, locale, reduced-motion và trạng thái lỗi theo mục 6/8; screenshots 360/768/1440 light/dark, zoom 200%, exports/print. Bổ sung UI assertion và ghi kết quả vào phần UI của report nháp. | Evidence ghi đúng candidate/source/theme/viewport và thao tác, tách mock component test khỏi workflow thật. Chỉ sửa presentation trong phạm vi bàn giao; lỗi auth/state/numeric/query trả Codex. Không tự cấp verdict APPROVE/DONE cho G5. |

Gemini chịu trách nhiệm test phần mình sửa. Nhóm “nhẹ–trung bình” nghĩa là ít quyết định xuyên tầng sau khi contract ổn định; G2 vẫn có nhiều trạng thái và không phải việc chỉ dựng trang tĩnh.

### 7.4. Contract, quyền sửa file và ranh giới bàn giao

C0 ghi ngay trong hồ sơ bàn giao: request/response/types và nullability; enum status/response_type; payload restricted/legacy/stale; canonical value/display value/unit/rank; source/evidence IDs và callback save/evidence/follow-up/rerun/export. Tái sử dụng model/helper hiện có, không tạo một tầng ViewModel hay framework mới chỉ để chia việc. C0 chỉ cần selector/adapter nhỏ khi contract hiện tại thực sự thiếu.

- **Codex giữ:** backend, migration, auth/projection; API/types/client contracts; `useWorkspace` và reference/replay/account state; response/history adapters; fact/artifact binding, numeric sort/format và export logic. Gemini không sửa các phần này để làm fixture/test pass.
- **Gemini giữ trong đợt của mình:** component trình bày mới, analyses/overview page UI, sidebar links, briefing/print styles, locale keys và UI tests. Page CRUD dùng client đã bàn giao; các thao tác tác động execution nhận callback có contract.
- **File dùng chung** như `ResultCanvas`, `AnswerView`, `DataTableView`, `ChartView`, workspace/history pages, analyses detail, `globals.css`, locale và report chỉ có một người sửa tại một thời điểm. Ghi trạng thái bàn giao trước khi đổi người; phần format/binding/export trong cùng file vẫn thuộc Codex, phần layout/labels thuộc Gemini theo từng đợt.
- Khi contract thiếu hoặc cần đổi field/helper chung, Gemini ghi rõ tình huống và trả Codex xử lý; có thể tiếp tục phần UI độc lập. Không vá bằng `any`, cast che lỗi, mock production, nhận rows/facts do browser tự cấp hoặc thêm dependency. Fixture cho unit/component test được phép, phải tách khỏi runtime.
- Trong đợt 2, action còn chờ C3/C4 phải disabled hoặc chưa hiển thị, có lý do phù hợp; không nối callback giả báo thành công. Đến C5 mọi action thuộc scope phải chạy thật.
- Giữ nguyên guardrails và trần G3; không sửa verifier G4, tune prompt/model, đọc/tune holdout, chạy live provider để làm UI pass hoặc mở scope G6. Live smoke G5 nếu cần được Codex gom theo workflow nghiệm thu, không chạy lặp theo từng component.

**Ngoại lệ R8, 15/12/2026** — Theo yêu cầu tiếp tục hoàn thiện Gate 5, cho phép sửa riêng lỗi G4 khi liên kết bộ lọc địa lý theo vai trò với cột vật lý. Verifier kiểm đường JOIN theo catalog, khóa đầy đủ, alias và cardinality; không cấp proof cho đường giao nhau hoặc ràng buộc ngoài scope làm hẹp tập; từ chối cấu trúc JOIN không chứng minh được. Giữ nguyên AST, RBAC, cost guard, trần retry và prompt. [Handoff R8](../reports/gate-5-batch-5-luna-round-1.md) ghi kiểm chứng; [review vòng 5](../reports/gate-5-batch-5-code-review-round-5.md) đã APPROVE.

### 7.5. Thứ tự thực hiện sau khi người dùng duyệt plan

Mặc định đi tuần tự theo năm đợt để hạn chế xung đột và số lần nạp lại context. Người dùng có thể giao cả đợt cho một agent; không cần mở chat cho từng gói nhỏ.

| Đợt | Người thực hiện | Gói | Điểm bàn giao |
| --- | --- | --- | --- |
| 1 | Codex | C0 → C1 → C2 | Đã triển khai, kiểm thử và independent review Ready; contract bàn giao tại [batch 1 report](../reports/gate-5-batch-1-handoff.md). Minor test-coverage recommendation được ghi ở report. |
| 2 | Gemini | G1 → G2 | Đã hoàn thành component, pages và CRUD UI; Codex và review độc lập xác nhận R1–R6/R3b đã đóng, **Ready cho C3 → C4**. Codex chạy lại type-check và 10 file Vitest (38 tests) pass; evidence CRUD candidate/screenshots và các follow-up ghi tại [batch 2 report](../reports/gate-5-batch-2-handoff.md). |
| 3 | Codex | C3 → C4 | **Hoàn thành; review độc lập Ready cho bàn giao.** Gate 5 backend wrapper 20/20; 8 frontend suites 68/68; type-check, Ruff candidate và graphify đều pass. Chi tiết contract, review và giới hạn tại [batch 3 handoff](../reports/gate-5-batch-3-handoff.md). |
| 4 | Gemini | G3 → G4 | **Hoàn thành remediation vòng 4 (đã đóng toàn bộ R1–R7, vòng 3 và lỗi `Important · R4` về `ctx.baseline` ở vòng 4; independent re-review verdict `Ready for C5 handoff`).** `tsc --noEmit --incremental false` pass; 14 Vitest suites bàn giao `113/113` passed; `graphify update .` pass (7053 nodes); 21 screenshots hậu kiểm (`18` & `21` dùng hợp đồng `period` 1997 + `baseline` 1995 trên Line & Area) + viewport mô phỏng 200% + 2 Chrome CDP PDF tại [batch 4 handoff](../reports/gate-5-batch-4-handoff.md). |
| 5 | Codex | C5 | **DONE / APPROVE.** Hai vòng Luna code, Astra review vòng 4–5. R8/R8b/R9 đóng. [Báo cáo](../reports/gate-5-report.md) và [review cuối](../reports/gate-5-batch-5-code-review-round-5.md). |

Không phải mỗi đợt đều chạy full suite/live. Đợt 1 đã chạy Gate 5 backend group và hai regression node replay/approval; đợt 2 chạy type-check và UI tests liên quan; đợt 3 chạy lại Gate 5 backend group, frontend suites liên quan, type-check và Ruff candidate. Full regression/build và smoke workflow được gom ở C5; lặp lại sau đó chỉ khi code đổi hoặc còn lỗi cần kiểm. Các ca bảo mật, precision và persistence vẫn phải có evidence trực tiếp.

### 7.6. Mẫu giao việc và tiêu chí nhận lại

Mỗi lần bàn giao dùng một ghi chú ngắn, cập nhật cùng hồ sơ làm việc/report G5 khi đã có kết quả thực tế. Đợt 1 có contract tại [gate-5-batch-1-handoff.md](../reports/gate-5-batch-1-handoff.md):

1. Gói/đợt được giao, candidate/checkout và files được phép sửa; đọc rule graphify trong AGENTS.md trước khám phá code, query trước search/read source khi graph tồn tại.
2. Contract/payload/callback đã chốt, dependency nào đã pass và phần nào còn chờ tích hợp; không yêu cầu agent tự audit lại toàn repo.
3. Hành vi cần đạt và ca kiểm tương ứng mục 8; giữ rõ phần Codex sở hữu trong file dùng chung.
4. Khi trả việc: files đã đổi, lệnh/kết quả test, screenshot/export artifact, vấn đề còn mở và hành vi chưa kiểm. Không chỉ ghi “đã xong UI”.
5. Codex kiểm diff ở ranh giới auth/state/numeric/binding và test liên quan lúc nhận lại; lỗi presentation trả Gemini sửa tại phạm vi đó, tránh Codex viết lại toàn bộ phần đã đạt. Lỗi contract/security/execution do Codex xử lý.

Không ấn định phần trăm tiết kiệm quota hoặc thời lượng theo số gói: effort giữa các gói không bằng nhau. Mục tiêu là chuyển phần UI lặp lại sang Gemini, giữ số lần Codex đọc/tích hợp ở các mốc cần thiết mà vẫn đủ kiểm thử. Đợt 1 đã bắt đầu sau khi người dùng duyệt plan; các đợt tiếp theo giữ nguyên thứ tự ở bảng trên.

## 8. Ma trận kiểm thử

Thêm `tests/api/test_saved_analyses.py`, `tests/api/test_stored_result_projection.py`; bổ sung API/schema/history và frontend component/integration tests.

| Ca | Điều kiện pass |
| --- | --- |
| Save answer/partial / pending/error | Đúng allow/reject, warning không mất, backend không nhận rows giả |
| CRUD/pin hai user + Admin | Owner-only, Admin không tự sở hữu |
| Xóa chat, source đổi, metric version đổi | Snapshot còn xem được nếu quyền cho phép; rerun revalidate, không overwrite |
| Admin→Analyst với JWT cũ | Current role có hiệu lực trên chat/history/replay/SQLRun/report/export/trace |
| Legacy thiếu provenance | Không trả narrative/flat/package nhạy cảm, lý do rõ |
| View/refresh/pin/export | 0 warehouse dispatch; rerun mới có query |
| CSV/HTML attack strings, số âm, Decimal | Escape/formula protection đúng; số không bị đổi precision |
| PARTIAL/insufficient/no-data/pending | Chat/history/report cùng response semantics |
| Account switch/retry/duplicate save decision | Không data leak hoặc double query; idempotency server còn đúng |
| UI 360/768/1440, light/dark, keyboard | Không mất action/input, focus/a11y/table fallback dùng được |
| Metric polarity/chart gaps/contribution âm | Không xanh giả cho late rate tăng, không nối gap/pie âm-dương; labels/precision đúng |
| Zoom 200%/contrast 4.5:1/mobile | Không mất approval/phần thiếu, trang không overflow, bảng cuộn có nhãn |
| Rejected/expired/stale/save-export failure/empty | Mỗi state có hành động, retry giữ input; không chỉ badge màu |

Đếm dispatch bằng instrumentation G0/G3, không suy từ nút có spinner. Kiểm snapshot persistence thật, không chỉ mock frontend data.

## 9. Lệnh, DoD, report và rollback

```powershell
.venv\Scripts\python.exe scripts/run_chat_first_backend.py
.venv\Scripts\python.exe -m ruff check .
npm --prefix src/frontend run type-check
npm --prefix src/frontend run test
npm --prefix src/frontend run build
graphify update .
```

Test mới đăng ký vào wrapper storage cô lập. Docker smoke build project/port/app volume candidate riêng, warehouse copy read-only; không dùng image branch tám phase làm evidence, không xóa volume cũ.

- [x] Tất cả API/UI/export trong G5 có owner/current-role projection và tests, bao gồm đường đọc cũ.
- [x] Save/open/pin/rerun/CSV/briefing hoạt động qua server contracts; xem/export không query.
- [x] Facts/precision/partial/limitations nhất quán trong các ca đã kiểm, không verified giả hoặc KPI trộn scope.
- [x] Hai persona hoàn thành workflow, screenshots/accessibility/regression/build đạt.
- [x] Migration twice/legacy/delete-source-chat/rollback compatibility được xác minh; report/review không còn Important/Critical.
- [x] Có evidence bàn giao từng đợt Gemini/Codex theo mục 7; các callback, selectors và export đã được nối vào workflow thật, không còn placeholder/mock runtime.

**Trạng thái 15/12/2026** — Gate 5 DONE / APPROVE. R8/R8b và UTC R9 đã đóng sau TDD, kiểm live/Chrome, restart và Astra review vòng 5. Report phân biệt lượt live trước guard star cuối với recheck trên image cuối. Hai sự cố đọc holdout và chạm storage trước đây vẫn được công khai, chưa xác minh tác động. Chưa chạy đánh giá live holdout.

Report ghi migration/endpoint matrix, dispatch counts, downgrade evidence, workflow/screenshots từng viewport/theme, exports đã kiểm, test commands/results và gaps bàn giao G6. Rollback không xóa SavedAnalysis/warehouse; giữ bảng mới, candidate DB backup và version adapter, không dùng git clean/reset hoặc pop stash. Không tạo report DONE trong lần lập plan.
