# Gate 0 — Baseline and isolation report

**Status:** CLOSED_ACCEPTED_WITH_KNOWN_ISSUES — người dùng chốt G0 ngày 04/12/2026 ở mức baseline; baseline/lifecycle và remediation mục 15 đã triển khai, kiểm chứng, code review APPROVE. Human narrative scores vẫn pending và được bàn giao, không tự chuyển chất lượng agent sang PASS. Xem [quyết định đóng và backlog cho các gate sau](gate-0-known-issues.md).  
**Date:** 2026-12-04  
**Plan:** [Gate 0 implementation plan](../plan/gate-0-implementation-plan.md)  
**Master plan:** [Self-service analytics generalization](../../plans/self-service-analytics-generalization.md)

## Summary

**Quyết định đóng:** người dùng chấp nhận baseline với lỗi nghiệp vụ đã biết và yêu cầu chuyển các lỗi sang đúng gate sau. Điều kiện cũ “không còn pending narrative trước khi đóng G0” được hoãn theo quyết định này; scores chưa nhập và `review.json` gốc không thay đổi. G0 đã đóng để làm đầu vào review G1, không đồng nghĩa chất lượng sáu ca hoặc nghiệm thu G6 đã đạt. File Word trước thời điểm chốt được giữ làm báo cáo lịch sử; trạng thái đóng hiện hành nằm ở report Markdown và backlog liên kết trên.

Gate 0 adds a general isolated full-API evaluator, development and holdout datasets, independent DuckDB oracles, SQL/cost/approval/provider-event capture, and cleanup/integrity evidence. It also fixes the two DuckDB connection lifecycle failures found in the original API suite. The original connection-lifecycle fix stays within connection ownership, readiness, and shutdown. The separately approved remediation in §15 changes generic context resolution and Preflight/analytics propagation; it adds no branch, expected response, SQL, or filter for a particular DEV ID.

Evaluator behavior is data-driven: date-role alternatives, derived ratios, rank limits, aliases, sample floors, and expected SQL columns are declared in oracle metadata. The runner does not branch on DEV case IDs and accepts arbitrary development case IDs. Holdout coverage includes alternate date roles, ascending ranking with eligible rows, sample floors of 100/110/250, a zero-eligible-supplier boundary case, a missing-source request, and a false premise; it is preflighted offline and never sent to the live agent.

The original before/after runs captured all six cases and serve as historical baseline evidence. Their DEV-04/DEV-05 clarifications motivated the separately reviewed G0 §15 remediation below. The new three-run set evaluates the remedied code and remains mixed: DEV-03/04 numeric oracles pass in all three; DEV-05 now proceeds with a disclosed March baseline but its detail oracles remain `not_assessed`; DEV-06 still clarifies with zero SQL as expected. No per-case narrative is marked passed automatically.

## Supplemental remediation — Gate 0 §15 (2026-12-04)

**Implementation status:** complete and code-review approved; G0 baseline accepted by the user. **Quality status:** pending human review for all six development cases, explicitly carried forward at closure. Scope was limited to Gate 0 conversation context, clarification and open investigation; no G1–G4 work or live holdout tuning was performed.

### Root cause and architecture

The repository already had two separate persistence mechanisms. Conversation `Message` rows retain user/assistant turns and metadata; the SQLite LangGraph checkpointer retains graph execution state and supports interrupt/resume. The issue was not the absence of a memory database. The API only constructed a clarification context when the immediately previous assistant turn had status `CLARIFICATION_REQUIRED`. A completed analysis such as DEV-03 therefore was not made available to Preflight before it returned early, so a same-conversation follow-up could ask again for the period. Checkpoint state alone was not a safe business-scope contract for this early decision.

The implementation uses the existing conversation database for bounded, owner-checked scope history and keeps the checkpointer for graph execution/resume. It does not add a memory service or send prior assistant answers, SQL, or result rows to Preflight.

### Steps completed

| Plan step | Change and evidence |
| --- | --- |
| R0 — preserve scope | Confirmed no G1 evaluator/date-role patch remained to revert; preserved the existing G0 runner, datasets, oracle, user changes, warehouse and canaries. |
| R1–R2 — history before Preflight | API loads only terminal turns in the same authorized conversation. Versioned `_resolution` records carry original/resolved question, validated source turn IDs, origin, analysis mode, assumptions and optional comparison boundaries. Pending clarification uses a separate path. A clipped or incomplete scope is marked and cannot be cited. Binding is persisted before graph dispatch; new work uses a per-turn graph thread while conversation history remains in `Message` rows. |
| R3 — generic clarification/comparison contract | Preflight may treat a self-contained question as independent even when clarification is pending, and may let Planner select investigative dimensions. `previous_period` is allowed only for a supported full calendar period and comparable metric; it applies to an inherited comparison only when the current structured evaluation says it is still in use. Explicit `none` drops it; changed focal periods are recalculated. Assumptions are disclosed and persisted. |
| R4 — downstream continuity | Sync and async Supervisor paths bind and propagate the same resolution through request-scoped context. The analytics adapter receives the resolved question, mode and canonical comparison pair. Approval snapshots and resume retain original question, scope and assumptions; response metadata exposes the resolution. |
| R5 — regression and live evaluation | Added generic regressions for history eligibility/clipping, independent vs referenced clarification, inherited/changed/removed comparisons, API persistence/reload, approval resume and sync/async analytics adapters. Full wrapper, Ruff, offline preflight and three isolated live repeats passed their execution/integrity checks. |
| R6 — review/report | Updated this report and the Word report. Final code review ran read-only with `gpt-6.1-sol` / `xhigh`; findings were fixed and reviewed again until `APPROVE` on the final fingerprint below. |

### Final verification

| Check | Result |
| --- | --- |
| Focused context/Preflight/approval/adapter regressions | 45 passed |
| Chat-first wrapper `--group all` | API 121 passed; HITL 31 passed; evals 53 passed; canaries and checkout `data/`/`outputs/` unchanged |
| Registered analytics adapter node through wrapper `--node-id` | 1 passed |
| `.venv/Scripts/ruff.exe check .` | Passed |
| `git diff --check` | Passed |
| `graphify update .` | Passed after final code change |
| Final offline development preflight | Captured; run `20261204T131717Z-e0a3bfe2` |

Final live run IDs: `20261204T131727Z-592b8876`, `20261204T132121Z-6eb80fe4`, and `20261204T132456Z-95242db2`. Each run captured all six cases; `oracle_status`, `integrity_status` and `cleanup_status` are `passed`; every case reloaded with HTTP 200; error lists are empty. Protected storage snapshots are unchanged before/after each chain, and app-source/warehouse hashes match before/after each run. Each run recorded 9 provider warnings, 0 provider errors and 0 fallback events. The run summary's `oracle_status=passed` means the independent oracle execution completed; it does not mean every case's numeric verdict passed. All three runs correctly retain `quality_status=pending_review`.

- [Run 1 summary](../../../outputs/self-service-analytics/gate-0/20261204T131727Z-592b8876/summary.json) · [observations](../../../outputs/self-service-analytics/gate-0/20261204T131727Z-592b8876/observations.json)
- [Run 2 summary](../../../outputs/self-service-analytics/gate-0/20261204T132121Z-6eb80fe4/summary.json) · [observations](../../../outputs/self-service-analytics/gate-0/20261204T132121Z-6eb80fe4/observations.json)
- [Run 3 summary](../../../outputs/self-service-analytics/gate-0/20261204T132456Z-95242db2/summary.json) · [observations](../../../outputs/self-service-analytics/gate-0/20261204T132456Z-95242db2/observations.json)

The final live runs share app-source SHA-256 `a120e919da3050a95d4b8200814b037aa39f69e5f3a97e11d7a05f6def34c355`, development dataset SHA-256 `5b73974314b4d21ac3f4d9288f7a7c2fd85683cd64ed718a9c6648df84566da6`, and read-only TPC-H warehouse SHA-256 `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`. Runtime was Python 3.11.9, DuckDB 1.5.5, SQLGlot 30.18.0 on Windows; provider/model was Gemini `gemini-3.5-flash-lite`. No credential value was recorded. Holdout was not run live.

### Remediation run results

| Case | Three-run observation | Numeric evidence / review status |
| --- | --- | --- |
| DEV-01 | Completed 3/3; original question and quarter comparison were retained. | Quarter totals `not_assessed` 3/3. Segment contribution passed once and was `not_assessed` twice. Narrative remains pending. |
| DEV-02 | Completed 3/3. Run 1 sorts by total shipments instead of late rate; run 3 filters receipt date OR ship date, so its population differs. | `needs_review` 3/3: two runs lack disclosed date role, the third has conflicting SQL date roles. Run 1 also has a highest-rate KPI of 58.68% while prose reports 73.79%. These are agent defects as well as evaluator limitations; see K01–K04 in the handoff. |
| DEV-03 | Completed 3/3; January 1995 net revenue about 260.32M. | `january_net_revenue` passed 3/3. |
| DEV-04 | Completed 3/3 after DEV-03 in the same persisted conversation. Metadata cites the completed source turn with `resolution_origin=persisted`; SQL uses January 1995 and `MACHINERY`. Reload returned HTTP 200. | `january_machinery_net_revenue` passed 3/3 (about 50.87M). This confirms the follow-up scope reached SQL in these runs. |
| DEV-05 | Completed 3/3 without asking the user to choose a dimension. The answer discloses March 1995 as the derived comparison for April and reports April revenue about 255.38M vs March 263.82M. | Totals, segment and region contribution oracles were `not_assessed` in all three runs; do not treat dimensions or causes as numerically validated. Human narrative review remains pending. |
| DEV-06 | Fresh conversation asked for a time period 3/3; 0 SQL dispatches each time. | Expected clarification behavior; narrative review pending. |

The first live captures made before the final reviewer findings remain preserved as historical artifacts and are not used as final-code evidence. Only the three run IDs above support the remediation result. No holdout run was used to shape behavior.

The follow-up read-only audit of DEV-01/02 identified additional presentation/semantic defects: DEV-01 has a Q2 KPI containing Q1's value in two runs despite separate totals and contribution tasks; DEV-02 has the sort, KPI and mixed-date-role issues above. The KPI hydrator selects the first result row and can fall back to an arbitrary numeric cell. Fixing scope, evidence binding and presentation belongs to the later gates recorded in [the handoff backlog](gate-0-known-issues.md), rather than another G0 runtime patch.

### Final code review

Review findings were resolved in successive read-only review rounds: independent questions no longer inherit an unrelated pending clarification; incomplete/clipped context cannot be reused as complete scope; inherited assumptions survive paraphrase through structured metadata; a changed period gets a newly derived authoritative pair; current `comparison_kind` controls whether the pair is used, independent of DIRECT/MULTI_STEP; and the wrapper accepts a registered full node ID. The final reviewer found no remaining Critical or Important code issues.

| Fingerprint | SHA-256 |
| --- | --- |
| Raw diff | `d737a4e9b58792b8b3f48fa49d4ea5030d9d84f38b1dacc91c8897e992bdd7ad` |
| Code manifest including untracked Python modules | `36283db18e4be3970dbfd21264d9ede2ae011b4351bacaa081069f160c068da0` |
| `src/agents/turn_resolution.py` | `75fa198d90cc63243fe409c130afa1a2b07e556f49b9888ccb147f7e59a56d4c` |
| Reviewer verdict | `APPROVE` — `gpt-6.1-sol`, `xhigh` |

Reproduction commands for the final remediation workflow:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\ruff.exe check .
git diff --check
.venv\Scripts\python.exe -B -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --preflight
.venv\Scripts\python.exe -B -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --live --repeat 3 --run-label gate-0-context-clarification-final
graphify update .
```

## Fingerprints and data provenance

| Item | Value |
| --- | --- |
| Baseline commit | `82573df39bda285f69027b8fe76e79da55f70290` |
| Before app-source SHA-256 | `df6ef05e1f29adddf8af7386ddb80668a79184938fce65a2e54d77be5483f75f` |
| After app-source SHA-256 | `e1b77b9573df3a3c72d305d02e26738fcef07e4f445088ac3e1e355d767521ac` |
| TPC-H warehouse SHA-256 | `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` |
| Development dataset SHA-256 | `5b73974314b4d21ac3f4d9288f7a7c2fd85683cd64ed718a9c6648df84566da6` |
| Holdout dataset SHA-256 | `c36be2d569b6b0062ee3283054f36e7018c7d3c68c0ad06551a77e18298bbeb7` |
| Provider/models | Gemini; `gemini-3.5-flash-lite` for tier 1 and tier 2 |
| Runtime | Python 3.11.9; DuckDB 1.5.5; SQLGlot 30.18.0; Windows |
| Analysis settings | 3 tasks, 5 SQL queries, 120 seconds, max retries 3; Analyst role; demo auth and LangSmith tracing disabled |

The manifests store credential presence only; no credential values or `.env` contents are recorded. Settings are the actual allowlisted worker values. The manifest distinguishes application settings from the parent process startup/case/shutdown watchdogs and does not claim every setting has a runtime enforcement hook. The original before/after live pair predates later generic evaluator reliability fixes and holdout-only scenario revisions; its fingerprints are recorded above. The separate §15 remediation runs below use their own final app-source SHA, and the before run used a detached worktree at the baseline commit. The warehouse path remained read-only in both sets.

The golden source retained the expected row counts: region 5, nation 25, supplier 1,000, customer 15,000, part 20,000, partsupp 80,000, orders 150,000, and lineitem 600,572. Both datasets validate against this source. Every oracle is one SELECT and runs against a copied, read-only database with external access disabled.

## Lifecycle findings and changes

The original API suite reproduced two failures: readiness returned 503 for an active read-only warehouse connection, and the HITL test attempted to open the same DuckDB file with incompatible connection settings.

The fix centralizes the shared read-only connection configuration, removes readiness's read-write fallback, tracks whether the connector owns a connection before closing it, resets the owned connector at shutdown, and disposes the async application database engine/session factory. The HITL regression test reuses the already-open connector. These changes address connection lifecycle; they do not alter agent reasoning or business semantics.

The live worker now validates resolved database/checkpoint/pending/warehouse/trace paths before importing the connector or API modules. It runs with an isolated environment and synthetic `.env` storage-path traps, separate storage per conversation chain, and a copied warehouse. The parent snapshots checkout `data/` and `outputs/`, source code, and warehouse after each chain. Worker termination and cleanup are guaranteed on monitor/setup exceptions; if the process cannot be stopped, the temp root is retained and cleanup failure is reported.

## Verification — original lifecycle baseline (2026-12-03)

| Check | Result |
| --- | --- |
| `scripts/run_chat_first_backend.py --group all` | API: 103 passed; HITL: 29 passed; eval: 52 passed |
| `.venv/Scripts/ruff.exe check .` | Passed |
| Development preflight | Passed; run `20261203T143807Z-6f8fb256` |
| Holdout preflight | Passed; run `20261203T143621Z-a62deb71` |
| Final before live run | Captured; run `20261203T140712Z-7525b6f7` |
| Final after live run | Captured; run `20261203T140931Z-1fff3ad6` |
| Graph update | `graphify update .` passed after the final code edits |

Both original live runs used the full ASGI API route, the same provider/models, settings, development dataset hash, and warehouse hash. All cases had successful HTTP requests, valid terminal `QueryResponse` schemas, matching persisted assistant turn evidence after reload, and no worker timeout. Both summaries report `oracle_status=passed`, `integrity_status=passed`, `cleanup_status=passed`, and an empty error list. Each run recorded eight benign Google GenAI library warnings, with zero provider errors and zero fallback events. The final remediation run set and its separate counts are in §“Supplemental remediation — Gate 0 §15”.

The original live captures represent the evaluator and holdout revisions available at capture time and do not include the later context/clarification remediation. Use the separate three-run remediation set above for current agent behavior. No holdout was exposed to live evaluation.

- [Final before summary](../../../outputs/self-service-analytics/gate-0/20261203T140712Z-7525b6f7/summary.json) · [observations](../../../outputs/self-service-analytics/gate-0/20261203T140712Z-7525b6f7/observations.json)
- [Final after summary](../../../outputs/self-service-analytics/gate-0/20261203T140931Z-1fff3ad6/summary.json) · [observations](../../../outputs/self-service-analytics/gate-0/20261203T140931Z-1fff3ad6/observations.json)
- [Development preflight](../../../outputs/self-service-analytics/gate-0/20261203T143807Z-6f8fb256/summary.json) · [holdout preflight](../../../outputs/self-service-analytics/gate-0/20261203T143621Z-a62deb71/summary.json)

Earlier iterative artifacts remain preserved. Only the final pair above is used in the comparison below.

## Development case results — original baseline pair

| Case | Before | After | Numeric evidence |
| --- | --- | --- | --- |
| DEV-01 | Completed; 2 SQL dispatches, 8 cost-probe events, 2 approvals | Completed; 1 SQL dispatch, 4 cost-probe events, 1 approval | Quarter totals not assessed in either run. Segment contribution: not assessed before, passed after. |
| DEV-02 | Completed; 1 SQL dispatch, 2 cost-probe events | Completed; 1 SQL dispatch, 4 cost-probe events, 1 approval | Automated `needs_review`: the short `final_answer` omits the date role, but `detailed_insight` says order date. The order-date oracle's top result matches Supplier#000000912 at 76/103 (0.737864; 73.79%). The full artifact is not automatically comparable yet: its singular count-column aliases and percent-form rate are not represented by the current oracle metadata. |
| DEV-03 | Completed; 1 SQL dispatch, 4 cost-probe events, 1 approval | Completed; 1 SQL dispatch, 4 cost-probe events, 1 approval | January net revenue passed both runs. |
| DEV-04 | Clarification; no SQL | Clarification; no SQL | Not assessed; follow-up failed to reuse January/MACHINERY context. |
| DEV-05 | Clarification; no SQL | Clarification; no SQL | Not assessed; explicit April scope still prompted clarification. |
| DEV-06 | Clarification; no SQL | Clarification; no SQL | Expected behavior observed. |

The different DEV-01/DEV-02/DEV-03 SQL and approval counts show model/run variance; they are not attributed to a broad quality improvement. The evaluator stores all SQL dispatch/result events, cost probes, approval evidence, response and reload evidence, plus provider events. Task IDs and trace IDs are attached when exposed by the response; otherwise the artifact names the source as unavailable. Cost probes link to a unique dispatch by SQL hash when possible.

DEV-02's question does not specify whether 1995 means order, ship, or receipt date. Its three independent oracle alternatives use exact `Decimal` ratios derived from integer counts. SQL and `detailed_insight` both identify order date; the automated selector only scans the short `final_answer`, so it returns `needs_review` despite the detailed disclosure. The independent order-date oracle's top supplier matches the answer's counts, with a raw rate of 0.737864 displayed as 73.79%. The run still has no automatic full-table numeric verdict: the actual artifact uses `late_delivery_count`/`total_delivery_count` aliases absent from the oracle metadata, and represents the rate as a percentage. Human review should decide whether the detailed disclosure is sufficient, inspect the full ranking/counts and sample floor, and consider the truncation note. The harness should be generalized to inspect all user-visible answer text and declare output units before using this selector for future cases; this does not add a DEV-specific branch.

## Holdout freeze and generalization scope

The holdout contains 38 cases: 26 independent questions and six two-turn chains. It includes order/ship/receipt date roles, ascending and descending rankings, minimum sample floors of 100, 110, and 250, an ascending ranking with eligible suppliers, a separate 250-row threshold with no eligible suppliers, a request for attributes absent from the source, and a false categorical premise. The final holdout hash is recorded above. It was validated and its SELECT-only oracles were executed offline; no live holdout run or holdout-based prompt/router change was made.

No `DEV-*` branch, expected response, or business-rule shortcut was added to app code. The evaluator's selectors/comparators use dataset metadata and SQL structure. The separate §15 change is a generic Preflight/context contract, not a DEV-specific prompt branch. Numeric pass/fail is one measure only; overall generalization still requires varied holdout and narrative review at later gates.

## Narrative review

The rubric uses five dimensions scored 0–2: scope/assumptions, numeric correctness, objective completeness, analysis quality, and limitations/recommendations. Answers/partials require at least 8/10 with no zero dimension; clarifications are reviewed against their expected behavior. The six cases remain `pending_review`; the code reviewer does not score narrative content. The user explicitly accepted G0 as a baseline with these unentered scores on 2026-12-04; they are carried forward rather than represented as completed or passed.

| Case | Review status | Human review focus |
| --- | --- | --- |
| DEV-01 | Pending | Quarter totals remain `not_assessed`; inspect the one segment pass among three runs, explanation, next checks, and causal caution. |
| DEV-02 | Pending | Decide whether the date role is sufficiently disclosed; inspect varying top suppliers, exact counts/rates, rank, the ≥100 floor, full table/truncation, and automated selector limitations. |
| DEV-03 | Pending | Numeric pass in all three remediation runs; review communication context and scope. |
| DEV-04 | Pending | Numeric pass in all three; verify persisted source turn, January/MACHINERY SQL scope, and response. |
| DEV-05 | Pending | Review disclosed March baseline, April premise, explanation and proposed next checks; totals and dimension oracles are not assessed. |
| DEV-06 | Pending | Fresh-chat clarification and zero SQL observed in all three; confirm wording is appropriate. |

## Reproduction commands

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\ruff.exe check .
.venv\Scripts\python.exe -B evals/self_service_runner.py --preflight --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb
.venv\Scripts\python.exe -B evals/self_service_runner.py --preflight --dataset evals/datasets/self_service_holdout_vi.json --db-path data/tpch.duckdb
.venv\Scripts\python.exe -B evals/self_service_runner.py --live --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --run-label after-final-worker-bootstrap
```

The before run used a detached worktree at the baseline commit with the evaluator and datasets available at that capture time. The after run used the working tree at its capture time. Both used the same development dataset hash and unchanged golden warehouse; the app source behavior is represented by the before/after fingerprints above. Later evaluator reliability fixes and holdout-only revisions were not part of those live captures. No holdout live run was performed.

## Handoff and definition of done

- Original G0 lifecycle work and the supplemental context/clarification implementation, regressions, three-run capture, integrity/cleanup checks, and code review are complete.
- DEV-04 context reuse and DEV-05 open investigation now have final-code live evidence. Carry DEV-02's date-role disclosure and evaluator mapping gap, DEV-01's incomplete oracle assessment, and any narrative-quality findings into later semantic work; do not add DEV-specific branches.
- A single numeric pass does not show broad self-service behavior. G1–G6 should use the frozen holdout and broader metric/date/grain/continuation coverage.
- **Approved code review:** `gpt-6.1-sol` (`xhigh`) returned `APPROVE` for final raw diff fingerprint `d737a4e9b58792b8b3f48fa49d4ea5030d9d84f38b1dacc91c8897e992bdd7ad`; no Critical or Important findings remain.
- **Pending:** human scoring of all six development narratives. The report and run `review.json` files remain `pending_review` until those scores are supplied.
- **Closure decision:** G0 is accepted with known issues on 2026-12-04; the pending item above belongs to quality review and does not imply reopening G0 runtime. Use [the per-case handoff and acceptance matrix](gate-0-known-issues.md) when reviewing subsequent gate plans. G1–G6 have not been implemented by this documentation update.

## Definition-of-done checklist

- [x] Code/source fingerprint, provider/model, runtime, actual allowlisted settings, source/dataset hashes, and row counts recorded without secrets.
- [x] Development and holdout validate; SELECT-only oracles execute on the golden source; holdout was not used for live tuning.
- [x] Both connection lifecycle failures fixed; API/HITL/eval groups pass; Ruff passes.
- [x] Final before and after live runs capture all six cases with terminal responses, approvals where requested, and persisted reload evidence.
- [x] No provider errors/fallbacks or worker timeouts obscure the final runs; both integrity/cleanup summaries pass.
- [x] Numeric comparator fixtures cover correct/mismatched values, aliases, ordered rows, exact ranking, and exact derived ratios; DEV-03 has live numeric evidence.
- [x] Source warehouse, protected storage, canaries, and app source remained unchanged during each run; worker resources were cleaned.
- [x] Connection/readiness changes remain within lifecycle; supplemental Preflight/context changes are generic and contain no DEV-ID dispatch or expected-answer rules.
- [x] User accepted baseline closure with known issues; per-case evidence and unresolved rubric scores are recorded and handed off. This replaces the prior no-pending-scores closure condition by explicit user decision; it does not grant quality PASS.
- [x] Final remediation code review returned `APPROVE` for fingerprint `d737a4e9b58792b8b3f48fa49d4ea5030d9d84f38b1dacc91c8897e992bdd7ad` with no Critical or Important findings.
