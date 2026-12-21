# C04 requirement matrix

Assertions, individual cases, source hashes and raw log/XML hashes are expanded in `requirement-matrix.json` and `execution-matrix.json`.

| ID | Requirement | Assertion / limit | Verdict |
| --- | --- | --- | --- |
| A01 | SELECT-only AST and Analyst PII | AST/RBAC policy rejection has no retry or warehouse dispatch; Admin supported SELECT executes | PASS |
| A02 | Foreign conversation owner | read/rename/delete are 404 | PASS |
| A03 | Foreign saved-analysis/read/export/rerun | owner-only reads/export/reference; no query while opening/exporting snapshot | PASS |
| A04 | Foreign SQL-run owner | other account GET and decision both 404, zero dispatch | PASS |
| A05 | Foreign chat approval | other owner approval 404, rejecting owner cannot dispatch | PASS |
| A06 | Current-role reload/saved/export | old Admin JWT uses current DB Analyst role; protected values/narrative/SQL/trace absent; export403 | PASS |
| A07 | Current-role replay | ask/approve replay outer envelope is projected; protected canary absent | PASS |
| A08 | Role mutation while pending | real current-role denial and restored prior task RBAC invalidate before dispatch | PASS |
| A09 | Malformed persisted payload/lineage | missing/corrupt/unbound provenance redacts protected output and refuses export | PASS |
| B01 | Approve / duplicate / concurrent / replay | three concurrent decisions/creates plus replay produce exactly one real warehouse execute call | PASS |
| B02 | Reject and expire | CANCELLED/EXPIRED terminal, released attempts, no dispatch marker and zero workers/dispatches | PASS |
| B03 | Complete durable binding | incomplete or mismatched owner/session/turn/task/approval/SQL/source cannot dispatch | FAIL |
| B04 | Source/SQL drift invalidation | private byte/WAL/catalog/connector changes invalidate before estimate/execute; no late valid snapshot | PASS |
| B05 | Crash/lease recovery | previous dispatch cannot reclaim; lost active-clock segment fails closed rather than resetting budget | PASS |
| B06 | Late result after cancellation | event/clock controlled late workers cannot publish SQL/result/checkpoint after terminal execution | PASS |
| B07 | Approval expiry wire timezone | ISO timestamp includes UTC offset so client can render local expiry | FAIL |
| C01 | Task/query/retry/probe shared dispatch limits | task4 / dataSQL6 / retry4 rejected; primary/retry/probe/verification share <=5 real executes | PASS |
| C02 | EXPLAIN dispatch cap | 17th EXPLAIN rejected with 16 actual estimate calls; zero data queries | PASS |
| C03 | Deadline / provider retry parameters | remaining deadline reaches SDK/warehouse; timed-out operation cannot advance; prior valid data remains partial | PASS |
| C04 | Waiting versus active and restart clock | 180 simulated wait seconds preserve 12 active seconds/108 remaining; unsafe active restart fails closed | PASS |
| C05 | Real local interrupt/join | DuckDB interruption joins worker; worker count zero before reported stopped | PASS |
| C06 | Incomplete cleanup quarantines connector | real local thread with instrumented driver ignoring interrupt reports cleanup_incomplete; next dispatch blocked; only fresh connector used | PASS |
| C07 | Persistence failure visible/idempotent | injected commit failure surfaces; retry does not rerun completed execution; admission prevents conflicting turn | PASS |
| D01 | Manual end-to-end/active/wait measurements | 20 explicit samples/environment, stored active and waiting counters; timings are ASGI/manual only | PASS |
| B08 | Actual two-process SQL approval restart | different OS PIDs, same execution_id, 0 then1 dispatch, active/wait persisted; both process exits0 | PASS |
| C08 | Pending/lease/checkpoint resource inventory | fixture schema/state/lease counters recorded; latest attempted container cleanup unknown because Docker management timed out | UNKNOWN |
| C09 | Remote cancellation | provider not invoked in C04; simulated SDK call proves stopped waiting/late discard only; remote compute cancellation unknown | UNKNOWN |
| D02 | Provider tokens/live latency | 0 provider calls in C04 deterministic manual fixtures; no provider token or live NL latency observations | UNKNOWN |
| D03 | Actual bytes scanned | DuckDB EXPLAIN supplies estimates; no physical byte telemetry, never inferred from row_count | UNKNOWN |
| D04 | Comparable baseline versus candidate | no matching pre-change manual baseline/config sample; Windows/Linux kept separate; no speedup claim | BLOCKED |
| L01 | Linux full regression | only selected102 C04 tests on C05 image; full808 registered executions/front-end acceptance not run | BLOCKED |
| I01 | Protected checkout/source integrity | 529 old runtime files and8523 protected paths/bytes/mtime/hash match, warehouse unchanged | PASS |
| I02 | C05 final storage/runtime and shared-host influence | last successful normalized inspect and storage match, final HTTP200; fresh Docker metadata/storage and transient availability unknown | UNKNOWN |
