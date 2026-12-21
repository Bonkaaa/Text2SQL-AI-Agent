# Gate 6 — Checkpoint commit local ngày 21/12/2026

## Kết quả

Đã tạo commit `88a3adda9078dab5b4b98d41559bfa3beed98ff9` — `build: pin candidate Python dependencies` trên branch `codex/chat-first-baseline`, từ HEAD gốc `82573df39bda285f69027b8fe76e79da55f70290`.

Commit gồm `.env.example`, `Dockerfile`, `requirements.txt` và `constraints-c06.txt`. `pip check` đạt; toàn bộ phiên bản trong constraints khớp môi trường cài đặt. Chưa cài lại dependency hoặc build Docker trong đợt này.

Lần kiểm ban đầu đã tạm dừng trước backend. Sau khi đọc kết quả, người dùng chọn **commit tiếp hiện trạng, ghi rõ các test đang fail**. Source sản phẩm và tests giữ nguyên byte; không sửa logic, đổi kỳ vọng hoặc thêm skip. Các commit chỉ lưu checkpoint; chưa push.

| Nhóm | Commit | Nội dung |
| --- | --- | --- |
| 1 | `88a3add` | Dependencies Python và Docker backend |
| 2 | `92bf86f` | Backend, deterministic controls, API và tests |
| 3 | `da95fd7` | Frontend, Next.js/lockfile và tests |
| 4 | `b6fe589` | Evaluator, datasets, tests và demo-questions.txt mà tests cần |
| 5 | `be860ec` | Tài liệu hiện hành và lịch sử |
| 6 | `docs(gate6): preserve selected evidence and known failures` | Báo cáo này và evidence chọn lọc |
| 7 | `chore(graphify): refresh repository knowledge graph` | Graph AST đã cập nhật |

Hai dòng cuối dùng subject vì báo cáo nằm trong chính commit evidence, trước commit graph. Tra toàn bộ SHA thực tế bằng `git log --oneline --reverse 82573df..HEAD`; không ghi hash tự tham chiếu vào báo cáo.

## Kiểm chứng mới

Các lần kiểm chạy trên snapshot file dự kiến commit, với môi trường Python hiện có của repository. Python dùng storage tạm, môi trường không kế thừa API keys và tắt tracing bên ngoài. Không chạy acceptance live hoặc sửa logic sản phẩm.

| Kiểm tra | Kết quả | Ghi chú |
| --- | --- | --- |
| Dependency constraints và pip check | PASS | Không lệch phiên bản, không broken requirements |
| Ruff trên snapshot backend | PASS | `ruff check .` |
| Backend ban đầu | FAIL | 1.026 passed, 45 failed, 8 skipped, 1 teardown error |
| Kiểm lại 45 test fail | FAIL | 39 passed, 6 failed, 1 teardown error sau khi cấp C04_EVIDENCE và bật trace local |
| Evals trước tích hợp docs fixture | FAIL | 166 passed, 10 failed; một failure do thiếu demo-questions.txt trong nhóm commit, đã chuyển fixture vào cùng evaluator |
| Toàn bộ pytest sau tích hợp source | FAIL | 1.234 passed, 13 failed, 8 skipped, 1 teardown error; đầy đủ log trong full.log |
| Tám ca baseline qua wrapper, chạy riêng | PASS | 8 passed; inherited canaries và checkout data/outputs không đổi |
| Frontend type-check | PASS | Snapshot cùng source/lockfile dự kiến commit |
| Frontend Vitest | PASS | 262 tests, 47 test files |
| Frontend production build | PASS | Snapshot trên ổ D; Next.js 15.5.29 |
| Build snapshot ổ C | FAIL, nguyên nhân môi trường | Junction node_modules trên ổ D làm webpack phân giải sai đường dẫn; log giữ nguyên, chạy cùng ổ D đạt |
| Ruff frozen scripts/evidence | PASS | Dùng ngoại lệ ruff.toml có sẵn, không sửa bytes các script lịch sử |
| Selected evidence JSON | PASS | 196 file JSON tại lần kiểm parse, không lỗi; đây không phải kiểm toàn bộ raw evidence |
| Graph AST update và query | PASS | 42.486 nodes, 61.662 edges; query create_query_budget tìm đúng source |

Lượt backend đầu không phải kết quả hợp lệ để kết luận 45 lỗi sản phẩm: 35 ca C04 thiếu biến output evidence và bốn ca tracer bị tắt ghi trace. Lượt kiểm lại chỉ chạy 45 ca fail đó; không cộng hai lượt thành tuyên bố toàn suite PASS. Tám ca baseline tự skip trong full suite đã được chạy riêng qua wrapper, không sửa điều kiện skip của tests.

Full suite chạy từ snapshot source đã tích hợp, với storage tạm, C04_EVIDENCE, trace local bật và bearer giả chỉ cho các unit tests CLI có client được mock. Không dùng token tài khoản thật. Các ca tên live trong benchmark_matrix dùng fake client; không chạy acceptance live. Docker/Linux chưa kiểm lại.

Lượt wrapper đầu chạy chồng thời gian với full suite: 8 tests pass nhưng canary phát hiện output của snapshot thay đổi. Không tính lượt đó là PASS của wrapper. Đã lưu log baseline-canaries-overlap và chạy lại wrapper riêng sau khi full suite kết thúc; lượt riêng exit 0, canaries/data/outputs không đổi. Các file nguồn trong checkout làm việc được đối chiếu với raw hashes ban đầu và giữ nguyên.

## Sáu failure còn tái hiện

1. `tests/agents/test_analytics_graph.py::test_analytics_graph_single_query_flow`: mock `SimpleNamespace` thiếu `max_analysis_tasks`.
2. `tests/agents/test_analytics_planner.py::test_planner_complex_question_multi_tasks`: test kỳ vọng `AnalysisPlan`, implementation dùng `PlanDraft`.
3. `tests/agents/test_response_synthesizer.py::test_synthesize_kpi_only`: layout trả `stacked`, test kỳ vọng `focus`.
4. `tests/agents/test_response_synthesizer.py::test_synthesize_column_case_insensitivity`: không tìm thấy KPI mong đợi (`StopIteration`).
5. `tests/test_graph_lifecycle.py::test_supervisor_shared_async_checkpointer_reuses_graph`: nhận `ERROR` thay `COMPLETED`; teardown ghi nhận một lần gọi tài nguyên mà fixture cấm.
6. `tests/test_phase8_account_activity.py::test_turn_trace_is_scoped_to_conversation_owner`: SSE trả 200 nhưng body rỗng, thiếu `task_description` mong đợi.

Đây là quan sát tại snapshot hiện tại, chưa kết luận mỗi ca là lỗi implementation hay test chưa cập nhật. Không sửa test, skip thêm test hoặc đổi kỳ vọng để tạo PASS.

## Bảy failure bổ sung trong suite tích hợp

Ngoài sáu failure backend trên, full suite còn có:

- `test_role_matrix_admin_vs_analyst_pii_access`: test kỳ vọng một lần gọi `get_diagnostic_llm`, thực tế không gọi; các assertion chặn Analyst và cho phép Admin trước đó đã qua.
- Bốn biến thể `test_component8_fallback_suite_lifecycle`: mocks cũ không nhận tham số `headers` của client hiện tại.
- Hai biến thể `test_component8_live_suite_closes_client`: ca none gặp `KeyError: question`, ca request gặp exception `offline request failure` từ fake client.

Chi tiết từng node nằm trong full.log. Không đồng nhất một mock/fixture mismatch với lỗi bảo mật sản phẩm; không kết luận đã sửa chúng.

## Tài liệu

Đối chiếu 73 đường dẫn tài liệu cũ bị xóa tìm thấy 59 bản di chuyển giữ nguyên nội dung. Mười bốn tài liệu còn lại bị xóa trong working tree ban đầu, không có bản thay thế giống hệt trong gói chọn lọc; giữ nguyên quyết định hiện hữu và còn truy được từ Git base.

Kiểm liên kết tương đối ghi nhận 394 target thiếu trong snapshot nội dung hiện hữu: 373 ở archive, 17 ở evaluations, 4 ở plans; không phát hiện target thiếu trong bảy tài liệu current bằng phép kiểm này. Đây là kiểm heuristic, không kiểm anchors hoặc mọi cú pháp Markdown. Không sửa liên kết lịch sử trong đợt checkpoint; docs-link-check.json liệt kê từng mục. Mô tả Next.js 14 trong một số tài liệu cũng chưa đồng bộ với package 15.5.29 hiện tại.

## Phạm vi evidence và phần còn local

[Evidence đợt checkpoint](gate-6-commit-checkpoint-evidence/20261221-local/) lưu command, exit code, thời gian và log cho các kiểm chứng trên. `groups.json` là danh sách đề xuất của bảy nhóm commit, chưa phải danh sách đã commit. `selected-paths.json` ghi size/raw SHA-256 tại thời điểm kiểm kê và trạng thái từng nhóm; `local-only-paths.json` ghi các file pending bị loại khỏi gói chọn lọc. Các file mới của chính báo cáo checkpoint không thuộc inventory ban đầu.

Danh sách chọn lọc cuối bao gồm 810 đường dẫn từ inventory ban đầu, cùng các log và chỉ mục mới của chính đợt checkpoint. Có 6.824 file ban đầu, khoảng 443 MiB gồm raw captures/logs, báo cáo live dạng JSON và cache build, giữ nguyên local. Chỉ mục này chỉ bao phủ file tracked thay đổi và untracked không bị gitignore tại thời điểm kiểm kê; không phải danh mục toàn bộ ignored DB/WAL hoặc file trên máy. Tên file/đường dẫn chỉ có trong chỉ mục không có nghĩa nội dung đó có trong Git.

Reports/plans, manifest/summary/index và scripts frozen cần thiết được chọn lọc; gói evidence kèm log/chỉ mục checkpoint khoảng 12 MiB. Raw evidence không bị di chuyển hoặc xóa. Quét mẫu khóa API phổ biến, private keys, GitHub tokens và URL DB có credentials không phát hiện match trong các nhóm source/backend/docs/evidence đã quét. Đây là quét theo mẫu, không phải bảo đảm không còn mọi loại dữ liệu nhạy cảm.

Manifest lịch sử giữ nguyên HEAD/run ID/hash và verdict. Inventory C03 v7 có 151 file `.next-phase6-clean` trong 562 entries; source checkout không tái lập toàn bộ raw hashes đó. `core.autocrlf=true` cũng có thể làm bytes trong Git checkout khác raw SHA lịch sử; không sửa manifest cũ để khớp. Muốn tái lập raw observations phải dùng bản lưu local tương ứng.

## Trạng thái nghiệm thu và bước tiếp theo

C03 v7 vẫn **FAIL** theo [báo cáo cuối](gate-6-c03-budget-campaign/20261221T083900Z-v7-resume/final-review/report.md). Commit dependencies và các checks mới không thay verdict đó.

Người dùng đã cho phép tiếp tục commit hiện trạng với các failures được công bố. Đợt sửa tiếp theo cần xử lý/triage 13 failures và lỗi teardown, sửa docs drift/liên kết nếu thuộc phạm vi được chọn, rồi refreeze và nghiệm thu candidate mới theo quy tắc Gate 6. Không dùng các commit checkpoint hoặc kết quả tests này thay cho acceptance C03.
