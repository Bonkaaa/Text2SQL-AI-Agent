# Codebase Refactor Implementation Plan after Gate 4

**Status:** Complete; Milestones A, B1–B6, C1–C3, D1–D5, E1–E2 and F1–F2 are implemented and independently reviewed. The frontend full-suite baseline still has 39 pre-existing failures; changed-scope tests pass and the failure count is unchanged. **Baseline Gate 4 approval:** Python fingerprint `b6e8c3f55ace265966dbaaf502d0f6d85c8ab2943ccd56bf557d0878c73b4135`. Refactor acceptance is separate from the historical Gate 4 verdict.

## Goal and invariants

Refactor the codebase in reviewable, independently testable patches, beginning with analytics verification. Preserve existing public APIs, persisted payloads, SQL proof semantics, fact values/verdicts/provenance, narrative behavior, and lifecycle controls.

- Keep `verified`, `unverifiable`, and `proven_contradiction` boundaries unchanged, including SQL NULL/three-valued logic, lineage, alias, outer join, and proof behavior.
- Preserve precision, fact/finding ordering and references, requirement/completion statuses, retry/budget/deadline/cancellation, RBAC and approval execute-once.
- Keep oracle/eval logic independent from production verification. Do not read/tune holdout, change warehouse data, prompts, provider schemas, or dependencies.
- Retain existing working tree changes. Do not reset, clean, commit or overwrite unrelated files.
- Keep `src.agents.analytics.verification` as a compatibility facade for its seven current public exports. Internal modules must not import back through that facade.
- Record each patch, source fingerprint, checks, reviewer verdict and remaining limitation in `reports/codebase-refactor-report.md`.

## Milestones and patches

### A — Baseline, tests and presentation/completion

**A0 Baseline — implemented:** Recorded the source fingerprint, scoped Gate 4 manifest hash, original test-module SHA-256, all 57 baseline node IDs, seven facade exports, nine private facade imports, monkeypatch targets, and isolated backend counts before movement. The exact node IDs and import/patch inventory are in [codebase-refactor-gate4-baseline-test-nodes.txt](../reports/codebase-refactor-gate4-baseline-test-nodes.txt) and [codebase-refactor-report.md](../reports/codebase-refactor-report.md).

**A1 Test organization — implemented:** Moved tests without changing existing assertions into `tests/agents/verification/` by SQL scope, post-execution/period, narrative, completion and entrypoint behavior. Updated the runner to register the directory and safely accept node IDs contained within that registered directory. All 57 baseline test names occur exactly once; one runner-selection regression test was added.

**A2 Facade plus presentation — reviewed:** Created `src/agents/analytics/verification_core/` with shared types/coercion/formatting, SQL core, narrative, and completion modules. The `verification.py` facade preserves all seven existing exports. Private test imports now target implementation modules; implementation modules do not import through the facade. Independent review found no Critical, Important, or Minor findings.

### B — SQL proof and post-execution

**B1 Expression/relation — reviewed:** Moved the numeric/cast/expression and CTE/source-binding group into `verification_core/sql_expression.py`; the cast/date strongly connected helpers remain together. Independent review found no Critical, Important, or Minor findings. **B2 Scope proof — reviewed:** Moved predicate classification, SQL 3VL, date coverage, active scope, period-window predicate matching, and non-NULL evidence as one dependency closure into `verification_core/sql_scope.py`. Independent review found no Critical, Important, or Minor findings. **B3 Metric/pre-execution — reviewed:** Moved conditional aggregate, formula, rate numerator/denominator proofs into `verification_core/metric_proofs.py` and the pre-execution coordinator/helpers into `verification_core/pre_execution.py`, keeping the policies separate. The independent review found no remaining findings after assigning the post-execution logger to its own module. **B4 Period/post-execution — reviewed:** Period label/projection helpers now live in `verification_core/period_mapping.py`; post-execution and fact-selection helpers live in `verification_core/post_execution.py`. The shared next-check question predicate moved to `common.py`, and the now-unused `sql_core.py` shell was removed. Independent review found no Critical, Important, or Minor findings.

**B5 Artifact processing — reviewed:** Replaced positional candidate tuples with internal named dataclasses; separated SQL/artifact normalization from lineage construction; split fact extraction families and reconciliation inputs. Replaced the 1,315-line closure and its captured mutable outer state with an explicit per-artifact result/accumulator while preserving iteration and fact-ID order. Independent review found no remaining findings and confirmed no case-specific branching. **B6 Reconciliation — reviewed:** Move rollup, cross-artifact totals, premise checking and final assembly behind separate helpers. Provenance helpers require explicit verdict, proof method, precision and derivation inputs; no verified default. Independent review found no remaining findings after removing one redundant initialization.

### C — Shared mechanics and finalization

**C1 Transport — reviewed:** Share totals-verification request and response-to-artifact mapping while retaining sync and async budget dispatch adapters. Preserve reservation/commit, dispatch limits, timeout, cancellation and error behavior. Independent review found no issues.

**C2 Finalization — reviewed:** Add a typed helper for common narrative/completion/package reconciliation. Migrate analytics presentation, Supervisor, approval response and resume fallback one at a time. Each caller retains explicit policies for source snapshot, attempt lineage, terminal states, selected facts and next-check timing. Keep intermediate graph completion node for bounded replan. Independent review found no findings.

**C3 Predicate mechanics — reviewed:** Share normalized conjunct evidence (outer/referenced columns, source identity, opaque operands, unconditional tautology, and the full single-column 3VL classification) across WHERE scope, cohort, and conditional aggregate proofs. Keep WHERE, SUM payload NULL, numerator and denominator policy adapters and their verdict decisions separate. Cross-source same-name comparisons, including mixed-column compounds, remain unverifiable; unconditional tautologies take precedence and same-source NULL semantics remain intact. Independent review found no remaining findings.

### D — Intent and orchestration

**D1 — reviewed:** Split intent-resolution helpers by catalog, source/inheritance, metrics, period/baseline, filter/sort and requirements in `src/agents/analytics/intent_resolution/`; retain `intent.py` as the orchestration and compatibility facade. **D2 — reviewed:** Move shared message normalization, HITL parsing, preflight-context hints and Supervisor message construction to `supervisor_shared.py`; preserve existing Supervisor exports and the text-extractor patch point. **D3 — reviewed:** Extract resume hydration, one-attempt execution and result-to-artifact mapping while the outer task loop retains retry/budget ownership. **D4 — reviewed:** Separate persisted approval validation, approved-query dispatch and resumed-turn response assembly; retain budget/pending lifecycle ownership in the orchestration boundary. **D5 — reviewed:** Move persisted turn message/snapshot decoding and fingerprint normalization to `analysis_context_messages.py`; keep `analysis_context.py` as the scope-resolution facade using the existing resolver and merge helpers.

Preserve context precedence/hash, API/wire schemas, status transitions, invocation counts and execute-once semantics.

### E — Eval runner

**E1 — reviewed:** Split dataset contracts/validation and independent oracle comparison/execution into `self_service_contracts.py` and `self_service_oracle.py`; keep `self_service_runner.py` as the CLI and compatibility facade. The oracle stays independent of production proof logic. **E2 — reviewed:** Move isolated child-worker runtime and its environment, masking, PII and provenance helpers into `self_service_worker.py`; keep process supervision, watchdogs, cleanup, run/rescore orchestration and runner-level CLI patch seams in `self_service_runner.py`. Preserve `python -m evals.self_service_runner`, flags, exit codes, artifact schema, provenance, secret masking, cleanup and source fingerprinting.

### F — Frontend workspace

**F1 — reviewed:** Extract pure message/trace merge, stale approval and notification classification into `workspace-message-state.ts`. **F2 — reviewed:** Extract trace stream start/abort/reconnect lifecycle into `workspace-trace-stream.ts`. Keep `useWorkspace` public return shape and account generation, revision, retired approval, abort/unmount and stale-response protections. No state-management dependency was added.

## Parity and acceptance

Before changing an implementation group in A2, B5, C or D, add characterization assertions against the unrefactored baseline for any uncovered behavior. Tests use deterministic fixtures/oracles and mocks; refactor does not require live providers.

Compare SQL acceptance/proof/findings and metric bindings; facts including canonical/display value, type/unit/scale/verdict/provenance/derivation refs; requirement/completion/narrative outputs; and dispatch/retry/approval side effects. Ignore literal timestamps and random IDs only where nondeterministic, while checking reference relationships. Never sort findings/facts to conceal reordering.

After each patch run focused nodes/tests; verifier patches also run Gate 4. At each backend milestone run:

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
.venv\Scripts\ruff.exe check src tests scripts
git diff --check
graphify update .
```

Frontend milestone F runs `npm --prefix src/frontend test` and `npm --prefix src/frontend run type-check`. Review public imports, private test imports, monkeypatch resolution, import cycles and side-effect order. Maintain Gate 4 edge coverage for NULL/non-NULL, positive/negative/unknown scope, WHERE and aggregate cohorts, precision/rounding, rankings/ties, lineage, direct/multi-step, sync/async, approval/resume, budgets/cancellation and legacy-untyped artifacts.

Request independent read-only review after every milestone under the `requesting-code-review` skill; fix Critical/Important findings before moving on. Do not extend Gate 4 approval to refactored fingerprints until the milestone's own evidence passes.

## Reporting and completion

Create `reports/codebase-refactor-report.md` on A0 and append each patch's moved responsibilities, compatibility checks, test mapping, commands/results, fingerprint/manifest, review verdict and limitations. Keep raw live artifacts historically linked to their source fingerprints.

Roadmap is complete only after all milestones A–F pass, public contracts remain compatible, no internal import cycle remains, Gate 4 tests are fully collected, the artifact closure/finalization duplication is resolved, and each milestone has an independent review with no open Critical/Important finding.
