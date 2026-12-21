# G6-G02 / T1 — Ruff, Frontend Type-Check, Test & Build (Offline Staging)

**Gemini · 16/12/2026 · G6-G02 HOÀN TẤT (COMPLETE), không có drift candidate/storage, sẵn sàng bàn giao Codex review.**  
**Lưu ý nghiệm thu:** G6-G02 hoàn tất **không** đồng nghĩa toàn Gate 6 `PASS` hoặc `acceptance_eligible` (`acceptance_eligible = false`). Live acceptance (`G6-C03`), đánh giá ma trận security/lifecycle/performance (`G6-C04`), Docker candidate & UI matrix (`G6-C05`/`G6-G04`), review độc lập code scorer `g6-c02-v1` và chấm rubric narrative (`K05`) đều chưa thực hiện trong gói việc này.

---

## 1. Thông tin bàn giao (`§7.4`)

| Trường bàn giao | Giá trị xác thực |
| --- | --- |
| **Mã việc / Bước** | `G6-G02 / T1` (Xác minh nền — Ruff & Frontend `type-check` / `test` / `build`) |
| **Người thực hiện chính** | Gemini |
| **Người nhận / Thẩm định** | Codex |
| **Ngày thực hiện (UTC)** | `2026-12-16` |
| **Run ID** | `20261216T091857Z-g02` |
| **Thư mục evidence** | [gate-6-g02-evidence/20261216T091857Z-g02](gate-6-g02-evidence/20261216T091857Z-g02/artifact-index.json) |
| **Manifest candidate đầu vào** | [gate-6-c02-candidate-manifest.json](gate-6-c02-candidate-manifest.json) (SHA-256: `4c0a072c8fc69ef842a33217ca93b501bd2624639a44b826fc699ffd68bfd126`) |
| **Hướng dẫn bàn giao áp dụng** | [gate-6-c02-g02-handoff.md](gate-6-c02-g02-handoff.md) (SHA-256: `5f8b74aa23f85a6e972fe22094247294904ed481168540ae5dd836ca8d4479c4`) |
| **Branch & HEAD** | `codex/chat-first-baseline` @ `82573df39bda285f69027b8fe76e79da55f70290` |
| **Runtime content SHA-256 (tự tính lại)** | `7fc0521e96aca3b24d61fa7ca3b311d6473aae5749bd13fabc92214faaff049a` (`529` entries, `239` untracked) |
| **Python compatible fingerprint (tự tính lại)** | `24ccf53d0163e6b0b2af6b9d0c510abb5bcedc20024e0003b732ad90ca887ce1` |
| **Staging frontend ngoài checkout** | `C:\Users\kinng\AppData\Local\Temp\querypilot-g6-g02-20261216T091857Z-g02\frontend` (giữ nguyên trên ổ đĩa) |
| **Quyết định holdout** | Tuân thủ [gate-6-holdout-disposition.md](gate-6-holdout-disposition.md) (`RETAIN_FROZEN_WITH_DISCLOSED_STRUCTURAL_EXPOSURE`); chỉ kiểm kích thước & SHA-256 (`c36be2d5...`), **0** đọc/parse nội dung hay gọi live/tuning |
| **Runtime tools xác minh** | Python `3.11.9`, Node `v24.16.0`, npm `12.2.1`, Next `15.5.29`, React `18.3.1`, TypeScript `5.9.3`, Vitest `1.6.1`, Vite `5.4.21` |
| **Chính sách thực thi** | Chạy tuần tự; child env allowlist nghiêm ngặt (`CI=true`, `NEXT_TELEMETRY_DISABLED=1`, `PYTHON_DOTENV_DISABLED=1`, `PYTHONDONTWRITEBYTECODE=1`, không kế thừa secrets/tracing/DB URLs); 0 sửa code/config/test/dataset; 0 `npm install/ci`; 0 subagent |

---

## 2. Kiểm tra đầu vào, concurrency và staging ngoài checkout

Toàn bộ log thô của cả lần đầu (Attempt 1) lẫn lần hiệu chỉnh bộ kiểm (Attempt 2) đều được giữ nguyên trong thư mục evidence, không ghi đè hoặc xóa lỗi.

| Bước chuẩn bị | Trạng thái | Exit code | Tóm tắt kết quả thực tế | Bằng chứng / Log |
| --- | :---: | :---: | --- | --- |
| **Entry drift & concurrency (Attempt 1)** | `RECORDED_FALSE_POSITIVE` | `1` | 529 runtime, 1.081 workspace, 73 tracked deletions, 5 datasets, non-secret settings, dependencies, warehouse + 8.523 files `data/`+`outputs/` đều khớp; báo nhầm 4 tiến trình AMD `CNext` (`Radeonsoftware.exe`, `cncmd.exe`, `cmd.exe`, `AMDRSSrcExt.exe`) do khớp chuỗi con `"next"`. | [Attempt 1 log](gate-6-g02-evidence/20261216T091857Z-g02/entry-drift-check.log) · [Process check](gate-6-g02-evidence/20261216T091857Z-g02/process-check-before.json) |
| **Entry drift & concurrency (Attempt 2)** | `PASS` | `0` | Dùng token regex chuẩn cho `"next"`: `concurrent_conflict_detected = false` (289 tiến trình), `drift_count = 0`, `runtime_content_sha256 = 7fc0521e...`, `python_compatible_fingerprint = 24ccf53d...`, `runtime_diff_sha256 = 1442c0a0...`, `tracked_diff_sha256 = 07cb7f54...`, `protected_data_outputs_files = 8523`. | [Attempt 2 JSON](gate-6-g02-evidence/20261216T091857Z-g02/entry-drift-check-attempt2.json) · [Log](gate-6-g02-evidence/20261216T091857Z-g02/entry-drift-check-attempt2.log) · [Cmd](gate-6-g02-evidence/20261216T091857Z-g02/entry-drift-check-attempt2-command.json) |
| **Robocopy frontend source** | `PASS` | `1` | Copy từ `src\frontend` sang staging (`robocopy ... /E /XJ /XD node_modules .next* .vite .turbo .cache /XF .env* *.tsbuildinfo /R:1 /W:1`). Exit code `1` (`< 8`, copy thành công). | [Source log](gate-6-g02-evidence/20261216T091857Z-g02/00a-robocopy-source.log) · [Cmd](gate-6-g02-evidence/20261216T091857Z-g02/00a-robocopy-source-command.json) |
| **Robocopy `node_modules`** | `PASS` | `1` | Copy toàn bộ `src\frontend\node_modules` sang staging (`robocopy ... /E /XJ /XD .vite .cache /R:1 /W:1`). Exit code `1` (`< 8`, copy thành công). | [NM log](gate-6-g02-evidence/20261216T091857Z-g02/00b-robocopy-node-modules.log) · [Cmd](gate-6-g02-evidence/20261216T091857Z-g02/00b-robocopy-node-modules-command.json) |
| **Staging verification (Attempt 1)** | `RECORDED_EXCLUDED_NEXT_CACHE` | `1` | 125/125 file nguồn thực khớp và `node_modules` khớp `29.760` file (`491.212.703` bytes, 0 reparse points); báo thiếu 151 file trong `src/frontend/.next-phase6-clean/*` vốn nằm trong inventory C02 nhưng bị loại trừ chủ đích bởi `/XD .next*`. | [Attempt 1 JSON](gate-6-g02-evidence/20261216T091857Z-g02/staging-verification.json) · [Log](gate-6-g02-evidence/20261216T091857Z-g02/staging-verification.log) |
| **Staging verification (Attempt 2)** | `PASS` | `0` | Xác nhận 125/125 source files trong inventory khớp SHA-256 (loại trừ đúng 1 `.env.example` và 151 `.next-phase6-clean/*`), 126/126 non-excluded files khớp 1-1 với checkout, 0 reparse points, có đủ `tsc.cmd`/`vitest.cmd`/`next.cmd`, 6 package (`next`/`react`/`react-dom`/`typescript`/`vitest`/`vite`) & `node_modules` (`29.760` files, `491.212.703` bytes) khớp tuyệt đối. | [Attempt 2 JSON](gate-6-g02-evidence/20261216T091857Z-g02/staging-verification-attempt2.json) · [Log](gate-6-g02-evidence/20261216T091857Z-g02/staging-verification-attempt2.log) · [Cmd](gate-6-g02-evidence/20261216T091857Z-g02/staging-verification-attempt2-command.json) |

---

## 3. Kết quả chi tiết các lệnh G6-G02

Biến môi trường child process cho cả 4 lệnh chỉ gồm allowlist 14 khóa (`APPDATA`, `CI`, `HOMEDRIVE`, `HOMEPATH`, `LOCALAPPDATA`, `NEXT_TELEMETRY_DISABLED`, `PATH`, `PYTHONDONTWRITEBYTECODE`, `PYTHON_DOTENV_DISABLED`, `SYSTEMROOT`, `TEMP`, `TMP`, `USERPROFILE`, `WINDIR`).

| Bước | Trạng thái | Exit code | Thời gian UTC (Bắt đầu → Kết thúc) | `argv` & `cwd` | Kết quả đo thực tế / Warnings / Lỗi | Ảnh hưởng & Nội dung chuyển Codex | Raw log & SHA-256 |
| --- | :---: | :---: | --- | --- | --- | --- | --- |
| **1. Ruff** | `PASS` | `0` | `2026-12-16T09:23:28.668Z` → `09:23:29.740Z` (`1.062s`) | `["D:\\Text2SQL-AI-Agent\\.venv\\Scripts\\python.exe", "-B", "-m", "ruff", "check", "D:\\Text2SQL-AI-Agent", "--no-cache"]` · `cwd`: `D:\Text2SQL-AI-Agent` | `All checks passed!` — 0 lỗi, 0 warnings. | Không có lỗi lint Python trên toàn checkout hiện hành. | [01-ruff.log](gate-6-g02-evidence/20261216T091857Z-g02/01-ruff.log) (`82b3e6a6...`) · [Cmd](gate-6-g02-evidence/20261216T091857Z-g02/01-ruff-command.json) |
| **2. Frontend `type-check` (Attempt 1)** | `PASS` | `0` | `2026-12-16T09:23:29.742Z` → `09:23:38.415Z` (`8.672s`) | `["C:\\Program Files\\nodejs\\npm.cmd", "--prefix", "C:\\Users\\kinng\\AppData\\Local\\Temp\\querypilot-g6-g02-20261216T091857Z-g02\\frontend", "run", "type-check", "--", "--incremental", "false"]` · `cwd`: `C:\Users\kinng\AppData\Local\Temp\querypilot-g6-g02-20261216T091857Z-g02` | `tsc --noEmit --incremental false` thoát `0`, 0 lỗi TypeScript ngay từ lần đầu (không cần Attempt 2 sau build). | Type-check đạt trên staging sạch không chứa `.next*` hay `*.tsbuildinfo`. | [02-type-check.log](gate-6-g02-evidence/20261216T091857Z-g02/02-type-check.log) (`907b9310...`) · [Cmd](gate-6-g02-evidence/20261216T091857Z-g02/02-type-check-command.json) |
| **3. Frontend `test`** | `PASS` | `0` | `2026-12-16T09:23:38.419Z` → `09:24:13.234Z` (`34.812s`) | `["C:\\Program Files\\nodejs\\npm.cmd", "--prefix", "...\\frontend", "run", "test"]` · `cwd`: `C:\Users\kinng\AppData\Local\Temp\querypilot-g6-g02-20261216T091857Z-g02` | Vitest `v1.6.1`: **46/46 test files passed**, **248/248 tests passed**, 0 failed, 0 skipped (Duration `31.17s`).<br>**2 stderr warnings (non-fatal):** (1) `The CJS build of Vite's Node API is deprecated`; (2) `dashboard-chart.test.tsx`: `The width(0) and height(0) of chart should be greater than 0...`. | Toàn bộ unit/integration frontend tests đạt trên candidate mới nhất. Cảnh báo jsdom chart `width(0)/height(0)` và Vite CJS deprecation giữ nguyên để Codex ghi nhận (không tự sửa code/test trong G02). | [03-test.log](gate-6-g02-evidence/20261216T091857Z-g02/03-test.log) (`cb376948...`) · [Cmd](gate-6-g02-evidence/20261216T091857Z-g02/03-test-command.json) |
| **4. Frontend `build`** | `PASS` | `0` | `2026-12-16T09:24:13.237Z` → `09:24:57.023Z` (`43.782s`) | `["C:\\Program Files\\nodejs\\npm.cmd", "--prefix", "...\\frontend", "run", "build"]` · `cwd`: `C:\Users\kinng\AppData\Local\Temp\querypilot-g6-g02-20261216T091857Z-g02` | Next.js `15.5.29`: `Compiled successfully in 13.6s`, `Generating static pages (14/14)`, 13 routes (`12 ○ Static`, `1 ƒ Dynamic /analyses/[id]`).<br>**Warnings (non-fatal):** `No build cache found` (đúng kỳ vọng trên staging sạch) + **5 ESLint `react-hooks/exhaustive-deps` warnings** tại `analyses/page.tsx:119:6`, `analyses/[id]/page.tsx:187:6`, `overview/page.tsx:151:6`, `sql/page.tsx:106:6`, `ConversationPanel.tsx:65:6`. | Build production thành công, không cài thêm package hay tải mạng. 5 hook warnings chuyển Codex xem xét khi review/triage kỹ thuật (không nằm trong diện failure G02). | [04-build.log](gate-6-g02-evidence/20261216T091857Z-g02/04-build.log) (`f3f72ad5...`) · [Cmd](gate-6-g02-evidence/20261216T091857Z-g02/04-build-command.json) |

Tổng hợp script chạy kiểm tra: [run_g02_checks.py.txt](gate-6-g02-evidence/20261216T091857Z-g02/run_g02_checks.py.txt) · [g02-checks-summary.json](gate-6-g02-evidence/20261216T091857Z-g02/g02-checks-summary.json).

---

## 4. Kiểm tra sau chạy: Cô lập staging, candidate & toàn vẹn storage

| Hạng mục kiểm tra sau chạy | Kết quả thực tế | Bằng chứng |
| --- | --- | --- |
| **Thay đổi trong staging (`node_modules` excluded)** | `189` file tạo mới đều nằm hoàn toàn trong `.next/` (`added_non_next_files: []`, `removed_files: []`, `modified_files: []`). Không thay đổi `next-env.d.ts` hay `tsconfig.json`. | [staging-post-run-diff.json](gate-6-g02-evidence/20261216T091857Z-g02/staging-post-run-diff.json) |
| **Checkout `src/frontend/`** | `608/608` file ngoài `node_modules` không đổi byte/mtime/SHA-256 (`checkout_frontend_unchanged: true`); `6/6` package `node_modules` chính khớp SHA-256. | [post-run-integrity.json](gate-6-g02-evidence/20261216T091857Z-g02/post-run-integrity.json) |
| **Runtime & Workspace fingerprint** | `529/529` runtime entries (`7fc0521e96aca3b24d61fa7ca3b311d6473aae5749bd13fabc92214faaff049a`), `24ccf53d0163e6b0b2af6b9d0c510abb5bcedc20024e0003b732ad90ca887ce1`, `1.081` workspace entries, `73` tracked deletions, `runtime_diff_sha256` & `tracked_diff_sha256` khớp 100% trước chạy và manifest C02 (`drift_count: 0`). | [post-run-integrity.json](gate-6-g02-evidence/20261216T091857Z-g02/post-run-integrity.json) · [Log](gate-6-g02-evidence/20261216T091857Z-g02/post-run-integrity.log) |
| **Warehouse & WAL/SHM** | `data/tpch.duckdb` giữ nguyên `27.799.552` bytes, SHA-256 `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`; `tpch.duckdb-shm`, `tpch.duckdb-wal`, `tpch.duckdb.wal` đều vắng mặt. | [post-run-integrity.json](gate-6-g02-evidence/20261216T091857Z-g02/post-run-integrity.json) |
| **Toàn bộ `data/` & `outputs/`** | `8.523/8.523` file khớp tuyệt đối `path`, `bytes`, `mtime_ns`, `sha256` so với snapshot trước chạy và bản sau chạy của C02. | [checkout-protected-files-before.json](gate-6-g02-evidence/20261216T091857Z-g02/checkout-protected-files-before.json) |
| **Datasets, lockfiles & `graphify-out/`** | `5/5` datasets, `4/4` lock/requirements files và `3/3` file `graphify-out/*` khớp SHA-256 với manifest C02. | [post-run-integrity.json](gate-6-g02-evidence/20261216T091857Z-g02/post-run-integrity.json) |
| **Thư mục TEMP audit C02** | Không thao tác/xóa; kiểm tra chỉ đọc ghi nhận `C:\Users\kinng\AppData\Local\Temp\g6-c02-integrity-lwvhhyra` không tồn tại trên đĩa tại thời điểm hậu kiểm (`c02_blocked_temp_dir_exists: false`). | [post-run-integrity.json](gate-6-g02-evidence/20261216T091857Z-g02/post-run-integrity.json) |
| **Close-out & Secret scan** | Bảo toàn nguyên byte `gate-6-checklist.md` §0–10 (`gate-6-checklist-before-g02.txt`), mọi JSON parse hợp lệ, 0 link hỏng, **0** secret match trên toàn bộ evidence/report/checklist. | [closeout-verification.json](gate-6-g02-evidence/20261216T091857Z-g02/closeout-verification.json) · [artifact-index.json](gate-6-g02-evidence/20261216T091857Z-g02/artifact-index.json) |

---

## 5. Kết luận & Nội dung bàn giao Codex review

1. **Kết luận gói `G6-G02 / T1`:** **HOÀN TẤT (COMPLETE)**, không bị `BLOCKED`. Cả 4 kiểm tra theo hướng dẫn bàn giao (`ruff`, `tsc --noEmit --incremental false`, `vitest run` 46/46 files — 248/248 tests, `next build` 13 routes / 14 static pages) đều đạt `exit_code = 0` trên cùng candidate C02 (`7fc0521e...`) với môi trường cô lập hoàn toàn ngoài checkout.
2. **Tình trạng candidate & storage:** **Không có drift** (`drift_count = 0`) trước và sau khi chạy trên toàn bộ 529 runtime entries, 1.081 workspace entries, 5 datasets, warehouse `data/tpch.duckdb` (không WAL/SHM) và 8.523 tệp `data/` + `outputs/`.
3. **Điểm lưu ý chuyển Codex xem xét (non-blocking trong G02):**
   - **5 ESLint `react-hooks/exhaustive-deps` warnings** khi `next build` (`analyses/page.tsx`, `analyses/[id]/page.tsx`, `overview/page.tsx`, `sql/page.tsx`, `ConversationPanel.tsx`) và **2 stderr warnings** trong `vitest run` (`Vite CJS Node API deprecated`, `dashboard-chart.test.tsx` `width(0)/height(0)`).
   - **2 lần chạy đầu có mã lỗi `1` của script kiểm tra (đều được giữ nguyên log):** (a) `entry-drift-check` Attempt 1 khớp nhầm chuỗi `"next"` vào tiến trình `CNext` của AMD Radeon; (b) `staging-verification` Attempt 1 báo thiếu 151 tệp cache `.next-phase6-clean/*` trong inventory C02 vì `robocopy` đã loại trừ đúng `/XD .next*` theo hướng dẫn C02. Cả hai đều được xác minh lại bằng Attempt 2 exit `0`.
   - **Phạm vi còn lại của Gate 6:** Toàn bộ `G6-C03` (live development/demo & holdout, chốt reviewer độc lập & chấm rubric 5 chiều), `G6-C04` (ma trận security/lifecycle/performance), `G6-C05`/`G6-G04` (Docker candidate & UI review), review code độc lập scorer `g6-c02-v1`, và `G6-G06`/`G6-C07` (docs/ADR-0008/report tổng) **chưa thực hiện**. G02 đạt không cấu thành `Gate 6 PASS` hay `acceptance_eligible`.
