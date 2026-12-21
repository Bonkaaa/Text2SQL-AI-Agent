# Gate 2 — Codex final re-review / sign-off

**16/12/2026 · APPROVE trong phạm vi G2 T0–T7 và remediation R01–R10 đã kiểm.** Không còn finding Critical/Important được xác nhận trong phạm vi review. Chưa nghiệm thu chất lượng G6 hoặc chạy C02.

Reviewer: Codex trực tiếp, không phải tác nhân triển khai bản sửa G2; không sửa product/test/harness trong lượt review và không giao subagent theo yêu cầu người dùng. Áp dụng checklist `requesting-code-review` về yêu cầu, severity, evidence và giới hạn; không sử dụng bước dispatch subagent vì người dùng cấm. [Review cũ NEEDS CHANGES](gate-2-codex-review.md) được giữ nguyên như lịch sử của snapshot cũ.

## Candidate và phương pháp

- Branch `codex/chat-first-baseline`, HEAD `82573df39bda285f69027b8fe76e79da55f70290`. HEAD không đại diện cho candidate dirty.
- Candidate runtime content SHA-256 **`9ab0996b988e774c651290a6d936e3b0a3da67f336b11cd35e8221dfcaf8647a`**, 528 entries gồm 238 untracked; Python fingerprint tương thích runner **`6c640e70cfcd5ed513552f6174c24c0981e97b1d947c30317b0e282c3a229f64`**. Đối chiếu nguyên byte với snapshot C01 trước và sau review; không có thay đổi runtime.
- [Inventory gốc](gate-6-c01-evidence/20261215-c01/candidate-content-inventory.json), [manifest bàn giao C02 mới](gate-6-c01-ready-candidate-manifest.json), [commands/exit codes](gate-6-c01-evidence/20261216-closure/review-commands.json), [kiểm đầu lượt](gate-6-c01-evidence/20261216-closure/baseline-check.json).
- Đọc plan G2, remediation report R01–R10, external review cũ, G1 sign-off và phần liên quan của G6/PRD/architecture; graphify trước source search. Review implementation/caller sau refactor và G5, không coi diff rỗng giữa hai HEAD giống nhau là phạm vi review.
- Kiểm static code và test assertions cho cả positive/negative controls, API/auth/current role, prompt boundary, merge, clock và frontend race. Tests dùng provider/graph doubles khi cần; không gọi provider live hoặc warehouse checkout. Wrapper chỉ seed warehouse test tạm ngoài checkout, cô lập app/pending/checkpoint/audit/trace và kiểm canary.

## R01–R10

| Finding cũ | Code/caller đã kiểm | Evidence mới và kết luận |
| --- | --- | --- |
| **R01 — outer approval replay lộ PII** | `resource_approval.decision_response` chuyển cả envelope qua `project_approval_response_for_user`; các nhánh `/approve` truyền current UserContext, không chỉ project nested turn. Ask replay cũng project canonical response. | Test `test_g2_r01_approve_replay_projects_outer_envelope_after_role_downgrade` pass. JWT/auth/DB role downgrade thật, kiểm outer/nested/protected fields; Admin và safe-column controls còn đọc được. **RESOLVED**. |
| **R02 — prior artifacts mất quyền vào graph** | `_validate_restored_artifacts_rbac` kiểm cả snapshot artifacts và plan.tasks[].query_artifact; missing SQL/provenance hoặc denied columns bị từ chối trước dispatch/continuation. `_validate_approval_resume_snapshot` gọi helper trước khôi phục graph. | Test `test_g2_r02_continue_approval_revalidates_prior_artifacts_and_plan_tasks_rbac` pass: Analyst+prior PII/missing provenance không execute hoặc đưa dữ liệu vào graph; Admin/safe controls được giữ. **RESOLVED**. |
| **R03 — hints/history đến Tier 2 trước validation** | `supervisor_shared._build_preflight_context_hints` lọc eligible/explicit heads, pending draft, legacy/denied history; `is_candidate_allowed_for_preflight` kiểm source/version/RBAC. Cả sync/async Supervisor dùng filtered inputs ở preflight boundary. | Group gate2 pass, gồm `test_g2_r03_preflight_excludes_unauthorized_and_stale_contexts_before_llm_call`: marker bị loại cho Analyst và stale source, Admin control còn marker. Resolver vẫn nhận thông tin denial cần thiết. **RESOLVED**. |
| **R04 — focal period bịa, lượng từ phi thời gian** | `_sanitize_llm_intent_draft` gọi `_has_period_cue_for_draft` cho mọi fresh/inherited period; all-available đòi dấu hiệu lịch sử/thời gian, không dùng lượng từ khách hàng làm quyền chọn kỳ. | Hai regression R04 và các preflight/fresh-failure tests của gate2 pass; controls có thời gian rõ/history vẫn hợp lệ, thiếu kỳ không dispatch. **RESOLVED**, gồm phần bổ sung remediation vòng 2 được report bàn giao. |
| **R05 — account switch/reopen nhận response A** | `useWorkspace.resetAllWorkspaceState` tăng accountGeneration; read/revision sequence không reset về số cũ; callbacks kiểm epoch. `protectedFetch` kiểm token/sessionVersion trước/sau await. | 37/37 tests trong useWorkspace-multiturn + api-client-phase3 pass, gồm switch+reopen cùng conversation, B 404, A trả 200 muộn. Test chạy cả mock helper và protectedFetch thật với network double; safe same-account/retry controls pass. **RESOLVED**. |
| **R06 — mất cumulative clear** | `merge_clarification_drafts` tích lũy clear_fields/clear_filter_columns, chỉ gỡ khi patch set lại trường/cột, giữ conflict cùng lượt cho resolver. | Combined R06–R09 regression và merge-matrix tests của gate2 pass; synthetic two-segment SELECT cho count 2 sau clear, không còn hồi sinh filter. **RESOLVED**. |
| **R07 — alias override thành hai filter AND** | Canonicalize filter identity bằng catalog trước set/clear/dedupe; pending/preflight dùng cùng resolver canonicalizer. | Alias spellings khác nhau thay filter cũ, giữ một AUTOMOBILE predicate và synthetic count 1; clear/override controls pass trong suite. **RESOLVED**. |
| **R08 — snapshot hardcode ID** | `_metric_draft_is_snapshot_or_entity_standalone` resolve alias qua catalog và đọc is_snapshot/default_date_role; entity ad-hoc xử lý theo expression/schema. Không dispatch theo DEV/BA ID. | Gate2 controls bao phủ aliases inventory, custom snapshot metric/dimension và entity ad-hoc giữa fresh/history; không kế thừa kỳ giao dịch sai. **RESOLVED** trong miền/catalog đã kiểm. |
| **R09 — pending relative clock trôi kỳ** | `resolve_turn_scope` dùng pending clock/timezone khi period giữ nguyên; explicit period override hoặc clear period dùng turn clock mới. Context/snapshot lưu provenance và clock. | Pending March31→April1 metric-only giữ March, explicit override sang April; absolute controls pass trong combined regression. **RESOLVED**. |
| **R10 — bỏ qua denial tuple** | `_validate_analysis_context_rbac` đọc `(reason, detail)` và trả denied cho reason khác None, phân biệt RBAC/version; kiểm top/nested/pending qua projection. Approval kiểm prior data và context trước resume. | `test_g2_r10_context_rbac_projection_and_resume_enforce_denial_tuple` pass: filter/dimension/sort/ad-hoc/all-available PII dù SQL an toàn vẫn bị redact/deny; Admin/non-PII và version/WAL controls giữ đúng hành vi. **RESOLVED**. |

R10 không nằm trong chín mục của external report cũ trên ổ đĩa; lượt này review trực tiếp phần remediation bổ sung trong implementation report và test/source hiện tại, không giả định một external round-2 file chưa tìm thấy đã tồn tại.

## Đối chiếu T0–T7

| Contract | Kết quả |
| --- | --- |
| T0 — inputs/config/identity | G1 approval có scope rõ; source warehouse và datasets được fingerprint. Model/budget giữ nguyên; reference metadata development/holdout đều 1995-07-01 UTC. |
| T1 — owner/reference/head | Scope loader đọc cùng conversation đã owner-lock; explicit ref thiếu/cross-chat/non-reusable bị từ chối, không fallback. Extractor chỉ lấy reusable terminal scopes và supersede ancestor đúng chuỗi; tests route/reload/head pass. |
| T2 — admission/preflight | Tier 1 câu gốc, Tier 2 structured call và schema/provider errors fail-closed; hints đã lọc trước model boundary. R03/R04 khép. |
| T3 — select/merge/provenance | Explicit/pending/standalone/head selection, ambiguity, clear/override, source/version và CAS/replay tests pass; R06–R09 khép. |
| T4 — propagation | Supervisor sync/async bind original question/context/requirements/clock; analytics adapter ưu tiên TurnScopeBinding; finally reset tokens. Approval khôi phục cùng binding và reset session/scope sau continuation. Gate2 propagation/CLI-path tests pass; không live CLI/provider. |
| T5 — persistence/restore/read policy | Context và pending snapshot sống qua reload; current-role/source revalidation và legacy fail-closed có assertions thật. R01/R02/R10 khép; broader export/history matrix của G5/G6 không tự được chứng nhận ở đây. |
| T6 — frontend reference/account isolation | UUID/null reference/retry semantics và account-switch/reopen controls pass; R05 khép. |
| T7 — evidence/handoff | Existing 3821bf16… runs chỉ là historical development evidence; không thay raw verdict, scores hay not_assessed. Fresh missing-period và scope behavior được xác minh offline trên code hiện tại; final numeric/narrative/live repeat acceptance vẫn thuộc G6. |

## Lệnh và kết quả mới

| Lệnh | Kết quả |
| --- | --- |
| `.venv\Scripts\python.exe -B scripts/run_chat_first_backend.py --group gate2` | **53 passed**, exit 0; [log](gate-6-c01-evidence/20261216-closure/g2-final-backend.log). Đây là G2 scoped regression cho re-review, không phải C02/full backend. |
| Cùng wrapper `--group gate1 --node-id ...::test_g2_r01_approve_replay_projects_outer_envelope_after_role_downgrade --node-id ...::test_g2_r02_continue_approval_revalidates_prior_artifacts_and_plan_tasks_rbac` | **2 passed**, exit 0; [log](gate-6-c01-evidence/20261216-closure/g2-approval-boundaries.log). Argv đầy đủ trong commands.json. |
| Installed Vitest, config/cache ở external TEMP, hai file `useWorkspace-multiturn.test.ts` và `api-client-phase3.test.ts` | **2 files / 37 tests passed**, exit 0; [log](gate-6-c01-evidence/20261216-closure/g2-account-isolation-attempt2.log). Root/plugin/jsdom/setup/alias tương đương repo, dùng installed dependency. |

Tổng ba phép chạy scoped: **92 passed, 0 product test failed**. Hai wrapper canary và protected byte/mtime checks sạch. Frontend attempt đầu **exit 1 trước collection** vì config TEMP của reviewer trỏ nhầm `@vitejs/plugin-react/dist/index.mjs`; installed exports là `dist/index.js`. Đã sửa config TEMP, giữ log lỗi/config cũ và rerun; không sửa product, package hoặc test để làm pass. Có cảnh báo cache.dir deprecated, không đổi kết quả tests.

Không chạy full regression/backend all, Ruff/type/build mới vì không sửa code; các check đó thuộc C02/G02. Không lấy việc không chạy chúng làm tuyên bố đã pass toàn candidate.

## Findings mới, declined to judge và verdict

Không có Critical/Important mới được xác nhận trong phạm vi code đã review. Các giới hạn được giữ rõ:

- Chất lượng narrative, numeric mapping DEV-01/DEV-05, completeness mọi tổ hợp và final live holdout: thuộc G4/G6, chưa cấp quality PASS.
- Security/lifecycle trên service/Docker candidate thật, migration và rollback service: thuộc C04/C05/G04, không bị gắn pass từ scoped G2 tests.
- Sự cố holdout được quyết định riêng tại [holdout disposition](gate-6-holdout-disposition.md); sign-off code G2 không tự chứng nhận đánh giá holdout.

**APPROVE — G2 technical re-review trên candidate fingerprint nêu trên.** Findings R01–R10 đã được xác minh khép trong scope; external sign-off thiếu ở C01-F01 được bổ sung bằng tài liệu này. Thay đổi runtime sau snapshot làm sign-off cần đánh giá lại phần bị ảnh hưởng và manifest mới. Review không yêu cầu giữ nguyên source history có nhãn NEEDS CHANGES như trạng thái hiện tại.
