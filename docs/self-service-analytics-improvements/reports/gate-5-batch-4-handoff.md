# Gate 5 — Bàn giao đợt 4 (G5-G3 → G5-G4)

**Ngày:** 14/12/2026  
**Trạng thái:** G5-G3 (Briefing, Print, Export UI) và G5-G4 (UI, Accessibility & Candidate Evidence) đã hoàn thành **vòng remediation 4** xử lý triệt để lỗi duy nhất còn mở từ [review vòng 4](gate-5-batch-4-code-review-round-4.md) (`extractAllowedYearBounds` đọc thiếu `ctx.baseline` khi so sánh hai kỳ 1 năm hợp lệ `period: 1997` + `baseline: 1995`), giữ nguyên R1–R7 và đạt verdict **`Ready for C5 handoff`** (0 Critical, 0 Important) từ independent Pro reviewer (`2c575af6-ee83-4ed3-8dd7-f5f79ef62141`).  
**Thông báo phạm vi:** Báo cáo này chỉ nghiệm thu đợt 4 (`G5-G3 → G5-G4`). Toàn bộ **Gate 5 chưa kết luận DONE**; nghiệm thu cuối, full frontend regression/build và live two-persona workflow thuộc **Codex `G5-C5`**.  
**Tham chiếu nền:** [Handoff đợt 3 (C3–C4)](gate-5-batch-3-handoff.md), [Handoff đợt 2 (G1–G2)](gate-5-batch-2-handoff.md), [Kế hoạch Gate 5](../plan/gate-5-implementation-plan.md).

---

## 1. Phạm vi file đã tạo / sửa & bảo toàn ranh giới hợp đồng

### Tạo mới
- `src/frontend/components/analyses/usePrintMode.ts` — Hook đồng bộ chế độ in (`flushSync` trên `beforeprint` / `afterprint` + `window.matchMedia("print")`, kèm tham số `disabled` khi `forcePrintMode` bật).
- `docs/self-service-analytics-improvements/reports/gate-5-batch-4-screenshots/` — 21 ảnh chụp màn hình hậu kiểm (`01`..`21`, gồm `768x1024` Dark, R2 Pie & multi-series tooltip, R3 `SQL LIMIT 10` cuộn tại bảng, R4 Line/Area dùng `period` + `baseline` thật & `p_partkey` danh mục, viewport mô phỏng 200% `720x450 @ DPR=2`) cùng 2 tệp PDF thật xuất từ Chromium headless CDP (`briefing-native-beforeprint.pdf`, `briefing-print-button-r1-r3.pdf`).
- `docs/self-service-analytics-improvements/reports/gate-5-batch-4-handoff.md` — Tài liệu bàn giao đợt 4 (tệp này).

### Chỉnh sửa (chỉ presentation, styling, locale & UI tests)
- `src/frontend/components/analyses/AnalysisSnapshotView.tsx`
- `src/frontend/app/(app)/analyses/[id]/page.tsx`
- `src/frontend/components/workspace/views/ChartView.tsx`
- `src/frontend/components/workspace/views/DataTableView.tsx`
- `src/frontend/components/workspace/views/SQLViewer.tsx`
- `src/frontend/components/analyses/ModalDialog.tsx`
- `src/frontend/app/globals.css`
- `src/frontend/locales/en.ts`
- `src/frontend/locales/vi.ts`
- `src/frontend/app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx`
- `src/frontend/components/workspace/views/ChartView.test.tsx`
- `docs/self-service-analytics-improvements/plan/gate-5-implementation-plan.md` (cập nhật dòng trạng thái Đợt 4)

### Xác nhận giữ nguyên phần Codex phụ trách
- **0 thay đổi** ở backend (`src/api/**`, `src/models/**`, `src/database/**`, `src/utils/**`, `src/agents/**`), `src/frontend/lib/api-client.ts`, `src/frontend/types/api.ts`, `src/frontend/lib/formatters.ts`, `src/frontend/hooks/useWorkspace.ts`, và `src/frontend/components/analyses/analysis-contract.ts`.
- Không tạo CSV `Blob` phía browser, không lưu snapshot/rows vào `localStorage`, không thêm public link/token, không cài dependency mới và giữ nguyên các thay đổi chưa commit của working tree.

---

## 2. G5-G3 — Briefing, Print & Export Controls

1. **Luồng Briefing 5 bước trên `/analyses/[id]` (`AnalysisSnapshotView.tsx`)**:
   - **Banner nguồn bất biến**: Xác nhận chỉ đọc bất biến (0 truy vấn warehouse) kèm thời điểm nguồn.
   - **Bước 1 — Scope (`AnalysisScopeBar`)**: Hiển thị metric/version, kỳ `[start, end_exclusive)`, `date_role`, nhóm phân rã, bộ lọc, ngưỡng mẫu tối thiểu, giả định và nút `Xem bằng chứng` / `Inspect evidence`.
   - **Bước 2 — Kết luận & KPI (`Executive answer`)**: Hiển thị `response.question` (`analyses.askedQuestion`), callouts, narrative (`directAnswer` hoặc fallback `analyses.noDirectAnswer` khi không có tóm tắt), thẻ `ScopedKpiCard` giữ nguyên `displayValue` / `entityEntries` / `periodLabel` / `rank` / `isTiedRank` / delta trung tính, và hiển thị nguyên văn cơ sở tỷ lệ `numerator / denominator` (`analyses.ratioBasis`) khi có trên `VerifiedFact` mà không tính lại bằng float; tránh lặp nhãn `"% percent"`.
   - **Bước 3 — Dữ liệu & Biểu đồ (`Data & charts`)**: Dùng lại `DataTableView` (kèm ghi chú lọc/sắp xếp chỉ tác động lên các dòng đã tải) và `ChartView` (kèm bảng dữ liệu thay thế `<details>` có thể mở rộng).
   - **Bước 4 — Kiểm chứng & Giới hạn (`VerificationSummary`)**: Hiển thị badge verdict tất định (`verified`, `partial`, `insufficient_data`, `restricted`, v.v.), kiểm tra tiền đề, checklist phần đã đáp ứng / còn thiếu, cảnh báo cắt giới hạn (`truncation`), hạn chế và gợi ý kiểm tra tiếp theo.
   - **Bước 5 — Bằng chứng & Nguồn (`Evidence & source`)**: Hiển thị tiêu đề hội thoại nguồn (hoặc thông báo nguồn đã xóa/legacy), thời điểm nguồn & thời điểm lưu, danh sách lineage `export_artifacts` / `artifactLineage` (`row_count / total_row_count` + nhãn cắt giới hạn), cùng `SQLViewer` / `TraceView`. Nhấn `Xem bằng chứng` sẽ chuyển thẳng tới đúng `QueryArtifact` đã kiểm chứng kèm banner lọc và nút `Xem tất cả truy vấn`.

2. **Print CSS & Browser Print-to-PDF (`globals.css`, `usePrintMode.ts`, `AnalysisSnapshotView.tsx`, `analyses/[id]/page.tsx`)**:
   - Nút `In / Lưu PDF` (`analyses.printBriefing`) dùng `flushSync(() => setPrintMode(true))` trước `window.print()`, có thông báo lỗi `role="alert"` (`analyses.printError`) và nút thử lại nếu `window.print()` ném lỗi.
   - `ChartView` dùng `useIsomorphicLayoutEffect` + `initialDimension={{ width: 640, height: 340 }}` trên mọi `<ResponsiveContainer>` và giữ ổn định React `key` qua chế độ screen/print, bảo đảm biểu đồ SVG đã mount sẵn (không hiện `"Loading chart container..."`) và không mất sort/chart-type/SQL-tab đang chọn khi in.
   - Khi in (`@media print` + `isPrintMode`), ẩn sidebar/header/nút thao tác (`data-print-hide="true"`), gỡ giới hạn `h-dvh` / `overflow-hidden` / `sticky thead` (`.h-dvh > div`, `print:overflow-visible`, `print:static`), ép biến màu sang nền trắng chữ tối tương phản cao kể cả khi đang bật Dark mode, mở rộng toàn bộ dòng bảng (`printAllRows` bỏ phân trang 15 dòng), hiển thị đồng thời cả bảng đầy đủ, biểu đồ và bảng fallback của biểu đồ (`<details open>`), và xuống dòng an toàn cho số Decimal dài và SQL (`[data-kpi-value]`, `[data-sql-canvas]`).

3. **Server HTML/CSV Export Controls & Khôi phục lỗi (`analyses/[id]/page.tsx`)**:
   - Nối trực tiếp tới `downloadSavedAnalysisExport(analysis.id, format, artifactKey, controller.signal)` của C4.
   - Nút `Bảng CSV` dùng disclosure kiểm soát (`aria-expanded`, `aria-controls`), hỗ trợ đóng bằng `Escape` và trả focus về trigger, click ngoài để đóng, và định vị vừa khung 360px mobile. Khi `export_artifacts` rỗng trên snapshot không restricted (như `insufficient_data`), nút `Bảng CSV` được disable kèm `title` + `aria-describedby` giải thích (`analyses.exportCsvUnavailable`).
   - Khi export lỗi, lưu `lastExportAttempt` (format, artifactKey, label) và hiển thị banner `role="alert"` kèm nút `Thử xuất lại` (`analyses.retryExport`) để gọi lại đúng artifact vừa lỗi.

---

## 3. G5-G4 — Cải thiện UI, Accessibility & Bảng kiểm đối chiếu

### 3.1. Sửa trình bày & WCAG 2.1 AA (>= 4.5:1 text / >= 3:1 chart graphics)
- **Token contrast (`globals.css`)**:
  - Light: `--muted` `#6b7588 → #556072` (5.66:1 trên `--surface-3`, 6.08:1 trên `--surface-2`, 5.93:1 trên `--canvas`), `--faint` `#95a0b2 → #5d687a` (5.64:1 trên `--surface`), `--green` `#11724f` (5.39:1 trên `--green-soft`), `--amber` `#8c5408` (5.69:1 trên `--amber-soft`), `--red` `#b03845` (5.43:1 trên `--red-soft`).
  - Dark: `--faint` `#748197 → #8d9bb0` (5.99:1 trên `--surface`); `.dark .bg-primary.text-white` & `.dark .bg-rose.text-white` dùng `color: var(--canvas)` (6.83:1 & 7.86:1).
- **`ChartView.tsx`**:
  - Khắc phục lỗi cắt nhãn trục Y dài ở mép trái SVG: tính `yAxisWidth` động từ dữ liệu (`Math.min(164, Math.max(64, (maxTickChars + 1) * 7 + 14))`), đủ chứa số 14–16 chữ số như `60,000,000,000,000`.
  - Chặn Pie chart khi có giá trị âm (hỗ trợ cả `"DECIMAL"`/`"NUMERIC"` viết hoa trong `column_types`), tự rơi về `bar` và disable nút Pie kèm `aria-label` rõ ràng; đặt `connectNulls={false}`; hỗ trợ `prefers-reduced-motion: reduce`; cập nhật `PALETTE` (`#5B5BD6`, `#17845D`, `#B87214`, `#8B5CF6`, `#0E7490`, `#DB2777`, tất cả >= 3.15:1 trên cả Light `#ffffff` và Dark `#171d28`) và dùng `text-foreground` / `var(--text)` (>= 15:1) cho `<Legend>` và nhãn `<Pie>`.
- **`DataTableView.tsx` & `SQLViewer.tsx` & `ModalDialog.tsx`**:
  - Gắn `role="region"`, `aria-label`, `tabIndex={0}` trực tiếp lên container cuộn thực tế `[data-briefing-table-scroll="true"]` để bàn phím cuộn ngang/dọc được bảng; thêm `scope="col"` cho cột `#`; đổi dash null `"-"` từ `text-muted/60` sang `text-muted`.
  - `SQLViewer.tsx`: nâng dòng số & comment từ `text-slate-600`/`text-slate-500` lên `text-slate-400` (>= 6.76:1 trên `bg-slate-900`).
  - `ModalDialog.tsx`: ưu tiên focus ô nhập liệu (`input`/`textarea`/`select`) trước nút đóng `X` khi mở hộp thoại; giữ focus trap `Tab`/`Shift+Tab`, `Escape` đóng và khôi phục focus về nút kích hoạt.

---

## 4. Kết quả kiểm thử (Tách biệt Fixture/Component Tests vs Candidate Thật)

### 4.1. Kiểm tra tự động (Type-Check, Component/Fixture Vitest & Graphify)
Chạy sau lần sửa code vòng 4 cuối cùng (`ChartView.tsx` SHA-256 `6DC1675C13087DE0BADF04A7895441FB3DE46296B0797CD98261558F68294FA2`):

| Lệnh | Phạm vi | Kết quả |
| --- | --- | --- |
| `npm --prefix src/frontend run type-check -- --incremental false` | Toàn bộ project TypeScript (`tsc --noEmit`) | **Pass (exit 0)** |
| `npm --prefix src/frontend run test -- "app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx" "components/workspace/views/ChartView.test.tsx" "components/analyses/__tests__/analysis-contract.test.ts" "components/analyses/__tests__/save-analysis-dialog.test.tsx" "components/workspace/__tests__/results.test.tsx" "components/workspace/__tests__/verification-summary.test.tsx" "components/workspace/__tests__/analysis-scope-bar.test.tsx" "app/(app)/analyses/__tests__/analyses-list.test.tsx" "app/(app)/overview/__tests__/overview.test.tsx" "components/layout/__tests__/AppSidebar.test.tsx" "lib/__tests__/api-client-phase3.test.ts" "hooks/__tests__/useWorkspace-multiturn.test.ts" "app/(app)/history/__tests__/history.test.tsx" "context/__tests__/language.test.tsx" --reporter=dot` | 14 Vitest suites bàn giao (component/page/contract/hook mocks) | **14 files, 113/113 tests passed** *(còn React `act(...)` stderr warning pre-existing ở `useWorkspace-multiturn.test.ts`)* |
| `graphify update .` | Cập nhật đồ thị tri thức mã nguồn | **Pass (7053 nodes, 22697 edges, 333 communities)** |

Các ca được phủ hồi quy trong `analysis-detail.test.tsx` (15 tests) và `ChartView.test.tsx` (17 tests) gồm:
- Thứ tự DOM 5 bước briefing + hiển thị câu hỏi gốc, `numerator / denominator`, `Inspect evidence` trỏ đúng `QueryArtifact`.
- Menu CSV (`aria-expanded`, `Escape` đóng & trả focus), trạng thái disable khi `export_artifacts` rỗng, giả lập HTTP 502 export & bấm `Retry export` khôi phục thành công.
- **R1**: Giữ nguyên thứ tự sort, quick filter (kèm banner `analyses.tablePrintFilterApplied`), lựa chọn `Line Chart` và truy vấn SQL `#2` xuyên suốt `Print / Save PDF` lẫn `afterprint`.
- **R2 (vòng 1 → vòng 3)**: Giữ nguyên chuỗi Decimal độ chính xác cao (`123,456,789,012,345.678900`, `0.000120`, `-0.000120`) và `series_labels` trên Pie, Legend và `formatChartTooltipEntry`, bao gồm series key `"value"` và **vòng 3 mục 3** (`y_keys: ["value", "revenue"]`, `series_labels: { value: "revenue", revenue: "Gross revenue" }` tra nhãn đúng 1 lần theo khóa dữ liệu thật).
- **R3 (vòng 1 + vòng 2)**: `resolveTableCoverageState` tách riêng `Truncated` và `SQL LIMIT {limit}`; `COMPLETE_A` (20/20) không bị gắn nhãn từ `CAPPED_B` (1/25), `TOP_TEN` (10/10, `LIMIT 10`, `truncated: false`) hiện `SQL LIMIT 10` nhất quán trên cả header bảng và `Evidence & source` (dù có hay không có `export_artifacts`), và không đoán khi binding mơ hồ hoặc thiếu `task_id`.
- **R4 (vòng 1 → vòng 4)**: `parseTimeBucket`, `isConfirmedTemporalAxis`, `extractAllowedYearBounds` & `insertTimeSeriesGaps` chèn khoảng trống `null` theo thời gian trên `Line` và `Area` (bật `dot={{ r: 3 }}` + `activeDot={{ r: 5 }}` ở `<Area>`), đọc hợp đồng `[ctx.period, ctx.baseline, ctx.comparison_period]` cùng `periodGrain` dự phòng từ `baseline.grain`, kiểm **vòng 4** với payload hợp lệ theo resolver (`period` 1997 + `baseline` 1995, `dimensions: []`) cho cả 2 thứ tự `[1995, 1997]` và `[1997, 1995]` trên Line & Area (2 SVG dots, đường `.recharts-*-curve` không nối `L`/`C`/`Q` qua 1996, dữ liệu gốc giữ nguyên), đồng thời giữ nguyên toàn bộ guard bảo vệ `p_partkey` (`[1003, 1001]`) kể cả khi có `baseline` và chặn đơn kỳ 1997 không có `baseline`.
- **R5 (vòng 1 + vòng 2)**: Dùng chung `resolveLegacyRechartsConfig` giữa `ChartView` và `AnalysisSnapshotView`, bảo đảm `recharts_config.data = []` không rò `response.data` sang `Chart data table` trên màn hình lẫn chế độ in, còn khi bỏ qua `data` (`undefined`) thì cả hai dùng chung `response.data`.
- **R6**: Phát sự kiện `window.dispatchEvent(new Event("beforeprint"))` độc lập vẫn commit đồng bộ đủ dòng bảng, biểu đồ fallback mở sẵn và SQL nhờ `flushSync` trong `usePrintMode`, và khôi phục đồng bộ khi `afterprint`.
- Rename dialog focus vào `<input>`, `Escape` đóng & trả focus về nút `Rename`; mở rộng `YAxis` (> 100px) cho nhãn số dài và chặn Pie cho `"DECIMAL"` âm.

### 4.2. Bằng chứng trên Candidate tích hợp & Chromium Headless CDP (Storage cô lập, 0 Live LLM/Warehouse)
- **Môi trường candidate**:
  - FastAPI chạy trên `127.0.0.1:8016` với `APP_ENV=testing` và storage nháp cô lập (`scratch/gate5_batch4/`: `tpch.duckdb`, `app.db`, `checkpoints.sqlite`, `pending_approvals.sqlite`), không chạm `data/` hay `outputs/` của checkout.
  - Next.js chạy trên `127.0.0.1:3016` (`NEXT_PUBLIC_API_URL=http://127.0.0.1:8016`).
  - Tài khoản kiểm tra: `batch4-analyst@example.com` (`Minh Anh Nguyen`, Role `Analyst`, ngôn ngữ `vi`).
- **Các bản chụp thật đã seed qua `POST /api/v1/analyses`**:
  - Đợt hậu kiểm vòng 1: `sa_ace4b635b5f540f1` (`COMPLETE_A` 20/20 + `CAPPED_B` 1/25 + 2 SQL + biểu đồ), `sa_86f73e6071974ffd` (R2 Pie Decimal `customer`/`orders`), `sa_1f8ee5321b2c4835` (R4 Monthly Gap Line), `sa_d53e535dca0a4b00` (Partial + Stale), `sa_509bdc6ce5e04ae9` (Insufficient 0 rows), `sa_5cb594848d3f4fb8` (Restricted RBAC).
  - Đợt kiểm vòng 2 (`verify_round2_cdp.py` trên bản seed mới):
    - **R2 Bar key `"value"` (`Revenue (USD)`)**: Hover chuột qua CDP `Input.dispatchMouseEvent` lên cột `"A"` trong Chrome headless → `.recharts-tooltip-wrapper` hiển thị nguyên văn `"A\n\nRevenue (USD) : 123,456,789,012,345.678900"` (`16-r2-bar-value-tooltip-1440.png`).
    - **R3 `TOP_TEN` (`LIMIT 10`, `truncated: false`)**: Xác nhận DOM trên `Data & charts` và `Evidence & source` đều có `SQL LIMIT 10` (`tableHasLimit10: true, evidenceHasLimit10: true`) và không có `Đã cắt giới hạn` / `Truncated` (`tableHasTruncated: false, evidenceHasTruncated: false`). *(Lưu ý ảnh `17-r3-sql-limit-10-1440.png` chụp ở `scrollY=0` nên hai nhãn này nằm bên dưới khung hình 900px, kết quả kiểm bằng CDP DOM query và Vitest `TOP_TEN` Case 4.)*
    - **R4 Năm kiểu số `[1997, 1995]` (`grain: "year"`)**: Trên **Area**, Chrome xác nhận `data-chart-gap-count="1"`, ticks `["1995", "1996", "1997"]` và **2 chấm SVG thực sự** (`.recharts-area-dots circle`, `dotCount: 2` tại `1995=100` và `1997=75`, không có chấm ở `1996`, `18-r4-numeric-year-gap-1440.png`).
    - **R5 `recharts_config.data = []` kèm `response.data`**: Xác nhận không xuất hiện tab `Chart` hay bảng `Chart data table` trên màn hình lẫn sau `beforeprint` (`hasChartTab: false, hasFallbackScreen: false, hasFallbackPrint: false`).
  - Đợt kiểm vòng 4 (`verify_round4_cdp.py` trên bản seed cập nhật `sa_8f59003c366a4d78` dùng đúng hợp đồng `period: 1997` + `baseline: 1995`, `grain: "year"`, `dimensions: []`):
    - **Line (`21-r4-baseline-line-1440.png`)**: Chrome xác nhận `data-chart-gap-count="1"`, trục X `["1995", "1996", "1997"]`, `.recharts-line-dots circle` = `2` (`1995=100`, `1997=75`), `.recharts-line-curve` là `["M74,10ZM1038,72Z"]` (hai điểm rời, không nối qua `1996`).
    - **Area (làm mới `18-r4-numeric-year-gap-1440.png`)**: Chrome xác nhận `data-chart-gap-count="1"`, trục X `["1995", "1996", "1997"]`, `.recharts-area-dots circle` = `2`, `.recharts-area-curve` là `["M74,10ZM1038,72Z"]` (không tô/nối qua `1996`).
    - **Đối chứng `p_partkey` (`sa_286cd61b5b6b42fa`)**: Kiểm chéo `Bar → Line → Area` đều giữ `gapCount: "0"` và ticks `["1003", "1001"]`.
- **Kiểm tra Chrome Headless CDP (PDF & viewport mô phỏng 200%)**:
  - **R6 Native `beforeprint`**: Trên `sa_ace4b635b5f540f1`, `before: false` → `duringSync: true` (`QUOC_GIA_THU_20_VIET_NAM_DAI` xuất hiện tức thì khi phát sự kiện), xuất PDF `briefing-native-beforeprint.pdf` (3 trang, xác minh nội dung bằng `pypdf`).
  - **R1 + R3 Button Print**: Sort `order_count`, chọn SQL `#2` (`CAPPED_B`), chuyển `Line Chart`, bấm `In / Lưu PDF` → giữ nguyên state trước/trong/sau `afterprint`, xuất PDF `briefing-print-button-r1-r3.pdf` (3 trang, xác minh bằng `pypdf`).
  - **Viewport mô phỏng 200% CSS-pixel (`R7`)**: Dùng `Emulation.setDeviceMetricsOverride({ width: 720, height: 450, deviceScaleFactor: 2, mobile: false })` để mô phỏng hình học viewport 200% CSS-pixel trên nền 1440×900 (`innerWidth: 720, scrollWidth: 720`, `0px` tràn ngang), lưu tại `15-zoom-200pct-dpr2-720x450.png`. *Đây là kiểm tra trên viewport mô phỏng (`DPR=2`), chưa thay thế thao tác phóng to trình duyệt 200% thực tế (mục zoom browser 200% thật tiếp tục bàn giao C5 kiểm trong nghiệm thu E2E).*
- **Thao tác Browser Subagent (`bda8ddae-bc46-4d69-be54-e8a4b3be60f2`)**:
  - Kiểm tra `1440x900` Light/Dark, `768x1024` Dark/Light (`body=768px`, `main=530px`, `0px` tràn ngang), `360x800` Light/Dark (`body=360px`, sidebar thu rail `66px`), menu `Bảng CSV`, focus/Escape trên modal `Đổi tiêu đề` (trả focus đúng về nút trigger), R2 Decimal Pie và R4 Monthly Gap Line.

### 4.3. Danh mục bằng chứng bàn giao (`docs/self-service-analytics-improvements/reports/gate-5-batch-4-screenshots/`)
1. `01-briefing-light-1440.png` — Briefing 5 bước Light (`sa_ace4b635b5f540f1`, `COMPLETE_A` 20/20 không có nhãn `Đã cắt giới hạn`, 1440×900).
2. `02-csv-export-menu-1440.png` — Menu `Bảng CSV` mở chọn artifact (1440×900 Light).
3. `03-chart-bar-light-1440.png` — `ChartView` Bar với legend `Doanh thu thuần (USD)` và trục Y 14 chữ số không bị cắt (1440×900 Light).
4. `04-briefing-dark-1440.png` — Briefing Dark mode (1440×900 Dark).
5. `05-chart-dark-1440.png` — `ChartView` Bar Dark mode (1440×900 Dark).
6. `06-tablet-dark-768x1024.png` — Tablet Dark mode 768×1024 (không tràn ngang).
7. `07-tablet-light-768x1024.png` — Tablet Light mode 768×1024.
8. `08-mobile-light-360x800.png` — Mobile Light mode 360×800 (`0px` tràn ngang).
9. `09-mobile-dark-360x800.png` — Mobile Dark mode 360×800 (`0px` tràn ngang).
10. `10-r2-decimal-pie-1440.png` — **R2**: Pie `WHALE: 123,456,789,012,345.678900` & `MID_TIER: 45,678,901,234,567.000120` + bảng fallback (1440×900 Light, `sa_86f73e6071974ffd`).
11. `11-r4-monthly-gap-line-1440.png` — **R4**: Line chart ngắt đoạn `1995-02` `null` giữa `1995-01` và `1995-03` + legend `Revenue (USD)` (1440×900 Light, `sa_1f8ee5321b2c4835`).
12. `12-partial-stale-1440.png` — Snapshot `Trả lời một phần` + cảnh báo stale source (1440×900 Light).
13. `13-insufficient-nodata-1440.png` — Snapshot `Thiếu dữ liệu` 0 dòng, CSV disabled (1440×900 Light).
14. `14-restricted-1440.png` — Snapshot `Bị giới hạn` RBAC (1440×900 Light).
15. `15-zoom-200pct-dpr2-720x450.png` — Viewport mô phỏng 200% CSS-pixel trên Chrome CDP (`720x450 @ DPR=2` via `Emulation.setDeviceMetricsOverride`, `scrollWidth = 720px`; zoom trình duyệt thật 200% để ở `C5`).
16. `16-r2-bar-value-tooltip-1440.png` — **R2 vòng 2**: Chrome Bar hover tooltip hiển thị `Revenue (USD) : 123,456,789,012,345.678900` với `y_keys: ["value"]` (1440×900 Light).
17. `17-r3-sql-limit-10-1440.png` — **R3**: Trang `TOP_TEN SQL LIMIT 10` cuộn tại `Dữ liệu & biểu đồ` hiển thị rõ `Hiển thị 10 trên 10 dòng ghi nhận · Giới hạn SQL LIMIT 10` (không có `Đã cắt giới hạn`).
18. `18-r4-numeric-year-gap-1440.png` — **R4 vòng 4 (Area + `ctx.baseline`)**: Area chart dùng hợp đồng `period` (1997) + `baseline` (1995) tạo trục `["1995", "1996", "1997"]` (`data-chart-gap-count="1"`, thấy rõ 2 chấm ở `1995=100` và `1997=75`, curve `M74,10ZM1038,72Z` ngắt qua `1996`).
19. `19-r4-partkey-categorical-1440.png` — **R4 vòng 3 mục 2**: `Top products` (`p_partkey`) ở chế độ Area giữ nguyên thứ tự `1003 → 1001` (`data-chart-gap-count="0"`, không sinh `1002`).
20. `20-r2-multiseries-tooltip-1440.png` — **R2 vòng 3 mục 3**: Hover Bar nhóm `A` hiện đồng thời `revenue : 50.000120` và `Gross revenue : 75.678900` khớp Legend.
21. `21-r4-baseline-line-1440.png` — **R4 vòng 4 (Line + `ctx.baseline`)**: Line chart dùng hợp đồng `period` (1997) + `baseline` (1995) (`data-chart-gap-count="1"`, trục `["1995", "1996", "1997"]`, 2 chấm SVG tại `1995=100` và `1997=75`, không nối qua `1996`).
22. `briefing-native-beforeprint.pdf` — PDF 3 trang thật từ Chrome `Page.printToPDF` qua native `beforeprint` (**R6**).
23. `briefing-print-button-r1-r3.pdf` — PDF 3 trang thật từ Chrome `Page.printToPDF` qua nút `In / Lưu PDF` bảo toàn sort + Line chart + SQL `#2` + phân tách `COMPLETE_A` / `CAPPED_B` (**R1**, **R3**).

---

## 5. Khắc phục Codex Code Review (Vòng 1 → Vòng 4) & Independent Re-Review

- **Review vòng 1** ([gate-5-batch-4-code-review.md](gate-5-batch-4-code-review.md)): 5 Important (`R1`–`R5`), 1 Verification risk (`R6`), 1 Evidence gap (`R7`).
- **Review vòng 2** ([gate-5-batch-4-code-review-round-2.md](gate-5-batch-4-code-review-round-2.md)): Chấp nhận **R1, R6**; mở lại **R2–R5, R7**; đã xử lý và review độc lập vòng 2 (`15d0c4a3-1ffc-48be-adb0-3e3dc98499cb`) đạt `Ready for C5 handoff`.
- **Review vòng 3 từ Codex** ([gate-5-batch-4-code-review-round-3.md](gate-5-batch-4-code-review-round-3.md)): Chấp nhận **R1, R3, R5, R6, R7** và R2 một series; xử lý 3 mục vòng 3 và qua review độc lập (`02a87dcb-2b64-49ef-90ee-1a312cabe0af`).
- **Review vòng 4 từ Codex** ([gate-5-batch-4-code-review-round-4.md](gate-5-batch-4-code-review-round-4.md)): Chấp nhận cả 3 ca vòng 3 khi chạy lại Chrome; mở 1 lỗi `Important · R4` vì `extractAllowedYearBounds` đọc `ctx.comparison_period` thay vì `ctx.baseline` của backend `AnalysisContext`, làm Line/Area nối liền 1995→1997 qua 1996 khi so sánh hai kỳ 1 năm hợp lệ (`period` 1997 + `baseline` 1995).
- **Remediation & Re-Review vòng 4 (`2c575af6-ee83-4ed3-8dd7-f5f79ef62141`, `TypeName: "research"`, `Model: "pro"`)**:
  - Đã viết TDD Red test trước trong `ChartView.test.tsx` dùng đúng payload `resolved` (`period` 1997 + `baseline` 1995, cả thứ tự `[1995, 1997]` và `[1997, 1995]`, kèm ca đối chứng `p_partkey` có `baseline` và đơn kỳ không `baseline`), xác nhận TDD Red (`data-chart-gap-count` nhận `"0"` thay vì `"1"`).
  - Sửa tối giản tại `ChartView.tsx` (`extractAllowedYearBounds` đọc `[ctx.period, ctx.baseline, ctx.comparison_period]`, `periodGrain` fallback `analysisCtx.baseline.grain`; **0 file Codex bị chạm**).
  - Chạy lại `tsc --noEmit --incremental false` (exit 0), 14 Vitest suites (`113/113` passed), `graphify update .` (`7053 nodes`), và kiểm chứng Chrome headless CDP trên dữ liệu `period` + `baseline` thật (`21-r4-baseline-line-1440.png` & `18-r4-numeric-year-gap-1440.png`: curve `M74,10ZM1038,72Z`, 2 dots, `p_partkey` giữ `1003 → 1001`).
  - Reviewer độc lập xác nhận cả 4 điều kiện đóng của Codex vòng 4 đã **CLOSED**, **0 file thuộc phạm vi Codex** bị sửa, **0 Critical**, **0 Important**, và cấp verdict cuối **`Ready for C5 handoff`**.

---

## 6. Mục chưa kiểm & Follow-up bàn giao Codex `G5-C5`

1. **Chạy toàn bộ regression & build (`C5`)**: Toàn bộ 45 frontend test suites, `npm --prefix src/frontend run build`, `npm --prefix src/frontend run lint`, backend suite đầy đủ và Docker smoke cô lập thuộc C5.
2. **Nghiệm thu live browser E2E & zoom trình duyệt thật 200% (`C5`)**: Kiểm thử hai persona end-to-end với LLM/DuckDB thật và kiểm thao tác phóng to trình duyệt 200% thật (ngoài viewport mô phỏng `720x450 @ DPR=2` đã kiểm ở `15-zoom-200pct-dpr2-720x450.png`).
3. **Đề xuất contract & Minor UI polish cho Codex xem xét ở `C5`**:
   - **Đề xuất mở rộng tùy chọn hợp đồng `ChartArtifact` (từ R4 vòng 3 mục 2)**: Cân nhắc thêm field tùy chọn `x_axis_kind?: "temporal" | "categorical"` trên `ChartArtifact` nếu tương lai muốn hỗ trợ cột thời gian đặt alias tự do (vd `bucket`, `x`) kèm bộ lọc 1 năm mà không cần suy diễn từ tên cột. Hiện `isConfirmedTemporalAxis` đã bảo toàn mọi chiều phân rã & mã định danh 4 chữ số.
   - `ChartView.tsx:100`: Cân nhắc `.trim()` trên `seriesLabels?.[labelKey]` nếu cần chuẩn hóa khoảng trắng đầu/cuối ở `formatChartTooltipEntry` (`ctx.baseline` đã được xử lý ở vòng 4).
   - `[data-sql-canvas="true"]` trong `globals.css` / `SQLViewer.tsx`: phần header tên file SQL trên PDF trang 3 giữ `bg-slate-950/60` nhưng chữ bị ép tối `#172033`.
4. **Các lỗi/follow-up pre-existing ngoài phạm vi Đợt 4 (giữ nguyên để Codex xử lý)**:
   - `src/frontend/lib/sql-formatter.ts:102`: Regex trong `tokenizeSqlLine` thiếu `.` và `-` ở nhóm ký tự toán tử/dấu câu (`[,;()=<>!+*\/%]+`), khiến dấu chấm alias bảng (vd `r.r_name`) và dấu trừ (`1 - l_discount`) bị rớt khi hiển thị trong `SQLViewer` (nút `Copy SQL` vẫn lấy chuỗi gốc đúng).
   - `src/frontend/app/(app)/workspace/__tests__/workspace-integration.test.tsx`: 2 assertion pre-existing từ trước Đợt 3 chưa green (đã ghi ở [handoff đợt 3](gate-5-batch-3-handoff.md)).
   - `src/frontend/components/workspace/views/__tests__/sql-viewer.test.tsx`: 2 test pre-existing giả định locale `"en"` mặc định trong khi `defaultLocale` là `"vi"`.
   - `src/frontend/app/(app)/overview/page.tsx`: follow-up P3 từ Đợt 2 về `handleRetryCard` / `handleLoadMore` / unpin đồng thời.
   - `src/frontend/components/workspace/AnalysisScopeBar.tsx`: follow-up P3 từ Đợt 2 về nhãn `sample_floor` lặp ở `<dt>` và `<dd>` khi là ràng buộc duy nhất.
