# Gate 5 Batch 4 — Code review vòng 2 sau remediation

Ngày lập báo cáo 14/12/2026. Phạm vi G5-G3 → G5-G4.

**Verdict là REQUEST CHANGES. Batch 4 chưa đủ điều kiện APPROVE bàn giao sang C5.**

Báo cáo này ghi lại kết quả re-review sau khi Gemini xử lý R1–R7. Đây là đầu vào cho vòng remediation tiếp theo. [Review vòng đầu](gate-5-batch-4-code-review.md) được giữ lại làm lịch sử. Khi xác định trạng thái sau remediation, dùng báo cáo vòng 2 này.

Tài liệu đối chiếu gồm [handoff Batch 4](gate-5-batch-4-handoff.md) và [plan Gate 5](../plan/gate-5-implementation-plan.md). Kết luận trong handoff rằng toàn bộ R1–R7 đã CLOSED cần cập nhật theo các finding dưới đây. Toàn Gate 5 vẫn chờ nghiệm thu C5.

## Kết quả xác minh

Các kết quả dưới đây được thực hiện trong lượt re-review ngay trước khi lập file này. Lượt ghi Markdown không chạy lại tests.

| Kiểm tra | Kết quả | Giới hạn |
| --- | --- | --- |
| TypeScript `--incremental false` | PASS | Không thay cho kiểm tra hành vi browser |
| 14 Vitest suites bàn giao | 105/105 tests PASS | Chưa bao phủ các biến thể còn lỗi bên dưới |
| Reviewer độc lập GPT-6.1 Sol, xhigh | REQUEST CHANGES | Xác nhận R2, R3, R4 và khoảng trống R7 |
| Chrome headless với component thật | Tái hiện R2, R3, R4, R5 | Fixture synthetic cô lập, không gọi backend/LLM/warehouse |
| Hai PDF Gemini bàn giao | Mỗi PDF có 3 trang và đủ 20 dòng | Đã trích xuất bằng pypdf, không xác nhận toàn bộ chất lượng thị giác |
| Screenshot bàn giao | Có đủ 15 file | Không coi sự tồn tại của file là đã đạt toàn bộ contrast/zoom |

105 tests pass vẫn có React `act(...)` warnings trong suite multiturn. Các warning này không làm suite fail.

Điểm cải thiện đã xác nhận gồm native print dùng `flushSync`, giữ cấu trúc table/SQL ổn định, đưa chart override lên parent, giữ canonical Decimal riêng khỏi số dùng để vẽ tọa độ, và bổ sung tests cho legacy fallback cùng thứ tự artifact.

## Trạng thái R1–R7

| ID | Kết quả vòng 2 | Mức độ còn mở |
| --- | --- | --- |
| R1 | Chấp nhận bản sửa giữ sort/filter, SQL selection và chart type khi in trong phạm vi đã kiểm | Đã đóng trong phạm vi Batch 4 |
| R2 | Còn mất precision với series có key `value` và nhãn hiển thị riêng | Important |
| R3 | Có export descriptor làm mất thông tin SQL LIMIT đã được lineage chứng minh | Important |
| R4 | Năm kiểu số vẫn bị nối qua kỳ thiếu | Important |
| R5 | Legacy chart và bảng fallback chọn nguồn dữ liệu khác nhau | Medium |
| R6 | Chấp nhận bản sửa native beforeprint đồng bộ trong phạm vi đã kiểm | Đã đóng trong phạm vi Batch 4 |
| R7 | Bổ sung ảnh/PDF đã có, nhưng mô tả browser zoom 200% chưa đúng bằng chứng | Evidence gap / Minor |

Không phát hiện Critical trong phạm vi review. R2–R4 vẫn chặn approve Batch 4.

## R2 — Tooltip mất Decimal precision với key `value`

Vị trí tại [ChartView.tsx dòng 73](../../../src/frontend/components/workspace/views/ChartView.tsx#L73), hàm `formatChartTooltipEntry`.

Hàm loại bỏ `item.dataKey === "value"` cho cả Bar/Line/Area. Khi Recharts truyền tên series đã được đổi thành nhãn nghiệp vụ, hàm dùng nhãn đó làm key tra canonical row. Tra cứu thất bại dẫn đến fallback về giá trị Number đã dùng để vẽ chart.

### Tái hiện

1. Tạo typed chart với `y_keys: ["value"]`, `series_labels: { value: "Revenue (USD)" }` và dữ liệu `{ period: "A", value: "123456789012345.678900" }`.
2. Cung cấp metadata `value` có type `DECIMAL` để chart project sang Number khi vẽ.
3. Chọn Bar và hover vào cột A trên Chrome.
4. Tooltip thực tế hiển thị `123,456,789,012,345.67`. Kết quả đúng phải là `123,456,789,012,345.678900`.

### Điều kiện đóng

- Giữ key dữ liệu thật để tra canonical value trên Bar/Line/Area. Xử lý fallback riêng cho Pie nếu Recharts yêu cầu.
- Giữ nguyên `series_labels` cho nhãn hiển thị, không dùng nhãn thay key dữ liệu.
- Regression phải dùng key `value` cùng nhãn khác key, số lớn có phần thập phân, số rất nhỏ và số âm. Kiểm tooltip thực qua interaction, bên cạnh helper test nếu cần.
- Không sửa public numeric/API contract để che lỗi. Nếu cần thay đổi ngoài presentation, bàn giao dependency cụ thể cho Codex theo plan.

## R3 — Export descriptor che mất SQL LIMIT

Vị trí tại [AnalysisSnapshotView.tsx dòng 57](../../../src/frontend/components/analyses/AnalysisSnapshotView.tsx#L57), hàm `resolveTableTruncation`. Source summary tại dòng 902 cũng ưu tiên export descriptor và cần được đối chiếu.

Hàm trả ngay `descriptor.truncated` khi có một export match, bỏ qua lineage có `isSqlLimited=true`. Backend có thể trả descriptor `truncated=false` cho SQL LIMIT vì [analyses.py dòng 176](../../../src/api/routes/analyses.py#L176) tính trường này từ execution cap hoặc `total_row_count > len(rows)`.

### Tái hiện

1. Bảng `TOP_TEN` trả đủ 10/10 dòng từ truy vấn có `LIMIT 10`.
2. Lineage đúng task/attempt có `status: "SUCCESS"`, `lineage_valid: true`, `is_sql_limited: true`, `sql_limit_value: 10`, `is_truncated_at_cap: false`.
3. Export descriptor của bảng có `row_count: 10`, `total_row_count: 10`, `truncated: false`.
4. Có descriptor, header chỉ hiện `Showing 10 of 10 recorded rows`. Bỏ descriptor nhưng giữ nguyên dữ liệu và lineage, header lại hiện thêm `Truncated`.

### Điều kiện đóng

- Kết hợp đúng metadata và lineage của artifact đang chọn. Descriptor `truncated=false` không được phủ định SQL LIMIT đã chứng minh.
- Hiển thị thông tin SQL limit/cap phù hợp ở bảng và source summary. Có thể dùng nhãn riêng cho SQL LIMIT nếu giúp diễn đạt đúng nghĩa.
- Thêm regression cho SQL-limited nhưng không capped, cả khi có và không có export descriptor.
- Giữ các regression bảng đầy đủ/bảng capped khác task, đảo thứ tự và trường hợp binding mơ hồ. Không lấy cảnh báo toàn analysis để gán chắc chắn cho một bảng.

## R4 — Năm kiểu số vẫn nối qua kỳ thiếu

Vị trí tại [ChartView.tsx dòng 108](../../../src/frontend/components/workspace/views/ChartView.tsx#L108), hàm `parseTimeBucket`.

Parser chỉ nhận string. `period.grain: "year"` là hợp đồng được hỗ trợ và ChartArtifact không giới hạn giá trị trục X thành string. Năm kiểu số từ `EXTRACT(year FROM ...)` vì thế có thể bị bỏ qua khi phát hiện gap.

### Tái hiện

1. Đặt `analysis_context.period.grain: "year"`.
2. Dùng rows `[{ year: 1995, value: 100 }, { year: 1997, value: 75 }]` và `x_key: "year"`.
3. Chọn Line hoặc Area.
4. Chrome vẽ đoạn nối thẳng từ 1995 đến 1997, `data-chart-gap-count="0"`. Khi đổi năm thành string, gap được phát hiện.

### Điều kiện đóng

- Hỗ trợ năm kiểu số hợp lệ hoặc chọn cách vẽ không ngụ ý liên tục khi chưa giải nghĩa được trục thời gian.
- Line và Area phải ngắt ở năm thiếu, không zero-fill và không mutate canonical rows.
- Thêm regression cho năm kiểu số, năm kiểu string, rows đảo thứ tự và category chart không có cadence.
- Không dùng ca `grain: "day"` dài hơn 366 ngày làm blocker trong vòng này vì grain ngày nằm ngoài hợp đồng AnalysisContext hiện hành.

## R5 — Legacy chart và bảng fallback không cùng nguồn

Vị trí gồm [AnalysisSnapshotView.tsx dòng 129](../../../src/frontend/components/analyses/AnalysisSnapshotView.tsx#L129), `resolveFallbackChartData`, và [ChartView.tsx dòng 335](../../../src/frontend/components/workspace/views/ChartView.tsx#L335).

Với `recharts_config.data: []`, ChartView dùng mảng rỗng vì mảng là truthy. Bảng fallback lại chuyển sang `response.data` khi config data rỗng.

### Tái hiện

```json
{
  "recharts_config": {
    "type": "bar",
    "x_axis": "name",
    "series": ["amount"],
    "data": []
  },
  "data": [{ "name": "RESPONSE_DATA_ROW", "amount": 200 }]
}
```

Chrome hiển thị chart báo không có numeric series nhưng bảng `Chart data table` vẫn có `RESPONSE_DATA_ROW — 200`. Đã tái hiện ở print mode. Đây là lỗi nhất quán dữ liệu trong phạm vi tiêu chí R5, dù handoff xếp trường hợp này vào Minor.

### Điều kiện đóng

- Chart và bảng thay thế dùng cùng quy tắc chọn rows, x key và series keys.
- Chốt hành vi cho config data rỗng, thiếu data và có data. Không tự lấy rows từ task khác.
- Thêm regression khi `recharts_config.data=[]` đồng thời `response.data` có rows, trên screen và print.

## R7 — Ghi đúng giới hạn bằng chứng zoom

[Handoff dòng 113](gate-5-batch-4-handoff.md#L113) dùng `Emulation.setDeviceMetricsOverride({ width: 720, height: 450, deviceScaleFactor: 2, mobile: false })`. Dòng 132 lại gọi ảnh này là `Real Chrome CDP zoom 200%`.

Thay viewport và DPR chứng minh layout trong cấu hình mô phỏng đó. Chưa có bằng chứng thay mức zoom browser thực tế.

Để đóng phần tài liệu, sửa mô tả thành viewport mô phỏng và ghi rõ kiểm browser zoom 200% thật còn chờ C5. Nếu thực hiện được browser zoom thật, bổ sung bằng chứng và thao tác tương ứng. Không cần chặn toàn bộ công việc để chờ một công cụ zoom cụ thể.

## Bằng chứng tái hiện

[PDF Chrome re-review, 4 trang](/C:/Users/kinng/.codex/visualizations/2026/12/12/01a268db-cb15-7200-9f8a-cf3056a379c1/gate-5-batch-4-recheck-2026-12-14.pdf) ghi lại R2, R4, R5 và đối chiếu R3 có/không có descriptor. PDF dùng component thật và fixture synthetic ngoài checkout. Đây là artifact cục bộ của máy review, có thể đính kèm riêng khi chuyển sang môi trường khác. Các bước tái hiện trong báo cáo đủ để dựng lại khi không truy cập được PDF.

Hai PDF và 15 ảnh của Gemini nằm trong [thư mục evidence Batch 4](gate-5-batch-4-screenshots/). Chúng hỗ trợ phần print/viewport đã kiểm, chưa thay cho các biến thể còn lỗi trong vòng 2.

## Yêu cầu remediation và bàn giao lại

1. Đọc AGENTS.md, plan, handoff và cả hai vòng review. Bảo toàn dirty working tree, không reset/clean/stash hoặc tự commit.
2. Dùng TDD cho R2–R5. Viết regression có trigger cụ thể, xác nhận đỏ trước sửa, triển khai và xác nhận xanh sau sửa.
3. Giữ phạm vi presentation/UI tests của Gemini. Dependency numeric/binding/semantics ngoài phạm vi phải ghi rõ cho Codex, không thay backend/public contracts để làm UI pass.
4. Giữ server export callback, SELECT-only, RBAC/projection, canonical snapshot và giới hạn query hiện hành.
5. Chạy type-check và 14 suite bàn giao bên dưới cùng tests bổ sung. Sau sửa code chạy `graphify update .`.
6. Gọi reviewer độc lập review bản sửa, xử lý các finding Critical/Important và trả evidence cho từng R2–R5.
7. Cập nhật handoff và plan theo verdict thực tế. Sửa mô tả R7, không tiếp tục ghi mọi finding đã CLOSED khi các lỗi trên chưa được xác minh đóng.

```powershell
npm --prefix src/frontend run type-check -- --incremental false

npm --prefix src/frontend run test -- "app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx" "components/workspace/views/ChartView.test.tsx" "components/analyses/__tests__/analysis-contract.test.ts" "components/analyses/__tests__/save-analysis-dialog.test.tsx" "components/workspace/__tests__/results.test.tsx" "components/workspace/__tests__/verification-summary.test.tsx" "components/workspace/__tests__/analysis-scope-bar.test.tsx" "app/(app)/analyses/__tests__/analyses-list.test.tsx" "app/(app)/overview/__tests__/overview.test.tsx" "components/layout/__tests__/AppSidebar.test.tsx" "lib/__tests__/api-client-phase3.test.ts" "hooks/__tests__/useWorkspace-multiturn.test.ts" "app/(app)/history/__tests__/history.test.tsx" "context/__tests__/language.test.tsx" --reporter=dot
```

Full regression, production build, Docker smoke và workflow hai persona vẫn thuộc C5. Các follow-up SQL tokenizer, workspace/locale tests và Overview đã bàn giao C5 trong review trước tiếp tục được theo dõi ở đó nếu không bị thay đổi trực tiếp.

Chỉ approve Batch 4 sau khi đóng R2–R4, xử lý R5, cập nhật R7 và review lại remediation. Phê duyệt Batch 4 không đồng nghĩa toàn Gate 5 đã đạt.
