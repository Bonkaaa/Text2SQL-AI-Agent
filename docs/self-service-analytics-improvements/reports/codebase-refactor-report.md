# Codebase Refactor Report

**Status:** Milestones A, B1–B6, C1–C3, D1–D5, E1–E2 and F1–F2 are implemented and independently reviewed. The frontend full-suite baseline still has 39 failures; focused changed-scope tests pass and the total failure count is unchanged after these refactors. This refactor report does not change or extend the historical Gate 4 approval.

## A0 — Baseline

- Baseline Python source fingerprint: `b6e8c3f55ace265966dbaaf502d0f6d85c8ab2943ccd56bf557d0878c73b4135` (`dirty=True`). This is the Gate 4 approved fingerprint recorded in [gate-4-report.md](gate-4-report.md).
- Gate 4 scoped 33-file manifest SHA-256: `8f7503743d69089218dd41352b2a2e01cae8b205d7a2c28e5ae0306f6a6e2b0d`.
- Original verifier test module SHA-256: `60faaab339998f6e71c91d0e0510726365d612ffc0fcc2373b4dcfdae152c432`; it contained 57 top-level tests. The complete baseline node list is preserved in [codebase-refactor-gate4-baseline-test-nodes.txt](codebase-refactor-gate4-baseline-test-nodes.txt).
- Baseline backend harness: 713 passed (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 57).
- The seven public exports from `src.agents.analytics.verification` were recorded and retained: `PreExecutionVerificationResult`, `evaluate_completion`, `select_verified_fact`, `validate_and_reconcile_narrative`, `verify_post_execution`, `verify_post_execution_sync`, and `verify_sql_pre_execution`.
- Baseline private test imports from the facade were `_active_cohort_nonnull_cols`, `_active_where_date_predicates_match_extracted_scope`, `_build_totals_verification_sql`, `_check_rollup_sql_conditions`, `_extract_domain_entities_in_text`, `_render_fact_headline_summary`, `_resolve_entity_spans_in_text`, `_validate_conditional_predicate_in_agg`, and `_verify_cohort_only_predicate`. The current tests import SQL proof helpers from `verification_core.sql_core` and narrative helpers from `verification_core.narrative`.
- Baseline monkeypatch seams were recorded: `ResponseSynthesizer.__init__/synthesize`; `nodes_mod.ResponseSynthesizer` and `checkpoint_session_analytics_progress`; `sup_mod.evaluate_input_preflight`, `get_bound_turn_scope`, `get_session_analytics`, and `run_supervisor`; `sess_mod.get_bound_turn_scope`, `get_session_analytics`, and `save_session_analytics`; `cli_mod.get_settings`; plus the dotted targets `src.agents.supervisor.evaluate_input_preflight` and `src.agents.analytics.query_budget.aexecute_budgeted_verification_query`.
- The baseline test file was backed up outside the repository under `%TEMP%\gate4-refactor-baseline\` to allow name and source-hash comparison without retaining a second production test module.

## A1 — Test organization

Moved the original tests into behavior-focused modules under `tests/agents/verification/`: SQL scope, post-execution and period mapping, narrative, completion, and entrypoints. Shared fixtures/helpers are in `_support.py`. Existing assertions were moved without semantic edits.

An AST name comparison against the baseline found all 57 original tests exactly once, with no missing or duplicate names. One additional regression test covers `--node-id` selection under the newly registered Gate 4 directory and rejects a path traversal attempt. `scripts/run_chat_first_backend.py` now registers the directory and restricts selected nodes to files within the registered group surface.

## A2 — Compatibility facade and core modules

Added `src/agents/analytics/verification_core/` with `common.py`, `completion.py`, `narrative.py`, and `sql_core.py`. `src/agents/analytics/verification.py` remains a compatibility facade exporting the same seven names. Private test imports point at implementation owners; the implementation modules do not route imports back through the facade. Moved common helpers, completion, and narrative functions were checked for AST parity during extraction.

## Validation

On Python fingerprint `2249067c98fc01aba5f37271b0db8ea9f0a1bfab535a52edb29a5c9b2b4d64e7` (`dirty=True`):

- `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all` — **714 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 58).
- The runner confirmed its canaries and checkout `data/` and `outputs/` remained unchanged.
- `.venv\Scripts\ruff.exe check src tests scripts` — passed.
- `git diff --check` — passed; Git emitted only existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph now has 6,625 nodes, 21,015 edges, and 285 communities.
- No live provider calls were used.

## Review and remaining work

The first independent review requested two changes: support Gate 4 node selection inside the registered test directory, and move shared coercion/formatting out of `sql_core.py`. Both were implemented. A later review noted that 35 async test decorators were not preserved; all 35 baseline `@pytest.mark.asyncio` markers were restored and checked against the baseline. The final independent review found no Critical, Important, or Minor findings, no import-cycle or monkeypatch compatibility issue, and confirmed all 57 baseline tests occur exactly once with one new runner test.

At the time of the A review, Milestones B–F had not started. The current refactored fingerprint is regression evidence for its milestone only; the historical Gate 4 approval remains scoped to its original fingerprint and manifest. Do not describe a refactored fingerprint as externally approved until its own review and required acceptance checks are complete.

## B1 — Expression and relation helpers

Moved 33 top-level definitions and 12 related constants from `verification_core/sql_core.py` into `verification_core/sql_expression.py`. The extracted cohesive group includes numeric/cast expression normalization, CTE and source binding, scalar constant evaluation, date-column recognition, and Boolean branch splitting. The extracted functions have no calls back into the remaining verifier module; `sql_core.py` imports the helpers it still uses from the new owner. An AST comparison confirmed all moved definitions are identical to their pre-move forms.

On Python fingerprint `139adbedfb3ea0cfff527e235b14b65dc9b7fdb4b00f34772dd8f3d0858f0a11` (`dirty=True`):

- Full backend harness — **714 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 58); canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with the existing LF/CRLF normalization warnings.
- `graphify update .` — completed after the code move.
- Independent read-only B1 review — **no findings**. Reviewer confirmed 129 top-level definitions and 19 constants are preserved exactly once and AST-identical, with no dependency cycles or imports back into `sql_core.py`/the compatibility facade.

B2–F remain unimplemented. This B1 fingerprint is not a new Gate 4 approval.

## B2 — Scope proof and SQL predicate semantics

Moved 37 scope/date helper functions, the `_ColConjunctEval` result type, and `_TPCH_REQUIRED_NONNULL_COLS` into `verification_core/sql_scope.py`. The moved dependency closure keeps tautology/contradiction recursion together and retains period-window predicate matching with the shared scope proof used by pre-execution and cohort callers. Test and narrative private imports now target `sql_scope.py` or `sql_expression.py` directly where those modules own the helpers. AST parity against the pre-B2 snapshot passed for every moved definition and constant.

On Python fingerprint `709497351a91c5582c0b25ae31e3c08b64aa5350bc34d3dd7f3094519f93f8f8` (`dirty=True`):

- Full backend harness — **714 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 58); canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with the existing LF/CRLF normalization warnings.
- `graphify update .` — completed after the code move.
- Independent read-only B2 review — **no findings**. Reviewer confirmed all 96 pre-B2 top-level definitions remain exactly once and AST-identical across the current modules, seven constants are preserved, and there are no cycles or back-imports from scope to `sql_core.py`/the facade.

B3–F remain unimplemented. This B2 fingerprint is regression evidence, not a new Gate 4 approval.

## B3 — Metric proofs and pre-execution coordination

Moved metric formula, conditional aggregate, and rate numerator/denominator helpers into `verification_core/metric_proofs.py`. Moved the pre-execution coordinator and its local helpers into `verification_core/pre_execution.py`. The coordinator consumes metric, scope, and expression modules directly; it does not import from `sql_core.py`.

The sync and async post-execution entrypoints were moved together into `verification_core/post_execution.py` during this milestone. The async entrypoint calls the synchronous implementation; keeping them together avoids a reverse import from `sql_core.py`. Remaining period mapping and post-processing helpers stay for B4.

The first B3 review noted that fallback warnings used the expression module's logger namespace. `post_execution.py` now owns its logger. On Python fingerprint `f1812f89c965851f9345a23b33c2e515fdc3e9f8367ffc30cdbb7e7c1c4a6837` (`dirty=True`):

- AST parity against the pre-B3 snapshot — all 58 original `sql_core.py` definitions and 7 constants remain exactly once and AST-identical.
- `verification.py` retains the same seven public exports; callable signatures were inspected after moving the entrypoints.
- Full backend harness — **714 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 58); canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings; `graphify update .` completed.
- Independent read-only B3 review — **no findings after the logger fix**. The reviewer confirmed all 58 baseline definitions and seven constants remain exactly once and AST-identical, facade exports/signatures match, and imports are acyclic. No live provider calls were used.

B5–F remain in progress. The B3 fingerprint is regression evidence, not a new Gate 4 approval.

## B4 — Period mapping and post-execution ownership

Moved the period label, projection, rounding, and period-delta helpers plus month-label constants into `verification_core/period_mapping.py`. Moved the remaining post-execution helpers and public `select_verified_fact` implementation into `verification_core/post_execution.py`. Moved `_question_requests_next_checks` into `common.py` because both narrative and completion use it. Removed the emptied `sql_core.py`; no source or test imports refer to it. The `verification.py` facade keeps the same seven public names and signatures.

The pre-B4 `sql_core.py` snapshot was compared with the new owners: all 24 definitions and four constants remain exactly once and AST-identical. The Gate 4 test imports for private post-execution helpers now target their owning module.

On Python fingerprint `212fb4894b9d7c5d2f539ade2c68909438ed12a88ef562ce8ad35ddd0a3b2ebc` (`dirty=True`):

- Focused Gate 4 verification suite — **58 passed**.
- Full backend harness — **714 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 58); canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with the existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,665 nodes, 21,286 edges, and 292 communities.
- Independent read-only B4 review — **no Critical, Important, or Minor findings**. The reviewer confirmed facade compatibility, exact AST preservation, resolving imports and no cycles. No live provider calls were used.

B5–F remain in progress. The B4 fingerprint is regression evidence, not a new Gate 4 approval.

## B5 — Artifact processing

Replaced positional candidate tuples with named internal dataclasses. Extracted per-artifact processing from the large nested closure into `_process_single_artifact`, with explicit context, result accumulator, and shared fact-ID allocator. Fact extraction retains rate → period → standard ordering. `_normalize_artifact` now returns normalized SQL/row metadata without mutating the result; `_build_artifact_lineage` separately validates attempt/source lineage and constructs `ArtifactCoverageLineage`. The per-artifact coordinator applies findings and `no_data_valid` updates in the original order. A characterization test added before extraction checks artifact order, fact-ID order, and reversed-input behavior against the original closure.

On Python fingerprint `43db4d8bfdfe7d44f749edcb2cf63b0882ed65405bf95d39cd9db51896de10e3` (`dirty=True`):

- Focused verification suite — **59 passed**.
- Full backend harness — **715 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 59); canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,694 nodes, 21,405 edges, and 282 communities.
- No live provider calls were used. The first B5 independent review found one Important finding because normalization and lineage/result mutation were combined; the follow-up patch separates those responsibilities. Follow-up independent review confirmed the finding is resolved, found no Critical/Important/Minor issues, and confirmed preserved ordering, `no_data_valid`, facade signatures, and the acyclic import DAG. No new case-specific branching was found.

This B5 fingerprint is regression evidence, not a new Gate 4 approval.

## B6 — Reconciliation and final assembly

Moved rollup fact generation, cross-artifact total/contribution reconciliation, directional premise checks, and `AnalysisVerification` assembly into separate helpers in `verification_core/reconciliation.py`. The post-execution sync function now coordinates artifact processing, the existing budgeted verification-query fallback, reconciliation, and result assembly. The reconciliation provenance helper requires callers to provide verdict, proof method, `scale`, `display_scale`, derivation inputs, and source/attempt identity; it has no default verdict. Retained `_check_rollup_sql_conditions` as a compatibility import for existing private test imports.

The full-harness run used Python fingerprint `e8b46279f0e9cf7c2b4c770bb29c06e86e6dbca5157993a7e6c54913b4d18548` (`dirty=True`). After the reviewed one-line cleanup, the final B6 source fingerprint is `178f1a71547c3313a62903f05c4d940fe8b9756de743798d9de2aa88f9f72e1a` (`dirty=True`):

- Focused verification suite — **59 passed**.
- Full backend harness — **715 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 59); canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed after final code cleanup; graph has 6,705 nodes, 21,483 edges, and 297 communities.
- The first focused run caught the moved private helper import in one existing test; the post-execution compatibility alias was restored and the complete focused suite then passed. No live provider calls were used.
- Independent B6 review found one Minor (duplicate premise result initialization); it was removed and reviewer confirmed no remaining findings. This fingerprint is regression evidence, not a new Gate 4 approval.

## C1 — Verification query transport

Added `verification_transport.py` to build the shared totals-verification request and map successful responses into typed `QueryArtifact` objects. Sync and async adapters still own their distinct dispatch calls and retain their existing terminal, cancellation, slot-count, active-time, exception, and fallback timing checks. Added a sync characterization test for request/response mapping, strengthened the existing async fallback test to check the mapped artifact, and covered invalid/failed response rejection.

On Python fingerprint `3725531fcafd312d0b73810923b927add06e10b3843c6709d32f264df1a40684` (`dirty=True`):

- Focused verification suite — **62 passed**.
- Full backend harness — **718 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 62); canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,716 nodes, 21,522 edges, and 319 communities.
- No live provider calls were used. Independent C1 review found no findings; request values, mapping defaults, fallback guards/timing, artifact ordering and compatibility remain unchanged, with no case-specific branching. This fingerprint is regression evidence, not a new Gate 4 approval.

## C2 — Narrative, completion and package finalization

Added typed `VerificationFinalization` and `reconcile_response_package` in `verification_core/finalization.py` to share narrative validation and completion evaluation. Migrated analytics presentation, Supervisor payload reconciliation, approval response, and resume fallback. Each caller passes evaluation, selected facts, terminal/budget state, narrative validation policy, and next-check timing explicitly; caller-owned status guards remain outside the helper. The intermediate analytics `completion_node` remains unchanged for bounded replan.

On Python fingerprint `faf86e6e20cb61ac962135aad7855963e1f7d469b957395d16c296ba8c4a741c` (`dirty=True`):

- Focused narrative/completion/approval/resume suites — **56 passed**.
- Full backend harness — **718 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 62); canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,722 nodes, 21,569 edges, and 297 communities.
- A separate fake-model test `test_supervisor_invoke_with_mock_model` still fails when run alone with `Model call limits exceeded: thread limit (100/100)`; the C2-focused supervisor suite had 38 passing tests and this failure is outside the migrated finalization paths. Independent C2 review found no findings and confirmed the retained bounded-replan node, caller-owned terminal/lineage policies, and acyclic imports. This fingerprint is regression evidence, not a new Gate 4 approval.

## C3 — Shared predicate mechanics

Added `_PredicateConjunctEvidence` and `_predicate_conjunct_evidence` in `verification_core/sql_scope.py`. The helper performs the existing effective-AND normalization once and records reusable syntax evidence: outer and referenced column names, source identity, opaque operands, unconditional tautology, and the full `_ColConjunctEval` result for single-column predicates. Reused it from WHERE scope matching, cohort-only predicates, and conditional aggregate predicates. Each caller still decides how the evidence affects its own verdict: WHERE widening/missing-filter policy, cohort and date-window policy, and conditional aggregate payload/NULL policy remain separate. Same-name columns across sources remain unverifiable, including when embedded in a mixed-column compound. The WHERE adapter handles unconditional tautologies before source-mismatch evidence and keeps provable widening behavior. Same-source self-comparisons retain their NULL-aware proof behavior. Independent review raised and resolved two Important findings (alias evidence propagation and tautology ordering); final C3 review found no remaining findings, no case-specific branching, and no import cycle.

On Python fingerprint `d30ef58c0b34e64a72505936f16109768fb8cc6ff75acd517de2eff50229846c` (`dirty=True`):

- Focused SQL-scope characterization suite — **29 passed**, including multi-alias comparisons, same-source controls, `=`, `<>`, `IN`, `NOT IN`, mixed-column compounds, WHERE/cohort/aggregate/rate outcomes, and tautology precedence/widening controls.
- Full backend harness — **719 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 63); runner confirmed canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,729 nodes, 21,609 edges, and 302 communities.
- No live provider/API calls were used. This fingerprint is regression evidence, not a new Gate 4 approval.

## E1 — Eval dataset contracts and independent oracle comparison

Moved eval schemas, read-only SQL validation, dataset validation/selection, and alias metadata validation into `evals/self_service_contracts.py`. Moved DuckDB oracle row execution and result comparison (aliases, decimal precision/units, ties/rankings and derived ratios) into `evals/self_service_oracle.py`. `evals/self_service_runner.py` re-exports the prior public/private names and retains run/rescore/worker orchestration and the `python -m` entrypoint. The oracle module imports only eval contracts and DuckDB; it does not import production verification logic.

On Python fingerprint `35d83403c5a78d262bc29144287728adaacb05f10e9a847706d6d9c1428d4566` (`dirty=True`, 151 source/eval/runner Python files):

- Eval runner and dataset suites — **95 passed before extraction and 95 passed after extraction**.
- Full backend harness — **720 passed** (API 122, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 63); runner confirmed canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,782 nodes, 21,661 edges, and 306 communities.
- Independent read-only E1 review found no findings. The reviewer confirmed one-way contracts/oracle dependencies, runner compatibility exports and CLI entrypoint, and generic comparison coverage. No pre-extraction source snapshot was available for AST parity comparison; the focused before/after suites and backend harness are the available parity evidence. No live provider/API calls were used. This fingerprint is regression evidence, not a new Gate 4 approval.

## E2 — Isolated evaluation worker runtime

Moved the child worker runtime and worker-specific safety helpers to `evals/self_service_worker.py`: restricted environment construction, worker storage validation, PII/secret handling, provider and SQL event capture, response provenance, and the authenticated isolated API run. `self_service_runner.py` keeps run/rescore orchestration, temporary-root and canary setup, process launch/monitoring, watchdogs, integrity checks and cleanup. The runner still owns `_worker_cli` and case-id splitting; its wrapper resolves runner-level `_worker_run` and splitter symbols so existing patch points remain effective. The `python -m` entrypoint, flags and artifact shapes remain unchanged.

On Python fingerprint `891d9d3b2084d7afd5f5941de559fe10d4d5f69fb0f8e652733a1435166bc278` (`dirty=True`, 152 source/eval/runner Python files):

- Eval runner and dataset suites — **95 passed before and after extraction**; the final suite is **96 passed**, including a regression test for runner-level worker CLI patch points.
- Full backend harness — **721 passed** (API 122, HITL 35, evals 96, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 63); canaries and checkout `data/`/`outputs/` were unchanged.
- CLI `--help` smoke check — passed with the existing options. Full Ruff — passed; `git diff --check` — no whitespace errors, with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,791 nodes, 21,748 edges and 320 communities.
- Independent read-only review found no findings. It confirmed the runner/worker dependency direction, preserved runner-level monkeypatch seams, and retained environment isolation, storage validation, secret masking, PII redaction, provenance, process cleanup and watchdog behavior. No pre-extraction snapshot was available for AST comparison; reviewer did not run tests or call providers.
- No live provider/API calls were used. This fingerprint is regression evidence, not a new Gate 4 approval.

## F1 — Pure workspace message and approval state

Moved `WorkspaceMessage` and notification types plus status/content classification, trace-event merge, approval advancement/staleness and existing-message reconciliation into `src/frontend/hooks/workspace-message-state.ts`. `useWorkspace.ts` re-exports the prior type names and passes each conversation’s retired-approval set to the pure helpers; state mutation, notifications, request revisions and account-generation guards remain in the hook.

- Existing workspace/multiturn/notification tests — **37 passed before extraction; 50 passed after**, including 13 new generic helper tests for statuses, trace ids, retired/current approvals and message data preservation.
- `npm --prefix src/frontend run type-check` — passed. Independent read-only review found no findings; it confirmed the helper logic matches the prior inline behavior and `useWorkspace` exports/return shape and async guards remain intact. The reviewer did not run tests.

## F2 — Workspace trace stream lifecycle

Moved per-turn stream controller management, event cursor/resume, terminal/closed/unavailable handling, reconciliation, bounded reconnect delay, online/focus wake-up and scoped abort/cleanup into `src/frontend/hooks/workspace-trace-stream.ts`. `useWorkspace.ts` supplies the current account-generation, mounted/deleted state, conversation reader, loading predicate and event updater; it still aborts on unmount, account reset and conversation deletion, and callers retain the returned controller for request-finally aborts.

On the combined F1–F2 frontend source/test fingerprint `0343edd6ef29366415e8b1689ae19217e8a4bdfefafca2499bc68f7e05c69894` (five workspace hook/module/test files):

- Focused workspace, message-state and trace-lifecycle suites — **59 passed**; frontend type-check — passed.
- Full frontend test suite — baseline **39 failed / 110 passed (149 total)**; after F1–F2 **39 failed / 132 passed (171 total)**. All **22 added tests passed**; the existing workspace-focused suites passed. The unchanged baseline failure count is in unrelated UI/navigation/storage assertions; the full suite still exits nonzero.
- Full Ruff — passed; `git diff --check` — no whitespace errors, with existing LF/CRLF normalization warnings. Final `graphify update .` completed; graph has 6,811 nodes, 21,802 edges and 319 communities.
- Independent read-only F2 review found no findings. It confirmed prior stream outcomes/cursor/finalizer behavior, abort wiring and stale generation protection, and verified the reconnect-wait test checks online/focus listener removal. Reviewers did not run tests or provider calls.
- No live provider/API calls were used. These fingerprints are refactor regression evidence, not a new Gate 4 approval.

## D5 — Turn message and snapshot decoding

Moved persisted reference fingerprint normalization, canonical-context decoding, compact context summaries, and conversation-message-to-scope-state conversion to `src/api/analysis_context_messages.py`. `analysis_context.py` keeps its existing imports/re-exports and continues to own explicit/inherited/implicit scope decisions, clarification merging, resolver invocation and the database-backed message loader. No new resolver was introduced.

On Python fingerprint `c419fb279ca1f2f6b817c45f0017ab7a239ae13508b1c66b6201b71400eb1040` (`dirty=True`, 149 source/eval/runner Python files):

- Scope and conversation characterization suites — **41 passed before extraction and 41 passed after extraction**.
- Full backend harness — **720 passed** (API 122, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 63); runner confirmed canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,776 nodes, 21,727 edges, and 314 communities.
- Independent read-only D5 review found no actionable findings: the decoder module has no facade import cycle, old imports including private helper names still resolve, and ordered turns, reusable/superseded heads, nested metadata, malformed-context fallback and clarification defaults remain intact. The reviewer had no pre-D5 source snapshot for direct AST parity comparison; the focused before/after tests and full backend harness are the available parity evidence.
- No live provider/API calls were used. This fingerprint is regression evidence, not a new Gate 4 approval.

## D4 — Approval resume validation, dispatch and response assembly

Extracted `_validate_approval_resume_snapshot` to validate ownership, SQL/RBAC, saved analysis context and artifacts, source identity, durable budget, SQL hash, attempt reservation and context binding. Its result carries any budget and reserved-attempt state already validated, so the existing invalidation handler can still close/cancel that state on later validation failures. Extracted `_dispatch_approved_query` for approved SQL dispatch and `_assemble_resumed_query_response` for the completed continuation response. `continue_approval` retains lifecycle orchestration, budget binding/reset, audit, pending transitions, partial-result handling and graph continuation; dispatch still imports the current pipeline function at call time so existing monkeypatch behavior is preserved.

On Python fingerprint `3d775b166bcb88cc7204ed3a8d3b004000b2b4b86a8265044d7de331b98b7736` (`dirty=True`, 148 source/eval/runner Python files):

- Focused approval, invalidation, RBAC, execute-once and continuation tests — **50 passed, 2 skipped**.
- Full backend harness — **720 passed** (API 122, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 63); runner confirmed canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,771 nodes, 21,742 edges, and 317 communities.
- Baseline note: before the D4 change, `tests/test_api.py::test_resource_approval_expiry_and_cancel` failed both in the combined baseline selection and alone while seeding `Conversation(id="expiry-900")`, raising a duplicate-primary-key error. It is outside the changed paths and was excluded from the post-change focused selection; the full backend harness passed its configured API baseline.
- Independent read-only D4 review found no findings. Reviewer confirmed every validation reject passes any already-parsed budget/reservation to the existing invalidation handler, early rejects stay pre-dispatch, route claim/lease/consume and continuation budget/audit/transition ownership remain in place, and the dispatch/response callables retain their original import timing and patch seams. Reviewer did not run tests or make provider/API calls.
- No live provider/API calls were used. This fingerprint is regression evidence, not a new Gate 4 approval.

## D3 — Task executor responsibility extraction

Moved approved non-turn result hydration and terminal retry-exhaustion artifact mapping into named helpers. Extracted a single SQL/control-pipeline attempt into `_execute_task_attempt`; `aexecute_analysis_task` retains budget setup, task reservation, schema/context preparation, the bounded retry loop, final stop reason, and terminal task status. Attempt inputs that affect approval provenance and processing ownership are passed explicitly. The helper stays in `task_executor.py` so existing module-global monkeypatch points remain intact.

On Python fingerprint `56ba3532d371302c85dcda2cb09c359e2c3d247590a8d72fd59ea9f48fee5e86` (`dirty=True`, 148 source/eval/runner Python files):

- Focused retry, semantic-audit, approval-resume, and budget tests — **9 passed**.
- Full backend harness — **720 passed** (API 122, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 63); runner confirmed canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,762 nodes, 21,709 edges, and 306 communities.
- Independent read-only review found no actionable findings: retry/budget ownership remains in the outer function, attempt state is returned to the caller, approval provenance inputs are threaded through, and module-level monkeypatch seams remain. The reviewer had no pre-D3 source snapshot for direct body-parity comparison; focused before/after tests and the backend harness provide the available parity evidence.
- No live provider/API calls were used. This fingerprint is regression evidence, not a new Gate 4 approval.

## D1 — Intent resolution groups

Moved catalog/schema/dimension and expression resolution to `src/agents/analytics/intent_resolution/catalog.py`; metric lookup and RBAC to `metrics.py`; calendar periods and baselines to `period_baseline.py`; filter, sort and patch-conflict handling to `filters.py`; requirement construction to `requirements.py`; and source-version plus inherited-scope validation to `source.py`. Shared resolver errors and constants live in `_common.py`. `intent.py` keeps `resolve_analysis_intent` as the coordinator and re-exports the moved helper names used by existing API, test and application imports. Sort resolution now has explicit inputs and returns its result/provenance/conflict to the coordinator; clear, explicit and inherited paths remain separate.

On Python fingerprint `8d372ce2b3019cdccc063b4907d74b4bb685cb8342068f5075664a14a528ab04` (`dirty=True`, 147 source/eval/runner Python files):

- Intent and API context characterization suites — **96 passed** before extraction and **96 passed** after the final extraction. Three focused explicit/inherited/merge sort tests also passed after sort was moved.
- Full backend harness — **719 passed** (API 121, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 63); runner confirmed canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,749 nodes, 21,671 edges, and 317 communities.
- Independent read-only review found no actionable findings and confirmed the in-repository facade imports, one-way module dependencies, and explicit sort paths. The reviewer could not compare exact function bodies against a pre-D1 source snapshot in Git or `%TEMP%`; parity is covered by the before/after characterization suite and full backend run.
- No live provider/API calls were used. This fingerprint is regression evidence, not a new Gate 4 approval.

## D2 — Shared Supervisor preparation and normalization

Moved six shared helpers to `src/agents/supervisor_shared.py`: message text extraction, deterministic failure fallback, pipeline-execution integrity, HITL parsing, preflight-context hints, and canonical-scope message construction. `supervisor.py` retains its existing public exports and imports the moved helpers for both sync and async orchestration. Its `check_hitl_pending` adapter passes the current `supervisor.extract_message_text` symbol to preserve the existing monkeypatch seam. No retry, dispatch, budget or approval behavior moved.

On Python fingerprint `429e2ff398d8c8d10ee98255a8e213b3214571af81c203d48103ac998cea544f` (`dirty=True`, 148 source/eval/runner Python files):

- Focused helper, preflight/context and sync/async tests — **8 passed** before movement; **9 passed** afterward, including the text-extractor monkeypatch characterization.
- Full backend harness — **720 passed** (API 122, HITL 35, evals 95, Gate 1 305, Gate 2 53, Gate 3 47, Gate 4 63); runner confirmed canaries and checkout `data/`/`outputs/` unchanged.
- Full Ruff — passed; `git diff --check` — passed with existing LF/CRLF normalization warnings.
- `graphify update .` — completed; graph has 6,755 nodes, 21,679 edges, and 298 communities.
- Independent read-only review found no findings: public exports, sync/async use, monkeypatch resolution and acyclic imports are preserved; no case-specific branching was introduced.
- No live provider/API calls were used. This fingerprint is regression evidence, not a new Gate 4 approval.
