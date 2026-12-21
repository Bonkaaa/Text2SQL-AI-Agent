# Gate 2 — External Codex review

**Ngày:** 06/12/2026, Asia/Bangkok.  
**Verdict: NEEDS CHANGES.**  
**Branch / HEAD:** `codex/chat-first-baseline` / `82573df39bda285f69027b8fe76e79da55f70290`.  
**Finding đã xác nhận:** 5 P1, 4 P2; không có P0/P3 được báo cáo.

Review chỉ đọc implementation. Chỉ tạo báo cáo này; không sửa source/test/config, oracle, expected answer, warehouse hoặc artifacts G0/G1/G2. Không thay verdict lịch sử và không triển khai/chốt G3. Các finding của reviewer phụ đều được agent chính đọc lại source và chạy lại repro trước khi đưa vào báo cáo.

## 1. Fingerprint và phạm vi quyết định

Worktree thực tế trộn G0/G1/G2 chưa commit, gồm cả source/test/documentation untracked và frontend build artifacts. Không coi toàn bộ diff với HEAD là G2. Phạm vi được xác định bằng contract T0–T7, source/caller thực tế và fingerprints của các báo cáo bàn giao.

| Fingerprint | Giá trị đã xác minh |
| --- | --- |
| Python app fingerprint theo `_code_fingerprint()` của runner | `e9e248af10c54c999b3dedc4844cadc2ea4f59e333d2d63a1ac70ea262d3972b` |
| Manifest review 454 file tracked/untracked, trước khi tạo báo cáo này | `9a12b4ec95f6c479be4437ecb51ddb85ee7e5b640d8f7619545c0fa0fea6497b` |
| `data/tpch.duckdb` | `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` |
| Development dataset | `7a397a2252e719d773ee469b31312de37f488cb396524628bca0f455efecca02` |
| `src/api/analysis_context.py` | `80275be43c7806e30c6724f31214664eabaf6223d9e9473f2e6d96199e250bd3` |
| `src/api/resource_approval.py` | `fef95d7b727a48f0bdbd4947c3e324b66e2be624d9676f1755503d09617a00f3` |
| `src/agents/preflight_gatekeeper.py` | `050ab650156285067ce9de2216bb0e8f6babe9755a4e69b0cd9b558a87f3991a` |
| `src/agents/supervisor.py` | `e0a9cfcf1d3c2d5ac4c2052a78a689d99cf6b93f8c24acbd8c7b8318c61c3ab9` |
| `src/frontend/hooks/useWorkspace.ts` | `ce37521821fe1da6e75ce04c8bf0c15cfacacff5609305e31e14d05a9a1ee3bb` |

**37/37 file hashes** trong bảng bàn giao G2 khớp worktree. Python fingerprint cũng khớp full live run và ba repeat cuối được báo cáo. Python fingerprint không bao gồm TypeScript; manifest 454 file bao gồm frontend/source/test/config/docs, loại frontend build output, `.vite` và graph generated output. Manifest là compact JSON UTF-8, danh sách `{path, sha256}` được sắp theo path.

Manifest và log review nằm ngoài checkout tại:

`C:\Users\kinng\AppData\Local\Temp\gate2-codex-review-779b2230e87f411abdcd86b854cbfc96`

Trong đó có `snapshot-before.json`, `status-before.txt`, `report-fingerprint-check.json`, `storage-check.json`, `live-evidence-audit.json` và các log kiểm chứng của agent chính. Sau các suite/probe: 454 file ban đầu không đổi; toàn bộ **7.226 file trong `data/` và `outputs/` giữ nguyên size/mtime**. Warehouse được kiểm hash và không mở để chạy truy vấn production trong review.

## 2. Findings

### G2-R01 — P1: `/approve` replay vẫn trả PII ở envelope ngoài

**Vị trí:** `src/api/resource_approval.py:270–272`; caller `src/api/routes/query.py:549–550`, `:685–687`; producer lưu duplicate data tại `src/api/resource_approval.py:575–577`.

**Trigger:** Admin đã hoàn tất approval có `SELECT c_phone FROM customer`; cùng owner sau đó bị đổi role trong database thành Analyst và replay approval cũ.

**Actual:** HTTP 200; `turn.data=null`, `turn.metadata.projection_restricted=true`, nhưng `ApprovalResponse.data=[{"c_phone":"PII-REPLAY-CANARY-827"}]` và `columns=["c_phone"]` vẫn trả ra. `decision_response()` lấy các field này trực tiếp từ `approval.execution_result`; caller chỉ project nested `turn`. `message` cũng đi từ raw execution result thay vì từ response đã project.

**Expected / tác động:** Projection phải bao phủ toàn bộ response của endpoint G2 đã sửa. Người đã mất quyền không được nhận rows/narrative/columns được bảo vệ qua một envelope khác.

**Repro và controls:** Repro A bên dưới dùng ASGI, SQLite và JWT thật; token cũ được giữ nhưng role database được hạ cấp. Admin thấy PII; Analyst vẫn thấy PII ở outer data; Analyst với `c_name` an toàn vẫn thấy dữ liệu; `/ask` replay che PII đúng; cross-owner `/approve` trả 404. Agent chính chạy lại, kết quả giống reviewer.

**Hướng sửa:** Project một canonical response rồi tạo mọi field public từ projection đó, hoặc project toàn bộ `ApprovalResponse`; không lấy lại raw `execution_result` sau bước kiểm quyền. Áp dụng cả replay và response sau quyết định approval.

**Phân loại:** Helper kế thừa G0/G1 có sẵn điểm yếu này; tích hợp projection mới của G2 chưa đáp ứng T5 trên chính `/approve`. Đây không phải yêu cầu mở rộng projection toàn app của G5 và không sửa lại quyết định G1 lịch sử.

### G2-R02 — P1: Resume chuyển artifacts cũ không còn quyền vào analytics graph

**Vị trí:** `src/api/resource_approval.py:591–597`, `:667–668`; phần kiểm quyền chỉ xét pending SQL/context tại `:365–414`. Snapshot được tạo thực tế ở `src/agents/analytics/nodes.py:239–261`.

**Trigger:** Một MULTI_STEP turn của Admin đã có supporting-query artifact chứa `c_phone`, đang chờ approval cho SQL an toàn khác; canonical context là `order_count` hợp lệ. Role giảm xuống Analyst trước resume.

**Actual:** Pending SQL và canonical context đều qua current-role validation. Code khôi phục toàn bộ `snapshot["artifacts"]`, giữ rows/SQL của bước Admin cũ rồi đưa vào `build_analytics_graph().ainvoke(...)`. Probe quan sát được `c_phone=SENSITIVE-PRIOR-ARTIFACT` tại graph boundary; pending query vẫn execute một lần, không invalidation.

**Expected / tác động:** Quyền hiện tại phải áp dụng cho dữ liệu persisted được đưa lại vào reasoning/synthesis. Check pending SQL không chứng minh quyền đọc các kết quả trước đó trong snapshot; che response cuối không ngăn PII đi vào graph/provider.

**Repro và controls:** Repro B dùng durable pending storage và source/context/RBAC validators thật; chỉ mock control execution và analytics graph boundary. Admin + prior PII: tiếp tục; Analyst + prior `c_name`: tiếp tục; Analyst + pending SQL PII: 0 execute, `UNAUTHORIZED_COLUMN`; Analyst + prior PII/pending SQL an toàn: execute 1 và graph nhận PII. Agent chính chạy lại đủ bốn ca. Không khẳng định đã gọi provider hoặc kiểm narrative đầu ra.

**Hướng sửa:** Revalidate/project cả artifacts và `plan.tasks[].query_artifact` trước execute/resume; thiếu provenance hoặc gặp protected dependency thì invalidation/partial theo contract, không chuyển raw snapshot sang graph.

**Phân loại:** Luồng snapshot kế thừa G1 chưa được harden đầy đủ bởi G2 T5. Nằm trong acceptance current-role của resume, không phải G5 history/export toàn app.

### G2-R03 — P1: Context bị từ chối vẫn được gửi vào Tier 2 trước kiểm quyền

**Vị trí:** `src/agents/supervisor.py:513–527`, async caller `:1463–1483`; summary chứa câu hỏi/filter values tại `src/api/analysis_context.py:149–164`. Revalidation chỉ chạy sau model call, tại `src/agents/supervisor.py:716–730`.

**Trigger:** Conversation cùng owner có completed Admin context với filter `c_phone=<private marker>`; owner hiện là Analyst. Gửi follow-up hoặc một câu doanh thu tự đủ scope mới.

**Actual:** `_build_preflight_context_hints()` đưa mọi `eligible_heads[].summary_for_llm` vào Tier 2, không kiểm current RBAC/source. Probe C gọi entry point `arun_supervisor` và capture tại model-call boundary: private marker được chuyển đi trong cả follow-up lẫn câu standalone. Resolver chạy sau đó mới từ chối explicit reuse với `inherited_scope_access_denied`.

**Expected / tác động:** Context không còn được phép đọc phải bị loại trước prompt. Câu mới độc lập cũng không được mang protected history vào model chỉ vì chat còn head cũ. Validation sau model call không thu hồi được dữ liệu đã chuyển đi.

**Controls:** Admin context hợp lệ có marker được chuyển; history rỗng không có marker; Analyst reuse bị từ chối ở resolver. Probe không gọi provider thật và dừng ngay sau capture.

**Hướng sửa:** Dùng current-role/source/version validation trước khi dựng prompt hints; pending draft và explicit reference cũng phải đi qua cùng boundary. Giữ lý do unavailable riêng, không dùng context đã bị từ chối làm gợi ý model.

**Phân loại:** Lỗi G2 mới ở loader → Preflight integration, T1/T2/T5.

### G2-R04 — P1: Fresh chat chấp nhận kỳ do model tự bịa

**Vị trí:** `src/agents/preflight_gatekeeper.py:254–259`, `:267–293`.

**Trigger:** Câu mới không có lịch sử, không nêu kỳ: “Doanh thu đang sụt giảm, phân tích nguyên nhân giúp tôi.” Model trả draft `metrics=[net_revenue]`, `period={kind:relative, relative_unit:year, relative_offset:0}`, `baseline={kind:previous_period}`.

**Actual:** Sanitizer chỉ xóa `all_available` không được yêu cầu; temporal-cue guard cho các dạng period khác nằm trong nhánh có reference/inherit. Draft fresh trên resolve thành `ready`, kỳ `[2032-01-01,2033-01-01)`, baseline 2031, provenance period `user_input` dù câu gốc không có thời gian.

**Expected / tác động:** Fresh thiếu kỳ phải clarification, 0 SQL trước đủ scope. Business reference clock chỉ quy đổi kỳ tương đối người dùng thực sự yêu cầu; không cấp quyền cho model tự chọn một năm. Context `ready` sai có thể dispatch và trở thành head cho các lượt sau.

**Repro và controls:** Repro D tái hiện với clock ngoài năm demo. Câu có “năm nay” resolve đúng; unprompted `all_available` bị xóa và hỏi period đúng. Raw full-live cuối `20261206T104025Z-e18d3d3f`, DEV-06 đã có đúng lỗi này: câu không có kỳ nhưng context là năm 1995/baseline 1994 và status `COMPLETED`. Không SQL trong lần live đó không làm scope tự bịa trở thành hợp lệ.

**Hướng sửa:** Kiểm nguồn của temporal scope cho mọi draft fresh/follow-up, giữ pending scope hợp lệ, chỉ derive baseline sau khi focal period có căn cứ. Không vá theo câu DEV hoặc cố định một năm.

**Phân loại:** G2 T2/T3/T7, không thể bàn giao việc chốt focal period sai cho completeness G4.

### G2-R05 — P1: Account reset tái sử dụng request generation, nhận response của tài khoản cũ

**Vị trí:** `src/frontend/hooks/useWorkspace.ts:238–239`, `:346–352`; `src/frontend/lib/api-client.ts:125–136` không từ chối late success khi auth generation đã đổi.

**Trigger:** Detail GET của tài khoản A đang chờ; đổi sang B, mở lại cùng conversation URL/ID; B nhận 404; sau đó response 200 của A về.

**Actual:** Reset xóa `reads` và `revisions`. Request cũ của A và request mới của B cùng có counter `1`, revision `undefined`; response A vượt kiểm tra và `messages` chứa `ACCOUNT_A_SECRET` trên workspace B.

**Expected / tác động:** Mọi kết quả bất đồng bộ phải gắn generation account/session và bị loại sau switch. Backend B trả 404 vẫn không ngăn dữ liệu A đã in-flight được dựng lên trên tài khoản mới.

**Repro và controls:** Repro E: candidate **2 pass / 2 fail**. Switch không reopen và reopen cùng account đều pass; switch + reopen fail cả khi mock API helper lẫn khi dùng `fetchConversationDetail/protectedFetch` thật, chỉ mock network responses. Agent chính chạy lại đủ bốn ca.

Đối chứng HEAD cô lập: switch + reopen pass vì counter tiến từ 1 lên 2; simple switch riêng fail do baseline chưa có reset. Diff xác nhận logic reset/xóa counters mới được thêm vào candidate. Đây là regression của nhánh mới, không gộp với 39 failures baseline.

**Hướng sửa:** Dùng account/session generation tăng đơn điệu, capture trước mỗi async operation và kiểm trước mọi state update; abort request khi cần. Không tái sử dụng generation sau reset.

**Phân loại:** Regression G2 T6, có bằng chứng HEAD đối chứng.

### G2-R06 — P2: Clarification sau làm mất lệnh clear của lượt trước

**Vị trí:** `src/api/analysis_context.py:517–519`; production path `resolve_turn_scope()` tại `:809–851`.

**Trigger:** Base completed: revenue tháng 1, filter BUILDING, sort theo revenue. User đổi sang `order_count` đồng thời `clear_filter_columns=[customer_segment]`; resolver hỏi lại sort không tương thích. Reply chỉ yêu cầu clear sort.

**Actual:** `merge_clarification_drafts()` thay toàn bộ clear directives bằng patch mới; segment-clear trước đó biến mất. Context sau resume `ready` nhưng filter BUILDING sống lại.

**Expected / tác động:** Clarification chỉ bổ sung phần còn thiếu; các thay đổi đã yêu cầu trước đó phải được giữ. SQL kế tiếp bị thu hẹp sai phạm vi.

**Repro và controls:** Repro D: reply chỉ clear sort trả BUILDING; restate cả hai clear trả filters rỗng đúng. Synthetic DuckDB SELECT trên hai segment cho actual count **1**, expected **2**.

**Hướng sửa:** Merge intent dạng cumulative delta với clear/set precedence và conflict handling xuyên toàn bộ clarification chain; chỉ hủy clear trước đó khi user thật sự set lại field tương ứng.

**Phân loại:** Lỗi G2 T3/T5 mới, không phải lỗi lựa chọn số liệu của G4.

### G2-R07 — P2: Override filter bằng alias khác tạo hai predicate mâu thuẫn

**Vị trí:** `src/api/analysis_context.py:499–513`, nhất là `:507–512`.

**Trigger:** Pending draft có `customer_segment=BUILDING`, còn thiếu kỳ. Reply bổ sung kỳ và đổi filter thành `customer.c_mktsegment=AUTOMOBILE`.

**Actual:** Pending merge so raw string của column trước canonicalization, giữ cả hai filter. Resolver normalize thành cùng `customer.c_mktsegment` nhưng context `ready` chứa cả `=BUILDING` và `=AUTOMOBILE`.

**Expected / tác động:** Hai alias cùng cột phải có cùng semantics set/override. Predicate AND hiện tại loại hết dữ liệu dù user chỉ đổi phân khúc.

**Repro và controls:** Repro D: đổi spelling như trên cho synthetic SQL count **0**; dùng cùng spelling `customer_segment` cho cả hai lần chỉ còn AUTOMOBILE, count **1**, đúng kỳ vọng.

**Hướng sửa:** Canonicalize filter identity bằng catalog dùng chung trước merge/clear/conflict detection; không xây alias map rời chỉ dành cho ca mẫu.

**Phân loại:** Lỗi G2 pending merge T3/T5; alias hợp lệ ở resolver G1 nhưng bị orchestration G2 xử lý sai.

### G2-R08 — P2: Standalone snapshot detection hardcode ID, bỏ qua catalog metadata

**Vị trí:** `src/api/analysis_context.py:556–563` trong `_is_standalone_self_contained()`.

**Trigger:** Hỏi inventory snapshot độc lập trong conversation đã có revenue theo kỳ. Draft dùng catalog alias `inventory value` hoặc `giá trị hàng tồn kho` thay cho canonical `inventory_value`.

**Actual:** Canonical ID resolve `ready` độc lập; hai alias trên bị xem là thiếu standalone scope, kế thừa kỳ revenue và clarification missing `period`. Fresh history rỗng thì cả canonical và aliases đều `ready`.

**Expected / tác động:** Câu snapshot tự đủ scope phải độc lập với lịch sử và spelling hợp lệ. Không được ép snapshot sang kỳ giao dịch hoặc hỏi thông tin không cần thiết.

**Repro và controls:** Repro D còn dùng catalog mở rộng hợp lệ: metric `stock_asset_position`, alias `stock assets`, `is_snapshot=True`, dimension có role/path `warehouse_brand`. Fresh `ready`, có revenue history lại hỏi period. Safe ad-hoc `COUNT(DISTINCT supplier.s_suppkey)` với custom `vendor_label`/entity role/path resolve fresh và history đều `ready`, không reference/filter kế thừa. Lỗi không xuất phát từ việc custom dimension luôn bị cấm.

**Hướng sửa:** Resolve metric/alias qua catalog và dùng snapshot/date metadata để đánh giá standalone; bỏ danh sách ID/alias cố định.

**Phân loại:** Lỗi tính tổng quát G2 T3 mới; không mở rộng chức năng G1.

### G2-R09 — P2: Pending relative scope trôi kỳ qua biên lịch

**Vị trí:** `src/api/analysis_context.py:702–718`, `:809–851`.

**Trigger:** Ngày 31/03/2032 hỏi “Show this month”, draft thiếu metric; pending persist reference date 31/03. Ngày 01/04 chỉ trả lời “Net revenue”.

**Actual:** Resolver closure luôn dùng clock turn mới; pending date đã lưu không được dùng khi merge. Context thành `[2032-04-01,2032-05-01)` thay vì kỳ March đã nêu trong câu gốc.

**Expected / tác động:** Reply chỉ bổ sung metric phải giữ phần scope thời gian đã biết. Clock của turn mới vẫn có thể dùng cho một yêu cầu thời gian mới được nêu rõ; không âm thầm diễn giải lại relative phrase của pending question.

**Repro và controls:** Repro D: metric-only reply trôi sang April; reply explicit yêu cầu “this month” đúng là April; original period absolute March + metric-only reply giữ March đúng.

**Hướng sửa:** Đóng băng phần period của pending draft theo clock gốc hoặc resolve phần được giữ bằng stored clock; temporal override mới dùng clock turn hiện tại. Persist provenance/clock tương ứng.

**Phân loại:** Lỗi G2 clarification/clock T3/T5.

## 3. Đối chiếu acceptance T0–T7

| Mục | Đã kiểm | Kết luận trên snapshot |
| --- | --- | --- |
| T0 | G0 known issues, G1 approval R01–R07, mixed dirty state, source/report fingerprints | Bàn giao và fingerprint khớp; không dùng internal approval thay review |
| T1 | Owner/conversation lock, explicit UUID/reference validation, completed/partial candidates, ancestor supersede, failed/cancelled exclusion | Các ca suite pass; prompt boundary còn R03 |
| T2 | Tier 1 câu gốc; một structured Tier 2 call; provider/schema/missing-draft fail closed; không skip/mock bypass | Các ca fail-closed pass; R03/R04 vẫn vi phạm scope/security |
| T3 | Pure selection/merge; requested-null khác resolved reference; fingerprint question/ref; CAS callback trước dispatch; default/ad-hoc/custom metadata controls | Không phát hiện lỗi admission/CAS khác; R04/R06–R09 |
| T4 | Sync/async Supervisor → adapter → DIRECT/MULTI_STEP → executor/synthesizer; CLI fresh path, context/requirements/original question/clock | Source trace và tests đã chạy không phát hiện blocker propagation khác; không live CLI/provider |
| T5 | Canonical typed-v1 persistence, pending snapshot, replay, current-role/source/version invalidation, error/cancel scope-token reset | Backend regressions pass nhưng R01/R02/R03/R06/R07/R09 còn mở |
| T6 | Composer reference null mặc định; retry UUID/null; server UUID riêng legacy message ID; reload/account switch | Targeted suite pass; adversarial account race R05 fail |
| T7 | Final run + 3 follow-up repeats, scope/reload/SQL/numeric evidence, DEV-02/06 variants | Evidence thật nhưng không phải toàn bộ behavioral verdict pass; xem mục 5 |

Đã kiểm source/caller, không chỉ file/test mới. Các per-turn API thread dùng `{session_id}:{turn_id}`; terminal replay không reinvoke checkpoint completed. Requested reference được giữ riêng qua fingerprint, omitted/null thống nhất. Không tìm được normal mutation/client path đủ căn cứ để báo thêm lỗi context-hash; không suy diễn một finding chỉ từ việc so hai stored hash strings.

Turn binding/original/resolved question/resolution/mode được khôi phục sau sync exception, async exception và cancellation trong probe offline của reviewer; approval resume reset cả session và scope tokens. `set_current_session_id()` tại Supervisor entry points thiếu local reset đã có trong HEAD; review này không xác nhận thêm đường lộ dữ liệu từ riêng chi tiết baseline đó.

## 4. Kiểm chứng chạy mới

### 4.1. Backend G0/G1/G2 cô lập

Đã đọc `scripts/run_chat_first_backend.py` và đăng ký `GROUPS` trước khi chạy. Wrapper lọc env, tắt dotenv/tracing, tạo temp cwd/storage/checkpoints/pending/DuckDB/audit/trace, kiểm inherited canaries và checkout snapshots.

```powershell
.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group all
```

| Group | Kết quả |
| --- | --- |
| api | 121 passed, 42.55s; DB/checkpoints/pending/DuckDB/audit/trace probes verified |
| hitl | 35 passed, 10.39s |
| evals | 95 passed, 2.87s |
| gate1 | 303 passed, 81.55s |
| gate2 | 48 passed, 23.77s |

Exit 0; `Inherited canaries and checkout data/ and outputs/ are unchanged.` Tổng 602 lượt test trong các group; không tuyên bố 602 unique tests vì group có node trùng. Đây là kết quả chạy mới, không sao chép report Antigravity.

### 4.2. Frontend type-check và targeted tests

```powershell
& src/frontend/node_modules/.bin/tsc.cmd --noEmit --incremental false --project src/frontend/tsconfig.json
```

Exit 0; không ghi incremental build info. Seven-file targeted suite dùng React plugin/config tương đương repo và cache ngoài checkout: **53/53 pass** (`useWorkspace-multiturn`, `useWorkspace`, hai API-client files, `auth`, `AuthContext`, `ChartView`).

Lệnh Vitest dùng executable có sẵn, không tải dependency:

```powershell
& src/frontend/node_modules/.bin/vitest.cmd run --config "$frontReview/exact.config.mjs" hooks/__tests__/useWorkspace-multiturn.test.ts hooks/__tests__/useWorkspace.test.ts lib/__tests__/api-client.test.ts lib/__tests__/api-client-phase3.test.ts lib/__tests__/auth.test.tsx contexts/__tests__/AuthContext.test.tsx components/workspace/views/ChartView.test.tsx
```

`$frontReview` là thư mục evidence frontend tại mục 6. Danh sách file test thực tế và kết quả đầy đủ nằm trong `targeted-seven.json`; không diễn giải suite pass thành proof không có race.

### 4.3. Kiểm riêng tuyên bố “39 frontend failures pre-existing”

Xuất frontend từ đúng HEAD bằng `git archive` vào TEMP, dùng dependencies hiện có, cùng React plugin/jsdom/setup và cache ngoài checkout; không checkout/reset worktree.

| Bản chạy full Vitest | Kết quả |
| --- | --- |
| Candidate | 108/147 pass, 39 fail; 22/35 files pass |
| HEAD frontend cô lập | 100/139 pass, 39 fail |
| So sánh failing file + full test name | **39/39 giống nhau** |

`exact-baseline-comparison.json` xác nhận `sameFailureNames=true`. Vì vậy tuyên bố baseline được hỗ trợ đối với HEAD, không chỉ vì report nói vậy. HEAD không tái dựng toàn bộ mixed tracked/untracked snapshot G1 được approve; giới hạn này được giữ rõ. R05 là repro bổ sung ngoài suite cũ và có đối chứng riêng, không bị miễn kiểm vì 39 failures trên.

### 4.4. Ruff và diff check

```powershell
.venv\Scripts\python.exe -B -m ruff check .
git diff --check
```

Cả hai exit 0; Ruff `All checks passed!`. Git chỉ cảnh báo LF/CRLF ở các file vốn có trong worktree, không báo whitespace/conflict error. Không auto-fix/format.

### 4.5. Probes bổ sung

Agent chính chạy lại A/B/C/D/E, gồm controls trong từng finding. A/B dùng app/pending SQLite TEMP; D dùng pure resolver và DuckDB in-memory SELECT trên hai giá trị synthetic; E dùng Vitest ngoài checkout. Không probe nào gọi provider hoặc warehouse production. E cố ý kiểm kỳ vọng bảo mật và **thất bại 2/4 tests** trên candidate; các assertion ở D xác nhận lỗi hiện tại và opposite controls, không phải chứng nhận implementation đã được sửa.

## 5. Audit evidence live có sẵn

Không gọi lại provider/live warehouse. Đọc raw `manifest/summary/observations/oracle-results/review` của run development đã có; không thay artifacts hay rescore output.

### 5.1. Full run và chuỗi follow-up

`20261206T104025Z-e18d3d3f`: fingerprint khớp; captured/integrity/cleanup/oracle execution passed; 0 provider errors. `quality_status` vẫn **pending_review**, không phải quality pass.

| Case | Raw status / SQL | Numeric verdict và nhận xét |
| --- | --- | --- |
| DEV-01 | COMPLETED, 2 SQL | quarter `not_assessed`; segment `needs_review`; G4/G6 tiếp tục kiểm |
| DEV-02 | CLARIFICATION_REQUIRED, 0 SQL | `needs_review`; lỗi “Ad-hoc expression must reference at least one valid schema column” |
| DEV-03 → DEV-04 | COMPLETED, mỗi case 1 SQL | Hai oracle pass; January revenue → January/MACHINERY đúng reference/filter/SQL |
| DEV-05 | COMPLETED, 3 SQL | Ba oracles `not_assessed`; chưa xác nhận đủ breakdown/narrative G4 |
| DEV-06 | COMPLETED, 0 SQL | Không có numeric verdict; focal year/baseline được gán dù question không có kỳ: R04 |
| DEV-07 → DEV-10 | COMPLETED, mỗi case 1 SQL | 4/4 numeric pass; đổi filter, đổi kỳ và clear phản ánh vào SQL |
| DEV-11 → DEV-12 | CLARIFICATION_REQUIRED 0 SQL → COMPLETED 1 SQL | Thiếu kỳ fresh được chặn; reply Q1 merge và oracle pass |

Canonical context trong response và reload khớp ở cả 12 ca; điều đó không chứng minh mọi context đều có căn cứ (DEV-06 là phản ví dụ).

Ba repeats `20261206T104622Z-41f7b50a`, `20261206T104731Z-39b7c621`, `20261206T104834Z-fc75f995`: cùng fingerprint, DEV-03/04 numeric pass, đúng SQL/ref, 0 provider errors. Đây là evidence tốt cho chuỗi đã thử, không phủ các pending merge/alias/role/race variations tìm được trong review.

### 5.2. DEV-02/DEV-06 variants và các nhãn pass

Các run trước `20261206T093237Z-eb8af061` và `20261206T095603Z-3c90314a` có DEV-02 COMPLETED, SQL giữ sample threshold. Riêng run `095603` có `HAVING COUNT(l.l_orderkey) >= 100`, nhưng numeric verdict vẫn `not_assessed` vì không map supplier ID. Chúng dùng fingerprint trước final; không thay thế nghiệm thu trên code cuối. Final DEV-02 hiện chặn draft representation `COUNT(*)` thay vì thực hiện truy vấn; không báo ca này đã pass chỉ từ SQL của run khác. G1 validator yêu cầu ad-hoc expression có schema column; review không tự đổi contract đó để làm xanh.

DEV-06 ở hai run trước hỏi clarification; final lại tự chọn năm. Đây là lỗi G2 chốt scope (R04), tách khỏi việc downstream không chạy SQL hoặc trả narrative chưa đủ của G4.

Run `20261206T104018Z-f8defcd7` là runner `--preflight`: kiểm môi trường/source/oracle, các observations còn `capture_status=not_started`. `summary.capture_status=captured` được gán cho preflight tại `evals/self_service_runner.py:3119`; không phải bằng chứng API Tier 2 đã hỏi/resolve đúng cả 12 câu. `oracle_status=passed` xác nhận oracle execution, không phải mọi numeric verdict của candidate pass.

`t3-provider-smoke.json` ghi `all_passed=true` cho schema smoke với Gemini, không đủ chứng minh merge/head/RBAC hay actual SQL semantics. Không có finding hardcode DEV ID/expected answer mới được xác nhận; R08 là hardcode snapshot IDs/aliases làm mất tính tổng quát metadata.

## 6. Reproduction commands và evidence ngoài checkout

Các script sau là probe read-only đối với repository, không phải test được thêm vào source tree. Dùng Python/executable từ repo hiện tại. Thư mục TEMP cần được giữ nếu muốn chạy lại nguyên lệnh; trigger, draft và controls đã được ghi riêng trong từng finding để tái tạo khi TEMP bị dọn.

```powershell
# A — authenticated approval replay / role downgrade
.venv\Scripts\python.exe -B 'C:\Users\kinng\AppData\Local\Temp\g2-approval-repro-b159e8a44fe241a7b3235594382fec0a\repro.py'

# B — current-role validation of restored artifacts at resume graph boundary
.venv\Scripts\python.exe -B 'C:\Users\kinng\AppData\Local\Temp\g2-resume-artifact-repro-3cea9b6547544e2a97edf282f1260772\repro.py'

# C — unvalidated heads reaching the preflight call boundary
$review = 'C:\Users\kinng\AppData\Local\Temp\gate2-codex-review-779b2230e87f411abdcd86b854cbfc96'
.venv\Scripts\python.exe -B "$review/run_isolated.py" prompt_probe.py

# D — generic merge, aliases, fresh period, snapshot/custom metadata, clock controls
.venv\Scripts\python.exe -B 'C:\Users\kinng\AppData\Local\Temp\g2-context-review-4bb2057de4954179972bfc0ed4881b0a\probe.py'

# E — candidate account race; expected security assertions currently fail
$frontReview = 'C:\Users\kinng\AppData\Local\Temp\gate2-front-review-e3003077913248f48a122028ffcc4c0a'
& src/frontend/node_modules/.bin/vitest.cmd run --config "$frontReview/probe.config.mjs"
```

Log agent chính: `approval-probe-parent.log`, `resume-artifact-parent.log`, `prompt-probe.log`, `context-probe-parent.log`, `frontend-race-parent-controls.log`; baseline race ban đầu: `frontend-race-head-parent.log`. Frontend full/config comparison: `exact-candidate-full.json`, `exact-baseline-full.json`, `exact-baseline-comparison.json` trong `$frontReview`.

## 7. Giới hạn và điều kiện review lại

Đã đọc sáu tài liệu được yêu cầu, AGENTS và các skill Graphify/Ponytail/requesting-code-review; dùng Graphify query trước source search/read, rồi kiểm source/caller thực tế. `graphify-out/wiki/index.md` không tồn tại. Hai tài liệu cũ được AGENTS dẫn là `DETAI.md`, `docs/agent-architecture-v2.md` không có trong checkout; review dựa vào gate contracts, G0/G1 handoff và implementation hiện có. Không rebuild graph vì không sửa code.

Không mở nội dung holdout để tuning, không chạy live holdout; chỉ đối chiếu checksum và chạy bộ regression cô lập đã đăng ký. Không chạy lại production build/live provider/production warehouse; kết quả build/live được bàn giao vẫn là evidence lịch sử, không ghi thành lệnh chạy mới. Các probes model/graph boundary không phải end-to-end provider run; giới hạn đó đã nêu ở từng finding.

Không yêu cầu triển khai budget G3, fact/completeness/replan G4, SavedAnalysis/UI scope selector hoặc projection toàn app G5 để sửa các lỗi trên. DEV-01/05 numeric/narrative, downstream execution completeness và human rubric tiếp tục thuộc gate tương ứng.

G2 chưa đủ điều kiện approve: còn lỗi lộ dữ liệu/quyền hiện tại, account isolation và scope/clarification. Sau remediation cần fingerprint mới, rerun probes với kỳ vọng lỗi đã được sửa, các controls tương ứng và regression chịu tác động; cập nhật evidence nghiệm thu fresh thiếu kỳ trên code cuối. Không đổi các verdict/run artifacts lịch sử thành pass.
