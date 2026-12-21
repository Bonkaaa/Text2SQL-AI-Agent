# C01 closure command/evidence journal — 16/12/2026

Workspace `D:\Text2SQL-AI-Agent`, PowerShell, existing `.venv`/installed frontend dependencies. Không gọi C02/full regression/acceptance live.

## Commands chạy kiểm G2

[review-commands.json](review-commands.json) là argv/cwd/timestamp/exit-code chính xác cho mọi lượt chạy. Không chỉ copy số pass từ report cũ.

1. `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group gate2`: exit 0, **53 passed**; scoped G2 technical review.
2. Cùng wrapper `--group gate1`, hai `--node-id` đầy đủ ở JSON cho R01 outer-envelope/current-role replay và R02 prior-artifact RBAC: exit 0, **2 passed**.
3. Installed `node src/frontend/node_modules/vitest/vitest.mjs run --config <external TEMP>/review.config.mjs hooks/__tests__/useWorkspace-multiturn.test.ts lib/__tests__/api-client-phase3.test.ts`: attempt 1 exit 1 trước collection vì reviewer đoán sai import `index.mjs`; installed plugin exports `index.js`. Config TEMP sửa theo installed package metadata; attempt 2 exit 0, **2 files / 37 tests passed**. Cả hai logs/configs được giữ; cache và bundled config nằm external TEMP đã cleanup, không đổi repo Vitest config, test, product hoặc dependencies.

Hai backend wrapper dùng external temporary cwd/storage/DuckDB seed test và sanitized baseline_env; cả hai in canary/data/outputs unchanged. Không có provider credential kế thừa, không gọi LLM thật. Lệnh Vitest sử dụng React/jsdom/setup/alias tương đương repository; không build/frontend full suite.

## Read-only audit/probes

- Đọc AGENTS, G2 plan/report/old external review, G6 plan/previous C01 reports và `requesting-code-review` skill/template. Trực tiếp review theo yêu cầu không subagent; không merge/commit.
- `graphify query "G2 context revalidation pending clock merge clarification preflight eligible hints TurnScopeBinding" --budget 2400`: exit 0, trước source searches/reads của lượt này. Các reads/rg tiếp theo tập trung vào analysis_context/messages, supervisor/shared, preflight, resource_approval/query, response_projection, graph adapter, frontend workspace/api-client và tests đã định vị.
- Python hashlib/git inventories: 528 initial runtime entries được so với C01 trước review; sau review tạo inventories mới, compact sorted-key content hash vẫn `9ab0996b…`, Python deps không drift. Không chỉ so HEAD.
- Chỉ đọc metadata session files ngày 14–15/12 trong workspace này, chọn root G5 và Luna theo parent IDs/cwd; sau đó parse response-item tool events (gồm custom_tool_call/output), không gọi lại agents. Helper đầu chỉ thấy function_call nên thiếu custom tool events; sửa parser trước kết luận, index cuối chứa đầy đủ phạm vi được chọn. Không dùng encrypted reasoning hoặc xuất toàn transcript.
- Flatten nested tool outputs để trích stage evals result lines; original invocation dòng 808 và output dòng 825 xác nhận 96 pass. Các mục polling/log tail được giữ nhưng không cộng thành số run độc lập. Historical source đọc ở dòng 9028 được so AST hai holdout tests với hiện tại: 2/2 trùng.
- Static AST của hai structural tests và contracts `load_dataset/validate_dataset/validate_select`: không API/LLM/warehouse execution, không write; pass không in payload. Session tool blocks có chữ holdout được scan cho write/runtime patch và triage; không thấy trong phạm vi kiểm. Đây không là proof tuyệt đối mọi hành động ngoài các session được kiểm.
- `rg -n 'self_service_holdout|\bH-[0-9]{2}\b|INTERGALACTIC' src -g '*.py'`: không match, rg exit 1 theo quy ước không tìm thấy; không phải test failure.
- Hash nguyên byte development/holdout/source/WAL; chỉ stream dataset header trước cases để lấy split/reference_date/expected_source. Không deserialize cases/questions/SQL/answers của holdout và không chạy hai holdout tests trong C01.
- Re-resolve allowlisted checkout Settings và prospective runner config từ dataset reference; không gọi provider, runner entrypoint, oracle hoặc preflight. `.env`, secret values và credential hashes không ghi vào artifacts.
- `git diff --binary HEAD -- <runtime paths>` và full tracked worktree diff (loại audit outputs), status -uall, git ls-files cached/others; exit 0. Raw diff bao gồm existing user work, không sửa/reset/clean/stash. Untracked có hash từng file.
- `git diff --check -- <G2 plan/report, checklist>`: exit 0; các tài liệu untracked còn được kiểm UTF-8, JSON schema parsing và links ở closeout thay vì suy từ diff check rỗng.

## Mutations đã thực hiện

Chỉ docs/evidence/manifest. [document-history-map.json](document-history-map.json) lưu archive/hash các tài liệu trước sửa, gồm G2 implementation report/plan và C01 report/followup/checklist. G2 external NEEDS CHANGES cũ và raw baseline verdicts giữ nguyên. Checklist Gemini §0–7 vẫn cùng byte prefix; append mục Codex mới.

Các snapshot/index C01 cũ giữ nguyên: khi một tài liệu mutable được cập nhật theo yêu cầu người dùng, bản byte cũ có archive/hash để đối chiếu, không giả định old index hash là current content. Manifest ready mới ghi updated document/worktree inputs. Runtime/source/dataset/oracle/expected output không sửa nên không graphify update.

## Closure

[closeout-verification.json](closeout-verification.json) kiểm links, actual hashes, protected storage và bảo toàn lịch sử; [artifact-index.json](artifact-index.json) index docs/logs/manifest và archives, loại chính index để không tự tham chiếu. Kết luận chỉ READY_FOR_G6_C02_ONLY; full regression, oracle, service, UI, narrative và acceptance vẫn chờ đúng package.
