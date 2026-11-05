# Phased Implementation Plan: Adaptive Text2SQL Investigation

> [!WARNING]
> **SUPERSEDED / THAY THẾ**: Kế hoạch sơ khởi này đã được thay thế chính thức và toàn diện bởi [docs/ARCHITECTURE_V4_1_IMPLEMENTATION_PLAN.md](file:///d:/Text2SQL-AI-Agent/docs/ARCHITECTURE_V4_1_IMPLEMENTATION_PLAN.md). Vui lòng tham khảo tài liệu v4.1 mới nhất để nắm bắt đầy đủ kiến trúc Pragmatic Minimalist hoàn chỉnh của hệ thống.

## Summary

Refine the current Supervisor → Analytics LangGraph → deterministic Control Pipeline incrementally. Simple questions run one query. Investigative questions can gather evidence through up to three query tasks, checking after each whether another is needed. The response stays JSON, includes numeric findings, and reports incomplete evidence with a typed `PARTIAL` status.

## Implementation Phases

### Phase 1: Make Query Evidence Reliable

- Carry execution metadata, including row count and table/column lineage, from the Control Pipeline into each `QueryArtifact`.
- Treat a successful query with zero rows as a valid result, distinct from a failed query. Return a clear no-results answer when appropriate.
- Keep the existing deterministic SQL safety, RBAC, cost, approval, execution, and audit controls in place for every query.

**Done when:** successful query artifacts preserve their execution metadata, and zero-row results are not reported as execution failures.

### Phase 2: Add the Bounded Investigation Loop

- Extend `AnalysisPlan` with a planner decision indicating whether follow-ups are useful. The planner starts with one task; no separate classifier or new agent is added.
- For investigative questions, execute one task, then use the existing Evidence Analyzer to decide whether the evidence is sufficient or to suggest one targeted follow-up. Repeat until sufficient or the limit is reached.
- For straightforward questions, skip the evidence check and synthesize after the first task.
- Cap each request at three tasks total, including the initial task. A failed task uses a slot; SQL repair retries remain separately capped by the existing retry limit. Never ask the user what to investigate next.

**Done when:** investigative tasks run sequentially with an evidence check between them, stop when sufficient, and never exceed three total tasks; straightforward questions use one task.

### Phase 3: Return Clear, Typed Results

- Add `PARTIAL` to the top-level `QueryResponse.status` and add a `limitations` field to `ResponsePackage`.
- Return `COMPLETED` when the evidence is sufficient, `PARTIAL` when some data was collected but the evidence remains insufficient or could not be assessed, and `FAILED` when no task produced a successful result.
- When the three-task limit is reached with unresolved questions, explain what was checked and what remains uncertain. Make numeric findings traceable to query results, and avoid claiming causation from data that only shows association or contribution.
- Propagate the status through the analytics graph, supervisor response, API, and stored history. Keep existing legacy response fields.

**Done when:** consumers receive the correct top-level status and limitations, while the answer reports numeric findings grounded in successful query artifacts.

### Phase 4: Verify Behavior with Focused Evaluations

- Cover: a simple one-query answer; an investigation that finishes before the limit; a three-task investigation that returns `PARTIAL`; failed tasks; empty successful results; and response JSON status and limitations.
- Add a small set of open-ended evaluation cases with expected numeric findings, alongside the existing SQL execution benchmark.
- Retain regression coverage for SELECT-only enforcement, RBAC, TPC-H date and metric rules, and the query repair limit.

**Done when:** focused tests and evaluations demonstrate the task limit, completion/partial/failure outcomes, numeric grounding, and unchanged safety controls.

## Interfaces and Assumptions

- The planner’s existing `AnalysisPlan` carries the follow-up decision; the existing Evidence Analyzer handles investigative sufficiency checks. No final critic or end-of-query review is added.
- The task limit is three per request, counting the initial task. The existing SQL repair retry cap is unchanged.
- No long-term memory, vector retrieval service, larger schema-grounding system, or frontend redesign is included. Detailed output readability can be addressed separately.
- `PARTIAL` is an additive API status; clients that enumerate statuses may need to handle it.
