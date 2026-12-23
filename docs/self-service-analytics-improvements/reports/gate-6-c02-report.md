# G6-C02 / T1 — Backend, oracle và môi trường offline

**Codex · 16/12/2026 · HOÀN TẤT phạm vi kỹ thuật C02, ĐỦ bàn giao G6-G02.** Không còn blocker C02 trong các kiểm tra đã thực hiện. **Chưa đủ điều kiện acceptance; chưa Gate 6 PASS.** G02 frontend, reviewer độc lập, live/narrative, lifecycle và candidate UI còn chờ đúng package. Không chạy package tiếp theo, Docker, development/demo/holdout live hoặc giao subagent.

## Candidate và phạm vi freeze

Đầu vào là [manifest C01 mới](gate-6-c01-ready-candidate-manifest.json), không dùng snapshot C01 bị chặn ban đầu. [Entry drift check](gate-6-c02-evidence/20261216-c02/input-drift-check.json) xác nhận 528 runtime entries và 1.153 workspace entries khớp trước khi chạy. Tuân thủ [quyết định holdout](gate-6-holdout-disposition.md): giữ frozen dataset, công khai exposure; lần này đọc cả nội dung đánh giá trong phạm vi oracle/structure/provenance/eligibility audit, không đưa vào provider hoặc dùng để tuning sản phẩm.

**Manifest bàn giao mới:** [gate-6-c02-candidate-manifest.json](gate-6-c02-candidate-manifest.json). Branch `codex/chat-first-baseline`, HEAD `82573df39bda285f69027b8fe76e79da55f70290`; HEAD riêng lẻ không định danh candidate đang có nhiều thay đổi chưa commit.

| Định danh | Giá trị / bằng chứng |
| --- | --- |
| Runtime content | `7fc0521e96aca3b24d61fa7ca3b311d6473aae5749bd13fabc92214faaff049a`, 529 entries, gồm untracked |
| Python theo thuật toán runner | `24ccf53d0163e6b0b2af6b9d0c510abb5bcedc20024e0003b732ad90ca887ce1`, khớp cả hai final preflight |
| Scorer | `g6-c02-v1`, schema 2; runner `14136e0d914d22df1bde9995de5cdd0073412e1eec6f9f0fc98558693c61020d`; helper và mọi component có hash riêng trong manifest |
| Warehouse | `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`, đúng G0, không DuckDB WAL; tám row counts khớp. Không cần tái lập oracle trên source mới |
| Datasets | Development `7a397a22…`, holdout `c36be2d5…`, variants `07bb68d6…`, BA `2a2d0900…`; hash đầy đủ trong manifest, không đổi byte |
| Runtime | Python 3.11.9, DuckDB 1.5.5, SQLGlot 30.18.0, Windows 10 build 22000; Node 24.16.0, npm 12.2.1, Next installed/lock 15.5.29 |
| Clock/model/budget | Evaluator `1995-07-01 / UTC`; Gemini tier 1/2 `gemini-3.5-flash-lite`, 3 tasks / 5 queries / 120 active seconds / 3 retries. C02 provider mode **offline**, không gọi model |

[Runtime delta](gate-6-c02-evidence/20261216-c02/runtime-changes-from-c01.json) chỉ có hai file sửa và một module eval mới được mô tả dưới đây; không sửa logic sản phẩm, dataset, oracle SQL, expected output, model hoặc budget. [Workspace delta](gate-6-c02-evidence/20261216-c02/workspace-changes-from-c01.json) thêm thay đổi `graphify-out/graph.json` do AST update. Inventory mới có 1.081 file hiện hữu và 73 tracked paths vốn đã missing được ghi riêng; **không có 73 thao tác xóa mới**. Đây là cách trình bày tường minh hơn wording inventory C01. Untracked content, tracked diff, dependency/settings/source/schema hashes đều được lưu, không chỉ HEAD.

Snapshot ổn định trong khoảng đo; không phải filesystem lock, storage triển khai hoặc acceptance freeze. Audit reports/checklist được loại khỏi runtime/workspace fingerprint để tránh self-reference và được index riêng. Bất kỳ thay đổi frozen code/helper/data/oracle/source/model/settings/dependency sau snapshot đều cần manifest mới, kiểm lại phần ảnh hưởng và acceptance mới theo plan; không ghép pass từ candidate cũ.

## Wrapper, runner và isolation đã xác minh

Đọc wrapper/runner/worker/contracts/oracle cùng tests liên quan sau graphify query. CLI thật được kiểm bằng `--help`; wrapper có tám group, mặc định/all chạy đủ, node selection không được áp dụng cho evals. Không thêm tùy chọn giả hoặc skip hai structural holdout tests.

Wrapper tạo external temporary root và storage riêng mỗi group; `baseline_env` chỉ giữ Windows host variables cần thiết, bỏ inherited provider credentials/tracing, tắt dotenv, tạo JWT disposable và cô lập app/checkpoint/pending/DuckDB/audit/trace. Warehouse test được seed **trong sandbox disposable của wrapper**, không phải warehouse source đã freeze. Runner/preflight dùng external byte copy từ source, mở read-only và tắt external access; không dùng runtime verifier/model làm oracle. Đã kiểm DuckDB WAL vắng trước/sau và source hash ổn định; nếu có WAL ở lượt sau phải có snapshot coherent mới, không copy base riêng rồi suy cùng source. Wrapper và runner chạy tuần tự.

App/pending/checkpoint checkout không được mở để migrate hoặc chạy API tests trực tiếp. [Storage audit](gate-6-c02-evidence/20261216-c02/storage-integrity-summary.json): **8.523 file trong `data/` và `outputs/` giữ nguyên path/bytes/mtime/SHA-256**, không thêm/xóa/thay đổi; protected base/WAL/SHM khớp trước/sau. [Ba SQLite copies](gate-6-c02-evidence/20261216-c02/sqlite-copy-integrity.json) gồm base và sidecars hiện có, `mode=ro`, `query_only`, integrity đều `ok`. Checkpoint có WAL 0 byte/SHM tồn tại từ đầu; không gọi đó là WAL vắng. `user_version` của ba DB đều 0; schema SQL thực được lưu, không suy migration đã đạt từ con số 0. App checkout legacy chưa có `saved_analyses`; không apply migration. Không phục dựng được nội dung trước sự cố G5; separate service storage/migrate/rollback thuộc C05.

## Oracle, provenance và mẫu số

Hai final preflight: development `20261216T034801Z-53781aeb`, holdout `20261216T034804Z-86a6dc1f`: exit 0; oracle/integrity/cleanup passed, observations chưa chạy, quality **pending_review**. [Commands](gate-6-c02-evidence/20261216-c02/preflight-final-commands.json), [equivalence initial/final](gate-6-c02-evidence/20261216-c02/initial-final-oracle-equivalence.json) nối source/SQL/spec/types/values/counts của final candidate với bộ được kiểm độc lập. Chỉ loại duration đo thực và canonicalize thứ tự khi oracle khai báo unordered; không bỏ sai lệch số liệu.

[Reference độc lập](gate-6-c02-evidence/20261216-c02/independent-oracle-summary.json): **52/52 query đạt** (15 development + 37 holdout). Audit chạy SQLite trên các primitive source columns từ warehouse copy, tiền được scale thành integer chính xác, derived ratio bằng Decimal/Fraction, ranking bằng giá trị chính xác. So monetary tại declared scale với ROUND_HALF_UP, integer exact, chỉ genuine float có tolerance đã ghi trong audit script. Không import runtime verifier, không model/provider call, không dùng câu trả lời candidate làm chuẩn. [Source audit script](gate-6-c02-evidence/20261216-c02/independent_reference.py.txt), chi tiết từng query và raw lần lỗi được giữ trong evidence; không sao chép holdout questions/answers vào báo cáo thường hoặc product prompt.

Đối chiếu AST/formula/grain/date-role trong [oracle review](gate-6-c02-evidence/20261216-c02/oracle-provenance-review.json): net revenue, discount, inventory value đúng công thức TPC-H; orders đếm distinct khi join lineitem; late = receipt sau commit với numerator/denominator, sample floors/rank direction và explicit date roles; snapshot metrics không tự thêm kỳ; customer/supplier nation joins theo đúng phía, không fan-out qua partsupp với lineitem thiếu composite key. Các JOIN thực đều là key paths chuẩn. DEV-02 có ba oracle date-role thay thế, phải chọn role được dùng/công khai, không đòi đạt cả ba. AVG quantity là genuine float; AOV/late rate có primitive tử/mẫu và Decimal/Fraction. Việc dùng engine/arithmetic độc lập **vẫn dựa trên declared oracle SQL scope** và review nghiệp vụ hiện có, không chứng minh mọi cách hiểu câu tự nhiên là duy nhất hoặc thay reviewer narrative.

[BA regression contracts](gate-6-c02-evidence/20261216-c02/ba-regression-summary.json): **30/30 khớp**, gồm 27 ground-truth SELECT so frozen display expectations trên read-only source copy và 3 no-SQL structural contracts (clarify/insufficient_data). Partial/missing-source vẫn giữ như dataset, không ép sinh số. Đây là kiểm contract/reference, **không phải 30 câu trả lời live của app**, không thay regression wrapper hoặc acceptance generalization.

[Mẫu số đã ghi trước live](gate-6-c02-evidence/20261216-c02/fixed-denominators.json):

| Split | Lượt/run | Eligible answer/partial/run | Follow-up/run | Cấu trúc |
| --- | ---: | ---: | ---: | --- |
| Development | 12 | 10 | 5 | 4 ca độc lập, 2 chuỗi hai lượt, 1 chuỗi bốn lượt; hai clarification không vào eligible denominator |
| Holdout | 38 | 37 | 6 | 26 ca độc lập + 6 chuỗi hai lượt; một thiếu nguồn không vào answer/partial denominator |

Ba run holdout dự kiến có 114 lượt, 111 eligible answer/partial và 18 follow-up: ngưỡng tổng tương ứng ít nhất **100/111** và **18/18**, đồng thời báo từng run (34/37 và 6/6 để đạt tỷ lệ tương ứng). Ca thiếu nguồn vẫn giữ trong tổng lượt và phải đúng response type; no-data/premise-sai/zero-count hợp lệ không bị loại khỏi eligible để tăng điểm. Rubric 8/10, không chiều 0, không pending-review, safety constraints giữ nguyên. C03 còn phải xác nhận reviewer và counts thực; **actual live runs = 0**. Không chuyển ca holdout hoặc rotate để che thất bại. Correction comparator audit được ghi dưới đây, không phải failure của candidate dùng để phát triển sản phẩm.

## Sửa harness K04 và kiểm lại

- `evals/self_service_period_projection.py`: normalization chỉ trong evaluator. Dùng SQL AST để chứng minh cùng natural date column, bounded date domain, metric và các CASE period spans; đổi label long series hoặc pivot conditional SUM wide một dòng. Không suy label từ giá trị/case ID, không cộng các group đã round, không dựng region rollup thiếu, không khôi phục precision bị mất. Unsupported shape giữ đường verdict cũ.
- `evals/self_service_runner.py`: giữ SQL lineage cho artifact candidates, gọi projection trước column matching; bump scorer từ `g1-t0-v1` sang `g6-c02-v1`. Coverage/truncation/source priority/conflicting artifacts vẫn giữ fail-closed.
- `tests/evals/test_self_service_runner.py`: thêm 9 executions từ fixture tổng hợp 2044, gồm positive/negative date-role/metric/period/filter/hash/missing-SQL, wide/grouped/precision, preview và conflicting artifact controls. Không sửa giá trị kỳ vọng dataset.

[Rescore riêng development](gate-6-c02-evidence/20261216-c02/k04-development-rescore/rescore-20261216T034053Z-96f3da70/rescore-summary.json), nguồn historical smoke `20261210T164923Z-d43926b5`: DEV-01 quarter totals `not_assessed → pass`; DEV-05 March/April totals `not_assessed → pass`; segment contribution vẫn pass. **DEV-05 region contribution vẫn `not_assessed`** vì capture có segment/shipmode, không có region artifact. Đó là evidence completeness cần xử lý/chấm ở G4/C03, không được coi thành pass bằng mapper. Scorer file hash trong runner chỉ bao runner; helper/component hashes được ghi bổ sung trong manifest C02. Rescore có input/output hashes và old/new verdict; toàn bộ original `outputs/` đã được kiểm giữ nguyên. Numeric fact pass không làm requirement/turn/narrative pass; quality và K05 vẫn pending.

## Lệnh thực, kết quả và raw logs

Các JSON `*-command.json` lưu argv/start/end UTC/exit/log; các audit script `.py.txt` là artifact tái lập, không phải product module. Evidence root: [20261216-c02](gate-6-c02-evidence/20261216-c02/artifact-index.json).

| Kiểm tra | Kết quả / artifact |
| --- | --- |
| `python -B scripts/run_chat_first_backend.py --group all` đầu vào | Exit 0, **799** registered executions trước sửa scorer; [raw](gate-6-c02-evidence/20261216-c02/backend-full-attempt1.log) |
| `... --group evals` sau sửa | Lần 1: 103 pass/2 fail do alias `window` trong fixture synthetic bị parse là Window. Sửa alias fixture thành `time_label`, không đổi đáp án. Lần 2: **105 pass**, exit 0; giữ [lần lỗi](gate-6-c02-evidence/20261216-c02/evals-period-attempt1.log) và [lần đạt](gate-6-c02-evidence/20261216-c02/evals-period-attempt2.log) |
| Backend all trên candidate cuối | Exit 0, **808 pass**, không skip: API123 + HITL35 + evals105 + G1 305 + G2 53 + G3 47 + G4 63 + G5 77; [raw](gate-6-c02-evidence/20261216-c02/backend-full-final.log). Có tests đăng ký ở nhiều group nên không gọi 808 là số test unique toàn repository |
| `python -B -m ruff check . --no-cache` | Exit 0, all checks passed; [raw](gate-6-c02-evidence/20261216-c02/ruff-current-code.log), kiểm bắt buộc cho edit C02, không thay G02 frontend |
| `python -B -m evals.self_service_runner ... --preflight` | Initial/final development + holdout đều exit 0; giữ đủ bốn run riêng, không `--live`/`--allow-holdout-live`; [final commands](gate-6-c02-evidence/20261216-c02/preflight-final-commands.json) |
| Independent reference | Lần 1 46/52, exit 1: audit comparator so ordered positions dù schema unordered. Sửa đúng unordered contract (DEV-02 cũng tái hiện), giữ mọi giá trị/SQL; lần 2 **52/52**, exit 0. [Raw lỗi](gate-6-c02-evidence/20261216-c02/independent-oracle.log), [raw đạt](gate-6-c02-evidence/20261216-c02/independent-oracle-attempt2.log). Source script trước correction một dòng chưa được archive byte-for-byte; raw command/result giữ nguyên, không claim có bản source archive hoàn hảo cho lần 1 |
| BA audit | Lần 1 helper báo 19 mismatch do chưa decode Decimal-string/ISO date; exit 0 của script không đồng nghĩa contracts pass. Bổ sung decode trong audit helper, không sửa expected: lần sau **30/30**, raw và source lần 1 được giữ |
| Storage close-out helper | Preflights đã pass; helper lần 1 exit 1 do SQLite connection external-copy chưa close lúc TEMP cleanup; lần 2 dừng vì giả định WAL vắng không đúng với checkpoint WAL có sẵn. Lần 3 storage-only exit 0: explicit close, copy/verify base+sidecars của ba operational DB; 8.523 fingerprints không đổi. Giữ cả ba log, không gọi lần lỗi là cleanup passed; TEMP copy lỗi không được dùng làm candidate storage |
| Snapshot helper | Lần 1 sai key tên trong manifest C01; lần 2 fingerprint scope helper khác runner. Sửa audit reader/thuật toán khớp runner, lần 3 exit 0; không phải code/source drift hay nới kiểm tra. Giữ raw failures |
| `graphify update .` | Exit 0, AST-only, không model/subagent; [raw](gate-6-c02-evidence/20261216-c02/graphify-update.log). 7.840 nodes, 24.278 edges; không chạy semantic label/rebuild |

Một số lệnh đọc/shape inspection tương tác có KeyError khi giả định JSON list hoặc SQL field luôn có; không chạy provider, không sửa dataset, không tính là test/regression pass. Các lệnh kiểm chứng có ý nghĩa nghiệm thu kỹ thuật đều có raw/exit artifacts ở trên. Không reset/clean/stash/commit, thay model/budget/rubric, xóa volume, seed/mutate source thật hoặc chỉnh raw baseline verdict.

**Giới hạn cleanup audit:** công cụ kiểm duyệt tự động từ chối trước thực thi lệnh dọn bản sao lỗi tại `C:\Users\kinng\AppData\Local\Temp\g6-c02-integrity-lwvhhyra`, lý do trả về `blocked by policy`. Không thử đường xóa khác. [Record](gate-6-c02-evidence/20261216-c02/failed-copy-temp-cleanup.json) xác nhận thư mục TEMP còn tồn tại; đây là bản sao audit đã đóng process, không là worker/candidate service hoặc volume đang dùng. Storage gốc và tất cả preflight/wrapper canaries vẫn nguyên. Không gọi lần cleanup bị chặn là đã thành công; artifact này còn lại để người dùng xử lý khi phù hợp, không ngăn chạy G02 read-only/staging ngoài checkout.

## Findings còn lại và bàn giao

| Requirement / finding | Evidence hiện có | Việc còn lại / owner |
| --- | --- | --- |
| F03 / G6-REQ-02 backend + oracle | C02 đầy đủ registered backend, preflight, independent reference, provenance/denominators/isolation như trên | **C02 khép** phần được giao; G02 còn full frontend type-check/test/build, lưu mọi failure và Codex review. Không gọi toàn T1 đã đạt trước G02 |
| K04 / G1-REQ-07 | Hai shape mismatch đã có SQL-proof projection và development rescore; unsupported/missing region vẫn fail-closed | Mapping được khép trong phạm vi hỗ trợ; completeness của historical DEV-05 region giữ not_assessed, G4/C03 kiểm candidate mới |
| K01/K02/K03/K06 | Precision/date-role/ranking/context regression và oracle controls pass offline | C03 answer/scope/disclosure; C04 lifecycle/security; G04 UI/chart/export/reload mới đủ final |
| K05 / G4-REQ-05 / G6-REQ-04 | Chỉ numeric/oracle/ref tests, narrative null/pending | C03 reviewer độc lập, 5 chiều rubric và actual denominator; không self-certify. Review code scorer mới cũng cần độc lập trước final |
| F04 historical provenance | Giữ raw G0 và smoke, thiếu failed runs cũ không được tái tạo giả | Không dùng history thiếu làm denominator final; docs T6 giữ giới hạn |
| F05 / G5-REQ-07 | Current files unchanged, three copied SQLite integrity ok, legacy migration chưa apply | C05 storage/volume/schema/migrate/rollback riêng; pre-G5 contents unknown vẫn là giới hạn |
| G6-REQ-03/05/06/07/08 | Chưa thực hiện final live/lifecycle/Docker/UI/remediation/docs review | Đúng package C03–C07/G02–G06 khi được giao; **không thực hiện trong lượt này** |

[Hướng dẫn G02](gate-6-c02-g02-handoff.md) bàn giao lệnh thật, yêu cầu drift check, log/exit và staging frontend/dependencies ngoài checkout, tránh Next/cache/config writes làm đổi candidate. CLI/config đã đọc/kiểm help; **staging copy và G02 checks chưa chạy**. Model/rubric/budget giữ nguyên; controls offline không chứng nhận service dispatch/performance thực. C02 không mở acceptance tự động, không gán Gate 6 PASS và không yêu cầu người dùng chấp nhận evidence chưa tồn tại.
