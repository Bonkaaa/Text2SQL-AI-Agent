# Gate 6 — Báo cáo hoàn thành gói việc `G6-G01 / T0`

> **Tóm tắt:** Hoàn tất kiểm kê toàn bộ bằng chứng `G0`–`G5`, backlog `K01`–`K06`, `ADR-0001`–`0007` (xác nhận `0008` khả dụng) và dựng khung checklist `49` requirements `G0`–`G6` cùng ma trận nghiệm thu plan tổng tại [gate-6-checklist.md](gate-6-checklist.md), đã qua 2 vòng review độc lập (`/requesting-code-review`) với kết luận **`Ready to merge?: Yes`** (`0 Critical`, `0 Important`). Tài liệu này là báo cáo hoàn thành riêng của `G6-G01`, không thay thế `gate-6-report.md` (dành cho bước `T6`).

---

## 1. Thông tin bàn giao (`§7.4`)

| Hạng mục | Chi tiết xác thực |
| --- | --- |
| **Mã việc / Bước** | `G6-G01` / `T0` (Chuẩn bị — Inventory & Khung Checklist) |
| **Người thực hiện** | Gemini |
| **Người nhận tiếp theo** | Codex (`G6-C01 / T0`) |
| **Ngày hoàn thành** | 2026-12-15 (`Asia/Bangkok`) |
| **Base branch / HEAD** | `codex/chat-first-baseline` @ `82573df39bda285f69027b8fe76e79da55f70290` (`dirty` working tree trước bước này: `121 M`, `73 D`, `56 ??` — `251` dòng `git status --short --branch` tính cả header) |
| **Candidate fingerprint** | `PENDING_FREEZE_AT_G6_C01` |
| **Files mới đã tạo (duy nhất)** | 1. [gate-6-checklist.md](gate-6-checklist.md)<br>2. [gate-6-g01-report.md](gate-6-g01-report.md) *(báo cáo này)* |
| **Files cũ bị sửa** | **0** (không sửa `gate-6-implementation-plan.md`, `src/`, `tests/`, `evals/`, `data/`, `outputs/`, `docs/decisions/`, `graphify-out/`, hay report `G0`–`G5`) |
| **Cam kết guardrails** | 0 đọc/mở/chạy `evals/datasets/self_service_holdout_vi.json`; 0 chạy `pytest`/`live evals`/`graphify update .`; 0 secrets; không tự gán `PASS`/`DONE` |

---

## 2. Kết quả kiểm kê chính trong `gate-6-checklist.md`

1. **Reports & Evidence `G0`–`G5` + Refactor ([Mục 1](gate-6-checklist.md#L35-L46)):**
   - **G0:** `CLOSED_ACCEPTED_WITH_KNOWN_ISSUES`; đủ 3 run cuối (`592b8876`, `6eb80fe4`, `95242db2`) + 5 run baseline/preflight (gồm `e0a3bfe2`); `docs/demo-questions.txt` đã chuyển sang [demo-questions.txt](../../evaluations/demo-questions.txt); narrative vẫn `pending_review`.
   - **G1:** `APPROVED_BY_CODEX` ([gate-1-codex-approval.md](gate-1-codex-approval.md)); 6 file review/handoff và 4 artifact `outputs/self-service-analytics/gate-1/` đều tồn tại.
   - **G2:** Report ghi `READY_FOR_EXTERNAL_REVIEW`, còn [gate-2-codex-review.md](gate-2-codex-review.md) trên ổ đĩa giữ `NEEDS CHANGES` trên snapshot cũ `e9e248af...` (thiếu file external Codex sign-off cho `3821bf16...`, mới có review nội bộ Vòng 4); đủ 6 artifact `3821bf16...` (trong 17 artifact lịch sử).
   - **G3:** Report giữ header `READY_FOR_EXTERNAL_REVIEW`, nhưng [gate-3-code-review.md §6](../code-review/gate-3-code-review.md#L247-L301) đã chốt `APPROVE` trên `5b2de530...`; run cuối `9ffa9285` chỉ chạy mục tiêu `DEV-05` & `DEV-11→12`.
   - **G4:** Report ghi `APPROVE — GATE 4 DEVELOPMENT SCOPE` trên `b6e8c3f5...`, nhưng phát hiện mâu thuẫn nội tại giữa `gate-4-report.md §11.4` và `§10.4` (manifest xác nhận `4a7793b4...` có **0 live runs**; 5 run sạch thuộc `5ed28112...`; 10 run `gate-4-final/` thuộc `eace22b5...` gồm `self_service_gate4_variants_vi.json`; còn smoke `d43926b5` trên `b6e8c3f5...` nằm trong `outputs/self-service-analytics/gate-0/`, không nằm trong `gate-4-final/`).
   - **Refactor:** Đủ [codebase-refactor-report.md](codebase-refactor-report.md), [codebase-refactor-audit.md](../code-review/codebase-refactor-audit.md) và [codebase-refactor-gate4-baseline-test-nodes.txt](codebase-refactor-gate4-baseline-test-nodes.txt) (A–F, tách `verification_core/*`, `intent_resolution/*`, `evals/self_service_{contracts,oracle,worker}.py`).
   - **G5:** `DONE / APPROVE` trong phạm vi G5 ([gate-5-batch-5-code-review-round-5.md](gate-5-batch-5-code-review-round-5.md)); **43/43** link `gate-5-evidence/*` trong `gate-5-report.md` (trong tổng số **169** file của `gate-5-evidence/`) và **38** screenshot tồn tại trên ổ đĩa.
2. **Backlog `K01`–`K06` ([Mục 2](gate-6-checklist.md#L49-L61)):** Cả 6 mã lỗi gốc từ G0 đều được truy vết sang sửa đổi lịch sử ở G1–G5 và gắn điều kiện nghiệm thu G6 (đặc biệt `K04` cột `not_assessed` và `K05` chấm rubric narrative độc lập).
3. **ADR & Tài liệu T6 ([Mục 3](gate-6-checklist.md#L64-L86)):** Liệt kê `ADR-0001`–`0007`, xác nhận mã **`0008`** trống và khả dụng cho `docs/decisions/0008-general-purpose-self-service-analytics.md`; ghi nhận các link tuyệt đối `file:///` cũ trong `docs/decisions/README.md` + `ADR-0001`–`0003` và header cũ ở [self-service-analytics-generalization.md](../../plans/self-service-analytics-generalization.md#L3).
4. **Checklist & Ma trận ([Mục 4–6](gate-6-checklist.md#L89-L219)):** Dựng 6 prerequisites (`PRE-01`..`06`), **49** requirements (`G0-REQ-01..06`, `G1..G5-REQ-01..07`, `G6-REQ-01..08`), **10** tình huống đại diện (`MP-SCEN-01`..`10`), và **8** ngưỡng/quy tắc nghiệm thu (`G6-GATE-01`..`08`). Không có ô nào tự gán `PASS` hay `DONE`.

---

## 3. Review độc lập (`/requesting-code-review`)

- **Subagent reviewer:** `TypeName="research"`, `Role="Independent G6-G01 Checklist Reviewer"`, [conversation `9a0331d3-76b8-413b-a75c-618eb29a522a`](conversation://9a0331d3-76b8-413b-a75c-618eb29a522a).
- **Minh bạch model:** Yêu cầu ban đầu nêu `carbon med`, tuy nhiên công cụ `invoke_subagent` chỉ hỗ trợ `Model` trong tập `inherit | flash_lite | flash | pro`. Do đó phiên review độc lập đã dùng `Model="pro"` (mức cao nhất khả dụng) ở chế độ strictly read-only, cấm đọc `self_service_holdout_vi.json` và `.env`.
- **Vòng 1 (`With fixes` — 0 Critical, 3 Important, 3 Minor):**
  - *Important #1:* Sửa nhầm lẫn fingerprint `4a7793b4...` kế thừa từ `gate-4-report.md §11.4`, bổ sung `eace22b5...` và `self_service_gate4_variants_vi.json` ở `gate-4-final/`.
  - *Important #2:* Thay `32/32` bằng con số có căn cứ `43/43` link duy nhất trong `gate-5-report.md` (trên tổng `169` file `gate-5-evidence/`) và bổ sung số test `gate5` (`77` trong `backend-r8b-final-gates.log`, `74` trước đó).
  - *Important #3:* Bổ sung đủ các điều kiện G6 còn thiếu ở §5.7/§6.2 (`BA01–BA30` regression-only, `counts lẫn %` từng run + gộp, usable-sample không thay tỷ lệ tổng, tách `requirement/fact verdict` khỏi `turn verdict`, ma trận security `G6-C04`, `deleted source chat`/`stale source`/`account switch`/local candidate URL, `SETUP_AND_OPERATIONS.md`, chống overclaim `"100% không hallucinate"`).
  - *Minor #1–#3:* Bổ sung lệnh verbatim + tóm tắt quan sát/blocker ở §0, run `e0a3bfe2` ở G0, đủ 6 artifact `3821bf16...` ở G2, chi tiết Refactor (`A1`, `E1–E2`, audit), legacy `file:///` ở `ADR-0001..0003`, ghi chú `frontend-verification-review1.json` (248/248) ở `PRE-02`/`G6-GATE-02`, `Data Engineer` ngoài scope, `63 passed` ở `G4-REQ-04`, và `G1` ở `G6-GATE-07`.
- **Vòng 2 (`Ready to merge?: Yes` — 0 Critical, 0 Important, 1 Minor tùy chọn đã xử lý):** Reviewer xác nhận toàn bộ 3 Important + 3 Minor đã được sửa đúng, kiểm lại 180 link (`0` lỗi) và `git diff --check` (`0`). Điểm Minor tùy chọn cuối (gắn chú thích `(worker_error)` cạnh link `90509ca5` ở `G4-REQ-07`) cũng đã được cập nhật ngay sau Vòng 2.

---

## 4. Các Blocker & Điểm trọng tâm chuyển Codex (`G6-C01`)

1. **Đóng băng Candidate & Manifest duy nhất:** Working tree `dirty` (`121 M`, `73 D`, `56 ??` trước G6-G01) qua nhiều đợt sửa G1–G5 + Refactor; cần chốt 1 manifest + hash thống nhất trước khi mở `T1`/`T2`.
2. **Đánh giá độc lập Holdout sau sự cố G5:** `gate-5-report.md` ghi nhận 2 unit test từng vô tình đọc `evals/datasets/self_service_holdout_vi.json`; cần `G6-C01` kiểm tra mức độ lộ và quyết định giữ nguyên hay xoay/bổ sung holdout theo `G6 §3`.
3. **Kiểm toàn vẹn Storage Checkout:** `gate-5-report.md` ghi nhận 1 lần `pytest` trực tiếp từng chạm `data/pending_approvals.sqlite` và `data/checkpoints.sqlite-shm` trong checkout; bảo đảm toàn bộ G6 chạy trên bản sao/volume riêng cô lập.
4. **Khoảng trống External Sign-off & Đồng bộ Report:** G2 thiếu file external Codex approval cho `3821bf16...`; `gate-3-report.md` giữ header cũ dù `gate-3-code-review.md §6` đã `APPROVE`.
5. **Chênh lệch mốc kiểm chứng G4/G5:** G5 sửa 2 file verifier G4 (`pre_execution.py`, `sql_scope.py`) thiếu byte baseline trước C5; các nhóm backend G5 chạy ở nhiều mốc khác nhau; ảnh layout/PDF/zoom G5 chụp trước `R8b`/R9 UTC; rollback mới kiểm ở mức ORM `HEAD`.
6. **Chốt Reviewer độc lập & Narrative Pending:** `review.json` từ G0–G4 vẫn `pending_review`; `K04` còn `not_assessed` ở `DEV-01`/`DEV-05`; cần chốt reviewer độc lập (`PENDING_ASSIGNMENT`) trước `G6-C03`.

---

## 5. Kết quả xác minh cuối sau lần sửa cuối cùng

| Kiểm tra (chỉ đọc) | Kết quả quan sát |
| --- | --- |
| Link check `gate-6-checklist.md` | `TOTAL_LINKS=180 BROKEN_LINKS=0` |
| Link check `gate-6-g01-report.md` | `TOTAL_LINKS=17 BROKEN_LINKS=0` (16 relative links tồn tại trên ổ đĩa + 1 `conversation://` link) |
| Phạm vi thay đổi Git (`git status -uall --short`) | Chỉ thêm đúng 2 file mới (`gate-6-checklist.md`, `gate-6-g01-report.md`); 0 file tracked/dataset/warehouse/output bị sửa |
| `git diff --check` | Exit `0` |
| Secret & Holdout check | `0` API keys/secrets; `0` lần đọc/chạy `self_service_holdout_vi.json` |
