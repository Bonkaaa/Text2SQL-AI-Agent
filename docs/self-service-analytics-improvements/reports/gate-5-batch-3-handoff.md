# Gate 5 — Bàn giao đợt 3 (G5-C3 → G5-C4)

**Ngày:** 13/12/2026  
**Trạng thái:** C3/C4 đã triển khai, kiểm tra phần bị ảnh hưởng và review độc lập ở mức **Ready để Gemini bắt đầu G3 → G4**. Kết quả này chưa nghiệm thu toàn Gate 5; C5 vẫn mở.

## 1. C3 — Workspace, evidence, số chính xác và rerun

- Gắn `AnalysisScopeBar`, `VerificationSummary` và `SaveAnalysisDialog` vào kết quả turn trong workspace. Save gửi source conversation/turn ID và title; backend đọc terminal answer/partial từ persistence để tạo snapshot.
- Follow-up “Đổi kỳ”, “Lọc thêm”, “Phân rã theo…” và Rerun mở một ask turn mới có `turn_id` mới cùng `reference_analysis_id`. Rerun chỉ truyền context đã kiểm tra; không dùng rows/facts đã lưu làm kết quả thực thi mới và không ghi đè snapshot.
- `POST /api/v1/query/ask` nhận `reference_analysis_id`; request từ chối khi vừa truyền turn reference lẫn analysis reference. Backend kiểm owner, áp current-role projection và revalidate source/catalog trước khi dispatch. Source hoặc catalog thay đổi trả `409 ANALYSIS_SOURCE_STALE`; reference mâu thuẫn trả `422`. Frontend hiển thị notice stale riêng theo ngôn ngữ.
- Evidence chỉ được tạo từ fact có `verdict=verified` và khớp chính xác `task_id`, `attempt_id`, `sql_hash` với lineage hợp lệ (`SUCCESS`, `lineage_valid=true`). SQLViewer chỉ mở QueryArtifact tương ứng; task-only, fact chưa verified và lineage/query fallback thiếu attempt/hash không tạo nút evidence khả dụng.
- Bảng fallback từ QueryArtifact giữ `data_schema_version`, `data_encoding` và `column_types`; Decimal string tiếp tục được so sánh chính xác, không chuyển thành JavaScript `Number`.
- Các thao tác pin, rename, delete và export bỏ qua kết quả muộn nếu đổi report, tài khoản hoặc role. Đổi locale có thể tải lại dữ liệu nhưng không làm mutation cùng view kẹt busy. Export bị abort khi đổi identity hoặc unmount.

## 2. C4 — Export HTML/CSV phía server

Endpoint tải:

```text
GET /api/v1/analyses/{analysis_id}/export?format=html
GET /api/v1/analyses/{analysis_id}/export?format=csv&artifact_key={task_id}:{attempt_id}
```

- Mỗi request kiểm tra owner và chiếu dữ liệu theo role hiện tại. HTML escape nội dung user/report. CSV lấy một artifact cụ thể, dùng CSV quoting, UTF-8 BOM và bảo vệ chuỗi có thể trở thành công thức bảng tính; số âm typed và Decimal được giữ chính xác.
- Export có source timestamp, scope, limitations, row count và trạng thái truncation. Thiếu artifact key hoặc artifact không hợp lệ không được thay bằng rows khác.
- GET detail và export chỉ đọc snapshot/QueryArtifact đã lưu; không chạy SQL mới. Response dùng `private, no-store`; không có public token/link bỏ qua auth.
- `downloadSavedAnalysisExport` dùng authenticated fetch, nhận `AbortSignal`, kiểm tra cancellation trước khi tạo object URL và bấm download. Detail page cung cấp nút HTML và danh sách CSV theo artifact.
- Đường browser-side CSV đã bị gỡ khỏi `DataTableView`; thao tác bảng/search/sort không còn nguồn export riêng có thể bỏ qua quyền và artifact contract.

## 3. Các file và contract chính

### Backend

- Request/context: `src/models/api_schemas.py`, `src/api/analysis_context.py`, `src/api/analysis_context_messages.py`, `src/agents/supervisor.py`, `src/api/routes/query.py`.
- Snapshot/projection/export: `src/models/analysis.py`, `src/models/saved_analysis_schemas.py`, `src/api/routes/analyses.py`.
- Regression: `tests/api/test_saved_analyses.py`.

### Frontend

- Workspace flow: `src/frontend/app/(app)/workspace/page.tsx`, `src/frontend/components/workspace/ConversationPanel.tsx`, `MessageItem.tsx`, `ResultCanvas.tsx`, `TurnResult.tsx`, `src/frontend/hooks/useWorkspace.ts`.
- Evidence/snapshot/export: `src/frontend/components/analyses/analysis-contract.ts`, `AnalysisSnapshotView.tsx`, `src/frontend/app/(app)/analyses/[id]/page.tsx`, `src/frontend/components/workspace/AnalysisScopeBar.tsx`, `VerificationSummary.tsx`.
- Numeric/API: `src/frontend/components/workspace/views/DataTableView.tsx`, `src/frontend/lib/formatters.ts`, `src/frontend/lib/api-client.ts`, `src/frontend/types/api.ts`, locales `en.ts`/`vi.ts`.
- Tests: `analysis-contract.test.ts`, `results.test.tsx`, `analysis-detail.test.tsx`, `api-client-phase3.test.ts`, `useWorkspace-multiturn.test.ts`, `workspace-integration.test.tsx`.

## 4. Checks and dispatch evidence

Regression-first tests reproduced and then closed the strict evidence binding, Decimal fallback sorting, stale pin after route switch, cancellation before export download, and locale reload busy-state cases.

Implementation followed the requested TDD workflow. Applied `ponytail` for focused implementation, `ui-styling` and `frontend-design` to keep the existing tokens/components and analysis-first layout, `ui-ux-pro-max` for accessible action names and status/error states, and `requesting-code-review` for the independent review below. G3/G4 still own the integrated visual and accessibility acceptance pass.

- `.venv\Scripts\python.exe scripts\run_chat_first_backend.py --group gate5` — **20 passed**; wrapper reports checkout `data/` and `outputs/` unchanged.
- `.venv\Scripts\python.exe -m ruff check src/api/routes/query.py src/api/routes/analyses.py src/api/analysis_context.py src/api/analysis_context_messages.py src/agents/supervisor.py src/models/api_schemas.py src/models/saved_analysis_schemas.py tests/api/test_saved_analyses.py` — **All checks passed**.
- `npm --prefix src/frontend run test -- components/analyses/__tests__/analysis-contract.test.ts components/analyses/__tests__/save-analysis-dialog.test.tsx components/workspace/__tests__/results.test.tsx components/workspace/__tests__/verification-summary.test.tsx components/workspace/__tests__/analysis-scope-bar.test.tsx hooks/__tests__/useWorkspace-multiturn.test.ts 'app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx' lib/__tests__/api-client-phase3.test.ts --reporter=dot` — **8 suites, 68/68 passed**.
- `npm --prefix src/frontend run test -- 'app/(app)/workspace/__tests__/workspace-integration.test.tsx' -t 'clearly reports' --reporter=dot` — stale-source rerun UI regression **1 passed** (2 other tests filtered out).
- `npm --prefix src/frontend run type-check` — **passed**.
- `graphify update .` — **passed, 7028 nodes**.

The complete `workspace-integration.test.tsx` file is not green in this checkout: two unrelated assertions remain (one expects SQL before selecting the SQL tab; one expects two conversation reads while the current flow makes three). C5 should correct or disposition them. The focused stale-source UI regression passes.

Backend regression evidence in `tests/api/test_saved_analyses.py` covers owner/current-role projection, source/catalog stale rejection before supervisor dispatch, no warehouse execution during view/export, and export escaping/formula protection/typed numeric fidelity. Automated suites used the existing isolated Gate 5 candidate wrapper; no live LLM or warehouse was invoked. Full frontend suite/build and browser workflow were not run here.

## 5. Independent code review

- **Reviewer:** independent subagent using Sol 6.1 xhigh; review was read-only and followed the requesting-code-review format.
- **Verdict:** **Ready for C3/C4 handoff.** No remaining Critical, Important, or Minor issue in reviewed scope.
- Closed findings: incomplete evidence binding and non-verified facts; late detail mutations/export crossing view or account; Decimal type metadata dropped from fallback tables; locale-triggered reload leaving action busy state stuck.
- Reviewer independently exercised evidence rejection, Decimal ordering, route/locale races, and export cancellation in memory. The reviewer did not independently rerun the reported suite/type-check commands.
- Reviewer left C5, live LLM/warehouse behavior, G3/G4 visual acceptance, and full Gate 5 acceptance open. Previously recorded Overview retry/load-more/unpin races and duplicate sample-floor label remain non-blocking follow-ups.

## 6. Gemini G3 → G4 handoff

- Keep the authenticated server download contract above. Use the existing HTML and per-artifact CSV callbacks; do not rebuild export from browser rows or add a public URL.
- G3 owns the briefing/print presentation: scope, answer/KPIs, tables/charts, verified evidence, limitations/missing requirements, source/time, and print styles. Keep the exported values and CSV selection bound to the server response.
- G4 owns integrated UI/a11y review on the candidate: answer/partial/restricted/stale/export-error states, keyboard/focus behavior, long Vietnamese labels, responsive widths, dark/light themes, and reduced motion. Capture screenshots and log browser workflow evidence for C5.
- Recheck the prior ChartView note about long y-axis tick labels clipping at the left edge. Keep the open Overview and duplicate sample-floor-label follow-ups visible in the final C5 report.
- C5 remains responsible for the complete two-persona workflow, full regression/build/smoke evidence, and the final Gate 5 verdict.
