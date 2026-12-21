# Gate 1 — External Codex code-review approval

**Ngày:** 05/12/2026 (Asia/Bangkok).  
**Workspace:** `D:\Text2SQL-AI-Agent`.  
**Branch / HEAD:** `codex/chat-first-baseline` / `82573df39bda285f69027b8fe76e79da55f70290`.  
**Verdict:** **APPROVE — Gate 1 code review trên snapshot bên dưới.**  
**Finding còn mở trong phạm vi đã review:** **0**.  
**Snapshot manifest SHA-256:** `3ab835b5dcab3d6d95e7be11eb3d2d0f058581c6604e2a1406756f87153e163f`.

## 1. Quyết định

Tất cả findings `G1-R01` đến `G1-R07` đã được xử lý, bao gồm các biến thể R03 về date role/JOIN dependency, dimension có entity_role độc lập với tên bảng, và metric ad-hoc anchor ngoài fact path.

Lượt này xác minh trực tiếp bản sửa cuối, chạy lại repro cũ cùng positive/negative controls, kiểm tra regression và đối chiếu fingerprint. Hai reviewer độc lập read-only `gpt-6.1-sol/xhigh` đều kết luận APPROVE cho delta cuối; agent chính kết hợp kết quả đó với các review đã hoàn tất của G1, suites hiện tại và snapshot để chốt code-review G1.

Đây là chấp thuận kỹ thuật cho G1 theo plan hiện tại, không triển khai/approve G2–G5 hoặc thay thế nghiệm thu chất lượng G6. Narrative G0 còn pending review vẫn được bàn giao theo quyết định đóng G0 trước đó.

## 2. Xác nhận lỗi ad-hoc anchor đã sửa

Default TPC-H catalog, `COUNT(DISTINCT ...)` và `period=all_available`:

| Metric / dimension | Đường hiện tại | Quyền chỉ cấp bảng đủ dùng | Fresh / inherited / physical-column control |
| --- | --- | --- | --- |
| `n_nationkey` / customer_segment | nation → customer | nation, customer | resolved / resolved / resolved |
| `r_regionkey` / customer_segment | region → nation → customer | region, nation, customer | resolved / resolved / resolved |
| `n_nationkey` / supplier | nation → supplier | nation, supplier | resolved / resolved / resolved |
| `c_custkey` / order_priority | customer → orders | customer, orders | resolved / resolved / resolved |

Agent chính chạy lại cả bốn case. Nation/customer case còn xác nhận:

- Deny `customer.c_nationkey` bắt buộc → unavailable cả fresh và inherited.
- Deny `supplier.s_nationkey` không dùng → vẫn resolved.
- Không còn detour supplier hoặc vòng lineitem/đơn hàng thừa trong các case trên.

Các điểm đã sửa trước đó cũng được giữ đúng:

- Custom dimension `ordering_customer_nation` / role `order_customer` giữ customer join_path và kiểm đúng dependencies.
- Order-date table, selected date column, composite partsupp key bị cấm đều bị chặn.
- Ship-date scope chỉ cần lineitem và deny cột không dùng vẫn được chấp nhận.
- Agent chính chạy lại **211 date-role dependency assertions** trên 11 metric, pass.

## 3. Kết quả kiểm chứng mới trong lượt sign-off

| Kiểm chứng | Kết quả |
| --- | --- |
| `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group gate1` | **301 passed in 54.41s** |
| `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group api` | **121 passed in 42.25s**; application/checkpoints/pending/DuckDB/audit/trace probes verified |
| `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group hitl` | **34 passed in 7.69s** |
| `.venv\Scripts\ruff.exe check .` | **All checks passed!** |
| `git diff --check` | **Exit 0**, chỉ warning LF/CRLF |
| Old repros và comparative controls | Đạt kỳ vọng, gồm fresh/inherited và alias/physical |
| Agent chính: date-role matrix | **211 assertions pass** |
| Independent reviewer 1 | **570 bounded assertions pass**, scoped APPROVE |
| Independent reviewer 2 | **5.207 assertions pass, 0 failures**, scoped APPROVE |

Không cộng các group thành số test duy nhất vì có node trùng. Các wrapper xác nhận inherited canaries và checkout data/outputs không đổi.

Hai reviewer kiểm các declared paths, dimension/filter/sort/tie/sample references, minimal tables, required/unused keys, edge đảo chiều, composite keys, finest anchor và custom-role ambiguity. Ma trận chỉ dùng physical-column parity khi cột không mơ hồ; custom catalog có nhiều role/path cho cùng cột phải hỏi làm rõ đúng contract.

Không có code/test/config thay đổi trong lượt review. Probes dùng temp cwd/env/storage với dotenv disabled, không gọi live provider hoặc warehouse production.

## 4. Tính tổng quát và các giới hạn được giữ rõ

- Không phát hiện workaround theo DEV ID, câu hỏi mẫu, ID repro, supplier cụ thể, kỳ demo hoặc expected answer trong các đường sửa đã review.
- Route hiện dựa vào cấu trúc metadata/cardinality/anchors; không dựa tiền tố tên role để đoán bảng.
- Giữ các custom declared customer/supplier/partsupp routes, không thay bằng một shortest-path rule làm mất vai trò.
- Các probe hỗ trợ JOIN một-nhiều hợp lệ và COUNT DISTINCT; không coi mọi JOIN một-nhiều là sai.
- Approval không phải chứng minh mọi biểu thức hoặc mọi SQL tương lai đều đúng; G1 cung cấp normalized scope/dependencies và contract để các gate sau dùng.
- G2 API/Preflight integration, budget G3, facts/completion G4, UI/projection G5 và quality acceptance G6 vẫn ngoài phần triển khai G1 này.
- Không mở hoặc chạy live holdout. Không rerun live provider/preflight/rescore trong lượt này.

Evaluator và frontend giữ nguyên hash qua các vòng sửa cuối. Kết quả evaluator **72 pass** và ChartView **4 pass** là từ lượt re-review trước, không ghi thành test vừa chạy lại. Các implementation R01/R02/R04–R07 không thay đổi trong delta cuối.

## 5. Evidence và snapshot được approve

**38/38 hash source/script/test/development dataset** trong report Antigravity khớp worktree. So với lượt review ngay trước, chỉ `src/agents/analytics/intent.py` và `tests/agents/test_analysis_intent.py` thay đổi trong manifest này. Agent chính kiểm lại cả 38 file sau khi tests/repro kết thúc: không file nào đổi trong lúc review.

**4/4 hash evidence G1** khớp report hiện tại: provider smoke JSON, development preflight summary, rescore manifest và rescore summary. Đây là artifact đã có của Antigravity, không phải các lượt live mới của Codex.

Manifest checksum bên trên là SHA-256 của compact JSON UTF-8 chứa danh sách `{"path": ..., "sha256": ...}`, path tăng dần và hash chữ thường. Các giá trị:

| File | SHA-256 |
| --- | --- |
| `evals/datasets/self_service_development_vi.json` | `aa321b6d2f540e0f768d056a4f007b64708521e60c1ee7783e0be50b19c9c8be` |
| `evals/self_service_runner.py` | `12a7282a5cddb2b6414cd35845540d159210d5306e71bc6919db15db033a6f9a` |
| `scripts/run_chat_first_backend.py` | `dec6048ded41bef6baafcc6402f52bcb1c2db48cf1d1fd4a81cba77696e74f17` |
| `scripts/smoke_intent_draft_provider.py` | `d930b4daf77475672047feca4a23c98ed647e09cb6a560e4246d143425a0e1cd` |
| `src/agents/analytics/graph.py` | `626a166110b6564dddef0ded85c09c266575ccef673b2a6d461e1f73a99b213a` |
| `src/agents/analytics/intent.py` | `f54eaaf46884b2b6e9df9d761f31895cc37defc317b15a3c133d99264fe10743` |
| `src/agents/analytics/nodes.py` | `32ad8ad5344af9545ddabf7b24ebe13c68d4aeebad04bf1f0f8109dd20f9bbd4` |
| `src/agents/analytics/response_synthesizer.py` | `c58ca64afa7fa49e1d2b2d8e228e2ab9af09caa93031652274c0b588dc30f9da` |
| `src/agents/analytics/task_executor.py` | `4ca6b0e33855213c1bff367ed951f58f173819be3ffacfc916cb8caa29d7446c` |
| `src/agents/control_pipeline/builder.py` | `4447c61e081dfc6af6d51c7757780b0782b13ca877bf1596dd973f34d184ce19` |
| `src/agents/control_pipeline/nodes.py` | `e5575d643d22ea941815fdc4b5ea7e6c9f79c49c8a445769d34c65d1d6535bb7` |
| `src/agents/control_pipeline/pending_store.py` | `17b3f4bffb150c90410a1f655a494ddc7d1d3a70e7aa1768b01d6c3a9c971b91` |
| `src/agents/schema_retriever.py` | `ea200306f3f4679ffbe9bf2b464f1758a7e0b973c43abf159c4417542863fa72` |
| `src/agents/tools/metadata_tools.py` | `9725a9e1185a84fa8c4532742e7fcce987ffad52399bed1bd4465c93cdb75076` |
| `src/api/conversation_turns.py` | `473ad4dd14920d2853d5f0ccd652173e0942b13020a9b82b5c14f1b206617a96` |
| `src/api/resource_approval.py` | `dd97cc38a6a40d18e66482a8ff5e53e9f8f51af6e0f79b442734a0023e895c09` |
| `src/api/routes/sql_runs.py` | `36dc7f4dcbad8a581b1b6b0c0bd51885421fe3e0fc6b77c5df3b570a4c56fbf7` |
| `src/database/models.py` | `39f51eeef414786b77c4b7216a70873dfcfea1307338cc2cec7eb0a4b3ce5fb8` |
| `src/database/session.py` | `67567f2d020aeb2f655f47b93d296e5bcc636039d411013d5c348e6206da90bf` |
| `src/frontend/components/workspace/views/ChartView.test.tsx` | `4afafca13886397a98acd8731c474d9c30b540b873618650c6d261d9025e71c2` |
| `src/frontend/components/workspace/views/ChartView.tsx` | `e59f0e8cd121692c46a1a20ed56119df959586bf6dd158eef392b9770fead16c` |
| `src/frontend/types/api.ts` | `1db321221c683c82c321fb31d43ffdb6fb027af3bfdb4ab747ac230f7a674fe1` |
| `src/models/analysis.py` | `51407dd7572770a813dc9350d09c169895acabe3555405812f7b6df37511179b` |
| `src/models/artifacts.py` | `aec82caf41b85ffd5a97552ee02fa9528f608ea300aac37463da7adcdd30eb1b` |
| `src/models/state.py` | `4ff50090771804e9bf85743838a6c62c4388b6c9d8e7e6f51e3df8b10b6a9ef6` |
| `src/utils/db_connector.py` | `69c1f64ab63188d462d51910cf245ff662d195ec5656b296fe672b747f9fc4f4` |
| `src/utils/numeric_values.py` | `4fd44691822c254b25844390384d53e668fa1fc6f9c8194a71c6521a9a52a78d` |
| `src/utils/response_assembler.py` | `0214cf726230326b564c1b211ab7c38f828512fa6e92f57341e65b8d9dce505e` |
| `src/utils/schema_context.py` | `cd38d7f8aaefd93fcc8dd396fe5594cda0d116f94d93a136a6b5da3582ccb4e4` |
| `tests/agents/test_analysis_intent.py` | `0143d30d380213d8998ef4f3a836cd162be45c8cd593ea9ee58e81731aa55be5` |
| `tests/agents/test_control_pipeline.py` | `93aa0144fcf524d4840bd9dc711b105078aa588bcd10e4f9bac0b1af2dd3468f` |
| `tests/agents/test_task_executor.py` | `7e39fc64bd8bb357eb45a77a264e0bb72abdcd41ff19b8afe2ee9b6176daa228` |
| `tests/api/test_approval_resume_invalidation.py` | `af8736788d2d252b4f4f9f3c539d58af603d68cd7980994a0e94fd861a512ede` |
| `tests/conftest.py` | `a2635764c1f818316e618b4201c50d41fb72170a7d86e3ab2026dfe30264acff` |
| `tests/evals/test_self_service_runner.py` | `8c3a7d6876e63d80e135817653cd7d1089cd379309162766920f4793ac215297` |
| `tests/test_sql_run_schema.py` | `8c0396c38cfab08a7147cd30535c90bd5989053179fb607bedd3633482ab2698` |
| `tests/utils/test_db_connector.py` | `7f81e909bbdbcca5716e719bde3e1ac14d2363e7aeae51dd0371bd34eaddad09` |
| `tests/utils/test_numeric_values.py` | `ec562ef924ba6dc10887a2591a34b108c7cbddea3a3cc5c06d40326027e0827f` |

Worktree vẫn chứa cả G0/G1 chưa commit; HEAD một mình không mô tả snapshot được approve. Nếu source/contract/test liên quan thay đổi sau approval, cần kiểm chứng và review lại delta/fingerprint.

## 6. Lịch sử review

Giữ nguyên các bản trước để thấy tiến trình sửa, không đổi các verdict lịch sử thành PASS:

- [Review đầu: R01–R07](gate-1-codex-review.md).
- [Re-review: dependency closure](gate-1-codex-rereview.md).
- [R03: declared dimension path](gate-1-codex-r03-review.md).
- [R03: ad-hoc anchor](gate-1-codex-adhoc-path-review.md).

File này là **quyết định code-review G1 mới nhất** trên fingerprint đã ghi. Có thể bàn giao contract G1 cho G2 theo implementation plan; không tự chạy triển khai G2 trong lượt review này.

