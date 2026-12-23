# G6-C01 command journal

Run/snapshot: `20261215-c01`; cwd `D:\Text2SQL-AI-Agent`; PowerShell. Ngày quan sát UTC 2026-12-15; timezone của người dùng Asia/Bangkok. Lệnh dưới đây đã chạy trong C01, không phải đề xuất chạy C02. Các Python probes chạy qua `.venv\Scripts\python.exe -B -` với PowerShell here-string, không lưu script vào source và không khởi ứng dụng.

## Đọc hướng dẫn và định vị

- `Get-Content .codex/skills/graphify/SKILL.md`, `Get-Content AGENTS.md`, `Get-Content docs/README.md`: exit 0.
- `Get-Content docs/self-service-analytics-improvements/plan/gate-6-implementation-plan.md`, `Get-Content docs/plans/self-service-analytics-generalization.md`, `Get-Content docs/current/PRD.md`, `Get-Content docs/current/AGENT_ARCHITECTURE.md`: exit 0; các lượt tiếp theo dùng Select-Object/rg để đọc phần liên quan và tránh output dài.
- `graphify query "Gate 6 prerequisites canonical precision current-role projection persisted replay export approval cancellation storage isolation schema migration regression K01 K06"`: exit 0, trước source search/read đầu tiên.
- Focused queries sau đó: `numeric_values.py db_connector.py canonical decimal serializer`; `resource_approval.py pending_store.py approval execute once cancellation quarantine`; `config.py database.py checkpointer schema migration run_chat_first_backend test_self_service_runner test_saved_analyses`; `Settings get_settings src/config.py`; `init_db session.py migration checkpointer`; `test_numeric_values test_stored_result_projection test_saved_analyses test_analysis_budget conftest`; `get_current_user_context auth_service checkpointer SqliteSaver`; `project_query_response_for_user conversations history sql_runs replay`; `get_shared_checkpointer`. Dùng `graphify query "<chuỗi>" --budget 750..2600`: exit 0. Graph có 7112 nodes và có thể truncate; không xem graph là assertion.
- `graphify path "project_stored_payload_for_user" "get_saved_analysis"`: exit 0, không tìm được directed path. Đọc code đã định vị để đối chiếu helper/route thay vì kết luận không có quan hệ.
- Đọc có phạm vi các reports/reviews G0–G5, checklist Gemini và backlog, refactor/ADR inventory; source/tests do graph hoặc read trước định vị: Get-Content với Select-Object; rg -n cho tên test, helper projection, schema/version, settings/constants. Exit 0. Không dùng dataset holdout làm nội dung đọc; chỉ hash bytes và đọc source hai test đã được bàn giao là từng đọc nó.

## Snapshot/read probes

| Lệnh / phương pháp đã chạy | Kết quả và outputs |
| --- | --- |
| `git branch --show-current`, `git rev-parse HEAD`, `git status --porcelain=v1 -uall`, `git ls-files -z --cached --others --exclude-standard` | Exit 0; branch/HEAD/status/file inventory. Không reset/clean/stash/commit. |
| `git diff --binary HEAD -- src tests evals scripts pyproject.toml requirements.txt ruff.toml docker-compose.yml Dockerfile` | Exit 0; candidate-runtime.diff, fingerprint fcab3a9d… |
| `git diff --binary HEAD -- . ':(exclude)docs/self-service-analytics-improvements/reports/gate-6-checklist.md' ':(exclude)docs/self-service-analytics-improvements/reports/gate-6-c01*'` | Exit 0; working-tree-before-audit.diff, fingerprint f1cd6814…; stderr CRLF warnings lưu riêng. Untracked không nằm trong git diff, có hash từng file. |
| Inline Python: hashlib.file_digest, importlib.metadata, sys/platform/sqlite version; `node --version`, `cmd /c npm --version` | Exit 0; runtime.json, python-distributions.json, inventories/snapshot-core/dataset-byte-hashes. Không pip/npm install. |
| Inline Python: `get_settings()` và `resolve_business_reference_clock`, chỉ xuất allowlist | Exit 0; settings-observed.json. Không xuất `.env`, credential, credential hash hoặc URL có secret. |
| Inline Python: copy base/WAL/SHM bằng shutil vào external TemporaryDirectory, `duckdb.connect(copy, read_only=True)` và SELECT count/information_schema; SQLite `mode=ro`, PRAGMA integrity/user_version/journal/table_info, sqlite_master | Exit 0; source-storage-audit.json, protected-storage-before/after-read. Không init/migrate/seed original; đọc schema/aggregate, không đọc private rows/checkpoint payload. Temp root được cleanup. |
| Inline Python: local Markdown balanced-link parser/hash, summary/manifest/review aggregates của 123 historical runs, G5 16-file comparison, G0 final và G4 smoke raw numeric verdicts | Exit 0 cuối; evidence-link-audit, historical-run-audit, g5-manifest-comparison, baseline-and-g4-smoke-verdicts. Parser đầu bắt dư `)` ở hai link được sửa ở helper, không sửa report cũ. |
| Một helper kiểm observations ban đầu giả định dict thay vì list | **Exit 1 / AttributeError**, không đổi source/raw artifacts; sửa inline helper để xử lý list và rerun exit 0. Không phải product/test failure. |
| Inline Python: đọc package.json/package-lock và top-level node_modules package.json, không chạy build | Exit 0; frontend-dependencies.json. Installed Next 15.5.29 khớp lock. |
| Inline Python: `_read_provider_config(dev_reference_date)` và `_settings_allowlist`, không gọi runner entrypoint | Exit 0; runner-settings-observed.json. Chỉ deserialize development header; không worker/preflight/oracle/provider call. Secret values giữ trong process, không in/lưu. |
| Inline Python: trích result lines/log hashes G5, copy checklist Gemini nguyên byte trước append, tạo manifest/report/checklist phần Codex | Exit 0; historical-regression-log-audit, gemini-handoff-original/preservation, manifest và docs C01. |
| Inline Python: rehash mọi runtime/workspace path, so git name inventory, exact configured secret scan | Exit 0; không có non-audit file đổi/thêm/mất, không có secret match trong outputs; snapshot-verification.json, secrets-check.json. |

## Narrow checks thực sự chạy

Argv, timestamps và exit codes đầy đủ ở [narrow-check-commands.json](narrow-check-commands.json). Mỗi lệnh là `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group <group> --node-id <node> ...`, chạy tuần tự với các node sau. Không gọi `--group all` và không filter/sửa expected output của node đã chọn.

| Log / group | Nodes |
| --- | --- |
| [precision.log](precision.log), gate1, **11 passed / exit 0** | `tests/utils/test_numeric_values.py`; `tests/api/test_approval_resume_invalidation.py::test_chat_approval_unchanged_source_preserves_decimal_and_empty_typed_v1`; `::test_manual_sql_run_unchanged_source_preserves_decimal_and_empty_typed_v1`; `::test_g2_r01_approve_replay_projects_outer_envelope_after_role_downgrade` |
| [projection-export.log](projection-export.log), gate5, **5 passed / exit 0** | `tests/api/test_saved_analyses.py::test_saved_analysis_reprojects_snapshot_and_titles_using_current_role`; `::test_saved_analysis_server_exports_are_artifact_bound_and_safe`; `::test_downgrade_blocks_nested_task_data_on_all_read_paths`; `tests/api/test_stored_result_projection.py::test_sqlrun_and_trace_are_projected_after_current_role_downgrade`; `::test_stored_projection_fails_closed_for_legacy_and_failed_pii_sql` |
| [approval-cancellation.log](approval-cancellation.log), gate3, **10 passed / exit 0** | `tests/agents/test_analysis_budget.py::test_fake_clock_hitl_wait_excluded_and_restart_never_resets_120s`; `::test_tight_deadline_cancels_slow_worker_and_discards_late_callback`; `::test_real_duckdb_worker_timeout_interrupt_and_quarantine_and_reconnect`; `::test_g3_cr05_detached_old_worker_cannot_overwrite_new_execution_progress`; `tests/test_resource_approval_phase2.py::test_concurrent_double_approve_and_replay_execute_warehouse_once`; `::test_crashed_dispatch_record_blocks_reclaim_and_fails_recovery`; `::test_resume_invalidation_on_legacy_sql_role_and_source_change` |

Wrapper tự tạo external `querypilot-phase0-*` root, môi trường/storage/warehouse tạm, dotenv disabled, tracing/provider credentials không kế thừa. Wrapper seed warehouse test tại root tạm; không seed/ghi warehouse acceptance hay checkout. Cả ba log xác nhận canary/inherited storage và checkout data/outputs unchanged. Byte/mtime probes C01 kiểm độc lập thêm các storage file đã định vị.

## Chưa chạy

Không full backend regression, frontend/type/lint/test/build, Ruff mới, runner preflight/oracle, live development/demo/holdout, Docker, acceptance hoặc package C02+. Không graphify update vì không đổi code. Không subagent, không cài dependency, không chỉnh product/oracle/dataset/expected output, không commit/reset/clean/stash/volume deletion.

Close-out: [closeout-verification.json](closeout-verification.json) và [artifact-index.json](artifact-index.json) ghi hashes, bảo toàn nội dung và link verification cuối. Hash index loại chính index để tránh tự tham chiếu; docs/checklist/manifest có hash riêng trong index.
