# Gate 5 — Code review đợt 2 (G5-G1 → G5-G2)

**Ngày review:** 12/12/2026  
**Người review:** Codex và subagent review độc lập  
**Candidate:** working tree chưa commit, trên base `82573df39bda285f69027b8fe76e79da55f70290`; số dòng bên dưới theo phiên bản được review.  
**Kết luận hiện tại (re-review sau bản sửa R3b, 12/12/2026):** **READY — đủ điều kiện bàn giao đợt 2 sang C3 → C4.** R1–R6 và R3b đã đóng; không có Critical/Important còn mở trong phạm vi review. Mục 2–7 giữ lịch sử findings và các lần review trước; mục 8 ghi kết luận mới nhất. Nghiệm thu toàn Gate 5 vẫn thuộc C5.

## 1. Phạm vi và điểm đã đạt

Đối chiếu với [plan Gate 5](../plan/gate-5-implementation-plan.md) và [handoff đợt 2](gate-5-batch-2-handoff.md). Review tập trung component scope/verification, adapter trình bày snapshot, Saved Analyses CRUD, overview, navigation và tests của G1/G2.

Các điểm đã đạt:

- Badge verification dựa trên dữ liệu verification; `COMPLETED` đứng riêng không được tự nâng thành verified.
- Chuỗi Decimal được giữ nguyên; không lấy dòng đầu bảng để tự tạo KPI.
- Các trang dùng typed API client thật, save chỉ gửi source references và title; restricted view có nhánh ẩn nội dung.
- Rerun/evidence/export chờ C3/C4 được disable tại các action mới.
- Screenshot đã mở để đối chiếu: `overview-1440-light.png`, `detail-360-light.png` trong thư mục `gate-5-batch-2-screenshots/`. Đây không phải một lượt kiểm UI live đầy đủ.

## 2. Findings cần sửa trước khi bàn giao

### R1 — P1: KPI theo nhóm mất nhãn nhóm

**Vị trí:** `src/frontend/components/analyses/analysis-contract.ts:704–728`; nơi render: `src/frontend/components/analyses/AnalysisSnapshotView.tsx:60–72` và KPI cards trong `src/frontend/app/(app)/overview/page.tsx`.

**Nguyên nhân:** backend phát sinh nhiều VerifiedFact có cùng `metric_or_measure`; tên nhóm nằm trong `entity_key`. `extractScopedKpis` lấy tên metric làm title nhưng bỏ `entity_key` và không đưa nhãn nhóm tới component.

**Ví dụ đúng hình dạng backend:**

```json
[
  {
    "fact_id": "f_asia",
    "metric_or_measure": "net_revenue",
    "entity_key": {"r_name": "ASIA"},
    "display_value": "100.00",
    "canonical_value": "100.00",
    "period_label": "Q1 1995",
    "verdict": "verified"
  },
  {
    "fact_id": "f_europe",
    "metric_or_measure": "net_revenue",
    "entity_key": {"r_name": "EUROPE"},
    "display_value": "90.00",
    "canonical_value": "90.00",
    "period_label": "Q1 1995",
    "verdict": "verified"
  }
]
```

**Thực tế:** mapper trả hai KPI cùng title `net_revenue`, mất ASIA/EUROPE. Người dùng không biết giá trị thuộc vùng/nhà cung cấp nào. Rank không thay thế được tên nhóm.

**Yêu cầu sửa:** giữ và hiển thị entity labels cùng tên metric ở cả detail và overview; hỗ trợ nhóm có nhiều dimension. Không ghép nhãn dựa trên SQL hoặc title do model tự đặt; giữ nguyên fact/artifact/task/attempt references.

**Điều kiện pass:** fixture có cùng metric và period, khác `entity_key`, render được tên từng nhóm cạnh đúng giá trị. Thêm biến thể nhiều dimension và đảo thứ tự facts. Fixture detail hiện dùng `metric_or_measure: "ASIA Net Revenue"`, đã che mất lỗi và cần được bổ sung fixture sát backend.

### R2 — P2: KPI bị lặp từ hai trường tương thích của API

**Vị trí:** `src/frontend/components/analyses/analysis-contract.ts:736–742`, liên quan cách tạo `id` tại dòng 762.

**Nguyên nhân:** mapper nối cả `response_package.artifacts` và `output_artifacts`. Trong đường tạo response bình thường, `src/utils/response_assembler.py:283–284` sao chép package artifacts vào output artifacts để tương thích client cũ.

**Cách tái hiện:** response không có verified facts, chứa một KPI trong package và bản sao KPI đó trong `output_artifacts`. `extractScopedKpis` trả 2 KPI thay vì 1. Hai KPI khác metric nhưng cùng task cũng có thể nhận cùng React key do dùng `task_id` làm ID.

**Yêu cầu sửa:** chọn một nguồn ưu tiên và dùng nguồn còn lại làm fallback, hoặc loại trùng bằng định danh thích hợp. Tạo key ổn định, phân biệt được nhiều KPI từ cùng một task; không loại nhầm hai chỉ số khác nhau chỉ vì chung `task_id`.

**Điều kiện pass:**

- Một KPI hiện diện ở cả hai trường chỉ render một lần.
- Hai KPI khác nhau thuộc cùng task vẫn hiện đủ, không trùng key.
- Response legacy chỉ có `output_artifacts` vẫn render được.
- Decimal và evidence references không thay đổi.

### R3 — P2: Refresh cũ ghi đè danh sách sau khi đổi bộ lọc

**Vị trí:** `src/frontend/app/(app)/analyses/page.tsx:77–105`, đặc biệt cập nhật state tại dòng 91–94; nút Refresh gọi `load()` không có signal tại dòng 231.

**Cách tái hiện đã xác nhận bằng test:**

1. Mở danh sách ở bộ lọc All.
2. Bấm Refresh, giữ request này chưa trả kết quả.
3. Chuyển sang Pinned; cho request Pinned hoàn thành trước.
4. Cho request Refresh của All hoàn thành sau.

**Thực tế:** tab Pinned vẫn được chọn nhưng rows/total bị thay bằng response All, có cả mục chưa ghim. AbortController của effect không hủy request Refresh thủ công.

**Yêu cầu sửa:** mọi lần load phải có quy tắc loại bỏ response cũ, áp dụng cho Refresh, Retry, filter và pagination. Chỉ request ứng với trạng thái hiện hành được cập nhật rows/total/error/loading. Dùng cơ chế tối giản như request generation hoặc controller thống nhất; không cần thêm thư viện.

**Điều kiện pass:** regression dùng deferred promises theo trình tự trên; Pinned rows/total không bị ghi đè bởi response All. Kiểm thêm đổi trang khi có request cũ và giữ recovery khi lỗi.

### R4 — P2: Overview bỏ sót các bản ghim sau mục 24

**Vị trí:** `src/frontend/app/(app)/overview/page.tsx:67–70` và cách hiển thị số lượng từ `entries.length`.

**Nguyên nhân:** trang luôn lấy `{ pinned: true, offset: 0, limit: 24 }`, bỏ qua `total`, không có phân trang hoặc tải thêm.

**Cách tái hiện:** API có 25 bản ghim, response đầu trả 24 items và `total: 25`. Overview chỉ hiện 24 mục, không có đường mở mục thứ 25 từ trang này và số lượng cũng chỉ ghi 24.

**Yêu cầu sửa:** thêm pagination/load-more hoặc cách điều hướng rõ tới phần bản ghim còn lại, dùng `total` đúng nghĩa. Giữ page size hữu hạn; không tăng limit tùy ý để che lỗi. Không phát sinh ask/warehouse query khi tải trang tiếp theo.

**Điều kiện pass:** fixture có hơn 24 mục; người dùng truy cập được trang/phần tiếp theo, số lượng phân biệt rõ đã tải và tổng số. Per-card error/retry và restricted states vẫn hoạt động.

### R5 — P2: Scope không hiển thị điều kiện cỡ mẫu tối thiểu

**Vị trí:** `src/frontend/components/workspace/AnalysisScopeBar.tsx:296–352`.

**Nguyên nhân:** `normalizeAnalysisScope` đã đọc `AnalysisContext.sample_floor` thành `sampleFloor`, nhưng ScopeBar không render trường này. Đây là một điều kiện scope độc lập với `filters`.

**Tác động:** ranking nhà cung cấp chỉ xét các bên có ít nhất 30 đơn hàng trông như ranking không hạn chế cỡ mẫu, dù điều kiện này đã loại một số nhà cung cấp khỏi kết quả.

**Yêu cầu sửa:** hiển thị metric/column, toán tử và ngưỡng của sample floor trong cả chế độ đầy đủ và compact. Hiện đúng giá trị backend, không tự tính ngưỡng từ rows.

**Điều kiện pass:** fixture có sample floor, kể cả khi không có filter khác; detail và overview đều hiện điều kiện, hỗ trợ vi/en.

## 3. Ghi chú minor

**R6 — P3: mốc cuối kỳ chưa thể hiện tính loại trừ.** `AnalysisScopeBar.tsx:44` hiển thị `1995-01-01 → 1995-04-01`, trong khi backend dùng `[start, end_exclusive)`. Cần ghi rõ mốc cuối không bao gồm ngày đó hoặc dùng cách biểu diễn lịch tương đương chính xác. Áp dụng cả baseline, tránh đổi ngày qua timezone làm lệch kỳ. Đây là ghi chú bổ sung từ reviewer độc lập; không nằm trong 5 finding chặn bàn giao ở trên.

## 4. Bằng chứng kiểm tra

| Kiểm tra do Codex chạy lại | Kết quả |
| --- | --- |
| `npm --prefix src/frontend run type-check` | Pass |
| 7 suite mới của đợt 2 và 2 regression suite history/language | 9 files, 31 tests passed |
| Reproduction R2: cùng KPI trong package và legacy output | Xác nhận lỗi: expected 1, actual 2 |
| Reproduction R3: All Refresh trả muộn sau Pinned | Xác nhận lỗi: unpinned row xuất hiện trong Pinned |
| Reproduction R4: 25 pinned items | Xác nhận lỗi: không tải trang tiếp theo, không có navigation/load-more |
| Kiểm mapper với hai facts ASIA/EUROPE cùng metric | Xác nhận R1: hai title `net_revenue`, mất nhãn entity |
| Đối chiếu sample floor trong parser và ScopeBar | Xác nhận R5: có parse nhưng không render |

Lệnh suite đã chạy:

```powershell
npm --prefix src/frontend run test -- components/workspace/__tests__/analysis-scope-bar.test.tsx components/workspace/__tests__/verification-summary.test.tsx components/analyses/__tests__/save-analysis-dialog.test.tsx "app/(app)/analyses/__tests__/analyses-list.test.tsx" "app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx" "app/(app)/overview/__tests__/overview.test.tsx" components/layout/__tests__/AppSidebar.test.tsx "app/(app)/history/__tests__/history.test.tsx" context/__tests__/language.test.tsx
```

Ba reproduction tests bổ sung chạy trong thư mục cache tạm và đã xóa sau review; chưa được thêm vào test suite chính. Người sửa cần thêm regression tests lâu dài cho các hành vi đã sửa. Review không thay đổi application code.

Chưa chạy lại workflow CRUD bằng browser/backend thật trong lượt review này; phần đó hiện dựa trên evidence Gemini ghi trong handoff. Chưa chạy full frontend suite/build, live provider/warehouse smoke hoặc kiểm keyboard/screen-reader/zoom toàn luồng.

## 5. Phạm vi giao Gemini sửa

- Sửa R1/R2 trong adapter trình bày mới `components/analyses/analysis-contract.ts` do Gemini tạo, cùng component/tests liên quan. Chỉ bảo toàn và trình bày fields đã có; không đổi backend API/type/client contracts, thuật toán verification hay canonical numeric logic. Nếu cần contract mới thì ghi rõ để Codex xử lý.
- Sửa R3/R4 trong list/overview pages và UI tests; R5 trong ScopeBar, locales và tests. R6 có thể xử lý cùng phần trình bày kỳ.
- Giữ backend, auth/projection, `useWorkspace`, history adapters và export logic trong phạm vi Codex. Chưa nối follow-up/rerun/evidence/export hoặc dùng callback giả.
- Không thêm dependency, mock production hoặc lưu rows/snapshot vào localStorage. Giữ nguyên mọi thay đổi sẵn có ngoài phạm vi sửa.
- Không cần lặp lại audit toàn repo, full backend suite hoặc live LLM để sửa các finding này.

## 6. Điều kiện nhận lại và chuyển sang C3 → C4

1. R1–R5 có code fix và regression tests tương ứng; không chỉ thay fixture để tránh điều kiện gây lỗi.
2. Type-check và các suite bị ảnh hưởng pass; ghi lệnh và số test thực tế.
3. Kiểm lại screenshot detail/overview sau khi thêm entity labels/sample floor và navigation sau mục 24; không làm hỏng tiếng Việt dài hoặc Decimal dài.
4. Chạy `graphify update .` sau khi sửa code theo AGENTS.md.
5. Cập nhật `gate-5-batch-2-handoff.md`: mapping R1–R5 → file/test/evidence, R6 đã sửa hay còn mở, và những hành vi chưa kiểm. Giữ nguyên lịch sử evidence, không ghi Ready chỉ dựa vào test pass.
6. Gửi lại Codex review phần sửa. Khi các finding chặn bàn giao đã đóng mới chốt đợt 2 để chuyển C3 → C4; nghiệm thu toàn Gate 5 vẫn thuộc C5.

Các việc C3/C4 như workspace integration, binding evidence chính xác, follow-up/rerun, canonical table sort và server export được giữ cho đợt 3. Chúng không được tính là lỗi thiếu implementation của đợt 2.

## 7. Re-review sau bản sửa R1–R6 — 12/12/2026

Đã đọc handoff cập nhật, đối chiếu code và permanent regression tests; subagent review độc lập xác nhận R1/R2/R5/R6 đúng với contract backend. Codex kiểm thêm R3/R4 và các thao tác CRUD trên danh sách.

### Trạng thái findings

| Finding | Kết quả re-review |
| --- | --- |
| R1 — mất nhãn entity | **Đóng.** Mapper giữ entity entries, detail/overview render tên nhóm cạnh đúng giá trị; references và Decimal không đổi. |
| R2 — KPI lặp/key trùng | **Đóng.** Ưu tiên package KPIs, legacy output là fallback; nhiều KPI chung task có key riêng. |
| R3 — response cũ ghi đè view | **Đóng phần GET; còn P2 ở mutation**, mô tả R3b bên dưới. |
| R4 — bỏ sót bản ghim sau mục 24 | **Đóng.** Có total/load-more, regression tải mục 25 và không gọi ask. |
| R5 — thiếu sample floor | **Đóng.** Full/compact hiển thị ngưỡng kể cả khi không có filter khác. |
| R6 — end-exclusive chưa rõ | **Đóng.** Period/baseline ghi rõ “đến trước/to before”, dùng ISO date không đổi timezone. |

### R3b — P2 còn lại: Unpin trả muộn làm mất rows trong tab All

**Vị trí hiện tại:** `src/frontend/app/(app)/analyses/page.tsx:132–143`, đặc biệt dòng 137–140.

`load()` đã có AbortController và request generation, nhưng `handleTogglePin` vẫn dùng `filter` và `items` đóng trong closure trước khi `await updateSavedAnalysis(...)`. Guard của GET không bảo vệ callback mutation này.

**Cách tái hiện đã xác nhận bằng Vitest với deferred promise:**

1. API có ba mục: A chưa ghim, B/C đã ghim; All hiển thị A/B/C, total = 3.
2. Chuyển sang Pinned, hiển thị B/C, total = 2.
3. Bấm Unpin B, giữ PATCH chưa hoàn thành.
4. Chuyển sang All; cho GET All hoàn thành và hiển thị A/B/C, total = 3.
5. Cho PATCH Unpin B trả thành công với `pinned: false`.

**Expected:** tab All vẫn hiển thị A/B/C, B đổi trạng thái thành chưa ghim, total vẫn là 3 vì Unpin không xóa analysis.

**Actual:** callback còn giữ `filter === "pinned"` và `items === [B, C]`, gọi `setItems([C])` rồi giảm total của view All từ 3 xuống 2. UI vẫn chọn All nhưng chỉ còn C và ghi `Showing 1–1 of 2`.

Đây là mất đồng bộ state tồn tại tới khi refresh, không chỉ là spinner hoặc nháy giao diện. Handoff chưa thể chốt Ready khi callback mutation vẫn ghi đè một query/view khác.

**Yêu cầu sửa:** quản lý kết quả mutation theo view hiện hành; không thay rows/total của All bằng dữ liệu Pinned chụp trước `await`. Kiểm query identity/generation hoặc refresh đúng view hiện tại sau success; nếu cập nhật tại chỗ thì dùng state mới và điều kiện filter hiện tại. Không gọi lại `load` cũ có closure của bộ lọc trước. Kiểm tương tự cho Unpin đồng thời ở nhiều rows và mutation hoàn thành khi đã chuyển trang.

**Điều kiện pass bổ sung:** permanent regression theo đúng 5 bước trên, xác nhận All giữ đủ A/B/C, B đã bỏ ghim, total = 3. Các regression Refresh/filter/pagination hiện có vẫn pass. Khi test này và phần sửa liên quan được review đóng mới chốt bàn giao C3 → C4.

### Verification ở lượt re-review

- `npm --prefix src/frontend run type-check`: **Pass**.
- Đúng 10 suites ghi trong handoff mới: **37/37 tests passed**.
- Reproduction R3b bổ sung: **Fail đúng lỗi** — expected A/B/C và `Showing 1–3 of 3`, actual chỉ C và `Showing 1–1 of 2`.
- Reproduction test chạy trong cache tạm và đã xóa; chưa sửa application code hoặc thêm regression vào suite chính.
- Đã mở `detail-r1-r5-r6-1440-light.png` và `overview-r4-loadmore-1440-light.png`: thấy entity labels, sample floor, kỳ loại trừ và nút tải thêm. Đây là kiểm screenshot hiện có; không phải lần chạy lại browser workflow thật.
- Không lặp full build/backend/live provider smoke; các bước đó vẫn ở C5 hoặc lượt tích hợp phù hợp.

Những ghi chú P3 trong handoff về presentation dedup của table/chart/callout, retry-card/load-more và nhãn sample floor lặp vẫn là follow-up đã ghi nhận. Lượt review này không nâng chúng thành finding chặn bàn giao. R3b là lỗi riêng đã có reproduction cụ thể.

## 8. Re-review sau bản sửa Unpin R3b — 12/12/2026

**Verdict: READY cho bàn giao đợt 2 → đợt 3 (C3 → C4).** Codex và subagent review độc lập xác nhận R3b đã đóng, không có Critical/Important mới trong phần sửa được review.

### Code và regression đã đối chiếu

- `analyses/page.tsx:145–180`: sau PATCH, handler đọc filter/user hiện tại từ `viewStateRef`; cập nhật `listState` bằng functional updater. Trong All, chỉ thay item tương ứng, giữ đủ rows và total; trong Pinned, loại item khỏi state mới nhất và giảm total khi item thực sự còn trong trang.
- Busy state theo từng ID (`pinningIds`) cho phép hai Unpin độc lập; callback hoàn thành sau không khôi phục rows đã loại bởi callback trước.
- `analyses-list.test.tsx:360–449` kiểm đúng trình tự Pinned → Unpin B pending → All A/B/C → PATCH hoàn thành; xác nhận A/B/C vẫn còn, B chuyển thành chưa ghim và total = 3. Cùng test kiểm hai Unpin B/C đồng thời trong Pinned.
- Đã rà effect lùi trang khi trang rỗng và đường delete dùng `loadRef` hiện hành; không phát hiện regression chặn bàn giao. Chưa có assertion riêng cho delete mục cuối ở trang sau; đây là giới hạn coverage, chưa phải lỗi đã quan sát.
- Hash các file implementation R1/R2/R4/R5/R6 giữ nguyên so với lượt review trước, nên các kết luận đã đóng được giữ lại; không audit lại toàn bộ phạm vi đã đạt.

### Verification mới nhất

| Kiểm tra do Codex chạy | Kết quả |
| --- | --- |
| `npm --prefix src/frontend run type-check` | **Pass** |
| 10 suites đúng danh sách handoff, gồm contract/scope/verification/save/list/detail/overview/sidebar/history/language | **38/38 tests passed** |
| Review độc lập phần sửa R3b và các nhánh liên quan | **Ready; không có Critical/Important hoặc actionable Minor mới** |

Candidate vẫn là working tree chưa commit trên base nêu ở đầu file. SHA-256 của `analyses/page.tsx`: `46A109B4F164749306E8CD1602D9915D79C194540922A138B3BCD0AB39CA588F`; SHA-256 của `analyses-list.test.tsx`: `8527805A93CA678F662F216D4E9734A2860EDCEB4455AA4E2BFEBA91121CA399`.

Lượt này chỉ review code và chạy checks, không sửa application code. Không chạy lại live browser/backend CRUD, full build hoặc provider/warehouse smoke; evidence browser trước đây vẫn được phân biệt trong handoff. Các ghi chú P3 đã ghi nhận và kiểm tích hợp toàn luồng giữ cho C3/C4/G4/C5 theo phân công.

Đợt 3 có thể bắt đầu C3 (nối workspace/save/scope/verification/evidence/follow-up/rerun và canonical numeric interactions), sau đó C4 (server HTML/CSV export cùng current-role projection). Việc nghiệm thu toàn Gate 5 và đóng các action còn chờ tích hợp vẫn thuộc C5.
