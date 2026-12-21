# Gate 5 — Báo cáo nghiệm thu G5-C5

**15/12/2026 · DONE / APPROVE trong phạm vi Gate 5.** [Astra review vòng 5](gate-5-batch-5-code-review-round-5.md) xác nhận không còn Critical, Important hoặc Minor trong phạm vi đã kiểm. Orchestrator chốt sau hai vòng Luna code và Astra review. Các giới hạn và sự cố cũ được giữ ở cuối báo cáo.

## Candidate và phạm vi

- Nhánh `codex/chat-first-baseline`, HEAD `82573df39bda285f69027b8fe76e79da55f70290`. Candidate là working tree có thay đổi tracked và untracked của nhiều batch. HEAD là mốc tham chiếu, không đại diện cho toàn bộ candidate.
- [Manifest](gate-5-evidence/candidate-r8b-final-manifest.json) ghi hash 16 tệp runtime được chọn, trong đó các tệp backend được đối chiếu với image. [Git status](gate-5-evidence/git-status-final.txt) và [numstat](gate-5-evidence/git-diff-numstat-final.txt) ghi phạm vi thay đổi so với HEAD tại mốc trước R8b; manifest mới ghi tệp candidate cuối. Không commit, push, reset, clean hoặc stash.
- Docker project `g5c5-candidate` dùng API 18080, web 13000, volume ứng dụng và trace riêng. Warehouse là bản sao TPC-H chỉ đọc. [Smoke cuối](gate-5-evidence/candidate-r8b-final-manifest.json) ghi image, readiness và mount. Không xóa volume.
- C5 hoàn thiện projection, binding nguồn, lưu và xuất, SQL formatter, trạng thái workspace/Overview và kiểm thử. Theo yêu cầu tiếp tục hoàn thiện Gate 5, orchestrator chọn ngoại lệ sửa verifier G4 giới hạn ở R8 và ghi tại §7.4. Bản sửa chứng minh chiều địa lý qua JOIN catalog, kiểm toàn HAVING/sample floor, chặn sampling và OFFSET chưa được yêu cầu. Guardrails, prompt và ngân sách giữ nguyên. Hai tệp verifier vốn untracked, thiếu baseline byte trước C5.

## Tổng hợp năm batch

| Batch | Kết quả |
| --- | --- |
| 1 · C0–C2 | Contract, SavedAnalysis, migration, API và projection. [Handoff](gate-5-batch-1-handoff.md) |
| 2 · G1–G2 | Scope, verification, trang analyses và Overview. [Handoff](gate-5-batch-2-handoff.md) |
| 3 · C3–C4 | Reference/rerun, binding số liệu và export phía server. [Handoff](gate-5-batch-3-handoff.md) |
| 4 · G3–G4 | Briefing, print, chart và accessibility. [Handoff](gate-5-batch-4-handoff.md) và [review vòng 5](gate-5-batch-4-code-review-round-5.md) |
| 5 · C5 | Tích hợp, TDD, regression, migration, Docker, browser và năm vòng review. R8, R8b và R9 đã đóng. |

## Ma trận kiểm thử theo §8

| Tiêu chí | Bằng chứng và trạng thái |
| --- | --- |
| Save answer/partial, pending/error | Đạt trong [API tests](../../../tests/api/test_saved_analyses.py). Payload client giả, rows/facts sai và số không hữu hạn bị từ chối. |
| CRUD, pin, hai owner và Admin | Đạt trong API tests. Chỉ owner quản lý được snapshot; Admin không tự sở hữu tài nguyên khác. |
| Xóa chat, source và metric version đổi | Đạt trong API tests. Snapshot giữ nguyên sau xóa chat; rerun kiểm lại phiên bản và nguồn trước dispatch. |
| Admin hạ xuống Analyst với JWT cũ | Đạt trong [projection tests](../../../tests/api/test_stored_result_projection.py) và API tests. Chat, history, replay, SQLRun, report, export và trace dùng quyền hiện tại. |
| Legacy thiếu provenance | Đạt trong tests quyền đọc. Protected narrative, trường legacy và package bị ẩn. Task lồng không khớp nguồn bị chặn. |
| View, refresh, pin, export và rerun | Đạt về không dispatch khi đọc và về tạo lượt mới khi rerun. [Bộ đếm G3](gate-5-evidence/saved-snapshot-evidence.json), [rerun](gate-5-evidence/final-live-rerun-scope.json) và test chặn connector. Luồng lọc EUROPE đã kiểm live, Chrome, lưu và xuất trên candidate mới. |
| CSV/HTML, số âm, Decimal | Đạt trong API tests và file xuất thực. Escape HTML, chống công thức, số typed âm và chuỗi Decimal được kiểm. |
| PARTIAL, insufficient, no-data, pending | Đạt trong tests API/component. [Browser fixture](gate-5-evidence/browser-state-fixtures.json) kiểm các trạng thái hiển thị. |
| Account switch, retry, duplicate | Đạt trong workspace/API tests. Turn ID và quyết định lặp giữ idempotency. |
| 360/768/1440, theme, keyboard | [Ma trận Chrome cuối](gate-5-evidence/ui-matrix-final.json) đạt sáu tổ hợp. [Browser cuối](gate-5-evidence/browser-final.json) kiểm SQL và race Overview. Focus, Escape và phục hồi focus có test giao diện. |
| Polarity, gap, contribution | Tests verifier/chart và regression K01/K06, DEV-01/02 kiểm chiều tốt/xấu, kỳ thiếu, âm/dương, thứ tự và sample floor. |
| Zoom, contrast, mobile | [Zoom Chrome thật](gate-5-evidence/chrome-zoom.json) 100% → 200%, DPR 1 → 2. [Contrast](gate-5-evidence/sql-contrast.json) ghi filename màn hình 15,70:1 và bản in 16,27:1. |
| Rejected, expired, stale, lỗi save/export, empty | Component/API tests và [chín trạng thái browser fixture](gate-5-evidence/browser-state-fixtures.json). Fixture dùng response chặn, không đại diện cho live E2E. |

## DoD theo §9

| Điều kiện | Trạng thái |
| --- | --- |
| Owner và current-role projection trên các đường đọc | Đạt trong tests và kiểm candidate, gồm legacy và task lồng. |
| Save/open/pin/rerun/export qua server, đọc không query | Đạt, gồm scope đổi kỳ kèm filter EUROPE trong evidence mới. |
| Facts, precision, partial và limitations | Đạt với dữ liệu có bằng chứng hợp lệ trong tests và snapshot đã kiểm. |
| Hai persona và UI | Đạt. Analyst hoàn thành ca đổi kỳ kèm filter trên candidate đã sửa R8, cùng workflow Stakeholder trước đó. |
| Migration, legacy, rollback và review | Migration và kiểm ORM rollback đạt trong phạm vi mô tả bên dưới. Review vòng 5 không còn Critical/Important. |
| Handoff và callback thật | Có đủ bốn handoff. API, UI và export được nối với server, có tests và browser kiểm. |

## API và migration

| Đường | Hành vi đã kiểm |
| --- | --- |
| POST `/api/v1/analyses` | Đọc turn server theo owner, chỉ lưu answer/partial hợp lệ, không nhận rows từ client. |
| GET `/api/v1/analyses` và GET `/{id}` | Danh sách owner, phân trang, pin và projection theo quyền hiện tại. |
| PATCH/DELETE `/api/v1/analyses/{id}` | Chỉ sửa title/pin hoặc xóa theo owner. Snapshot không bị sửa bởi PATCH. |
| GET `/api/v1/analyses/{id}/export` | CSV/HTML từ artifact đã kiểm quyền và lineage, không truy vấn warehouse. |
| POST `/api/v1/query/ask`, `/approve` | Reference theo turn hoặc analysis, kiểm nguồn và quyền, replay idempotent, giữ HITL. R8 đã sửa và kiểm live thành công. |
| `/api/v1/conversations` và trace | Owner và projection trước khi trả title, message hoặc trace. |
| `/api/v1/query-history`, `/admin/query-history` | Projection trước khi lọc và đếm, giữ semantics PARTIAL. |
| `/api/v1/sql/runs`, `/{id}`, `/{id}/decision` | Owner, quyền hiện tại và quyết định HITL. |

- [Migration](gate-5-evidence/migration-candidate-result.json) chạy init ba lần trên bản sao SQLite đã backup, kiểm idempotency, index unique, record legacy và snapshot sau mở lại.
- [Rollback](gate-5-evidence/rollback-head-result.json) dùng ORM tại HEAD trên bản sao candidate, init hai lần, đọc bảng cũ và ghi thử user/chat/message. Hai snapshot giữ hash. Chưa chạy toàn bộ dịch vụ HEAD sau rollback.
- [Restart cuối](gate-5-evidence/restart-r8b-final.json) giữ nguyên hash năm snapshot. Backup candidate được kiểm integrity trước khởi động có migration và trước restart.

## Quyền và tính bất biến

- Role lấy từ user record tại mỗi request. Test hạ Admin xuống Analyst với JWT cũ kiểm cả narrative, SQL, flat fields, package, fact, context và trace. [API regression](../../../tests/api/test_saved_analyses.py) bổ sung task có QueryArtifact lồng trên conversation, history, saved, CSV và replay.
- Legacy không chứng minh được nguồn bị hạn chế. Artifact, fact và lineage phải khớp task, attempt, key, hash SQL và trạng thái SUCCESS. SQL có cột PII bị RBAC chặn với Analyst.
- Snapshot không phụ thuộc việc giữ chat nguồn. Source hoặc metric version đổi làm rerun cần kiểm lại. Dữ liệu đã tải trước lúc hạ quyền không thể thu hồi từ máy người dùng.

## Dispatch, precision và evidence

| Hoạt động | Kết quả |
| --- | --- |
| Analyst hỏi doanh thu theo vùng 1995 | 1 SQL dispatch G3, 1 explain probe. |
| Stakeholder so sánh 1995/1996 | 2 SQL dispatch G3, 2 explain probe. |
| Rerun có chủ đích | 2 dispatch, turn mới, snapshot cũ giữ nguyên trong lần live trước. [Bằng chứng](gate-5-evidence/final-live-rerun-scope.json) |
| View, reload, pin, export | Test API chặn trực tiếp DuckDBConnector; thao tác thành công không dispatch. Browser ghi 0 POST query, dùng như bằng chứng UI bổ sung. |
| Đổi kỳ và lọc EUROPE | Đạt 1 dispatch, 1 explain, 0 retry, snapshot gốc không đổi. [Live](gate-5-evidence/candidate-r8b-live.json), [SQL recheck image cuối](gate-5-evidence/candidate-r8b-final-recheck.json) và [mở lại](gate-5-evidence/candidate-r8b-final-open-turn.json). |

Số dispatch lấy từ bộ đếm G3. Explain probes được đếm riêng. [Snapshot live](gate-5-evidence/saved-snapshot-evidence.json) lưu period, baseline, artifact, attempt và SQL hash. [API cuối](gate-5-evidence/candidate-r8b-final-open-turn.json) đọc lại lượt lọc, lưu và xuất thành công.

Decimal được giữ dạng chuỗi canonical. Tests kiểm KPI, bảng, chart, export, rank và đảo thứ tự dòng/cột, nhiều kỳ, filter, sample floor, SQL LIMIT và truncation. Selector không chọn dòng đầu làm KPI tùy ý. Chart giữ khoảng trống kỳ thiếu, polarity của metric và dùng bảng cho contribution âm/dương.

## Persona, browser và file xuất

- Analyst đã hỏi, mở SQL và evidence, đổi kỳ, xuất CSV. [SQL cuối](gate-5-evidence/analyst-sql-final-1440-light.png) kiểm copy chính xác, alias và phép trừ. Ca đổi kỳ kèm filter EUROPE đạt, một dòng 616225771.88. [Chrome mới](gate-5-evidence/candidate-r8b-browser.json) và [ảnh](gate-5-evidence/candidate-r8b-browser.png) kiểm scope, SQL và giờ Saved/Source UTC+7, 0 query POST khi mở.
- Stakeholder đã so sánh, xem contribution và next checks, lưu/mở, pin Overview, tải HTML và in. [Overview](gate-5-evidence/stakeholder-overview-1440-light.png), [briefing PDF](gate-5-evidence/stakeholder-briefing-review1.pdf), [print](gate-5-evidence/print-review1.json). PDF Chrome có ba trang A4, đã render và xem cả ba trang.
- File [Analyst CSV](gate-5-evidence/analyst-review1.csv), [Analyst HTML](gate-5-evidence/analyst-review1.html), [Stakeholder CSV](gate-5-evidence/stakeholder-review1.csv), [Stakeholder HTML](gate-5-evidence/stakeholder-review1.html) đã được mở và kiểm. Mỗi CSV có 5 dòng dữ liệu. Giá trị EUROPE 1995 là 634777681.19, năm 1996 là 616225771.88. Delta ghi trong CSV là -18551909.32; phép trừ hai giá trị hiển thị đã làm tròn cho -18551909.31. [Hash và API](gate-5-evidence/live-review1-validation.json) và [đối chiếu candidate sau](gate-5-evidence/candidate-review2-validation.json) ghi kết quả.
- Ảnh Chrome cuối [360 sáng](gate-5-evidence/analysis-final-360-light.png), [360 tối](gate-5-evidence/analysis-final-360-dark.png), [768 sáng](gate-5-evidence/analysis-final-768-light.png), [768 tối](gate-5-evidence/analysis-final-768-dark.png), [1440 sáng](gate-5-evidence/analysis-final-1440-light.png), [1440 tối](gate-5-evidence/analysis-final-1440-dark.png). Không tràn ngang trong ma trận. Bảng có vùng cuộn. Đã kiểm reduced motion và locale English, cùng tiếng Việt trong workflow.
- Workflow live dùng LLM và DuckDB thật. Các phép thử trạng thái hiếm dùng fixture browser hoặc component. Sáu tổ hợp layout, Overview, PDF và zoom dùng bằng chứng trước thay đổi verifier/UTC. Frontend không đổi. Chrome mới kiểm scope, SQL, giá trị và giờ lưu trên candidate cuối. Provider live chạy trước guard star modifier cuối, SQL được kiểm byte/hash và proven_match trên image cuối để tránh lặp provider.

## Lệnh và kết quả

| Kiểm tra | Kết quả |
| --- | --- |
| Backend qua wrapper cô lập | Các nhóm an toàn đạt API/HITL/G1/G2/G3 là 123/35/305/53/47 trong [log](gate-5-evidence/backend-r8-safe.log), [eval chọn lọc](gate-5-evidence/backend-r8-safe-evals.log) 94. Sau sửa cuối, [G4/G5](gate-5-evidence/backend-r8b-final-gates.log) 63/77 pass, không xfail. Tổng hợp theo nhóm mới nhất là 797 pass. Các nhóm được chạy ở các mốc sửa khác nhau như log đã ghi. API [123 pass](gate-5-evidence/backend-r8b-r9-regression.log) đã chạy lại trước guard star cuối. Loại hai test đọc holdout. |
| Ruff | `.venv\Scripts\python.exe -m ruff check .` [Pass](gate-5-evidence/ruff-r8b-final.log). |
| Frontend | `npm --prefix src/frontend run type-check`, `test`, `lint`, `build` đều trả 0. [248/248 trong 46 suite](gate-5-evidence/frontend-verification-review1.json). Còn cảnh báo hook lint và kích thước chart trong jsdom. |
| Graphify | `graphify update .` hoàn tất, [7112 node](gate-5-evidence/graphify-r8b-final.log). |
| Docker | Build từ working tree hiện tại. [Smoke cuối](gate-5-evidence/candidate-r8b-final-manifest.json) xác nhận backend healthy, readiness, web HTTP 200, volume riêng và warehouse read-only. |
| Dependency frontend | [Production audit](gate-5-evidence/npm-audit-summary.json) không có advisory, dev dependencies còn 19. [Runtime](gate-5-evidence/frontend-runtime-dependencies.json) không chứa Vitest, Vite hoặc ESLint. |

## Review và finding

| Vòng | Kết quả |
| --- | --- |
| [1](gate-5-batch-5-code-review-round-1.md) | R1–R6 về replay trace, fact, source title, SQL copy, concurrent save và Overview đã sửa bằng regression. |
| [2](gate-5-batch-5-code-review-round-2.md) | R2b và R7 về lineage và task lồng đã sửa bằng RED/GREEN. R8 phát hiện sửa verifier ngoài §7.4 và rủi ro JOIN hai đường. Đã hoàn nguyên phần verifier của phiên này. |
| [3](gate-5-batch-5-code-review-round-3.md) | R2b/R7 đóng. R8 vẫn mở tại candidate cũ. |
| [4](gate-5-batch-5-code-review-round-4.md) | CHANGES REQUESTED, R8b về sampling/HAVING/OFFSET và R9 về UTC. Luna sửa bằng TDD. |
| [5](gate-5-batch-5-code-review-round-5.md) | APPROVE, không còn finding. Reviewer kiểm độc lập 52 biến thể HAVING, 18 đối chứng geography, 4 cách biểu diễn thời gian gồm thiếu offset, UTC, +07 và −05 và hậu kiểm fact từ mẫu. |

R8, R8b và R9 đã đóng với [handoff Luna vòng 1](gate-5-batch-5-luna-round-1.md), [vòng 2](gate-5-batch-5-luna-round-2.md) và review vòng 5. Fact từ mẫu 10 bị từ chối, đối chứng đủ dữ liệu 20 được verified. UTC roundtrip đúng trên POST/GET/list/PATCH và Chrome. Live có finding NARRATIVE_NUMERIC_MISMATCH, bộ sửa bỏ insight thiếu bằng chứng và giữ câu trả lời đúng giá trị. Đây là hạn chế chất lượng narrative đã được xử lý tại runtime, vẫn được lưu trong evidence.

## Sự cố và giới hạn

- Một lần pytest trực tiếp đã chạm timestamp của `data/pending_approvals.sqlite` và `data/checkpoints.sqlite-shm` trong checkout. Canary phát hiện thay đổi. Không có backup trước sự cố để xác minh nội dung cũ, và có khả năng pending store đã khởi tạo hoặc ghi ownership. Không xóa hay khôi phục dữ liệu cũ. Fixture sau đó được cô lập, canary lần cuối không đổi.
- Một lần chạy wrapper đầy đủ trước đó đã vô tình cho hai unit test đọc holdout G6. Không chạy đánh giá live trên holdout. Các lần chạy sau loại hai test này, không thể đảo ngược lần đọc trước. Tác động lên tính độc lập của đánh giá G6 chưa được xác minh.
- Chưa kiểm rollback toàn bộ service HEAD. Không có baseline từng byte của hai tệp verifier G4 untracked trước C5. Chưa xác minh mọi biến thể SQL ngoài các ca đã kiểm.

## Bàn giao và verdict

**DONE / APPROVE cho Gate 5 trên candidate đã review.** Orchestrator chốt dựa trên review vòng 5 và evidence liên kết. Chưa thực hiện đánh giá Gate 6. Tính độc lập holdout sau lần đọc trước cần được xử lý trong quy trình G6, cùng các giới hạn rollback service và dependency phát triển đã nêu.
