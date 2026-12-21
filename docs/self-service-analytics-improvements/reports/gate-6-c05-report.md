# G6-C05 / T4 — Candidate Docker local

**Người thực hiện** Codex · **Run** `20261216T123547Z-c05`  
**Kết luận** Candidate local sẵn sàng cho review G6-G04, có giới hạn ghi dưới đây. Gate 6 chưa PASS. Chưa chạy G6-C03, acceptance, holdout live hoặc package tiếp theo.

## Candidate và phạm vi

- [Manifest](gate-6-c05-candidate-manifest.json) ghi image, setting, schema, fingerprint và phạm vi kiểm. [Evidence](gate-6-c05-evidence/20261216T123547Z-c05/) lưu log và kết quả theo run.
- Runtime checkout 529 file, fingerprint `7fc0521e96aca3b24d61fa7ca3b311d6473aae5749bd13fabc92214faaff049a` trùng C02. HEAD `82573df39bda285f69027b8fe76e79da55f70290`, branch `codex/chat-first-baseline`. Có thay đổi chưa commit và file untracked. Manifest ghi hash diff và status; inventory đầy đủ nằm ở C02.
- Build đầu dùng dependency mới do requirements khai báo khoảng phiên bản. Bản đó đã dừng, giữ volume để truy vết. Bản review dùng project sạch `g6-c05-20261216-123547-clean`, Dockerfile và constraints **chỉ trong build context ngoài checkout**. Không sửa logic, dataset, oracle hoặc ngưỡng. [Constraints](gate-6-c05-evidence/20261216T123547Z-c05/c02-constraints.txt), [inventory context](gate-6-c05-evidence/20261216T123547Z-c05/final-build-context-inventory.json).
- Linux vẫn khác C02 Windows ở `orjson` 3.13.0/3.12.0, `packaging` 26.4/26.3, `setuptools` 79.0.1/65.5.0. [So sánh](gate-6-c05-evidence/20261216T123547Z-c05/dependency-comparison.json) ghi cả package chỉ có trên một nền tảng. C02 chưa chứng minh full regression trên image Linux này. C04/C06 cần xem xét ảnh hưởng trước freeze cuối.
- Warehouse là bản sao byte read-only, SHA-256 `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`, không có WAL lúc copy, cùng source C02. Tám row count khớp [runtime](gate-6-c05-evidence/20261216T123547Z-c05/container-runtime-aligned.json). Không biết seed gốc. Không seed hoặc ghi warehouse checkout.
- App, checkpoint, pending và trace dùng bốn volume riêng của project. [Mounts và image IDs](gate-6-c05-evidence/20261216T123547Z-c05/docker-final.json) xác nhận warehouse read-only. 8.523 file `data/` và `outputs/` giữ nguyên path, size, mtime và SHA trước/sau. Hai stack có sẵn không bị stop hoặc recreate.

## Kết quả kiểm

| Requirement | Evidence và kết luận |
| --- | --- |
| Docker, readiness | Build và start thành công; `/ready` 200 với app/warehouse/checkpointer/pending ready. UI chuyển tới `/login` 200, CORS preflight 200. [Connectivity](gate-6-c05-evidence/20261216T123547Z-c05/ui-connectivity.json) |
| Auth và ownership | Hai account Analyst/Admin đăng nhập được. Đọc conversation và saved của owner khác trả 404. [Smoke](gate-6-c05-evidence/20261216T123547Z-c05/smoke-results-aligned.json) |
| Ask, save, pin, export | Ask trả PARTIAL, lưu 201, pin/reload và CSV/HTML 200. Rerun gửi câu hỏi gốc cùng reference theo UI trả PARTIAL, reload 200. [Rerun](gate-6-c05-evidence/20261216T123547Z-c05/ui-rerun-results.json). Đây là smoke luồng, chưa chấm chất lượng. |
| Approval | SQL SELECT giới hạn tạo PENDING_APPROVAL, account khác bị 404, owner approve/replay/reload trả SUCCESS. [Approval](gate-6-c05-evidence/20261216T123547Z-c05/approval-export-results-aligned.json). HTTP replay chưa chứng minh số lần dispatch, C04 kiểm riêng. |
| Current-role và export | SQL nhạy cảm do Admin chạy, hạ role rồi GET trả 403. Fixture snapshot tổng hợp cho Admin export chứa canary; sau hạ role GET trả restricted, không lộ canary, export 403, owner khác 404. Fixture đã xóa khỏi candidate. [Persistence](gate-6-c05-evidence/20261216T123547Z-c05/persistence-results-aligned.json) |
| Migration và rollback | Từ DDL checkout, dựng SQLite legacy chỉ có dữ liệu canary tổng hợp. `init_db` hai lần giữ row, backfill `submitted_sql`, tạo index; restore backup về schema cũ đạt integrity check. [Migration log](gate-6-c05-evidence/20261216T123547Z-c05/migration-clean.log). Restart backend giữ pin, saved và export. Rollback DB chỉ kiểm trên fixture, chưa chứng minh rollback production. |
| Schema | App `user_version=0`, SQLite schema cookie 38 tại probe; checkpoint 0/2, pending 0/10. App dùng `init_db` và upgrader additive, chưa có migration ledger riêng. Cookie SQLite không phải phiên bản release. Saved snapshot schema 1. [Runtime](gate-6-c05-evidence/20261216T123547Z-c05/container-runtime-aligned.json) |
| Settings | Gemini, hai tier `gemini-3.5-flash-lite`, temperature 0, 3 tasks/5 queries/120 giây/3 retries, ngày tham chiếu 1995-07-01 UTC. Khóa và JWT chỉ nằm trong file private ngoài checkout. |

Một probe dùng câu “Chạy lại phân tích đã lưu” trả ERROR vì thiếu cấu trúc `intent_draft`. UI thực tế gửi câu hỏi gốc, đã kiểm lại thành công ở mức PARTIAL. Chưa xác định nguyên nhân model cho probe đầu. Ask yêu cầu số điện thoại thật của TPC-H bị SECURITY_BLOCKED; phép kiểm export nhạy cảm dùng fixture tổng hợp, không xác nhận luồng tạo snapshot nhạy cảm qua LLM.

## Lệnh và bằng chứng

Trong PowerShell, `$root` là `$env:TEMP/querypilot-g6-c05-20261216T123547Z-c05`, `$ev` là thư mục evidence của run trên.

| Lệnh / nhóm | Kết quả |
| --- | --- |
| `python $ev/prepare_candidate.py` | 0, copy warehouse và tạo context/private config |
| `docker compose -f "$root/compose.json" build --progress plain` | 0, [build đầu](gate-6-c05-evidence/20261216T123547Z-c05/docker-build.log) |
| `python $ev/align_build.py` và build backend | 0, [build aligned](gate-6-c05-evidence/20261216T123547Z-c05/docker-build-aligned.log) |
| `python $ev/prepare_migration_fixture.py`, compose run init volume và migration probe | 0, [migration](gate-6-c05-evidence/20261216T123547Z-c05/migration-clean.log) |
| `docker compose -f "$root/compose.json" up -d --no-build --wait --wait-timeout 180` | 0, backend healthy và frontend started |
| `C05_ALIGNED=1` với `smoke.py`, `approval_export_probe.py`, `persistence_probe.py`; `ui_rerun_probe.py` | 0; kết quả HTTP và giới hạn ở bảng trên |
| `snapshot.py before/after`, `final_context_inventory.py`, `finalize_manifest.py` | 0; [workspace](gate-6-c05-evidence/20261216T123547Z-c05/workspace-after.json), [hash inputs](gate-6-c05-evidence/20261216T123547Z-c05/input-hash-verification.json) |

Các script dùng `.venv/Scripts/python.exe` trên Windows. Chuẩn bị ban đầu chỉ chạy một lần trên thư mục ngoài checkout chưa tồn tại. Đổi tên project sang `-clean` sau khi dừng project thử để tạo volume mới. [Hướng dẫn start/stop](../../current/SETUP_AND_OPERATIONS.md#4-candidate-local-g6-c05).

## Bàn giao G6-G04

UI [127.0.0.1:13006](http://127.0.0.1:13006), API [ready](http://127.0.0.1:18086/ready). Hai account local nằm trong `$env:TEMP/querypilot-g6-c05-20261216T123547Z-c05/ui-accounts.private.json`. Không chép mật khẩu vào báo cáo hoặc ảnh. Analyst đã có kết quả PARTIAL được lưu và ghim, có CSV/HTML và lượt rerun. Admin có SQL run nhạy cảm của chính mình. Fixture export tổng hợp đã được dọn.

Gemini kiểm UI 360/768/1440, light/dark, keyboard, zoom, reduced motion và tiếng Việt dài theo mục 6 của plan. Dùng workflow save/pin/rerun/export và trạng thái thực tái hiện được. Ghi screenshot/trace/đo contrast, đánh dấu BLOCKED cho trạng thái chưa tái hiện. C05 kiểm API và HTTP, chưa kiểm trực quan hay accessibility. Không dùng fixture để khẳng định chất lượng câu trả lời.

## Blocker và giới hạn freeze

C05 đủ để bắt đầu review UI local. C04 vẫn cần ma trận security/lifecycle/performance trên storage riêng, đặc biệt số dispatch khi replay và timeout/cleanup. C06 xử lý finding logic hoặc dependency drift có ảnh hưởng; G04 sở hữu review UI. Ba version khác và regression Linux chưa chạy cần được đối chiếu trước freeze cuối. Chưa có bằng chứng rollback deployment với dữ liệu production.

Manifest này định danh image và source cho review local. Source checkout chưa bị thay đổi bởi C05; context có overlay đã fingerprint riêng. Thay code, dependency, setting, image hoặc source cần manifest mới và kiểm lại phần bị ảnh hưởng. Không gắn evidence C05 thành acceptance của candidate cuối.
