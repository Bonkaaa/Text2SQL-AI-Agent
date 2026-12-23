# G6-C01 / T0 — Audit prerequisites và snapshot candidate

> **Cập nhật 16/12/2026:** [C01 closure](gate-6-c01-closure-report.md) đã khép G2 external review và holdout disposition; **ĐỦ ĐIỀU KIỆN BÀN GIAO C02**, chưa chạy C02/acceptance. Dùng [manifest mới](gate-6-c01-ready-candidate-manifest.json). Kết luận CHƯA ĐỦ và findings trong bản snapshot 20261215-c01 bên dưới được giữ như lịch sử; xem bảng chuyển trạng thái trong closure. Bản trước sửa được archive, không sửa raw baseline verdict.


**Codex · 15/12/2026 · snapshot `20261215-c01`. Kết luận: CHƯA ĐỦ prerequisites để chuyển G6-C02.** Đây là kết quả hoàn thành công việc audit C01, không phải Gate 6 PASS hoặc candidate đủ điều kiện acceptance. Không mở C02 trong phiên này.

[Manifest candidate](gate-6-c01-candidate-manifest.json) · [Checklist, phần Codex §8](gate-6-checklist.md#8-kết-quả-thẩm-định-codex--g6-c01--t0) · [Artifacts](gate-6-c01-evidence/20261215-c01/).

## Phạm vi và căn cứ

Đọc AGENTS.md, docs/README, [plan G6](../plan/gate-6-implementation-plan.md), plan tổng §4.4, G0–G6, §8–10, PRD và AGENT_ARCHITECTURE hiện hành; đối chiếu inventory/bàn giao thực tế của Gemini trong checklist §0–7 với reports, reviews, manifests, raw summaries/reviews/observations và code candidate. Không dùng nhãn DONE làm bằng chứng.

Đã kiểm 49 requirement trong checklist, 6 prerequisite, K01–K06, 10 scenario và 8 quality gate; phân loại và giới hạn theo từng ID ở checklist §8. Chỉ chạy kiểm tra đọc và ba lệnh wrapper chọn node để xác minh precision, projection và cancellation. Không sửa product/test/harness/oracle/dataset/expected output; không chạy full regression, oracle/preflight runner, live development/demo/holdout, Docker hoặc package sau; không giao subagent.

Skill graphify được đọc và dùng trước source search/read. Query đầu là `graphify query "Gate 6 prerequisites canonical precision current-role projection persisted replay export approval cancellation storage isolation schema migration regression K01 K06"` (exit 0). Query tập trung định vị numeric_values, db_connector, response_projection, resource_approval, pending_store, config, database/session, wrapper và tests. Directed path projection → saved-analysis không có đường trong graph; source thật vẫn được kiểm ở các file đã định vị. Không sửa code nên không chạy graphify update.

## Candidate và fingerprint

| Thành phần | Quan sát thực tế |
| --- | --- |
| Branch / HEAD | `codex/chat-first-baseline` / `82573df39bda285f69027b8fe76e79da55f70290` |
| Mốc snapshot | `2026-12-15T16:46:59.626206+00:00` (23:46:59 Asia/Bangkok); khoảng audit và test có timestamp riêng |
| Working tree | `121 M`, `73 D`, **740 file untracked** theo `git status --porcelain=v1 -uall` đầu audit; con số `56 ??` của Gemini là dạng gộp thư mục trước bàn giao, không cùng phép đếm. Xem [status nguyên bản](gate-6-c01-evidence/20261215-c01/git-status-before.txt). |
| Candidate content SHA-256 | `9ab0996b988e774c651290a6d936e3b0a3da67f336b11cd35e8221dfcaf8647a` |
| Python fingerprint tương thích runner | `6c640e70cfcd5ed513552f6174c24c0981e97b1d947c30317b0e282c3a229f64` |
| Tracked runtime diff SHA-256 | `fcab3a9d0ed749698fa7b83762901895d970310cf8b374e1b0d8e2be03b4aaed`; [raw diff](gate-6-c01-evidence/20261215-c01/candidate-runtime.diff) |
| Phạm vi nội dung | 528 entries của src/tests/evals/scripts và root config/build/dependencies, **238 file untracked**; 1.151 entries inventory worktree rộng hơn. Có byte hash từng file, đường dẫn thiếu được ghi `missing`; không chỉ dựa HEAD hoặc tracked diff. |
| So với G5 cuối | [16/16 file](gate-6-c01-evidence/20261215-c01/g5-manifest-comparison.json) khớp manifest R8b; đây là tập chọn lọc, không suy rằng toàn bộ candidate đã được G5 chứng nhận. |

Thuật toán content fingerprint: SHA-256 của compact UTF-8 JSON, `sort_keys=True`, separators `(',', ':')`, danh sách entries sắp theo path trong [candidate-content-inventory.json](gate-6-c01-evidence/20261215-c01/candidate-content-inventory.json). Có size, SHA, tracked flag; không normalize CRLF. [Workspace inventory](gate-6-c01-evidence/20261215-c01/workspace-content-inventory.json) ghi cả thay đổi tài liệu đã có. Audit outputs/checklist được loại để tránh tự tham chiếu và được index/hash riêng khi đóng audit. Credentials và `.env` thật không được lưu/hash.

Python 3.11.9, Windows kernel/build `10.0.22000`, `win-amd64`; Node `v24.16.0`, npm `12.2.1`, SQLite `3.45.1`. DuckDB 1.5.5, sqlglot 30.18.0, DeepAgents 0.7.14, LangGraph 1.2.11, checkpoint-sqlite 3.1.1, FastAPI 0.141.1, Pydantic 2.13.5, SQLAlchemy 2.1.4; [toàn bộ Python distributions](gate-6-c01-evidence/20261215-c01/python-distributions.json). Frontend installed/lock: **Next 15.5.29**, React 18.3.1, TypeScript 5.9.3, Vitest 1.6.1; [declared/locked/installed](gate-6-c01-evidence/20261215-c01/frontend-dependencies.json). Không cài/cập nhật package. Mô tả Next 14 trong hồ sơ chuẩn đã lệch, chuyển G5/G6-T6 đồng bộ, không đổi runtime tại C01.

Provider/config phân biệt ba nguồn:

- **Checkout Settings thực:** Gemini, tier1/tier2 `gemini-3.5-flash-lite`; `analytics_reference_date=null`, timezone UTC, ngày resolve tại snapshot `2026-12-15`; tracing bật trong checkout. [Settings allowlist](gate-6-c01-evidence/20261215-c01/settings-observed.json).
- **Runner development được resolve đọc:** cùng model; reference `1995-07-01` từ development header, UTC, Analyst, demo auth/tracing tắt. Đã gọi riêng hàm resolve allowlist, không khởi worker/provider/oracle/preflight. [Runner profile](gate-6-c01-evidence/20261215-c01/runner-settings-observed.json).
- **Service candidate đang chạy / clock holdout cuối:** unknown; C01 không mở service/container và không deserialize holdout header. Không lấy Settings checkout hoặc profile dự kiến thay evidence của service/acceptance.

Budget quan sát giữ 3 task / 5 SQL / 120 active seconds / 3 retry; SQL 30s, LLM 45s, explain 5s, cleanup grace 2s; hard explain cap 16 trong code. Không thay ngân sách, model, rubric hay ngưỡng. Profile/clock/source thống nhất cho acceptance cần được chốt và ghi manifest mới; hiện mới có snapshot bị chặn.

Dataset SHA-256 hiện tại:

| Dataset | SHA-256 |
| --- | --- |
| development | `7a397a2252e719d773ee469b31312de37f488cb396524628bca0f455efecca02` |
| holdout (chỉ hash bytes) | `c36be2d569b6b0062ee3283054f36e7018c7d3c68c0ad06551a77e18298bbeb7` |
| G4 variants | `07bb68d67d8283f5edcf08d19b5553e23e74f3469a02c651957e8de64d4017e8` |

Các dataset còn lại và size ở [dataset-byte-hashes](gate-6-c01-evidence/20261215-c01/dataset-byte-hashes.json). Oracle SQL nhúng được định danh bằng toàn bộ dataset hash; code runner/oracle/contracts/worker có byte hash trong manifest. Scorer hiện `g1-t0-v1`, schema 2; không mặc nhiên coi tên version không đổi là scorer không đổi sau refactor. Independent oracle correctness, mapping và mẫu số thuộc C02, chưa chạy trong C01.

## Source và storage

Warehouse gốc `D:\Text2SQL-AI-Agent\data\tpch.duckdb` có SHA-256 **`c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`**, bằng baseline G0. Không có warehouse `.wal`/`-wal`/`-shm` tại snapshot. Row counts: region 5; nation 25; supplier 1.000; customer 15.000; part 20.000; partsupp 80.000; orders 150.000; lineitem 600.572. Provenance là file local hiện có, đối chiếu byte hash và counts với manifest G0; lệnh sinh/seed nguyên thủy không được quan sát độc lập trong phiên này.

Đã sao chép base và WAL/SHM hiện có vào external `TemporaryDirectory(prefix='g6-c01-read-')`, chỉ mở bản sao DuckDB `read_only=True` để SELECT count/schema và SQLite `mode=ro` để PRAGMA/schema. Không mở connector trên warehouse thật, không seed/migrate bản gốc. Hash/size/mtime trước, sau đọc và sau tests không đổi; đây là bằng chứng ổn định trong khoảng quan sát, không phải khóa source hoặc snapshot giao dịch liên DB. [Audit source/storage](gate-6-c01-evidence/20261215-c01/source-storage-audit.json) và các file `protected-storage-*.json` lưu đủ base/WAL/SHM.

Có thể dùng **cùng source baseline** ở mốc này. Không cần đổi oracle vì source hash khác ở thời điểm audit; vẫn cần C02 kiểm oracle độc lập do code/dataset đã đổi từ G0. Nếu source/WAL thay đổi sau snapshot, phải refreeze và tái lập oracle với provenance mới; không seed để ép hash.

| Storage checkout | Schema/migration quan sát trên bản sao |
| --- | --- |
| `data/app.db` | Integrity `ok`, user_version 0, journal `delete`, 8 tables; **chưa có `saved_analyses`**. users password_version/theme, turn/title fields và numeric/source/budget/dispatch SQLRun fields hiện có. Không có migration ledger. |
| `data/pending_approvals.sqlite` | Integrity `ok`, user_version 0, WAL; pending_approvals/session_ownership và các cột turn/snapshot/source/dispatch/lease có mặt; không có migration ledger. |
| `data/checkpoints.sqlite` | Integrity `ok`, user_version 0, WAL; checkpoints/writes; WAL hiện 0 byte, SHM được hash. Không deserialize private checkpoint bodies; version payload từng checkpoint **unknown**. |

Schema fingerprint và columns đầy đủ nằm trong artifact. Không gọi user_version 0 là version ứng dụng 0 hoặc tự gán số migration. Code dùng migration additive ở `database/session.py`, pending store tự thêm cột và SqliteSaver.setup; canonical schema 1/typed-v1, AnalysisContext 1, SavedAnalysisSnapshot 1, approval snapshot 1 và budget 1. Contract version không chứng minh mọi record cũ đã được upgrade. Checkout app DB chưa migrate SavedAnalysis là trạng thái thực, không phải lỗi integrity.

G5 migration init 3 lần/idempotency, ORM HEAD rollback và restart snapshots có nội dung evidence; service rollback toàn bộ chưa có. Không tái dùng storage checkout hoặc volume G5 để coi là candidate G6. **Storage/volume service G6 chưa provisioned, đường dẫn thực unknown** (C05). C01 tests thực dùng external `querypilot-phase0-*` qua wrapper; các root tạm được context manager cleanup. Bản seed wrapper chỉ nằm trong root test dùng một lần, không thay source acceptance. Canary wrapper và byte checks C01 đều sạch.

Integrity `ok` hiện tại không chứng minh pending/checkpoint giữ nguyên nội dung trước lần G5 pytest trực tiếp. Không có backup trước sự cố; không thể phục dựng lịch sử đó bằng mtime mới hoặc một lần integrity check.

## Nội dung requirement/evidence đã kiểm

**Precision:** `db_connector.execute_query` gọi canonicalize_rows với cursor type/precision/scale; Decimal được format fixed-point string, có metadata schema/encoding/types. Serializer và guard persistence không cho decimal typed-v1 bị lưu float; API/chart legacy projection tạo bản sao. Test hẹp kiểm số vượt độ chính xác IEEE-754, Message/pending/SQLRun, chat/manual approval và safe empty selection. Export server dùng rows gắn lineage/types, giữ chuỗi Decimal âm, chống CSV formula và escape HTML; không dispatch warehouse khi xem/export trong test. **Có bằng chứng đạt phạm vi này**, chưa phải chứng nhận mọi KPI/chart/briefing thực.

**Current-role:** dependency nạp User từ DB mỗi request, normalize role hiện tại thay vì tin role cũ trong JWT. Đã đối chiếu callsites conversation/list/detail/trace, history, ask/approve replay, SQLRun, SavedAnalysis/list/detail và export tới helper projection. Helper kiểm context, SQL AST/RBAC, successful attempt/artifact/fact lineage; legacy không có provenance bị redact. Tests mới chạy kiểm Admin → Analyst với JWT cũ, nested task, SQLRun/trace, outer approval, saved titles và CSV/HTML. **Có bằng chứng đạt trên các ca chạy**, ma trận đầy đủ source/account/UI còn C04/G04.

**Approval/cancellation:** code kiểm owner/session, AST/RBAC, source identity, context_hash, approved SQL hash, reserved waiting slot và durable budget; CAS dispatch marker yêu cầu `dispatch_record IS NULL`. Tests xác nhận double approve/replay chỉ chạy một lần; crash marker không reclaim; legacy/SQL/role/source đổi không chạy SQL. Wait HITL không reset 120s; provider deadline ngừng chờ và bỏ late result, **remote cancellation vẫn unknown**. Test worker DuckDB thật kiểm interrupt, quá grace → quarantine fail-closed session khác, rồi reconnect; detached worker không ghi đè execution mới. **Có bằng chứng đạt phạm vi test hẹp**; scope mutation/TOCTOU/worker crash/restart toàn matrix không được tự suy đã chạy trong C01.

**Regression:** G3/G4 full harness lịch sử và G5 logs có kết quả thật nhưng khác fingerprint/thời điểm. G5 `backend-r8-safe.log` còn **1 failed, 55 passed** ở gate5 `[renamed_columns]`; log sau chứng minh G4/G5 63/77 pass. Không lấy tổng “797” ghép mốc làm pass toàn candidate. Frontend review1 thật có 46 suite/248 tests và type/lint/build exit 0, nhưng trước R8b/R9; G2 39 failures là baseline lịch sử, không tự khẳng định còn hiện tại. [Trích kết quả log có hash](gate-6-c01-evidence/20261215-c01/historical-regression-log-audit.json).

**Links/artifacts:** [link audit](gate-6-c01-evidence/20261215-c01/evidence-link-audit.json) kiểm 408 local link occurrences của checklist, G0–G5 reports, reviews chính, backlog và refactor report: 405 tồn tại, 3 thiếu cùng trỏ `tests/agents/test_analysis_verification.py` đã tách ở refactor. Tất cả link local trong phần Gemini checklist tồn tại. Chưa xác nhận mọi `#L...` là heading anchor đúng hoặc tài nguyên bên ngoài; file tồn tại không đồng nghĩa assertion đạt. [123 historical summaries/manifests/reviews](gate-6-c01-evidence/20261215-c01/historical-run-audit.json) đã đối chiếu nội dung aggregate; không thực thi lại chúng.

## Findings và gate sở hữu

| ID / loại | Requirement và evidence hiện có | Thiếu/việc cần bổ sung, gate sở hữu |
| --- | --- | --- |
| **F01 — CHƯA ĐỦ, blocker đầu vào** | PRE-01, G2-REQ-01..07: report ghi remediation R01–R10 trên `3821bf16...`; external review còn NEEDS CHANGES tại `e9e248af...`. | **G2:** external sign-off có phạm vi/candidate rõ sau remediation, kiểm tác động refactor/G5; không dùng test hẹp C01 thay phê duyệt toàn G2. |
| **F02 — CHƯA ĐỦ, blocker tính độc lập** | PRE-06, G0-REQ-06, G6-REQ-03: hai test tại `tests/evals/test_self_service_dataset.py` là `test_holdout_has_independent_cases_and_six_conversation_chains` và `test_holdout_covers_date_roles_missing_sources_false_premises_and_rank_variants`. Cả hai load/validate **toàn bộ holdout, gồm questions/oracles**, không chỉ hash; test thứ hai assert nội dung case/date role/rank/sample. G5 thừa nhận lần đọc; hash file vẫn bằng G0. | **G0/G6:** ghi rõ ai/tiến trình tiếp cận, output/failure từng test và có dùng failure để phát triển hay không; reviewer độc lập adjudicate tính độc lập. Nếu dùng failure để tune, chuyển development và bổ sung holdout độc lập theo plan. C01 không có bằng chứng đã tune, cũng không có evidence đủ để chứng nhận chưa ảnh hưởng. Wrapper `all` hiện vẫn bao gồm hai test: C02 phải xử lý sealed execution/disclosure, không âm thầm bỏ test hoặc gọi suite chọn lọc là full pass. Không sửa/rotate dataset ở C01. |
| **F03 — CHƯA ĐỦ, nghĩa vụ T1** | PRE-02, G6-REQ-02: logs G5 tách mốc, có intermediate fail; 16 hash G5 khớp nhưng không đủ bao toàn runtime. | **G6-C02/G02:** sau khi đầu vào được giải quyết, oracle/mapping/provenance và toàn backend/frontend/lint/build trên một manifest. Đây là evidence còn phải tạo ở package sau, không phải test failure mới C01. |
| **F04 — CÓ BẰNG CHỨNG LỖI HỒ SƠ** | G4-REQ-07, G6-REQ-03/04, K04/K05: report G4 header/§11.4 gán repeats cho `4a7793b4...`, §10.4 nói không gọi provider; manifest tìm được 0 live run trên hash đó. 5 run gate-4 thuộc `5ed28112...`; 10 run gate-4-final thuộc `eace22b5...`, gồm worker/integrity/cleanup errors. Smoke `b6e8c3f5...` ở gate-0 chỉ DEV-01/05, còn not_assessed. | **G4/G6:** đính chính provenance (C01 ghi đối chiếu, không rewrite report cũ). G4 §4.2 xác nhận đã dọn các run lỗi/dở dang `693cfc16`, `ae4cc5fb`, `058222ef`; cần tìm archive nếu có, hoặc ghi không phục dựng được mẫu số lịch sử. 3 repeat `19e0a9d6/fdceac4f/9b30e30b` có provider_errors **2/1/4**, fallback **0/0/10** theo raw summary; không gọi “sạch” theo nghĩa không provider error. Future G6 giữ mọi run; không thể chữa lịch sử bằng chạy bù rồi xóa lỗi. |
| **F05 — CHƯA ĐỦ, giới hạn storage** | PRE-06/G0-REQ-05/G5-REQ-07: SQLite copies integrity ok và C01 không đổi bytes; G5 không có pre-incident backup. App checkout chưa có saved_analyses, G6 volumes chưa tạo. | **G0/G5/G6:** lưu giới hạn lịch sử không thể suy hồi; không dùng checkout làm acceptance DB. C02 kiểm canary/isolation, C05 backup/migrate/restart/rollback trên storage riêng; không phục hồi/xóa DB để giả định sạch. |
| **F06 — CHƯA ĐỦ, freeze config** | G0-REQ-01/G2-REQ-05/G6-REQ-01: model/budget đã đo; checkout dynamic UTC date/tracing khác development runner reference `1995-07-01`/tracing off. | **G6:** chốt profile/clock của candidate cuối cho tất cả run; xác minh holdout header trong quy trình độc lập sau F02; manifest mới cho service/storage/settings thật. Không đổi env trong C01 để che khác biệt. |
| **F07 — CHƯA ĐỦ, quality final** | K01–K06, MP-SCEN-01..10, G6-GATE-01..08: raw review scores null/pending; G0/dev và G4 mapping còn not_assessed; reviewer G6 chưa chỉ định. | **G1/G2/G4/G5 theo từng K; G6-C02/C03/C04/G04:** kiểm mapping và số liệu/lineage, chấm độc lập narrative, full workflow/reload/export trên candidate cuối. Reviewer cần có trước final, không tự chấm PASS trong C01. |
| **F08 — CÓ BẰNG CHỨNG LỖI LINK / DOC DRIFT** | Ba link source-test G4 đã mất sau refactor; PRD/architecture/AGENTS mô tả Next 14 trong khi installed+lock 15.5.29; bộ chuẩn chưa phản ánh đầy đủ SavedAnalysis/migration thực. | **Refactor/G5/G6-T6:** cập nhật navigation và tài liệu theo runtime. Không là phát hiện product failure trong C01; không tạo ADR hoặc sửa docs chuẩn của T6 tại đây. |

F01/F02 cùng hồ sơ freeze/isolation chưa khép làm đầu vào C02 **chưa đủ** theo phạm vi được giao. F03 và F07 là phần việc các package sau phải tạo evidence, không bị gán là việc C01 phải chạy thay. Các pass hẹp không đóng mọi prerequisite hoặc xóa các finding trên.

## K01–K06 và raw baseline

[Đối chiếu verdict gốc](gate-6-c01-evidence/20261215-c01/baseline-and-g4-smoke-verdicts.json) giữ nguyên ba run `592b8876`, `6eb80fe4`, `95242db2`: DEV-01 quarter not_assessed 3/3, segment pass 1/3; DEV-02 needs_review 3/3; DEV-03/04 pass 3/3; DEV-05 ba oracle not_assessed 3/3; DEV-06 clarification không numeric verdict. Narrative scores vẫn null/pending. Không re-score hoặc viết lại raw observations/review.

K01 fact binding/precision và K06 provenance có bằng chứng code/tests/export hiện tại, nhưng KPI/chat/reload/Overview/briefing trên candidate cuối chưa đầy đủ. K02 sort/sample và K03 date role có review/tests/live lịch sử, cần kiểm chung sau R8b. K04 vẫn mở cụ thể ở DEV-01 comparison và DEV-05 totals/region, không được nâng not_assessed thành pass nhờ HTTP 200. K05 cần reviewer narrative độc lập và completeness/premise/causal caution. Không K nào được đóng quality PASS trong C01. Requirement/fact verdict và turn/capture verdict được giữ tách biệt.

## Lệnh, kết quả và artifacts

| Kiểm tra mới chạy trong C01 | Kết quả / artifact |
| --- | --- |
| `git status --porcelain=v1 -uall`, branch/HEAD, `git diff --binary HEAD -- <runtime/config paths>`; Python byte inventory | Exit 0; status/diff và inventories như trên; 528 runtime entries đã rehash không đổi sau tests |
| `graphify query ...` và focused queries; `graphify path ...` | Exit 0; path không có directed match được ghi rõ, không suy là dependency không tồn tại |
| Python read-only Settings, dependency metadata, package-lock/installed package metadata, byte hashes | Exit 0; runtime/settings/dependencies/datasets artifacts, không xuất secrets |
| Python copy base/WAL + DuckDB SELECT counts/schema + SQLite PRAGMA trên copies | Exit 0; protected storage trước/sau giống nhau, integrity ok trên cả ba SQLite |
| `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group gate1 --node-id ...` | **11 passed**, exit 0; [precision.log](gate-6-c01-evidence/20261215-c01/precision.log) |
| Cùng wrapper `--group gate5 --node-id ...` | **5 passed**, exit 0; [projection-export.log](gate-6-c01-evidence/20261215-c01/projection-export.log) |
| Cùng wrapper `--group gate3 --node-id ...` | **10 passed**, exit 0; [approval-cancellation.log](gate-6-c01-evidence/20261215-c01/approval-cancellation.log) |
| Link/raw run/log/manifest audits | Exit 0 cuối; 408 links, 123 summaries, 16/16 hash G5. Helper đầu đọc nhầm observations dạng list thành dict trả AttributeError/exit 1; đã sửa helper đọc và tạo artifact đầy đủ, không thay product hoặc raw file. |

**26 passed / 0 failed** là mẫu kiểm hẹp C01. [Argv chính xác, timestamps, exit codes](gate-6-c01-evidence/20261215-c01/narrow-check-commands.json) có đầy đủ node IDs để tái lập; [command journal](gate-6-c01-evidence/20261215-c01/commands.md) ghi các nhóm kiểm đọc. Wrapper chạy tuần tự, canaries đều unchanged, không skip hay đổi expected trong các node chọn. Không chạy Ruff/full pytest/frontend/build trong C01 vì không sửa code; các lần chạy đó thuộc C02/G02, không trình bày log lịch sử như kết quả mới.

## Freeze và đầu vào cần bàn giao

Manifest là **snapshot để truy vết candidate bị chặn**, không phải acceptance freeze đủ điều kiện. Nó định danh code cả untracked, dataset/oracle, dependency, source/WAL và config đã quan sát; không khóa tiến trình khác, không chứa secrets, không sao lưu toàn bộ working tree để phục hồi, không chứng nhận storage trước sự cố hoặc service chưa tạo. Các audit docs được kiểm/hash riêng ở close-out; bằng chứng cũ giữ nguyên.

Để bàn giao C02 cần F01 sign-off G2, F02 quyết định độc lập và chính sách chạy các test holdout, giới hạn storage F05 được ghi nhận cùng cơ chế cô lập, và profile/reference clock F06 cụ thể. Sau đó C02 nhận manifest mới, source baseline hiện khớp, 49-row audit, K01–K06 còn mở và ba log hẹp; tạo evidence oracle/regression của chính C02. C01 không tự sửa các blocker, không mở package tiếp và không đề xuất Gate 6 PASS.

Mọi thay đổi sau snapshot về code/test/harness/docs đã fingerprint, dataset/oracle, source/WAL, dependencies/settings hoặc storage liên quan cần manifest mới theo plan. Không ghép pass của snapshot này thành bộ acceptance của candidate khác.
