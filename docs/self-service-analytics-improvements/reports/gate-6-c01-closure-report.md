# G6-C01 — Khép hai đầu vào và bàn giao G6-C02

**16/12/2026 · ĐỦ ĐIỀU KIỆN BÀN GIAO G6-C02 / T1.** C01 và hai việc bổ sung đã hoàn tất ở phạm vi audit/re-review/incident disposition. **C02 chưa chạy; candidate chưa đủ điều kiện acceptance và Gate 6 chưa PASS.**

[G2 final review](gate-2-codex-final-review.md) · [Holdout disposition](gate-6-holdout-disposition.md) · [Manifest bàn giao mới](gate-6-c01-ready-candidate-manifest.json) · [Checklist §9](gate-6-checklist.md#9-khép-c01-và-đầu-vào-c02--codex-16122026) · [Evidence mới](gate-6-c01-evidence/20261216-closure/).

## Hai việc đã xử lý

| Đầu vào | Kết quả |
| --- | --- |
| **F01 — external review G2 thiếu** | Codex trực tiếp re-review R01–R10 trên source/callers hiện tại và G2 T0–T7. **APPROVE scoped G2**, không còn Critical/Important được xác nhận. Không dùng NEEDS CHANGES của snapshot cũ làm verdict hiện tại. 53 backend G2 + 2 approval boundaries + 37 frontend tests đạt; R05 kiểm cả protectedFetch thật với network double và account A→B cùng conversation ID. |
| **F02 — holdout chưa adjudicate** | Truy lại session/tool output G5: lần wrapper mặc định all lúc 2026-12-14 17:04:11 UTC có stage evals **96 passed**; các mốc khác cũng ghi 96 pass, không gán mọi tail/poll là run mới. Hai structural tests lúc đó có AST giống hiện tại; không gọi API/LLM/warehouse execution. Chưa thấy holdout failure dùng để phát triển trong evidence kiểm được. **Giữ bộ frozen, công khai structural exposure**, khép incident disposition để C02 kiểm offline có kiểm soát. Không tự coi file hoàn toàn chưa từng được tiếp cận hoặc quality PASS. |

Không cần sửa logic sản phẩm để đóng hai đầu vào trên. Không thay dataset/oracle/expected/model/budget/rubric, không giao subagent. Khép bằng review có evidence và quyết định sự cố; không đơn thuần đổi nhãn trong checklist.

## Candidate và phạm vi freeze

- Branch `codex/chat-first-baseline`; HEAD `82573df39bda285f69027b8fe76e79da55f70290`, dirty worktree được giữ.
- Runtime content **`9ab0996b988e774c651290a6d936e3b0a3da67f336b11cd35e8221dfcaf8647a`** (528 entries, gồm 238 untracked); Python **`6c640e70cfcd5ed513552f6174c24c0981e97b1d947c30317b0e282c3a229f64`**. Runtime/datasets/source giữ nguyên so snapshot C01; chỉ reports/plan/checklist và evidence audit được cập nhật.
- Manifest mới fingerprint lại trạng thái worktree/docs/settings/dependencies hiện tại, archive các bản tài liệu trước sửa và giữ manifest/index cũ như snapshot lịch sử. Không dùng timestamp hoặc HEAD riêng để định danh candidate.
- Source warehouse vẫn **`c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`**; counts/provenance từ read-only copy C01 còn áp dụng vì bytes/WAL được kiểm không đổi. Không mở/seed/migrate warehouse thật trong lượt này.
- Development hash `7a397a2252e719d773ee469b31312de37f488cb396524628bca0f455efecca02`; holdout `c36be2d569b6b0062ee3283054f36e7018c7d3c68c0ad06551a77e18298bbeb7`. Chỉ stream metadata trước cases để xác nhận cả hai reference **1995-07-01**, cùng expected source; actual prospective runner timezone UTC, provider Gemini, tier1/tier2 `gemini-3.5-flash-lite`, budget 3 task/5 SQL/120 active seconds/3 retry.
- Checkout clock vẫn dynamic theo config; profile eval lấy ngày từ dataset như runner hiện tại, không chỉnh `.env` hay truyền ngày ngầm vào question. G2 tests dùng fake providers/clock controls, không phải benchmark model. Service settings/storage G6 chưa provisioned, vẫn unknown thuộc C05.

Freeze này đủ định danh đầu vào offline C02; không khóa filesystem hoặc ngăn tiến trình khác. Mọi code/test/harness/dataset/oracle/source/WAL/dependency/profile thay đổi sau đó cần manifest mới; C02 phải kiểm drift trước chạy. Raw baseline verdict và narrative pending được giữ nguyên.

## Chỉnh cách hiểu prerequisites

Kết luận **CHƯA ĐỦ** trong report/manifest snapshot 20261215-c01 là lịch sử đúng tại thời điểm F01/F02 chưa khép. Các báo cáo được cập nhật để dẫn tới kết luận mới này; bản gốc trước sửa được lưu trong evidence.

| Mục | Vị trí đúng trong quy trình |
| --- | --- |
| G2 sign-off; incident/holdout disposition; candidate/source/profile và cách cô lập đã xác định | Đầu vào C01 đã xử lý để bàn giao C02. |
| Independent oracle/provenance/mapping, mẫu số, safe commands và toàn backend regression | **C02 chưa thực hiện**; là đầu ra của T1, không dùng sự chưa chạy để bắt C01 phải thực hiện C02. |
| Ruff/frontend type-check/test/build trên candidate thống nhất | G02 sau khi C02 xác minh môi trường/lệnh. 37 tests frontend mới chỉ là scoped G2 review. |
| Full role/lifecycle/performance, Docker/service migration/rollback/UI matrix | C04/C05/G04; chưa đạt, không phải bắt tạo volume/service trước offline C02. |
| Narrative reviewer/rubric, ba lượt demo/holdout, chất lượng final | C03 và các bước acceptance sau prerequisites T1; vẫn pending, chưa được gán PASS. |

G4 provenance sai và các run lỗi bị dọn được ghi như giới hạn lịch sử F04; C02 không được dùng chúng làm đủ mẫu số hoặc cần chạy live bù ngay. F05 không có backup trước sự cố SQLite vẫn là unknown lịch sử; hiện hash/mtime/integrity sạch không hồi tố chứng minh nội dung cũ. C02 dùng temp storage, C05 dùng volume riêng; không migrate/reset checkout để giả định sạch. Links/docs drift thuộc T6.

## Handoff cụ thể cho C02

1. Kiểm manifest mới/source/WAL/dependencies/profile có drift; giữ storage ngoài checkout bằng wrapper hiện tại, không pytest trực tiếp theo cấu hình app thật. Commands/options/cleanup vẫn phải được C02 xác minh.
2. Giữ **đủ test**, gồm hai holdout structural tests. Chúng được định danh trước là offline validation trong worker không có credentials/tracing kế thừa. Capture raw logs riêng, không đưa questions/SQL/answers holdout vào product/model hoặc dùng failure để tuning. Chi tiết và điều kiện mở lại/rotation trong disposition.
3. Kiểm oracle độc lập, mapping DEV-01 comparison/DEV-05 totals/region và provenance/mẫu số; giữ not_assessed/pending cho đến khi có evidence. Không sửa expected theo candidate.
4. Chạy backend/full regression T1 và bàn giao lệnh frontend G02; chưa lấy kết quả scoped review ở đây thay full regression. Nếu sửa harness/code, refreeze trước sử dụng evidence mới.

## Lệnh và xác minh lượt khép

[review-commands.json](gate-6-c01-evidence/20261216-closure/review-commands.json) lưu argv/cwd/time/exit codes; raw logs giữ cả frontend helper config failure trước collection và lần sửa config TEMP chạy 37 pass. Không có product failure bị xóa. Metadata/AST/session/header probes có artifact riêng, không gọi lại holdout test, runner preflight, oracle, provider hoặc acceptance.

[Close-out verification](gate-6-c01-evidence/20261216-closure/closeout-verification.json) và [artifact index](gate-6-c01-evidence/20261216-closure/artifact-index.json) ghi runtime/storage/historical-artifact preservation, links và hashes cuối. Không rebuild graph vì không sửa code; không Docker, commit/reset/clean/stash hoặc xóa volume.

**Kết luận: READY_FOR_G6_C02_ONLY.** Hai thiếu sót đầu vào được khép theo scope/evidence nêu trên; các gate chất lượng acceptance tiếp tục chờ đúng package. User chưa yêu cầu thực thi C02 trong lượt này nên công việc dừng ở bàn giao đã sẵn sàng.
