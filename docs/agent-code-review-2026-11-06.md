# Agent Code Review: Outstanding Issues

## Scope And Status

- Review date: 2026-11-06.
- Reviewed revision: `71324980b2ed9ff042630558cdec4c63cb8e64b9`.
- Reviewed range: `7132498~5..7132498`, covering `8c8f541`, `06a4c95`, `65c0db8`, `4724ef4`, and `7132498`.
- Follow-up verification found the checkout still on the same revision, with no changes since the review.
- All 12 findings below remain unresolved at the recorded revision: 10 P2 findings and 2 P3 findings.
- The latest commit only tightens date-column matching to avoid treating `o_orderkey` as a date column. It does not address these findings.

This document records review findings, not implemented fixes. Locations refer to the recorded revision and may move after subsequent edits. Proposed regression tests below have not been added to the application test suite.

P2 denotes a functional correctness or reliability issue. P3 denotes a lower-impact correctness issue. IDs follow the original review, with the additional lifecycle finding recorded as ISSUE-12.

## Summary

| ID | Priority | Issue | Status |
| --- | --- | --- | --- |
| ISSUE-01 | P2 | Explicit checkpointer overrides contaminate the default graph cache | Unresolved |
| ISSUE-02 | P2 | Missing optional LLM credentials prevent API startup | Unresolved |
| ISSUE-03 | P2 | Nested query filters bypass semantic validation | Unresolved |
| ISSUE-04 | P2 | Unaliased aggregate outputs bypass NULL validation | Unresolved |
| ISSUE-05 | P2 | Zero counts hide empty inputs and invalid filters | Unresolved |
| ISSUE-06 | P2 | Scalar NULL calculations are mistaken for empty input | Unresolved |
| ISSUE-07 | P2 | Component 7 passes a synchronous saver to an async runner | Unresolved |
| ISSUE-08 | P2 | Component 8's fallback client skips application lifespan | Unresolved |
| ISSUE-09 | P2 | The role-matrix unit test uses real configured services | Unresolved |
| ISSUE-10 | P3 | Regenerated mock reports fail the report-integrity test | Unresolved |
| ISSUE-11 | P3 | Benchmark database provenance is hardcoded | Unresolved |
| ISSUE-12 | P2 | Failed startup leaves a closed checkpointer registered globally | Unresolved |

## ISSUE-01: Explicit Checkpointer Overrides Contaminate The Default Graph Cache

- Priority: P2.
- Locations: [src/agents/supervisor.py:75-84](../src/agents/supervisor.py#L75-L84), [src/api/routes/query.py:483-484](../src/api/routes/query.py#L483-L484), and [src/api/routes/query.py:510-517](../src/api/routes/query.py#L510-L517).

**Problem:** An explicit `arun_supervisor(..., checkpointer=B)` call replaces the globally cached supervisor graph. If lifespan has registered shared saver A, a subsequent call without an override still returns the graph using B. The cache comparison checks the explicit parameter rather than the resolved `active_cp`.

**Impact:** Default requests can read the wrong checkpoint namespace. Closing B can make later requests fail with `no active connection`. HITL approval can read the pending state from A but resume the graph associated with B.

**Verification:** In-memory probes confirmed that the default getter returned the override saver after A was registered. A real interrupted graph on A remained interrupted while the approval handler returned success with an unrelated result from B. A closed `AsyncSqliteSaver` override also caused later default calls to fail. The baseline created request-local graphs for explicit overrides.

The trigger requires an in-process caller using an explicit checkpoint override while a shared saver is active. The checkpoint object is not a raw HTTP input parameter.

**Recommended fix:** Keep explicit-override graphs separate from the application singleton, or compare the cached graph's saver against the resolved `active_cp` on every lookup.

**Regression coverage:** Register A, invoke with B, and then invoke without an override. Assert that the default graph uses A. Repeat after closing B, and verify that HITL approval resumes the interrupted graph on A rather than returning B's state.

## ISSUE-02: Missing Optional LLM Credentials Prevent API Startup

- Priority: P2.
- Location: [src/api/main.py:79-82](../src/api/main.py#L79-L82).

**Problem:** Lifespan unconditionally compiles the supervisor before reaching `yield`. With the default OpenAI configuration and no `OPENAI_API_KEY`, `get_chat_model()` returns `None`, but supervisor construction falls back to a model-name string. DeepAgents then raises a missing-credentials error during construction.

**Impact:** The entire API fails to start, including health, authentication, and deterministic security-response endpoints. LLM credentials are nullable in `Settings`, so this configuration is currently permitted by the settings contract.

**Verification:** With the same credential-free configuration and isolated database initialization, baseline lifespan reached `yield`; the reviewed revision raised `OpenAIError: Missing credentials`. No LLM inference was performed in this probe.

**Recommended fix:** Defer or guard model-dependent graph initialization when the provider is unconfigured. Preserve controlled query-level failure rather than preventing unrelated endpoints from serving.

**Regression coverage:** Start lifespan with absent LLM credentials and in-memory infrastructure. Assert that health and non-LLM endpoints remain available and that a model-dependent request returns a controlled failure.

## ISSUE-03: Nested Query Filters Bypass Semantic Validation

- Priority: P2.
- Location: [src/agents/analytics/semantic_validator.py:77-86](../src/agents/analytics/semantic_validator.py#L77-L86).

**Problem:** The validator collects `WHERE` and `HAVING` only from the root `SELECT`. It does not collect the corresponding clauses inside CTEs or derived queries.

**Reproduction:** The following query returns zero rows for the invalid categorical alias, but current validation accepts the result:

```sql
WITH target AS (
    SELECT c_custkey
    FROM customer
    WHERE c_mktsegment = 'AUTO'
)
SELECT c_custkey FROM target;
```

**Impact:** The executor reports `SUCCESS` instead of correcting `AUTO` to `AUTOMOBILE`. Nested hallucinated dates can also be missed when an unrelated outer filter prevents the date-regex fallback from inspecting the nested condition.

**Verification:** An in-memory DuckDB probe and baseline comparison confirmed acceptance at the reviewed revision versus `SEMANTIC_INVALID_CATEGORICAL` at the baseline. An executor probe confirmed that current validation skipped the correction attempt. Follow-up verification reproduced the categorical failure again.

**Recommended fix:** Inspect relevant nested query scopes and gather their filtering clauses. Continue excluding string literals used only for presentation in `SELECT` or `CASE` output expressions.

**Regression coverage:** Add CTE and derived-table cases with invalid categorical values and unintended out-of-bounds dates. Include set-operation coverage, and retain tests proving that presentation literals are ignored.

## ISSUE-04: Unaliased Aggregate Outputs Bypass NULL Validation

- Priority: P2.
- Location: [src/agents/analytics/semantic_validator.py:97-99](../src/agents/analytics/semantic_validator.py#L97-L99).

**Problem:** `sqlglot` returns an empty `alias_or_name` for unnamed aggregate expressions. DuckDB returns an expression-based output-column name instead, so the aggregate column is omitted from `cols_to_check`.

**Reproduction:** On a matched order-status group, the following expression produces a NULL metric:

```sql
SELECT o_orderstatus, SUM(NULLIF(o_totalprice, o_totalprice))
FROM orders
GROUP BY o_orderstatus;
```

Current validation accepts it. Adding only `AS total_price` to the aggregate makes current validation reject the same result with `SEMANTIC_NULL_AGGREGATE`.

**Impact:** Removing or adding an output alias changes the validation verdict, even though the calculation and data are identical. This bypasses the current grouped-NULL contract.

**Verification:** A real matched-group DuckDB probe confirmed the alias-dependent verdict. The baseline rejected both forms. Existing grouped-NULL tests cover aliases but not this unnamed projection.

**Recommended fix:** Map aggregate projections to actual result columns, preferably by projection position, rather than relying exclusively on aliases.

**Regression coverage:** Run equivalent aliased and unaliased grouped aggregates that return NULL and assert the same rejection. Retain coverage that non-aggregate NULL columns are not rejected merely because their names resemble metric names.

## ISSUE-05: Zero Counts Hide Empty Inputs And Invalid Filters

- Priority: P2.
- Locations: [src/agents/analytics/semantic_validator.py:112-115](../src/agents/analytics/semantic_validator.py#L112-L115) and [src/agents/analytics/semantic_validator.py:139-140](../src/agents/analytics/semantic_validator.py#L139-L140).

**Problem:** Empty-input detection requires every aggregate output to be NULL. A zero `COUNT(*)` is non-NULL, so it prevents an empty scalar result from being recognized. SQL still returns one output row, meaning `row_count == 0` cannot recover that information.

**Reproduction:**

```sql
SELECT COUNT(*) AS n, SUM(o_totalprice) AS total
FROM orders
JOIN customer ON o_custkey = c_custkey
WHERE c_mktsegment = 'AUTO';
```

The result shape is `[{"n": 0, "total": null}]` with `row_count = 1`. Current validation accepts it. With `SUM` alone, the same invalid filter is correctly rejected as `SEMANTIC_INVALID_CATEGORICAL`.

**Impact:** Adding a count column can suppress categorical correction. An unintended `EXTRACT(year FROM o_orderdate) = 2024` filter similarly bypasses the out-of-bounds-date check when the question did not request 2024.

**Verification:** The categorical comparison was reproduced directly against the current validator. In-memory DuckDB and baseline comparisons also confirmed the count-plus-sum date case, and executor probes showed that correction was skipped.

**Recommended fix:** Determine empty input independently from individual aggregate NULL values, accounting for zero counts. Do not require a count column to be NULL before examining the filtering conditions.

**Regression coverage:** Test count-plus-sum results with invalid categorical values, unintended future dates, and legitimate user-requested empty periods. Use the real SQL output shape of one row with a zero count rather than an artificial empty result list.

## ISSUE-06: Scalar NULL Calculations Are Mistaken For Empty Input

- Priority: P2.
- Locations: [src/agents/analytics/semantic_validator.py:117-124](../src/agents/analytics/semantic_validator.py#L117-L124) and [src/agents/analytics/semantic_validator.py:306-312](../src/agents/analytics/semantic_validator.py#L306-L312).

**Problem:** A scalar all-NULL aggregate with a filter is treated as valid empty input after categorical and date checks. NULL aggregate output alone does not prove that the filter matched zero records; matching records with a broken calculation can produce the same output.

**Reproduction:** A probe used one matching lineitem with extended price `100`, discount `0.05`, and ship date `1995-01-01`. The repository's net-revenue formula produces `95`. This deliberately broken generated expression instead produces NULL:

```sql
SELECT SUM(NULLIF(l_extendedprice, l_extendedprice) * (1 - l_discount)) AS revenue
FROM lineitem
WHERE l_shipdate = DATE '1995-01-01';
```

The matching-input count was one, but current validation accepted the NULL metric and returned feedback describing no matching records. Baseline validation rejected the result.

**Impact:** Computable metrics with erroneous generated expressions can bypass correction. The validator cannot reliably distinguish no matching input from a NULL calculation using the current heuristic.

**Recommended fix:** Carry or establish matching-input cardinality before applying the no-data allowance. Keep metric validity separate from input emptiness, and do not assert no matching records solely because scalar aggregates are NULL.

**Regression coverage:** Cover both genuine empty input and matched input whose generated expression returns NULL. Preserve legitimate no-data behavior without accepting a broken metric for matched rows.

## ISSUE-07: Component 7 Passes A Synchronous Saver To An Async Runner

- Priority: P2.
- Locations: [scripts/test_components/07_test_supervisor_orchestrator.py:76](../scripts/test_components/07_test_supervisor_orchestrator.py#L76), [lines 97-102](../scripts/test_components/07_test_supervisor_orchestrator.py#L97-L102), and [lines 132-137](../scripts/test_components/07_test_supervisor_orchestrator.py#L132-L137).
- Related guard: [src/agents/supervisor.py:909-915](../src/agents/supervisor.py#L909-L915).

**Problem:** The automated suite constructs `create_text2sql_supervisor()` with its default synchronous `SqliteSaver`, then passes that graph to `arun_supervisor()`. The updated async runner explicitly rejects synchronous savers.

**Impact:** TC7.2 and TC7.3 return `ERROR` before either routing path executes. The component suite does not validate the consultation or analytics behavior it claims to exercise.

**Verification:** The exact suite with isolated construction dependencies and a real in-memory `SqliteSaver` recorded two failed routing tests and zero graph `ainvoke` calls. The baseline async runner used an async fallback instead.

**Recommended fix:** Construct the suite graph with `MemorySaver` or a properly managed `AsyncSqliteSaver`, or omit the supplied graph and let the async runner manage it.

**Regression coverage:** Execute the automated suite offline with async-compatible resources. Assert that both routing tests reach graph invocation and return their expected outputs.

## ISSUE-08: Component 8's Fallback Client Skips Application Lifespan

- Priority: P2.
- Location: [scripts/test_components/08_test_api_endpoints.py:51-55](../scripts/test_components/08_test_api_endpoints.py#L51-L55).

**Problem:** When no live server is available, `get_api_client()` returns `TestClient(app)` without entering the client's context. FastAPI lifespan does not run under that usage.

**Impact:** Application-database initialization and shared async-checkpointer setup are skipped. Health can pass because it returns a constant response, while other endpoints fail against an uninitialized database.

**Verification:** An offline fallback-client probe returned HTTP 200 for health with no lifespan events. The real metrics handler against an empty in-memory application database raised `OperationalError: no such table: audit_logs`. Entering the same client as a context manager produced startup and shutdown events.

**Recommended fix:** Manage the fallback client's context for the complete custom-question or automated-suite run. Close the live HTTP client appropriately as well.

**Regression coverage:** Force the no-live-server branch with isolated infrastructure. Assert lifespan entry and exit, initialized application tables, and successful requests to endpoints that depend on startup.

## ISSUE-09: The Role-Matrix Unit Test Uses Real Configured Services

- Priority: P2.
- Locations: [tests/evals/test_benchmark_matrix.py:79-85](../tests/evals/test_benchmark_matrix.py#L79-L85) and [lines 95-103](../tests/evals/test_benchmark_matrix.py#L95-L103).

**Problem:** `test_role_matrix_admin_vs_analyst_pii_access()` obtains the default control-pipeline singleton instead of using an injected test warehouse. It does not request the opt-in shared TPC-H fixture or isolate diagnostic and audit dependencies.

**Impact:** Ordinary pytest execution can invoke the configured diagnostic LLM and write real audit logs. Without a preexisting warehouse, the permitted-query assertion fails because the customer table is absent. With API credentials present, the test can make paid external requests.

**Verification:** The exact test was run with an empty in-memory warehouse and a sentinel replacing the external model factory. Under those conditions it recorded two model invocations and two attempted audit writes before failing the permitted-query assertion. These were isolated probes; no external inference was actually performed.

**Recommended fix:** Inject a seeded in-memory connector into a fresh pipeline graph and mock diagnostic and audit dependencies. If a real-service integration test is intended, make it explicitly opt-in and separate it from the offline unit suite.

**Regression coverage:** Run the role matrix with no configured API credentials or application warehouse. Assert the Admin/Analyst verdicts and prove that no external model or real audit logger is invoked.

## ISSUE-10: Regenerated Mock Reports Fail The Report-Integrity Test

- Priority: P3.
- Locations: [tests/evals/test_benchmark_matrix.py:47-49](../tests/evals/test_benchmark_matrix.py#L47-L49), [lines 57-59](../tests/evals/test_benchmark_matrix.py#L57-L59), and [evals/benchmark_runner.py:236-238](../evals/benchmark_runner.py#L236-L238).

**Problem:** The integrity test requires `benchmark_mode == "baseline_ground_truth_verification"`, matching the committed smoke and full reports. The runner emits `"mock_baseline_verification"` whenever `mock=True`.

**Impact:** Regenerating the offline baseline reports through their producer causes the integrity test to fail. Producer output, committed metadata, and test expectations are inconsistent.

**Verification:** A three-query in-memory mock run produced the mock label, and the exact report-integrity test rejected the resulting JSON.

**Recommended fix:** Align the runner, committed reports, and assertions on the intended provenance labels. Keep mock ground-truth verification distinguishable from actual model-generated SQL evaluation.

**Regression coverage:** Test report metadata using output produced by `run_benchmark(mock=True)` rather than relying only on committed JSON. Add a separately isolated real-agent mode case if that mode has a distinct contract.

## ISSUE-11: Benchmark Database Provenance Is Hardcoded

- Priority: P3.
- Location: [evals/benchmark_runner.py:240](../evals/benchmark_runner.py#L240).

**Problem:** Every report states `TPC-H SF=0.01 (8 tables)`, regardless of the supplied `db_path`, actual scale factor, or database schema.

**Impact:** The new provenance field can misrepresent the benchmark environment. A warehouse seeded at SF=0.1, or a custom database selected through `--db-path`, is still reported as SF=0.01 with eight tables.

**Verification:** An in-memory run containing only scalar `SELECT` queries still reported eight TPC-H tables at SF=0.01. The application lifespan also supports seeding its warehouse at SF=0.1.

**Recommended fix:** Record the supplied database identity and verified metadata. Mark scale or schema as unknown when it cannot be established rather than asserting a fixed value.

**Regression coverage:** Generate reports for databases with different known metadata, including a custom schema. Assert that the report reflects the selected database or explicitly marks unverified fields as unknown.

## ISSUE-12: Failed Startup Leaves A Closed Checkpointer Registered Globally

- Priority: P2.
- Location: [src/api/main.py:81-89](../src/api/main.py#L81-L89).

**Problem:** Lifespan registers the async saver before graph compilation, but clearing the shared reference occurs only after `yield`. If compilation raises, the connection context closes while `_shared_async_checkpointer` still points to that saver.

**Impact:** Subsequent in-process callers select the closed saver instead of their normal fallback and can fail with `no active connection`. Fixing the optional-credentials startup path alone does not guarantee cleanup for other initialization failures.

**Verification:** The failed-startup probe confirmed that the getter still returned the registered saver after its connection closed. A checkpoint lookup then raised `ValueError: no active connection`. Normal shutdown clears the reference correctly.

**Recommended fix:** Put graph initialization and `yield` inside a `try/finally` that always clears shared saver and graph references, including startup failure and exceptional shutdown paths.

**Regression coverage:** Force graph construction to raise after saver registration. After lifespan exits, assert that the shared getter returns `None` and that the default graph cache no longer retains the failed lifecycle's resources. Also test exceptional context exit after a successful startup.

## Verification Results And Limitations

- The combined focused run passed 44 tests, with the external-service-dependent role-matrix test deliberately deselected. Pending-approval lookups and audit writes were isolated for that run.
- A later confirmation run passed all 17 existing semantic-validator tests. Direct probes still reproduced nested-filter acceptance and count-plus-sum masking.
- In-memory DuckDB, real in-memory checkpoint graphs, mocked model responses, and baseline comparisons confirmed the principal regressions described above.
- `ruff check --no-cache src tests evals` passed. Repository-wide `ruff check .` reported 41 component-script lint violations; those style violations are not additional findings in this report.
- Passing existing tests does not establish that these issues are fixed. The missing regression scenarios are described under each finding.
- No live LLM benchmark was run, no dependencies were installed, and no application code or Git history was changed during the review.

## Fix Priorities

1. Fix checkpoint-cache isolation and lifecycle cleanup together: ISSUE-01, ISSUE-02, and ISSUE-12.
2. Correct semantic validation and add realistic result-shape coverage: ISSUE-03 through ISSUE-06.
3. Restore usable, isolated component and role-matrix tests: ISSUE-07 through ISSUE-09.
4. Align benchmark provenance and report-generation tests: ISSUE-10 and ISSUE-11.
