# G6-C04 / T3 — Security, lifecycle, budget và performance

**Kết luận: C04 CHƯA ĐẠT.** Đã hoàn tất phạm vi kiểm có thể thực hiện và bàn giao findings; chưa đủ điều kiện freeze/C03. Không sửa logic sản phẩm, oracle, dataset, expected output hoặc ngưỡng để làm test đạt. Không chạy acceptance development/demo/holdout, không thực hiện C06/G05, không giao subagent, không tuyên bố Gate6 PASS.

Run **`20261216T141000Z-c04`**. Thời điểm bắt đầu thực đo trong snapshot: `2026-12-16T14:06:36Z`; run ID là nhãn artifact. [Manifest C04](gate-6-c04-evidence/20261216T141000Z-c04/candidate-manifest.json), [index SHA-256](gate-6-c04-evidence/20261216T141000Z-c04/evidence-index.json), [ma trận requirement](gate-6-c04-evidence/20261216T141000Z-c04/requirement-matrix.md), [từng execution/assertion/hash](gate-6-c04-evidence/20261216T141000Z-c04/execution-matrix.json), [đối chiếu G04](gate-6-c04-g04-review.md).

## Candidate và đầu vào

- Branch `codex/chat-first-baseline`, HEAD `82573df39bda285f69027b8fe76e79da55f70290`. **529 file runtime C02/C05 vẫn khớp** fingerprint `7fc0521e96aca3b24d61fa7ca3b311d6473aae5749bd13fabc92214faaff049a` trước/sau. Thêm đúng một test C04; manifest ghi inventory/fingerprint 530 file và hash các harness riêng. Không dùng HEAD thay cho định danh dirty checkout. Không reset, clean, stash, commit hoặc xóa volume.
- Manifest C05 SHA `1357a3af9cc9e7b9c3b45e1cd7cf27c65edaaf08844e3b61717a99dfe47ec4a9` giữ nguyên. Backend image `sha256:c6865ba25df8b22d3515e48876681814f95f7eb225b03bef6cfd92696b3bfae4`; đối chiếu Python source trong image với checkout không thấy khác biệt. C04 không sửa manifest C05.
- Warehouse gốc và copy đều SHA `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`, không WAL tại snapshot; 8 row counts khớp, trong đó orders150000/lineitem600572. Copy ổn định trước/sau, mở read-only; Linux bind warehouse read-only. Không biết seed gốc; không seed/write warehouse gốc. Một số regression cũ tự seed warehouse **fixture riêng**; không trình bày chúng như truy vấn trên source C05.
- Đã đọc plan Gate6 §2/5/7, plan tổng G3/G5/G6 và các contract, PRD/architecture/data-flow, checklist và handoff C02/G02/C05/G04. [Input verification](gate-6-c04-evidence/20261216T141000Z-c04/input-verification.json) kiểm hash inventory C02, manifest C05, toàn bộ **105/105** artifact G04 và các link. G3/G5 reports và evidence liên quan có hash riêng; kết luận bên dưới dựa trên assertion và quan sát mới, không dựa trạng thái DONE hay tổng PASS lịch sử.

## Cô lập, settings, schema và sự cố storage

Storage ban đầu ở `%TEMP%/querypilot-g6-c04-20261216T141000Z-c04`; hiện ở **`D:/Codex-C04-Storage/querypilot-g6-c04-20261216T141000Z-c04`**. App, pending, checkpoint, traces, pytest fixtures, audit copies và warehouse đều riêng. Mỗi test có tmp_path/app DB riêng; Linux dùng container `g6-c04-*`, network none, không publish port, không dùng named volume của stack khác. Source ứng dụng lấy từ image C05 bất biến, chỉ mount tests C04 read-only. Extension TPC-H Linux được tải vào cache C04 riêng từ DuckDB chính thức, có hash; container chạy tests không có mạng/provider credentials.

Settings cuối: Gemini `gemini-3.5-flash-lite` cho cả hai tier, temperature0; **không gọi model**. Chat giữ 3 tasks/5 SQL/120 active seconds/3 retries, EXPLAIN cap16; query timeout30s, explain5s, cleanup2s, row limit1000, TTL900s, reference1995-07-01 UTC; demo auth/tracing tắt. SQL Workbench vốn có budget riêng **1 task/1 SQL/42 active seconds/0 retry**, được đo đúng scope; không đổi trần chat120s. Các fixture lifecycle chỉ hạ ngưỡng trigger HITL, dịch timestamp expiry hoặc làm hỏng persisted binding; các deadline/fake clock trong regression được ghi là mô phỏng.

Môi trường sạch ban đầu không kế thừa dotenv nên các **trường model không dùng tới** rơi về defaults openai/gpt-4o/gpt-4o-mini. [Observation ban đầu](gate-6-c04-evidence/20261216T141000Z-c04/settings-observed.log) được giữ. Sau audit, harness ghim trường cấu hình đúng C05; [allowlist cuối](gate-6-c04-evidence/20261216T141000Z-c04/settings-observed-aligned.log). Windows chạy lại26 probe trên D:. Linux đã chuẩn bị profile ghim nhưng vòng đó bị BLOCKED bởi Docker management timeout; bộ102 đã hoàn tất trước đó dùng các trường model mặc định không được gọi. Không có provider dispatch hoặc thay cấu hình model của C05 trong bất kỳ vòng nào. Evidence regression với model/clock giả vẫn là deterministic tests, không được ghép thành acceptance live.

[Storage audit](gate-6-c04-evidence/20261216T141000Z-c04/storage-audit.json) kiểm SQLite bằng read-only online backup rồi integrity/schema/state trên copy. App có saved_analyses, pending có session_ownership/pending_approvals, checkpoint có checkpoints/writes. Ghi riêng **source schema cookie và backup cookie**; `user_version=0`, cookie SQLite và schema DDL/hash không phải release migration version. `init_db` additive, không thấy migration ledger; C04 không chứng nhận rollback production.

**Sự cố cần công khai:** C: hết dung lượng trong vòng Windows aligned (9pass/17setup errors), rồi lỗi khi chuẩn bị private env Linux attempt5, **trước khi vòng Linux đó tạo container/chạy test**. Move directory đầu bị lỗi ở pytest symlink `current`; sau đó native PowerShell kiểm tuyệt đối hai root và di chuyển 967 regular fixture files còn lại sang D:, giữ các directory/reparse link rỗng cũ. Không xóa fixture, container hay volume để che lỗi. [Relocation record](gate-6-c04-evidence/20261216T141000Z-c04/storage-relocation.json) ghi cả hai lần, old regular files remaining=0, dung lượng được thu hồi và giới hạn. Root fixture C04 chuyển vị trí, byte warehouse không đổi. Windows rerun trên D giữ đủ các failure sản phẩm.

Đối chiếu [drift](gate-6-c04-evidence/20261216T141000Z-c04/drift.json) cuối chứng minh **8.523 file checkout data/outputs giữ nguyên path/size/mtime/hash** và runtime/warehouse không đổi. Lần inspect/exec thành công gần nhất ở `snapshot-after.json` có C05 IDs/image/start-time/restart-count và byte/mtime storage không đổi; mount array chỉ đổi thứ tự, không đổi nội dung. **Fresh container/storage fingerprint cuối UNKNOWN** vì Docker quản lý timeout; không tái dùng quan sát trước đó như quan sát mới. [HTTP cuối](gate-6-c04-evidence/20261216T141000Z-c04/c05-final-connectivity.json) xác nhận ready200 (bốn checks ready) và UI login200. Không stop/recreate C05 hay stack có sẵn. **Ảnh hưởng khả dụng thoáng qua và cleanup container Linux attempt6 UNKNOWN**; đã interrupt client C04, không restart Docker để tránh ảnh hưởng C05. Đây là blocker isolation/cleanup, không suy “không ảnh hưởng gì” từ HTTP cuối.

## Ma trận requirement và kết quả thực

Ma trận đầy đủ nối **requirement → case → assertion → artifact/hash → verdict** nằm trong JSON/Markdown được dẫn đầu báo cáo; execution-matrix chứa từng assert cùng source/hash, không lấy tổng số test thay cho coverage.

| Phạm vi | Assertion / evidence chính | Kết luận |
| --- | --- | --- |
| SELECT-only/PII | AST/control tests; 3 probe Analyst gồm wildcard và PII qua CTE; HTTP403, **0 warehouse dispatch**, không retry policy violation. Admin SELECT có kiểm thực thi. | PASS trong các ca đã kiểm. |
| Owner | Conversation read/rename/delete404; saved/read/export/rerun owner-only; SQL-run foreign read/decision404; foreign chat approval404. | PASS trong các API/fixture có assertion. |
| Quyền hiện tại | JWT Admin cũ sau hạ role DB: chat/history/trace/SQL-run/replay/saved/export được project hoặc từ chối; canary protected vắng. Pending PII sau downgrade không dispatch. | PASS kỹ thuật; sensitive saved snapshot là fixture, không phải LLM E2E. |
| Invalid payload/lineage | Legacy/malformed artifact/fact/attempt/provenance bị hạn chế hoặc export403; không trả raw narrative/trace. | PASS các ca projection đã kiểm. |
| Approve/concurrency/replay | Ba quyết định đồng thời + replay, và duplicate create, có spy tại `DuckDBConnector.execute_query` gọi hàm gốc. **1 execute**, một dispatch marker. Chat regression cũng assert warehouse once. | PASS; không dùng HTTP200 đơn lẻ làm bằng chứng. |
| Reject/expire | CANCELLED/EXPIRED, ba concurrent decisions + replay, **0 execute**, không dispatch marker, budget terminal và không còn reserved/waiting/dispatched attempt. | PASS; expiry là timestamp fixture riêng. |
| Durable binding | Manual session/turn/task sai, owner null, binding.approval_id null; chat turn/task sai, owner/binding approval null vẫn chạy. | **FAIL — C04-F01**, chín ca invalid binding vẫn **1 execute/ca**. Không chứng minh exploit cross-owner qua API; mutation được thực hiện trong DB fixture riêng. |
| SQL/source/provenance đổi | SQL hash đổi, missing source, byte/WAL/catalog/connector/role drift trong fixture invalidates trước dispatch; kiểm cả capture→save và giữa task. | PASS các negative controls; không thay source C05. |
| Restart | Hai OS process lần lượt create pending và resume/replay trên cùng SQLite; PID khác, execution_id giữ nguyên, tổng **1 dispatch**. | PASS thực process restart của SQL run. Chat store/recovery dùng fixture/reopen và clocks riêng, không gọi là restart cả deployment. |
| Budget | SQL thứ6/task4/retry4 bị chặn; primary/retry/probe/verification chia cap5. EXPLAIN lần17 bị chặn với **16 estimate calls/0 data dispatch**. | PASS tại các boundary có counter. |
| Waiting/active | Fake clock 180s wait bảo toàn12s active/108s remaining; active segment mất khi restart fail-closed. Restart thật lưu active/wait riêng. | PASS trong scope nêu rõ. |
| Timeout/worker | Query DuckDB thật timeout0.05s, interrupt/join, active_worker_count0; driver giả bỏ qua interrupt báo cleanup_incomplete/quarantine và chặn session khác. Late provider/checkpoint callbacks giả bị discard. | PASS local guarantees đã quan sát; remote compute cancellation **UNKNOWN**. |
| Expiry timezone | ISO response SQL-run expiry không có offset ở cả Windows/Linux; browser Date(string) sẽ diễn giải theo giờ local. Server TTL vẫn chặn đúng. | **FAIL — C04-F02**, xác nhận F-G04-05. |
| Linux/dependencies | Tests hẹp trên image thật và serialization contracts; same failures như Windows. Full Linux/backend808/frontend acceptance chưa chạy. | Không chứng nhận full Linux regression. |

Raw regression Windows: **137 PASS**, thêm ownership/persistence/numeric **9 PASS**. Bộ probe C04 cuối Windows: **16 PASS / 10 FAIL / 0 skip** (26); Linux image: **92 PASS / 10 FAIL / 0 skip** (102, gồm76 regression và26 probe). Mười failure gồm chín binding và một timezone; assertions được giữ nguyên, không xfail/đổi expected để đạt. [Test counts](gate-6-c04-evidence/20261216T141000Z-c04/test-counts.json) giữ riêng mọi vòng, không cộng các rerun thành số test unique hay bằng chứng đạt requirement.

## Timing và chi phí

Đo **20 mẫu/environment**, Analyst manual SELECT5 dòng từ region, request_id mới mỗi mẫu, không provider. E2E là gọi ASGI qua auth/SQLite/control/DuckDB/persist; không gồm browser, mạng HTTP thật hay LLM. Active lấy budget persisted, dừng trước một phần projection/commit cuối nên không đồng nhất E2E; waiting lấy field riêng. Không bỏ mẫu đầu hay outlier. p50/p95 dùng type7: nội suy tuyến tính tại `(n−1)q` trên mẫu đã sắp xếp.

| Môi trường / mẫu | E2E p50 / p95 / max (ms) | Active p50 / p95 / max (ms) | Waiting p50 / p95 (ms) |
| --- | --- | --- | --- |
| Windows, n=20 | 46.19 / 53.21 / 94.65 | 16.00 / 18.35 / 63.00 | 0 / 0 |
| Linux C05 image, n=20 | 63.18 / 135.65 / 341.98 | 22.71 / 46.28 / 61.64 | 0 / 0 |

Windows dùng aligned-D/profile cuối; Linux là attempt4 đã hoàn tất với trường model mặc định không dùng. Hai bảng khác OS/Python/storage, không dùng so sánh cải thiện. Restart thật (n=1): quan sát active0.078→0.156s, waiting9.685s, 0→1dispatch, PID khác/execution ID giữ nguyên.

Mỗi tập20 mẫu có **20 data attempts/20 executes/20 EXPLAIN, 0 retry/0 approval/0 provider call**; task_ids đăng ký=0 vì manual_sql không chạy analytics planner. Estimated bytes mỗi query=1024 theo estimator scan-cardinality×projected-columns×12, **không phải bytes thực**. Actual bytes và provider tokens **UNKNOWN/not supplied**, không suy từ row_count. Mẫu approve/restart riêng có waiting khác0; chỉ có một restart nên không trình bày p95 approval như một workload đại diện.

Hai môi trường khác OS/Python/dependencies/storage nên giữ bảng tách, **không có baseline cùng cấu hình để kết luận nhanh/chậm hơn**. Giá trị max và mẫu gốc được giữ; mẫu đầu có thể chịu cold initialization nhưng chưa instrument đủ để quy nguyên nhân mọi outlier. Không đặt SLA p95 mới, không nới cap120s. Live NL/provider performance còn thiếu, không chạy C03 để lấp vào đây.

## Linux và dependency drift

Đối chiếu [runtime image thực](gate-6-c04-evidence/20261216T141000Z-c04/c05-actual-runtime.json): Python3.11.18 Linux so với Windows3.11.9; orjson **3.13.0 vs3.12.0**, setuptools **79.0.1 vs65.5.0**. Packaging **thực import26.3**, cùng Windows26.3, nhưng có thêm system dist-info26.4 bên cạnh user site26.3. Báo cáo C05 chọn26.4 từ inventory là chưa đủ để xác định version active; không sửa manifest lịch sử C05.

[Dependency contracts Windows](gate-6-c04-evidence/20261216T141000Z-c04/dependency-windows.log) và [Linux](gate-6-c04-evidence/20261216T141000Z-c04/dependency-linux.log) cùng đạt6 assertions: canonical Decimal string, integer lớn, date, nested JSON roundtrip qua orjson, packaging requirement và setuptools discovery. App/persistence/current-role/budget tests hẹp trên Linux dùng image đúng C05, không cài lại Python packages. Đây không phải kiểm đầy đủ build/install/toolchain hoặc chứng minh mọi serialization edge; shadow metadata cần dọn/chốt dependency ở C06 trước freeze.

## Findings và gate sở hữu

| ID / mức | Tác động đã chứng minh | Owner đề nghị |
| --- | --- | --- |
| **C04-F01 / High** | Binding persisted thiếu/sai vẫn dispatch ở cả chat và manual; vi phạm fail-closed contract. Route owner filter vẫn có hiệu lực trong các probe cross-owner. | **G3**, C06 kiểm đủ owner/session/turn/sql_run/plan/task/attempt/approval/source binding trước claim/dispatch, không sửa trong C04. |
| **C04-F02 / Medium** | Expiry mất UTC offset, UI hiển thị sai giờ; server expire0dispatch vẫn đạt. | G3 timestamp + G5 UI, **C06**; cùng F-G04-05. |
| **C04-F03 / Medium** | Packaging shadow metadata làm mô tả dependency không khớp active import; chưa có full Linux regression. | Environment/freeze G6, **C06**; chốt manifest mới sau thay đổi. |
| **C04-F04 / Low** | Full Ruff còn4 lỗi trong C05 evidence scripts (migration_probe2 import issues, prepare_candidate unused os, runtime_probe import order). | Evidence hygiene G6, xử lý trong package được cho phép sau C04; **giữ nguyên raw C05**. |
| **C04-F05 / Medium** | Footprint fixtures C04 làm C: hết chỗ; relocation riêng giải phóng dung lượng nhưng transient shared-host availability chưa được chứng minh. | G6 isolation/harness; đã chuyển riêng storage C04, còn yêu cầu capacity precheck và theo dõi khi rerun/freeze. |

[Triage G04](gate-6-c04-g04-review.md) đối chiếu đủ10 findings và6 BLOCKED, giữ raw verdict29/7/6. Error mapping F01 và mobile signout F02 được Codex đánh Medium theo tác động đã thấy; F03 time-series giữ High trong ba workflow quan sát, không suy mọi time-series hỏng. Các lỗi format/limit/KPI/export/localization chuyển C06/G5 (G4 nếu lineage/coverage thực sai), token contrast có thể G05 sau giao phạm vi. Không thực hiện các sửa đó. UI restricted/legacy/stale/expired/5xx/gap chưa được biến thành PASS từ fixture API; zoom giả lập DPR cũng chưa chứng minh browser zoom200% thật.

## Lệnh, lỗi và khả năng tái lập

[Command index](gate-6-c04-evidence/20261216T141000Z-c04/command-index.json) dẫn argv, cwd, exit và raw logs; source harness có hash. Dùng Python3.11 `.venv`, dotenv/provider credentials bị loại, `-B`, `pytest_asyncio.plugin`, `no:cacheprovider`, basetemp riêng. Không chạy pytest trực tiếp từ checkout với storage mặc định. Command metadata giữ đường dẫn lúc chạy; các fixture đã chuyển sang D theo relocation record. Muốn tái lập tạo **run/root/container name mới**, không ghi đè evidence này.

- `audit.py run regression-windows ...pytest <9 files>`: exit0,137pass; ownership-and-persistence exit0,9pass. Approval restart hai process exit0; dependency contracts exit0.
- Probe attempt1 exit1:13pass/5fail; mở rộng25ca:15pass/10fail; thêm EXPLAIN cap: exit0; frozen26:16pass/10fail. Aligned trên C:9pass/17errors vì hết đĩa; aligned-D:16pass/10fail. Giữ đủ XML/log, không loại failure khỏi mẫu số.
- Linux lần đầu lỗi pytest capture/truncate trên Windows bind temp; attempt2 đổi temp trong container,70pass/16fail/8setup errors, trong đó19 ca lỗi thiếu offline TPC-H extension và5 binding failures. Tải extension riêng: lần1 lỗi shell quoting, lần2 thành công. Attempts3/4 lần lượt101/102 tests đều chỉ còn10 product failures; attempt5 hết disk **trước test**. Attempt6 dùng storage D/profile model đúng C05 nhưng Docker CLI bị treo, chưa quan sát output pytest, client bị interrupt; trạng thái/cleanup container UNKNOWN, **không tính là test run đã hoàn tất**. Linux orchestrator có thể exit0 sau khi ghi Docker/pytest exit1; phải đọc **child exit_code** trong metadata.
- `ruff check . --no-cache`: lần cuối exit1 với4 lỗi C05 nêu trên. Ruff C04 files: exit0. Các lỗi import/style C04 ban đầu có log và đã sửa trong harness, không sửa source sản phẩm hoặc raw C05.
- `graphify update .`: AST-only, exit0; cập nhật graph/report/html theo AGENTS. Không semantic/provider extraction hay subagent.

## Điều kiện còn thiếu trước freeze và C03

Trước hết cần khôi phục khả năng quan sát Docker và xác nhận cleanup riêng attempt6, giữ quy tắc không stop/recreate C05. Sau đó đề nghị người dùng quyết định **C06**: xử lý binding High trước, cùng expiry/error contract và dependency snapshot; triage G04 rồi giao G05 đúng file/phạm vi. Sau sửa cần manifest mới, rerun phần bị ảnh hưởng, full regression Linux trên môi trường đủ dung lượng/profile đúng, UI blocked states/recovery/zoom thực, và freeze cùng source/settings/schema/model. Không ghép PASS từ image cũ cho candidate mới.

Giữ reviewer độc lập **Gemini** cho scorer/narrative theo bàn giao; C04 không thay phần review đó. C03 chỉ mở sau chốt candidate cuối/reviewer và các điều kiện plan; cần live quality/rubric/performance riêng. Holdout không được dùng tuning trong C04; nếu dùng failure holdout để phát triển sau này phải theo rotation của plan. Rollback production, actual scan bytes và remote compute cancellation vẫn chưa có bằng chứng. C04 bàn giao đầy đủ failure/unknown để quyết định bước sau, **Gate6 chưa PASS**.
