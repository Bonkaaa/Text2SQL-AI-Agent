# Gate 5 — Batch 2 Implementation and Codex C3 Handoff (G5-G1 → G5-G2)

**Status:** G5-G1 and G5-G2 implemented; Codex re-review and independent subagent review confirmed R1–R6 + R3b closed and **Ready for Batch 3 (C3 → C4)**. Codex reran TypeScript type-check and 10 Vitest suites (38/38 tests). Isolated real-backend checks and screenshots below retain their original evidence scope; full Gate 5 acceptance remains at `C5`.  
**Scope Notice:** This report covers only Batch 2 (G5-G1 and G5-G2). Full Gate 5 acceptance (`C5`) remains open until C3–C5 are completed.  
**Date:** 2026-12-12  
**Base Reference:** Batch 1 handoff (`gate-5-batch-1-handoff.md`), Gate 5 plan (`gate-5-implementation-plan.md`).

---

## 1. Deliverables Implemented (G5-G1 → G5-G2)

### G5-G1 — Reusable Scope & Verification Presentation Components
- **`src/frontend/components/analyses/analysis-contract.ts`**:
  - Pure, strictly typed contract readers (`normalizeAnalysisScope`, `normalizeVerification`, `extractScopedKpis`, `buildSnapshotRenderModel`, `formatIsoDateTime`) using runtime type guards without `any`, unsafe casts, SQL parsing, or float conversion (`Number`/`parseFloat`) on canonical Decimal strings.
  - Preserves `display_value` / `canonical_value` verbatim; never synthesizes KPIs from table row 0; never treats `status === "COMPLETED"` / `"SUCCESS"` as `"verified"` without `verification.overall_verdict === "verified"`.
- **`src/frontend/components/workspace/AnalysisScopeBar.tsx`**:
  - Renders resolved metric definitions (label, version, unit, unverified expression warning), period, baseline, date role, dimensions/groups, filters, sort/top-N, assumptions (`catalog_default` vs `derived`), source identity, as-of timestamp (`business_reference_date` + `analytics_timezone`), snapshot timestamp, and stale/untrusted/dropped-reference notices.
  - Handles `restricted`, `legacy` (`analysisContext` null/empty), and `compact` (for `/overview` cards) states.
  - Exposes typed `onInspectEvidence?: (ref: EvidenceRefPayload) => void` callback; renders disabled button with `evidenceDisabledReason` when awaiting C3.
- **`src/frontend/components/workspace/VerificationSummary.tsx`**:
  - Renders deterministic verification badge (`verified`, `partial`, `insufficient_data`, `unverifiable`, `contradicted`, `no_data`, `clarify`, `blocked`, `restricted`, `error`, `legacy`), premise check callout, answered vs missing/unverifiable/contradicted requirement checklists, truncation lineage notice, limitations, missing sources, and read-only next checks.
  - Exposes typed `onInspectEvidence?: (ref: EvidenceRefPayload) => void` on both header and satisfied requirement items.

### G5-G2 — Saved Analyses CRUD, Detail Snapshot, Personal Overview & Navigation
- **`src/frontend/components/analyses/ModalDialog.tsx`**:
  - Accessible modal primitive (`role="dialog"`, `aria-modal="true"`, `Tab`/`Shift+Tab` focus trap, `Escape`/backdrop close, focus restoration to trigger).
- **`src/frontend/components/analyses/SaveAnalysisDialog.tsx`**:
  - Reusable save dialog receiving `conversationId`, `turnId`, `defaultTitle`, `onClose`, optional `onSave`, and `onSaved`.
  - Validates non-empty title (<= 200 chars), submits strictly `{ conversation_id, turn_id, title }` via `createSavedAnalysis` by default, preserves user input on failure for immediate retry, and displays link to `/analyses/[id]` upon success.
- **`src/frontend/components/analyses/AnalysisSnapshotView.tsx`**:
  - Renders `restricted` fail-closed panel, `snapshot === null` fallback, or valid read-only snapshot following analytical hierarchy: immutable provenance strip (handles deleted/null `source_title` without calling conversation API) → `AnalysisScopeBar` → direct answer, callouts, scoped canonical KPI cards (neutral delta pill, no polarity assumptions), and insights → `VerificationSummary` → keyboard-navigable tabs reusing `DataTableView` (inside labeled scrollable region), `ChartView` (with collapsible data-table fallback), `SQLViewer`, and `TraceView`.
- **`src/frontend/app/(app)/analyses/page.tsx`**:
  - Owner-scoped list with pagination (`limit = 12`), `All` / `Pinned` filter tabs, Refresh, Pin/Unpin (`PATCH { pinned }`), Rename modal (`PATCH { title }`, disabled for `restricted`, preserves input on error), Delete confirmation modal (`DELETE`, notes source conversation is kept), loading/empty/error recovery states, and account-switch (`user.id`) state reset.
- **`src/frontend/app/(app)/analyses/[id]/page.tsx`**:
  - Snapshot detail route reading `fetchSavedAnalysis(id)` (0 warehouse queries, 0 conversation fetches), supporting Pin/Unpin, Rename, Delete (redirects to `/analyses`), 404/error recovery, and disabled Rerun & Export buttons with plain localized unavailable reasons.
- **`src/frontend/app/(app)/overview/page.tsx`**:
  - Personal pinned KPI workspace (separate from Admin `/dashboard`) loading `fetchSavedAnalyses({ pinned: true, offset: 0, limit: 24 })` and `fetchSavedAnalysis(id)` per non-restricted pinned item.
  - Renders each pinned analysis in its own bounded Scoped KPI Unit with compact `VerificationSummary`, compact `AnalysisScopeBar`, Unpin/Open actions, and disabled Rerun action. Never aggregates/sums KPIs across cards or different scopes, shows explicit non-aggregation notice when >1 distinct `scopeKey` exists, and isolates per-card load errors with individual Retry controls.
- **Navigation & Locales**:
  - Updated `src/frontend/components/layout/AppSidebar.tsx` (added `/overview` and `/analyses` for all roles, kept `/dashboard` Admin-only, added nested `aria-current="page"` matching and visible focus outlines).
  - Updated `src/frontend/components/layout/AppHeader.tsx` (title mapping for `/overview`, `/analyses`, `/analyses/[id]`).
  - Updated `src/frontend/locales/en.ts` and `src/frontend/locales/vi.ts` with matching `nav.*`, `analysis.*`, `analyses.*`, `saveAnalysis.*`, and `overview.*` keys.

---

## 2. Files Created & Modified (Strict Batch 2 Boundary)

### Created
- `src/frontend/components/analyses/analysis-contract.ts`
- `src/frontend/components/analyses/ModalDialog.tsx`
- `src/frontend/components/analyses/SaveAnalysisDialog.tsx`
- `src/frontend/components/analyses/AnalysisSnapshotView.tsx`
- `src/frontend/components/workspace/AnalysisScopeBar.tsx`
- `src/frontend/components/workspace/VerificationSummary.tsx`
- `src/frontend/app/(app)/analyses/page.tsx`
- `src/frontend/app/(app)/analyses/[id]/page.tsx`
- `src/frontend/app/(app)/overview/page.tsx`
- `src/frontend/components/analyses/__tests__/analysis-contract.test.ts`
- `src/frontend/components/workspace/__tests__/analysis-scope-bar.test.tsx`
- `src/frontend/components/workspace/__tests__/verification-summary.test.tsx`
- `src/frontend/components/analyses/__tests__/save-analysis-dialog.test.tsx`
- `src/frontend/app/(app)/analyses/__tests__/analyses-list.test.tsx`
- `src/frontend/app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx`
- `src/frontend/app/(app)/overview/__tests__/overview.test.tsx`
- `src/frontend/components/layout/__tests__/AppSidebar.test.tsx`
- `docs/self-service-analytics-improvements/reports/gate-5-batch-2-screenshots/` (15 PNG screenshots)

### Modified
- `src/frontend/components/layout/AppSidebar.tsx`
- `src/frontend/components/layout/AppHeader.tsx`
- `src/frontend/locales/en.ts`
- `src/frontend/locales/vi.ts`
- `docs/self-service-analytics-improvements/plan/gate-5-implementation-plan.md`

### Untouched Codex-Owned Files Confirmed
- Zero changes to backend (`src/api/**`, `src/database/**`, `src/models/**`, `src/utils/**`, `src/agents/**`), `src/frontend/types/api.ts`, `src/frontend/lib/api-client.ts`, `useWorkspace.ts`, `useQueryHistory.ts`, `workspace/page.tsx`, `history/page.tsx`, `ResultCanvas.tsx`, `AnswerView.tsx`, `DataTableView.tsx`, `ChartView.tsx`, `SQLViewer.tsx`, `TraceView.tsx`, `TurnResult.tsx`, or `globals.css`.

---

## 3. Component Contracts & Codex C3/C4 Integration Points

### Exported Types & Props
- **`EvidenceRefPayload`** (`src/frontend/components/analyses/analysis-contract.ts`):
  ```ts
  export interface EvidenceRefPayload {
    taskId?: string | null;
    factId?: string | null;
    artifactKey?: string | null;
    attemptId?: string | null;
    requirementId?: string | null;
    sqlHash?: string | null;
    evidenceRefs?: string[];
  }
  ```
- **`AnalysisScopeBarProps`** (`src/frontend/components/workspace/AnalysisScopeBar.tsx`):
  - `analysisContext`, `verification`, `responseMetadata`, `sourceCreatedAt`, `sourceTitle`, `restricted`, `compact`, `evidenceRef`, `onInspectEvidence?: (ref: EvidenceRefPayload) => void`, `evidenceDisabledReason`, `className`.
- **`VerificationSummaryProps`** (`src/frontend/components/workspace/VerificationSummary.tsx`):
  - `verification`, `responseStatus`, `responseType`, `isPartial`, `restricted`, `metadata`, `fallbackError`, `executedQueries`, `onInspectEvidence?: (ref: EvidenceRefPayload) => void`, `evidenceDisabledReason`, `compact`, `className`.
- **`SaveAnalysisDialogProps`** (`src/frontend/components/analyses/SaveAnalysisDialog.tsx`):
  - `open`, `conversationId`, `turnId`, `defaultTitle`, `onClose`, `onSave?: (payload: SavedAnalysisCreateRequest) => Promise<SavedAnalysis>`, `onSaved?: (analysis: SavedAnalysis) => void`.
- **`AnalysisSnapshotViewProps`** (`src/frontend/components/analyses/AnalysisSnapshotView.tsx`):
  - `analysis`, `onInspectEvidence?: (ref: EvidenceRefPayload) => void`, `evidenceDisabledReason`.

### Integration Points Waiting on Codex C3 / C4
1. **Workspace Turn Integration (C3)**:
   - Mount `<SaveAnalysisDialog />` from terminal `answer` / `partial` turns in `workspace/page.tsx` / `MessageItem.tsx` / `ResultCanvas.tsx` (passing `conversationId`, `turnId`, and optional `defaultTitle`).
   - Mount `<AnalysisScopeBar />` and `<VerificationSummary />` inside `ResultCanvas.tsx` / `TurnResult.tsx` and wire `onInspectEvidence={(ref) => ...}` to open the exact SQL/artifact/attempt for `ref.taskId` / `ref.factId` / `ref.artifactKey`.
   - Wire follow-up actions ("Đổi kỳ", "Lọc thêm", "Phân rã theo…") and rerun action on `/analyses/[id]` and `/overview` to `askQuery` with `reference_analysis_id` (currently Rerun and Evidence buttons are visibly `disabled` with localized explanations).
2. **Server Export & Briefing (C4 / G3)**:
   - Wire Export controls on `/analyses/[id]` (currently `disabled` with `analyses.exportDisabled`) to server-projected HTML/CSV download callbacks and briefing/print view.

### Typed API Client Methods Used
- `createSavedAnalysis({ conversation_id, turn_id, title })` (default handler inside `SaveAnalysisDialog`)
- `fetchSavedAnalyses({ offset, limit, pinned }, signal)` (used on `/analyses` and `/overview`)
- `fetchSavedAnalysis(id, signal)` (used on `/analyses/[id]` and `/overview`)
- `updateSavedAnalysis(id, { title? , pinned? })` (used on `/analyses`, `/analyses/[id]`, and `/overview`)
- `deleteSavedAnalysis(id)` (used on `/analyses` and `/analyses/[id]`)
- Verified `askQuery` and `fetchConversationDetail` are **never** imported or called by any Batch 2 file.

---

## 4. Verification Results (Fixture Tests vs Real-Backend Candidate Checks)

### 4.1. Automated Frontend Type-Check & Component/Page Tests (Fixture-Based Mocks)
| Check | Scope | Result |
| --- | --- | --- |
| `npm --prefix src/frontend run type-check` | Full Next.js TypeScript project (`tsc --noEmit`) | **Passed (exit 0)** |
| `npm --prefix src/frontend run test -- components/analyses/__tests__/analysis-contract.test.ts components/workspace/__tests__/analysis-scope-bar.test.tsx components/workspace/__tests__/verification-summary.test.tsx components/analyses/__tests__/save-analysis-dialog.test.tsx "app/(app)/analyses/__tests__/analyses-list.test.tsx" "app/(app)/analyses/[id]/__tests__/analysis-detail.test.tsx" "app/(app)/overview/__tests__/overview.test.tsx" components/layout/__tests__/AppSidebar.test.tsx "app/(app)/history/__tests__/history.test.tsx" context/__tests__/language.test.tsx` | 8 Batch 2 suites (including `analysis-contract.test.ts` and R1–R6 / R3b regressions) + 2 existing regression suites (`history`, `language`) using Vitest + Testing Library fixtures | **10 test files passed, 38/38 tests passed** |
| `graphify update .` | Knowledge graph rebuild after R3b fix | **Passed (6986 nodes, 22464 edges, 332 communities)** |

*(Initial Batch 2 pre-review baseline had 9 test files / 31 tests passed and `graphify update .` at 6980 nodes prior to R1–R6 remediation.)*

### 4.2. Real-Backend Candidate CRUD + Multi-Viewport/Theme Visual Checks (Isolated Storage, 0 Live LLM/Warehouse)
- **Setup**: FastAPI candidate started on `127.0.0.1:8015` with isolated scratch SQLite paths (`gate5_batch2_app.db`, `checkpoints.sqlite`, `pending_approvals.sqlite`, `tpch.duckdb` copy) and `APP_ENV=testing`; Next.js dev server started on `127.0.0.1:3015` (`NEXT_PUBLIC_API_URL=http://127.0.0.1:8015`).
- **Seeded real snapshots via `POST /api/v1/analyses`**:
  - `sa_c414bf24beb9462b`: Verified answer with canonical decimal `123456789012345.678900`, full `AnalysisContext` (`order_date`), pinned via `PATCH`, source conversation deleted via `DELETE /api/v1/conversations/{id}`.
  - `sa_ceda303f28b2474d`: Partial answer with distinct scope (`ship_date`), `source_trusted: false`, `+2.3%` delta on late delivery rate, pinned via `PATCH`.
  - `sa_ea2b9a9b2ad24567`: Saved as Admin PII query (`c_phone`) then downgraded user role to `Analyst` in DB -> real `restricted: true` projection verified.
  - `sa_275ff274468d4daf`: Disposable unpinned snapshot renamed and deleted via UI.
- **Browser workflow verified (`http://127.0.0.1:3015`)**:
  - Login (`batch2-analyst@example.com`), Analyst sidebar links (`/overview`, `/analyses` visible; `/dashboard` hidden).
  - `/analyses`: 4 real items loaded, `Bị giới hạn` badge + disabled Rename confirmed, `Đã ghim` filter verified (2 items), Rename (`PATCH`) -> `"Bản nháp đã đổi tên"`, Delete (`DELETE`) -> removed leaving 3 items.
  - `/analyses/sa_c414bf24beb9462b`: rendered complete snapshot despite deleted source chat; `123456789012345.678900` preserved verbatim; Scope/Verification/Table/Chart(+fallback table)/SQL tabs verified; Retry & Export disabled.
  - `/overview`: rendered 2 distinct-scope pinned cards separately with non-aggregation banner and neutral `+2.3%` delta.
- **Visual/Responsive Critique & Fixes Applied**:
  - First pass at `768x1024` showed `Bị giới hạn` badge crowding against `Mở chi tiết` on `/analyses`, and single-KPI cards wrapping the trailing `0` of `123456789012345.678900` onto a second line.
  - Fixed row breakpoint (`md:flex-row` -> `lg:flex-row` in `analyses/page.tsx`), single-KPI grid span + non-breaking horizontal overflow scroll for long decimals (`overview/page.tsx`, `AnalysisSnapshotView.tsx`), and 4-column Scope Bar grid balance (`xl:grid-cols-4` in `AnalysisScopeBar.tsx`).
  - Re-ran `type-check` + 9 Vitest suites (31/31 passed) and re-captured `analyses-768-light.png`, `overview-1440-light.png`, and `detail-1440-light.png` confirming both fixes.
- **Captured Screenshots** (`docs/self-service-analytics-improvements/reports/gate-5-batch-2-screenshots/`):
  - Initial Batch 2 pass: `analyses-1440-light.png`, `analyses-768-light.png`, `analyses-360-light.png`, `detail-1440-light.png`, `detail-1440-dark.png`, `detail-360-light.png`, `overview-1440-light.png`, `overview-1440-dark.png`, `overview-768-light.png`, `overview-360-dark.png`
  - R1–R6 remediation pass: `detail-r1-r5-r6-1440-light.png`, `detail-r1-r5-r6-360-light.png`, `overview-r4-loadmore-1440-light.png`, `overview-r4-loaded25-1440-light.png`, `overview-r4-360-dark.png`

### 4.3. Review Remediation (`gate-5-batch-2-code-review.md`, R1–R6)

| Finding | Root Fix & Files | Permanent Regression Tests | Isolated Candidate Visual / Runtime Evidence |
| --- | --- | --- | --- |
| **R1 (P1)** — Grouped KPIs lost `entity_key` labels | Preserved `entity_key` entries (`entityEntries`, `entityLabel`) in `extractScopedKpis` (`analysis-contract.ts`); rendered group chips alongside `metric_or_measure` in `AnalysisSnapshotView.tsx` and `overview/page.tsx` without SQL/LLM-title guessing. | `analysis-contract.test.ts` (single & multi-dim `entity_key`, reversed fact order); `analysis-detail.test.tsx` (`ASIA`/`EUROPE` `net_revenue`); `overview.test.tsx`. | `sa_94467cf3ffe84a34`: rendered `ASIA` (`123456789012345.678900 USD`) and `EUROPE` (`98765432109876.543210 USD`) in `detail-r1-r5-r6-1440-light.png`, `detail-r1-r5-r6-360-light.png`, and `overview-r4-loaded25-1440-light.png`. |
| **R2 (P2)** — Duplicate KPI from `response_package` + `output_artifacts` & `task_id` key collisions | `extractScopedKpis` (`analysis-contract.ts`) prefers `response_package.artifacts` and falls back to `output_artifacts` only if package yielded 0 KPIs; generates collision-free keys (`kpi:<fact\|task>:<title>:<idx>`). | `analysis-contract.test.ts` (mirrored package/output deduplication, 2 distinct KPIs sharing `task_id`, legacy `output_artifacts`-only fallback, Decimal & lineage preservation). | Covered by unit contract tests; no duplicate KPI cards rendered on `sa_94467cf3ffe84a34` or `sa_d5e1c81e109d44dd`. |
| **R3 (P2)** — Stale Refresh response overwrote filtered/paginated list | Added unified `activeControllerRef` + monotonic `requestIdRef` guards to `load()` and effect cleanups in `analyses/page.tsx`, `analyses/[id]/page.tsx`, and `overview/page.tsx` (also covering `handleLoadMore` / `handleRetryCard`). | `analyses-list.test.tsx` (deferred-promise reproduction: `All` Refresh pending → switch to `Pinned` resolves first → stale `All` Refresh resolves later without overwriting `Pinned`; plus stale page-2 rejection). | Verified clean filter/pagination behavior on `http://127.0.0.1:3015` (browser automation did not inject artificial slow-network race; race sequence covered by deferred-promise test). |
| **R3b (P2)** — Late Unpin PATCH from `Pinned` removed rows / decremented `total` in `All` | Combined `items`/`total` into atomic `listState`, replaced `pinningId` with per-item `pinningIds`, tracked live `filter`/`offset`/`userId` via `viewStateRef` and `loadRef`, updated `listState` using live `viewStateRef.current.filter` & functional updates, and stepped back page via effect if empty after unpin/delete (`analyses/page.tsx`). | `analyses-list.test.tsx` (`R3b`: 5-step `Pinned` Unpin B pending → switch to `All` → resolve Unpin B keeping `A/B/C` and `Showing 1–3 of 3`; plus concurrent Unpin of `B` and `C` in `Pinned`). | Covered by deferred-promise Vitest regression (`5/5` tests pass in `analyses-list.test.tsx`). |
| **R4 (P2)** — Overview ignored `total` and dropped pinned items after #24 | Added `total`, `loadingMore`, `loadMoreError`, `handleLoadMore` (`offset: entries.length, limit: 24`), `Loaded {loaded} of {total}` status, and decrement on unpin in `overview/page.tsx` + `en.ts`/`vi.ts`. | `overview.test.tsx` (25 pinned fixture: initial 24 of 25, clicking Load More fetches `offset: 24, limit: 24`, renders item #25, updates count to 25, 0 `askQuery` calls). | Seeded 25 pinned snapshots in isolated DB; `overview-r4-loadmore-1440-light.png` (`Đã tải 24 trên 25` + `Tải thêm (còn 1)`), `overview-r4-loaded25-1440-light.png` (`25`), `overview-r4-360-dark.png`. |
| **R5 (P2)** — `sample_floor` parsed but not rendered in `AnalysisScopeBar` | Rendered `sample_floor` (`metric_or_column >= min_count`) in both full and `compact` modes in `AnalysisScopeBar.tsx`, including when no filters/dimensions exist. | `analysis-scope-bar.test.tsx` (full + compact, vi/en, no other filters); `overview.test.tsx` (`order_count >= 30` in compact card). | `orders.o_orderkey >= 30` rendered on `detail-r1-r5-r6-1440-light.png`, `overview-r4-loadmore-1440-light.png`, and `overview-r4-loaded25-1440-light.png`. |
| **R6 (P3, Minor)** — Period/baseline `[start, end_exclusive)` clarity | Updated `formatPeriodRange` in `AnalysisScopeBar.tsx` + `en.ts`/`vi.ts` to show `{start} to before {end}` / `{start} đến trước {end}` using raw ISO date strings without timezone conversion. | `analysis-scope-bar.test.tsx` (verified `1995-01-01 đến trước 1995-04-01` and `1995-01-01 to before 1995-04-01` on period and baseline). | `1995-01-01 đến trước 1995-04-01 (quarter)` and `1994-10-01 đến trước 1995-01-01` visible in `detail-r1-r5-r6-1440-light.png` & `overview-r4-loaded25-1440-light.png`. |

### 4.4. Unchecked Behaviors (Outside Batch 2 Scope)
- Full `npm --prefix src/frontend run test` across unrelated legacy suites and `npm --prefix src/frontend run build` (reserved for C5 integration/acceptance).
- Live LLM / live DuckDB warehouse query execution and `reference_analysis_id` rerun/follow-up flows (C3).
- Server HTML/CSV export and print briefing layout (C4 / G3).
- Save-from-workspace button inside live chat turns (C3).
- Dedicated keyboard/screen-reader/200%-zoom accessibility pass over integrated workspace + briefing (G4).

---

## 5. Contract Notes & Open Items for Codex

1. **`GET /api/v1/analyses?pinned=true` omits `snapshot`**:
   - Backend `list_saved_analyses` calls `_response(..., include_snapshot=False)`, returning `snapshot: null` in list responses. Therefore `/overview` currently fetches `fetchSavedAnalyses({ pinned: true })` and then calls `fetchSavedAnalysis(id)` per non-restricted pinned item (0 warehouse queries, N+1 metadata/snapshot reads). Acceptable for Batch 2; Codex may keep or optionally introduce a dedicated summary/KPI projection in C3/C5 if desired.
2. **Catalog `date_role` logical keys vs column names**:
   - `_revalidate_inherited_context` requires logical keys (`order_date`, `ship_date`, `commit_date`, `receipt_date`, `snapshot`, `not_applicable`), not raw column names (`o_orderdate`). `AnalysisScopeBar` renders `date_role` directly as provided by `AnalysisContext`; if human-readable labels for those keys are wanted in C3, a shared label map can be added.
3. **Minor pre-existing visual note in Codex-owned `ChartView.tsx`**:
   - On the Chart tab for `sa_c414bf24beb9462b`, 14-digit Y-axis tick labels (`52,100,450,123,456`) clip slightly at the left SVG margin in `ChartView.tsx` (untouched per Batch 2 boundary; flagged for C3/G4).
4. **Shared workspace components untouched**:
   - `DataTableView.tsx` still has its legacy browser CSV download button (awaiting C4) and `AnswerView.tsx` still formats numeric values via `formatCurrency`/`formatNumber` and green/red delta colors (awaiting C3).

---

## 6. Independent Subagent Code Review (Post-R1–R6 Fix)

- **Reviewer:** Subagent `ad7a4efe-55ae-41dd-81ae-967eb01011cd` (Medium model)
- **Verdict:** **`Ready`** — R1–R6 confirmed fixed with permanent regression tests, `tsc --noEmit` exit `0`, `10` test files / `37/37` tests passed, and zero violations of Batch 2 boundaries or guardrails.
- **Non-blocking P3 observations (for C3/C5 follow-up):**
  1. `analysis-contract.ts:1013-1032`: `buildSnapshotRenderModel` still iterates `[...pkgArtifacts, ...outArtifacts]` for tables, charts, and callouts (callouts and `task_id === null` artifacts are not deduplicated if mirrored by `response_assembler.py`).
  2. `overview/page.tsx:183-204`: `handleRetryCard` clears `retryingCardId` unconditionally in `finally` and shares `requestIdRef` with `handleLoadMore`; overlapping unpin + `handleLoadMore` can transiently shift `offset`/`total` until refresh.
  3. `AnalysisScopeBar.tsx:325,376`: When `sample_floor` is the sole constraint in the cell, both `<dt>` and `<dd>` render the `analysis.sampleFloor` label.

## 7. Codex Final Batch 2 Re-review — R3b Closed (2026-12-12)

- **Verdict: Ready for C3 → C4 handoff.** Codex and independent subagent review confirmed the late Unpin race is fixed; no new Critical/Important findings in the reviewed change.
- `handleTogglePin` now uses the current view filter/user and functional `listState` updates. All retains A/B/C and total = 3 after the late Unpin response, while B becomes unpinned. Concurrent unpins have per-item busy states and do not restore each other's removed rows.
- Codex independently reran `npm --prefix src/frontend run type-check` (**Pass**) and the 10 suites in section 4.1 (**38/38 tests passed**).
- Earlier R1/R2/R4/R5/R6 implementation hashes are unchanged from the accepted review candidate. Existing P3 follow-ups remain non-blocking; last-page delete stepback has no dedicated assertion, but no corresponding defect was observed in code review.
- Details and candidate file hashes are recorded in [code-review section 8](gate-5-batch-2-code-review.md#8-re-review-sau-bản-sửa-unpin-r3b--12122026). This sign-off covers the batch handoff; C3/C4 integration and final Gate 5 acceptance still follow the approved plan.
