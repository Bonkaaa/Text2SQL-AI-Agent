# Gate 5 — Code review đợt 4, G5-G3 → G5-G4

**Verdict của Codex là REQUEST CHANGES. Batch 4 cần sửa trước khi APPROVE bàn giao sang C5.**

Báo cáo này ghi lại lượt kiểm tra độc lập sau khi Gemini bàn giao Batch 4. Phạm vi gồm briefing, print, chart presentation, accessibility và bằng chứng nghiệm thu. Kết luận `Ready for C5 handoff` trong handoff của Gemini cần được đối chiếu với các finding còn mở dưới đây. Toàn Gate 5 tiếp tục chờ C5.

Tài liệu đối chiếu gồm [plan Gate 5](../plan/gate-5-implementation-plan.md), [handoff Batch 3](gate-5-batch-3-handoff.md) và [handoff Batch 4](gate-5-batch-4-handoff.md).

## 1. Kết quả kiểm tra và phạm vi bằng chứng

Các kết quả sau đã được thực hiện trong lượt review trước khi lập báo cáo này.

| Kiểm tra | Kết quả | Giới hạn |
| --- | --- | --- |
| TypeScript với `--incremental false` | Pass | Không thay cho kiểm tra browser |
| 14 Vitest suites được liệt kê trong handoff | 99/99 passed | Các test hiện có chưa phát hiện những trường hợp bên dưới |
| Source review và reviewer độc lập | Có finding cần sửa | Reviewer độc lập dùng React/Recharts/jsdom để tái hiện |
| Chrome headless xuất PDF với component thật | Tái hiện R1–R3 | Dùng fixture cô lập, không gọi backend/LLM/warehouse |
| Screenshot handoff | Có đủ 13 file đã liệt kê | Handoff xác nhận ảnh được chụp trước vòng sửa cuối |

Điểm đã làm tốt gồm bố cục briefing có scope, câu hỏi, KPI, verification và source, CSV dùng authenticated server callback, retry giữ artifact vừa lỗi, và chặn Pie khi có contribution âm với typed metadata.

Reviewer độc lập kết luận `With fixes`. Codex xác minh thêm bằng PDF thật và ghi nhận R3. Không có source code nào được sửa trong lượt review. Báo cáo này chỉ tạo tài liệu remediation, không chạy lại toàn bộ checks.

## 2. Danh sách cần xử lý

| ID | Mức độ | Vấn đề | Phân công |
| --- | --- | --- | --- |
| R1 | Important | Print làm reset loại chart, SQL query và sort của bảng | Gemini sửa presentation/state giữ lựa chọn |
| R2 | Important | Tooltip/Pie label hiển thị Decimal đã mất precision | Codex xử lý numeric boundary, Gemini phối hợp regression/presentation |
| R3 | Important | Bảng đầy đủ bị gắn nhãn Truncated do artifact khác | Gemini render đúng trạng thái artifact, chuyển Codex nếu thiếu binding contract |
| R4 | Important | Line/Area nối qua kỳ bị thiếu hoàn toàn | Gemini sửa khi contract đủ cadence, chuyển Codex nếu thiếu semantics thời gian |
| R5 | Important | Legacy chart thiếu bảng dữ liệu thay thế | Gemini dùng cùng dữ liệu và keys đã có |
| R6 | Rủi ro cần kiểm chứng | Native `beforeprint` chưa đảm bảo DOM cập nhật ngay | Gemini thêm regression riêng và kiểm tra browser |
| R7 | Thiếu evidence | Ảnh chưa phản ánh candidate cuối và zoom thật chưa được kiểm | Gemini cập nhật evidence và giới hạn còn mở |

R1–R5 là các vấn đề hành vi đã quan sát. R6 không được mô tả như lỗi PDF mất dòng đã xác nhận trên Chrome. R7 cần bằng chứng bổ sung hoặc ghi rõ phần còn chờ C5. Một số vấn đề ở chart có thể đã tồn tại từ batch trước, nhưng vẫn ảnh hưởng tiêu chí briefing/G4 trong candidate hiện tại. Không quy toàn bộ nguyên nhân cho thay đổi của Gemini.

## 3. R1 — In làm mất lựa chọn đang xem

Vị trí gồm `src/frontend/components/analyses/AnalysisSnapshotView.tsx` tại dòng 584 và 865. State liên quan nằm trong `DataTableView`, `ChartView` và `SQLViewer`.

Nhánh `effectivePrintMode` thay đổi cấu trúc parent của component. React `key` giống nhau không bảo toàn local state khi component bị unmount rồi mount dưới parent khác.

### Tái hiện

1. Mở snapshot có 20 dòng, chart mặc định Bar và ít nhất hai QueryArtifact.
2. Sort bảng giảm dần để `REGION_20` nằm đầu. Chọn SQL query 2.
3. In bằng nút của trang rồi đóng preview.
4. Chuyển sang chart, chọn Line, in lần nữa rồi đóng preview.

| Lựa chọn trước khi in | Quan sát khi in và sau khi trở lại |
| --- | --- |
| SQL query 2 | SQL query 1 |
| REGION_20 ở đầu bảng | REGION_01 ở đầu bảng |
| Line chart | Bar chart |

Bản in có thể thể hiện SQL khác với lựa chọn người dùng, đồng thời làm mất vị trí/thao tác đang xem. Giữ cấu trúc component ổn định hoặc đưa selection state cần bảo toàn lên parent. Việc mở đủ rows khi in phải giữ quy tắc sort/filter đã được lựa chọn và ghi rõ nếu bản in áp dụng filter.

### Điều kiện đóng

- Regression kiểm tra lựa chọn trước khi in, ngay trong lệnh print và sau `afterprint`.
- Line/Area/Pie đang chọn, query 2, sort và page/filter của bảng không bị reset khi quay lại.
- Bản in có đúng chart, SQL đang chọn và đủ dòng theo quy tắc đã công bố.
- Không chỉ assert sự tồn tại của `.recharts-responsive-container`.

## 4. R2 — Nhãn số mất canonical precision

Vị trí gồm `src/frontend/components/workspace/views/ChartView.tsx` tại dòng 54–57, tooltip dòng 196/228/257/302 và Pie label dòng 281. Dòng được nêu để định vị trên candidate review, có thể đổi sau remediation.

`projectRowsForChart()` chuyển Decimal string thành JavaScript `Number`. Tooltip và Pie label tiếp tục format giá trị projected đó, khiến mất chữ số và làm tròn số nhỏ thành 0.

| Canonical input | Pie label quan sát được |
| --- | --- |
| `123456789012345.678900` | `123,456,789,012,345.67` |
| `0.000120` | `0` |

Reviewer tái hiện với Recharts, Codex xác nhận lại trên Chrome. Bảng fallback giữ đúng string không khắc phục được việc label/tooltip hiện số sai. `series_labels` cũng cần được dùng cho legend/tooltip khi contract cung cấp nhãn đơn vị nghiệp vụ.

### Hướng sửa và điều kiện đóng

- Giữ canonical raw value theo đúng row/series để dùng cho label và tooltip. Có thể dùng số projected riêng cho tọa độ chart.
- Không suy giá trị canonical từ số đã chuyển thành float, không tìm row theo số làm tròn và không thay nguồn fact.
- Regression kiểm tra label/tooltip với số lớn, số rất nhỏ, số âm typed và nhãn series có đơn vị. Kiểm tra giữ nguyên trailing precision theo contract.
- Không chỉ assert input chưa bị mutate. Cần kiểm tra text thực sự được hiển thị.

Numeric format/binding thuộc Codex theo mục 7.4 của plan. Gemini cần ghi nhận dependency này và phối hợp bản sửa, không tự đổi API/types/formatter contract để test pass. R2 phải đóng trước khi chấp thuận candidate.

## 5. R3 — Truncation của artifact khác bị gán vào bảng đang in

Vị trí tại `src/frontend/components/analyses/AnalysisSnapshotView.tsx` dòng 331–334 và 595.

`tableIsTruncated` OR trạng thái bảng hiện tại với `normalizedVerification.hasTruncation`, trong khi trạng thái này tổng hợp mọi artifact của analysis.

### Tái hiện

- Task A có bảng `COMPLETE_A`, trả đủ 20/20 dòng và lineage không truncated.
- Task B có bảng `CAPPED_B`, trả 1/25 dòng và lineage bị truncated.
- Chọn bảng A và xuất PDF.

PDF hiện `COMPLETE_A Showing 20 of 20 recorded rows · Truncated`, dù chỉ task B bị cắt. Lineage trong cùng PDF vẫn ghi A đầy đủ và B truncated.

### Điều kiện đóng

- Nhãn cạnh bảng phải dựa vào đúng artifact đang chọn, gồm thông tin SQL limit/cap nếu contract chứng minh được.
- Cảnh báo có artifact bị cắt trong toàn analysis được giữ ở verification tổng.
- Test cả A đầy đủ/B truncated và A truncated/B đầy đủ, gồm đảo thứ tự artifact.
- Nếu không xác định chắc artifact của table, không gán trạng thái tổng như trạng thái chắc chắn của table. Ghi thiếu contract để Codex hoàn thiện nếu cần.

## 6. R4 — Line/Area nối qua kỳ dữ liệu bị thiếu

Vị trí tại `src/frontend/components/workspace/views/ChartView.tsx` dòng 191–212 và 223–243.

`connectNulls={false}` chỉ ngắt đường khi mảng dữ liệu có điểm `null`. Khi tháng 2 hoàn toàn không có row, hai row tháng 1 và tháng 3 vẫn được nối trực tiếp. Reviewer tái hiện bằng Recharts với context có grain tháng.

### Điều kiện đóng

- Fixture có tháng 1 và tháng 3, grain tháng đã được xác nhận, phải hiển thị gap ở tháng 2 cho Line và Area.
- Có thể thêm điểm rỗng chỉ cho rendering hoặc chia segment khi có cadence đáng tin từ contract. Không suy ra giá trị 0, không ghi điểm giả vào canonical snapshot.
- Giữ đúng thứ tự thời gian. Không áp quy tắc gap lên dữ liệu category không có cadence.
- Nếu context chưa đủ để diễn giải thời gian, phối hợp Codex chốt contract hoặc chọn cách biểu diễn không ngụ ý tính liên tục.

## 7. R5 — Legacy chart không có bảng thay thế

Vị trí tại `src/frontend/components/analyses/AnalysisSnapshotView.tsx` dòng 248 và 336–337.

`hasChart` chấp nhận `response.recharts_config`, nhưng `renderChartFallbackTable()` trả `null` nếu không có typed `activeChart`.

### Tái hiện và điều kiện đóng

Tạo snapshot chỉ có legacy `recharts_config.data`, `x_axis`, `series`, không có typed ChartArtifact. Chart vẫn vẽ được, nhưng thiếu chart data table trên màn hình và bản in.

- Bảng thay thế phải sử dụng cùng rows/keys mà chart legacy đang hiển thị, giữ raw values và nhãn có sẵn.
- Không đoán dữ liệu từ KPI/narrative hoặc lấy bảng của task khác.
- Có regression cho legacy-only, typed chart và no-data. Kiểm tra bảng thay thế hiện cả trên screen lẫn print.

## 8. R6 — Kiểm chứng riêng Ctrl+P/native beforeprint

Vị trí tại `src/frontend/components/analyses/usePrintMode.ts` dòng 17. Test hiện có ở `src/frontend/app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx` dòng 634 trở đi.

Handler `beforeprint` gọi `setPrintMode(true)` theo cập nhật React thông thường. Reviewer quan sát DOM vẫn có 15/20 dòng và chưa có chart ngay khi `dispatchEvent()` trả về, trước khi React flush. Test hiện tại click nút print có `flushSync` trước rồi mới dispatch `beforeprint`, nên không chứng minh luồng Ctrl+P độc lập.

Codex thử native print bằng Chrome headless và PDF cuối vẫn có đủ 20 dòng. Do đó bằng chứng hiện có xác nhận khoảng trống đồng bộ/test, chưa xác nhận Chrome thực tế bị mất dòng.

### Điều kiện đóng

- Thêm regression bắt đầu từ screen bình thường và kích hoạt native `beforeprint` mà chưa click nút print.
- Kiểm tra DOM khi print capture xảy ra, cùng cleanup `afterprint` và bảo toàn state theo R1.
- Xem xét cập nhật đồng bộ nếu cần. Kiểm tra cả nút print và native path trên browser thật, lưu PDF và ghi rõ phương pháp.

## 9. R7 — Bổ sung evidence trên candidate sau remediation

Handoff mục 4.3 xác nhận 13 screenshot được chụp trước vòng sửa cuối. Danh sách có 768px Light, chưa có 768px Dark. Ảnh `zoom200` dùng viewport 720×450 để mô phỏng, chưa chứng minh browser zoom thật 200%.

### Điều kiện đóng hoặc ghi nhận bàn giao

- Chụp lại các view bị ảnh hưởng trên candidate sau sửa, bao gồm biểu đồ, nhãn số, bảng và CSV controls.
- Bổ sung tablet Dark và ghi rõ viewport, locale, theme, source/candidate và thao tác.
- Lưu PDF thật với đủ rows, chart, selected SQL, assumptions/limitations và nguồn. Không dùng test mocked `window.print()` làm toàn bộ bằng chứng PDF.
- Kiểm tra zoom browser 200% nếu tool hỗ trợ. Nếu chưa làm được, giữ đúng nhãn `viewport mô phỏng` và ghi rõ phần còn chờ C5.
- Các giới hạn công cụ phải được ghi lại. Không cần mở live LLM/warehouse chỉ để kiểm tra presentation/print từ snapshot có sẵn.

## 10. Phạm vi Gemini và quy trình sửa

1. Đọc AGENTS.md, rule graphify, plan và handoff trước khi khám phá source. Bảo toàn dirty working tree, không reset/clean/stash hoặc tự commit.
2. Dùng TDD với regression có ý nghĩa cho từng finding. Xác nhận test đỏ trước sửa và giữ lại test sau sửa.
3. Gemini sửa presentation, stable component structure, accessibility, print CSS, labels và UI tests trong phạm vi bàn giao.
4. Ghi rõ dependency thuộc Codex ở numeric, fact/artifact binding hoặc semantics thời gian. Không sửa backend/auth/projection/reference pipeline, serializer HTML/CSV hay public contracts để che lỗi UI.
5. Giữ SELECT-only, current-role projection, server artifact export, idempotency và giới hạn query. Không thêm dependency, framework hay runtime mocks.
6. Chạy type-check và suite liên quan. Sau sửa code chạy `graphify update .`. Full regression/build, workflow hai persona và Gate 5 acceptance vẫn theo C5.
7. Yêu cầu review độc lập đọc code sau sửa, đóng Critical/Important và review lại phần remediation. Trả về evidence cụ thể theo từng R1–R7.

Chưa cần xử lý các follow-up trước đây trong cùng đợt này nếu không bị thay đổi trực tiếp. Các mục đó gồm SQL tokenizer làm rớt dấu chấm/dấu trừ, hai workspace integration assertions, SQLViewer tests phụ thuộc default locale, Overview retry/load-more/unpin và nhãn sample-floor lặp. Chúng tiếp tục được theo dõi cho C5 theo handoff.

## 11. Lệnh kiểm tra liên quan đã chạy ở lượt review

```powershell
npm --prefix src/frontend run type-check -- --incremental false

npm --prefix src/frontend run test -- "app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx" "components/workspace/views/ChartView.test.tsx" "components/analyses/__tests__/analysis-contract.test.ts" "components/analyses/__tests__/save-analysis-dialog.test.tsx" "components/workspace/__tests__/results.test.tsx" "components/workspace/__tests__/verification-summary.test.tsx" "components/workspace/__tests__/analysis-scope-bar.test.tsx" "app/(app)/analyses/__tests__/analyses-list.test.tsx" "app/(app)/overview/__tests__/overview.test.tsx" "components/layout/__tests__/AppSidebar.test.tsx" "lib/__tests__/api-client-phase3.test.ts" "hooks/__tests__/useWorkspace-multiturn.test.ts" "app/(app)/history/__tests__/history.test.tsx" "context/__tests__/language.test.tsx" --reporter=dot
```

Cả hai lệnh pass, với 99 tests trong 14 suites. Kết quả pass này không đóng các regression còn thiếu đã nêu ở trên.

## 12. Candidate và bằng chứng tái hiện

Working tree có nhiều thay đổi và file untracked từ các batch trước. Review dựa trên candidate hiện tại, không dùng toàn bộ diff từ HEAD để quy trách nhiệm Batch 4.

| File | SHA-256 lúc lập báo cáo |
| --- | --- |
| `src/frontend/components/analyses/AnalysisSnapshotView.tsx` | `AF22FE8F1E873FA5CCC93C1C910BEA695A58641D62E5A10293CDE65BD4ED2893` |
| `src/frontend/components/analyses/usePrintMode.ts` | `9737C00AEE5687231F519EB85CBFAB05BF363215ADDBB481778E8672BB889146` |
| `src/frontend/components/workspace/views/ChartView.tsx` | `EDC9CAF18F8817C94460D85E0EBF68822D5FCCC250DF74FE66F23E723C500171` |
| `src/frontend/app/(app)/analyses/[id]/page.tsx` | `EE2491F17F2F5E4FD04C590D927114662532018BF832DEBAFAB5EF2A9B154579` |
| `src/frontend/app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx` | `E161CEBB561B65F0EE155AE8B552C9E93172F4972C92E95A1849899B101A2E66` |

[PDF tái hiện R1–R3 trên máy review](/C:/Users/kinng/.codex/visualizations/2026/12/12/01a268db-cb15-7200-9f8a-cf3056a379c1/gate-5-batch-4-print-review.pdf) được tạo bằng Chrome headless với component thật và fixture synthetic, ngoài checkout. Đường dẫn này là artifact cục bộ của máy review. Khi gửi tài liệu sang môi trường khác, có thể đính kèm PDF riêng. Các bước tái hiện ở R1–R3 đủ để dựng lại tình huống.

## 13. Điều kiện review lại

- R1–R5 có bản sửa, regression và evidence phù hợp. Dependency Codex được xử lý hoặc bàn giao cụ thể, không bỏ qua vì khác owner.
- R6 có kết quả native print riêng, phân biệt rõ test DOM và PDF thật.
- R7 được cập nhật theo candidate cuối hoặc ghi rõ phần còn chờ C5, không mô tả mô phỏng như bằng chứng browser thật.
- Handoff Batch 4 và plan phản ánh verdict mới sau remediation, kèm lệnh/kết quả checks, screenshots/PDF và reviewer assessment.
- Chỉ kết luận APPROVE Batch 4 sau khi review lại. Toàn Gate 5 tiếp tục chờ C5.
