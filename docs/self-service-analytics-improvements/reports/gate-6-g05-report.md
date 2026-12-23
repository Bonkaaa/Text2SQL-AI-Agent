# G6-G05 / T5 — Sửa lỗi UI (`F-G04-02` & `F-G04-09`) và Bàn giao Review

> **Trạng thái:** `READY_FOR_CODEX_INTEGRATION` — Đã hoàn tất sửa 2 finding UI theo đúng phạm vi được giao, kiểm thử component + build + trình duyệt thật trên instance cô lập, và được subagent code review phê duyệt (`Ready to merge? Yes`). **Chưa refreeze candidate, chưa chạy acceptance live, Gate 6 chưa PASS.**

- **Run ID G05:** `20261217T033814Z-g05`
- **Candidate đầu vào:** `20261217T030849Z-c06-post-review-bfb17a8f7551` (Runtime SHA-256: `bfb17a8f7551d132e4a7d08dd54f43eef3e13aa5771b6dcfe6d9988664c1903c`, [Manifest đầu vào](gate-6-c06-post-review-candidate-manifest.json))
- **Git Branch & HEAD:** `codex/chat-first-baseline` @ `82573df39bda285f69027b8fe76e79da55f70290`
- **Thư mục Evidence:** [gate-6-g05-evidence/20261217T033814Z-g05/](gate-6-g05-evidence/20261217T033814Z-g05/) · [Chỉ mục SHA-256](gate-6-g05-evidence/20261217T033814Z-g05/evidence-index.json)

---

## 1. Candidate Đầu vào & Hash Trước/Sau từng Tệp

| Tệp tin | Vai trò | SHA-256 Trước (`baseline-hashes.json`) | SHA-256 Sau (`post-edit-hashes.json`) | Thay đổi |
| --- | --- | --- | --- | --- |
| [`src/frontend/components/layout/AppSidebar.tsx`](../../../src/frontend/components/layout/AppSidebar.tsx) | Sản phẩm (`F-G04-02`) | `56ade4d819a7bb26cd76d1cb5340c6a8fb39141c3b97aba33d9ffe7725a77a63` | `59c98d2e6bd72d176354097d3d54530afe43b86c7f6fa473ccfa8858383ec3f3` | Sửa `SidebarProfile` L226–255 (`12285` → `12190` B) |
| [`src/frontend/app/(auth)/login/page.tsx`](../../../src/frontend/app/%28auth%29/login/page.tsx) | Sản phẩm (`F-G04-09`) | `cc3c80db8b98534015e0264a2dfaf702ddc5143279d4a297472906812d9629bb` | `3237847c2715654e76da34fe7028b65bb0e966406729f1552d1e082d562ae0b9` | Sửa token màu panel tối L141, L163, L176 (`13366` → `13374` B) |
| [`src/frontend/components/layout/__tests__/AppSidebar.test.tsx`](../../../src/frontend/components/layout/__tests__/AppSidebar.test.tsx) | Test frontend (`F-G04-02`) | `00d04eb3c5272c59d7201f660aab40359392aa8c57042d9e0376a6c8820369c6` | `82f32a7da4a42199d18f8df22201759b022e8a99f2691d12653dff5e617621dc` | Thêm 4 ca test + `preventDefault` mock (`2664` → `6287` B; file untracked) |
| [`src/frontend/app/(auth)/login/__tests__/login.test.tsx`](../../../src/frontend/app/%28auth%29/login/__tests__/login.test.tsx) | Test frontend (`F-G04-09`) | `8dffc13cb1a74fc310c82a2ce9bb2ca5117f3609d41b64ecf595667656fccb62` | `0c3bba6978481bc4817da6a0bee0b178ff0da3aeb1f562be115cb9e792579ee7` | Thêm 1 ca guard token & form (`3040` → `3812` B) |
| [`data/tpch.duckdb`](../../../data/tpch.duckdb) | Warehouse gốc | `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` | `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` | Không đổi |
| [Candidate manifest C06](gate-6-c06-post-review-candidate-manifest.json) | Manifest đầu vào | `d6dc4acdd4c1af47454f728b470e281713410404d89c4032876d646df608abee` | `d6dc4acdd4c1af47454f728b470e281713410404d89c4032876d646df608abee` | Không đổi (không tự cập nhật manifest chính) |

---

## 2. Finding → Thay đổi → Test → Evidence → Verdict

> **Tách bạch nguồn kiểm chứng:**
> - **Browser thật (isolated D: build):** Backend copy tại `127.0.0.1:18095` + Next.js production build (`next start`) tại `127.0.0.1:13015` trên `D:\Gemini-G05-Storage\20261217T033814Z-g05\`, điều khiển bởi Chrome `159.0.8154.107` qua CDP với tài khoản tổng hợp đăng ký qua API thật `/api/v1/auth/register`.
> - **Component test:** Vitest + React Testing Library (`jsdom`), sử dụng mock `next/navigation`, `next/link`, `useAuth` (không đánh giá responsive media query CSS hay kích hoạt click mặc định từ `Enter`/`Space` trên nút native — hai phần này được chứng minh bằng Chrome thật ở trên).

| Finding (Gate sở hữu) | Thay đổi đã thực hiện | Test & Kiểm chứng | Evidence trực tiếp | Verdict |
| --- | --- | --- | --- | --- |
| **`F-G04-02`** (High · G5) — Ở `360px` trên các trang ngoài `/workspace`, nút menu tài khoản bị ẩn (`hidden md:block`), người dùng không mở được Preferences/Đăng xuất. | Hợp nhất nút trong `SidebarProfile` ([`AppSidebar.tsx#L226-L255`](../../../src/frontend/components/layout/AppSidebar.tsx#L226-L255)) thành **1** `<button type="button">` duy nhất giữ `aria-label={t("nav.accountMenu")}`, `aria-expanded={profileOpen}`, `aria-controls="app-sidebar-profile-menu"`, `title={user.name}`. Mobile & collapsed hiển thị `34×34px` quanh avatar `<span>`, desktop expanded mở rộng `md:w-full` kèm `<MoreHorizontal aria-hidden="true" />`. Không thêm dialog, Escape hoặc focus trap. | **Component (jsdom):** 6/6 tests trong `AppSidebar.test.tsx` pass (`/overview`, `/analyses`, `/sql`, collapsed sidebar, `aria-expanded`, `aria-controls`, focus trigger, thứ tự DOM `Tùy chọn` → `Đăng xuất`, `logout()` + `router.push("/login")`).<br>**Browser thật (Chrome CDP):** Trên cả 6 trang (`/overview`, `/analyses`, `/sql`, `/history`, `/data-sources`, `/settings`) × `360/768/1440` × Light/Dark (`36/36` ô): `acctBtnVisible=true` (`34×34` tại `360px`), `0` tràn ngang (`scrollWidth === innerWidth`). Ở `360×800` Light & Dark trên `/overview`: mở/đóng menu bằng chuột, `Enter` & `Space` giữ focus ở nút trigger, `Tab` đi qua `Tùy chọn` (`/settings`) rồi `Đăng xuất`, click `Tùy chọn` điều hướng `/settings` và đóng menu, click `Đăng xuất` từ `/sql` chuyển về `/login` và xóa token, contrast menu mở `0` lỗi (`min 5.37:1` Light / `5.99:1` Dark). Desktop `1440px` thu gọn sidebar vẫn mở menu tài khoản bình thường. | [after-browser.json](gate-6-g05-evidence/20261217T033814Z-g05/logs/after-browser.json) · [before-browser.json](gate-6-g05-evidence/20261217T033814Z-g05/logs/before-browser.json) · [02-test-targeted.log](gate-6-g05-evidence/20261217T033814Z-g05/logs/02-test-targeted.log) · [overview-360-light-menu-open.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/overview-360-light-menu-open.png) | **FIXED_IN_G05_SCOPE** *(chờ Codex tích hợp & refreeze)* |
| **`F-G04-09`** (Low · G5) — Panel trái tối `bg-slate-950` trên `/login` có `"DuckDB"` (`text-emerald` = `3.19:1`) và `"TPC-H"` (`text-slate-500` = `4.07:1`) dưới ngưỡng `4.5:1`. | Cập nhật 3 token màu trên panel tối cố định tại [`login/page.tsx`](../../../src/frontend/app/%28auth%29/login/page.tsx#L141-L176): chấm pulse `bg-emerald` → `bg-emerald-400` (`L141`), `"DuckDB"` `text-emerald` → `text-emerald-400` (`L163`), `"TPC-H"` `text-slate-500` → `text-slate-400` (`L176`). Giữ nguyên theme, bố cục, validation và auth. | **Component (jsdom):** 6/6 tests trong `login.test.tsx` pass (kiểm class token `text-emerald-400`/`text-slate-400`, form required, register redirect, lỗi `401`/offline).<br>**Browser thật (Chrome CDP):** Đo `computed-alpha-composite-wcag21` trên `/login` `1440×900` Light & Dark (`19` phần tử/theme): `0/38` lỗi (`min 5.00:1` Light, `6.83:1` Dark); `"DuckDB"` đạt `9.83:1` (`#34d399` trên `#0a1022`), `"TPC-H"` đạt `7.55:1` (`#94a3b8` trên `#070d1f`). Kiểm responsive `360/768/1440` (`0` tràn), sai mật khẩu giữ `/login` và hiện `role="alert"`, `Tab` qua `email` → `password` → `submit`, đăng nhập thành công chuyển `/workspace`. | [contrast-after.json](gate-6-g05-evidence/20261217T033814Z-g05/logs/contrast-after.json) · [contrast-before.json](gate-6-g05-evidence/20261217T033814Z-g05/logs/contrast-before.json) · [after-browser.json](gate-6-g05-evidence/20261217T033814Z-g05/logs/after-browser.json) · [login-1440-light.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/login-1440-light.png) | **FIXED_IN_G05_SCOPE** *(chờ Codex tích hợp & refreeze)* |

---

## 3. Tóm tắt Diff Giới hạn Phạm vi

- Không chỉnh sửa `package.json`, lockfile, `globals.css`, `tailwind.config.ts`, backend, API, RBAC, approval, KPI/chart hay manifest lịch sử.
- File patch tracked: [git-diff-g05.patch](gate-6-g05-evidence/20261217T033814Z-g05/git-diff-g05.patch) *(lưu ý: `git diff` so với `HEAD` `82573df` còn bao gồm các sửa đổi trước đó từ G0–C06 trong cùng 2 file sản phẩm; `AppSidebar.test.tsx` là file untracked `??` nên nằm ngoài `git diff` nhưng được băm SHA-256 trước/sau đầy đủ)*.
- Delta G05 thuần túy:
  1. `AppSidebar.tsx` (`L226–L255`): hợp nhất 2 nhánh nút/div trong `SidebarProfile` thành 1 `<button>` responsive, đổi `<div>` bên trong `<button>` thành `<span>`, thêm `aria-hidden="true"` trên `MoreHorizontal`.
  2. `login/page.tsx` (`L141`, `L163`, `L176`): đổi `bg-emerald` → `bg-emerald-400`, `text-emerald` → `text-emerald-400`, `text-slate-500` → `text-slate-400`.
  3. `AppSidebar.test.tsx`: thêm `e.preventDefault()` trong mock `next/link` để giữ `onClick` đóng menu mà không phát sinh lỗi điều hướng jsdom, thêm 4 ca test mới.
  4. `login.test.tsx`: thêm 1 ca test guard class token và form controls.

---

## 4. Phép đo Contrast WCAG 2.1 Thực (Trước vs Sau)

Phương pháp: `computed-alpha-composite-wcag21` trên Chrome `159.0.8154.107` thật (`1440×900` cho `/login`, `360×800` cho `/overview` menu mở), ngưỡng chữ nhỏ `>= 4.5:1`.

| Trang / Phần tử | Theme | Trước (`fg` trên `bg` → tỷ lệ) | Sau (`fg` trên `bg` → tỷ lệ) | Đạt `>= 4.5:1` |
| --- | --- | --- | --- | --- |
| `/login` — `"DuckDB"` (`span.text-xl.font-extrabold.font-mono`) | Light | `#11724f` (`rgb(17, 114, 79)`) trên `#0a1022` → **`3.19:1` (FAIL)** | `#34d399` (`rgb(52, 211, 153)`) trên `#0a1022` → **`9.83:1`** | **PASS** |
| `/login` — `"DuckDB"` (`span.text-xl.font-extrabold.font-mono`) | Dark | `#50d6a0` (`rgb(80, 214, 160)`) trên `#0a1022` → `10.17:1` | `#34d399` (`rgb(52, 211, 153)`) trên `#0a1022` → **`9.83:1`** | **PASS** |
| `/login` — `"TPC-H"` (`span.font-mono.text-[10px]`) | Light | `#64748b` (`rgb(100, 116, 139)`) trên `#070d1f` → **`4.07:1` (FAIL)** | `#94a3b8` (`rgb(148, 163, 184)`) trên `#070d1f` → **`7.55:1`** | **PASS** |
| `/login` — `"TPC-H"` (`span.font-mono.text-[10px]`) | Dark | `#64748b` (`rgb(100, 116, 139)`) trên `#070d1f` → **`4.07:1` (FAIL)** | `#94a3b8` (`rgb(148, 163, 184)`) trên `#070d1f` → **`7.55:1`** | **PASS** |
| `/login` — Tổng 19 phần tử/theme | Light / Dark | `2` FAIL (Light) / `1` FAIL (Dark) | `0` FAIL (Light min `5.00:1`, Dark min `6.83:1`) | **PASS** |
| `/overview(menu-open)` — Avatar `"GA"`, `"Tùy chọn"`, `"Đăng xuất"` | Light | *(Nút bị ẩn ở 360px)* | `"GA"` `6.09:1`, `"Tùy chọn"` `16.27:1`, `"Đăng xuất"` `6.00:1` (`0/21` lỗi) | **PASS** |
| `/overview(menu-open)` — Avatar `"GA"`, `"Tùy chọn"`, `"Đăng xuất"` | Dark | *(Nút bị ẩn ở 360px)* | `"GA"` `6.09:1`, `"Tùy chọn"` `15.03:1`, `"Đăng xuất"` `7.21:1` (`0/21` lỗi) | **PASS** |

---

## 5. Ảnh chụp Trước/Sau trên Browser Thật

Toàn bộ ảnh chụp từ instance cô lập `http://127.0.0.1:13015` (không dùng UI C05 cũ):

| Kịch bản | URL | Viewport / Theme | Trước (Baseline) | Sau (G05) | Quan sát chính |
| --- | --- | --- | --- | --- | --- |
| Panel tối `/login` | `/login` | `1440×900` Light | [before/login-1440-light.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/before/login-1440-light.png) | [after/login-1440-light.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/login-1440-light.png) | `DuckDB` & `TPC-H` đọc rõ, giữ bố cục & theme |
| Panel tối `/login` | `/login` | `1440×900` Dark | [before/login-1440-dark.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/before/login-1440-dark.png) | [after/login-1440-dark.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/login-1440-dark.png) | `TPC-H` sáng rõ (`7.55:1`), 0 lỗi |
| Mobile `/overview` đóng | `/overview` | `360×800` Light | [before/overview-360-light.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/before/overview-360-light.png) | [after/overview-360-light.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/overview-360-light.png) | Trước: thiếu nút; Sau: hiện nút `GA` ở đáy sidebar |
| Mobile `/overview` đóng | `/overview` | `360×800` Dark | [before/overview-360-dark.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/before/overview-360-dark.png) | [after/overview-360-dark.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/overview-360-dark.png) | Trước: thiếu nút; Sau: hiện nút `GA`, 0 tràn |
| Mobile `/overview` mở menu | `/overview` | `360×800` Light | — | [after/overview-360-light-menu-open.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/overview-360-light-menu-open.png) | Menu (`12..204px`) gọn trong 360px, đủ `Tùy chọn` & `Đăng xuất` |
| Mobile `/overview` mở menu | `/overview` | `360×800` Dark | — | [after/overview-360-dark-menu-open.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/overview-360-dark-menu-open.png) | Menu dark rõ nét, không che điều hướng |
| Mobile `/analyses` | `/analyses` | `360×800` Light / Dark | [light](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/before/analyses-360-light.png) · [dark](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/before/analyses-360-dark.png) | [light](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/analyses-360-light.png) · [dark](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/analyses-360-dark.png) | Nút `GA` hiển thị đầy đủ trên `/analyses` |
| Tablet & Desktop `/overview` | `/overview` | `768×1024` & `1440×900` Light/Dark | — | [768L](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/overview-768-light.png) · [768D](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/overview-768-dark.png) · [1440L](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/overview-1440-light.png) · [1440D](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/overview-1440-dark.png) | Nút tài khoản đầy đủ tên/vai trò + `...`, 0 tràn |
| Sau khi Sign out ở 360px | `/sql` → `/login` | `360×800` Light | — | [after/post-signout-login-360-light.png](gate-6-g05-evidence/20261217T033814Z-g05/screenshots/after/post-signout-login-360-light.png) | Về `/login` sạch, token đã xóa |

---

## 6. Lệnh Thực thi, Exit Code & Kết quả

| Lệnh | Exit code | Kết quả | Log |
| --- | :---: | --- | --- |
| `docker info` | `1` | Docker Desktop daemon không kết nối được; giữ nguyên không đụng C05 (`13006`/`18086` không active). | [docker-check.log](gate-6-g05-evidence/20261217T033814Z-g05/logs/docker-check.log) · [env-check.json](gate-6-g05-evidence/20261217T033814Z-g05/logs/env-check.json) |
| `.venv\Scripts\python.exe D:\Gemini-G05-Storage\20261217T033814Z-g05\run_browser_verify.py --mode before` | `0` | Tái hiện baseline `F-G04-02` + `F-G04-09` trên Chrome thật. | [browser-before-cmd.log](gate-6-g05-evidence/20261217T033814Z-g05/logs/browser-before-cmd.log) |
| `npm --prefix src/frontend run type-check` | `0` | 0 lỗi TypeScript *(lần 1 trước sửa mock cũng exit 0)*. | [01-type-check.log](gate-6-g05-evidence/20261217T033814Z-g05/logs/01-type-check.log) |
| `npm --prefix src/frontend run test -- components/layout/__tests__/AppSidebar.test.tsx "app/(auth)/login/__tests__/login.test.tsx"` | `0` | `2/2` files, `12/12` tests pass *(lần 1 cũng exit 0 nhưng có stderr jsdom navigation trước khi thêm `e.preventDefault()`)*. | [02-test-targeted.log](gate-6-g05-evidence/20261217T033814Z-g05/logs/02-test-targeted.log) |
| `npm --prefix src/frontend run test` | `0` | `47/47` files, `261/261` tests pass, 0 failed, 0 skipped. | [03-test-full.log](gate-6-g05-evidence/20261217T033814Z-g05/logs/03-test-full.log) |
| `npm --prefix src/frontend run build` | `0` | Next.js `15.5.29` build thành công. | [04-build.log](gate-6-g05-evidence/20261217T033814Z-g05/logs/04-build.log) |
| `.venv\Scripts\python.exe D:\Gemini-G05-Storage\20261217T033814Z-g05\run_browser_verify.py --mode after` | `0` | Xác nhận tất cả ca browser + contrast, 0 console/page errors. | [browser-after-cmd.log](gate-6-g05-evidence/20261217T033814Z-g05/logs/browser-after-cmd.log) |
| `graphify update .` | `0` | Cập nhật code graph AST sau khi sửa code. | [05-graphify-update.log](gate-6-g05-evidence/20261217T033814Z-g05/logs/05-graphify-update.log) |
| Subagent `g05-code-reviewer` (`/requesting-code-review`) | `0` | `Ready to merge? Yes` (0 Critical, 0 Important; 3 Minor không chặn). | [code-review-rounds.md](gate-6-g05-evidence/20261217T033814Z-g05/logs/code-review-rounds.md) |

---

## 7. Code Review Subagent & Điểm Minor Chuyển Codex Lưu ý

- **Kết quả review:** Subagent đọc-chỉ `g05-code-reviewer` (`ab3d67bb-c6fc-4f94-a1ad-b081d4ea12e7`) phê duyệt **`Ready to merge? Yes`** (`0` Critical, `0` Important).
- **Minh bạch model review:** Người dùng yêu cầu `carbon med`, tuy nhiên schema `invoke_subagent` chỉ hỗ trợ `inherit | flash_lite | flash | pro` (không có lựa chọn `carbon med`), nên đã dùng `Model: "pro"`.
- **3 điểm Minor ngoài phạm vi sửa G05 chuyển Codex cân nhắc nếu dọn tiếp:**
  1. `AppSidebar.tsx#L235`: `aria-label={t("nav.accountMenu")}` giữ nguyên theo điều kiện Handoff G05, nên trên desktop không đọc `user.name` (trade-off WCAG 2.5.3 Label in Name).
  2. `AppSidebar.tsx#L206-L211`: `initials` trả chuỗi rỗng nếu `user.name` rỗng/chỉ khoảng trắng (như `guest` fallback).
  3. `AppSidebar.tsx#L49`: `<aside>` dùng `h-screen` bên trong shell `h-dvh overflow-hidden` của `(app)/layout.tsx`.

---

## 8. Các Ca `BLOCKED` / `UNKNOWN` & Bàn giao Codex

1. **Docker & Full Linux Regression (`BLOCKED`):** `docker info` trả exit `1` (daemon không chạy), nên không kiểm tra được container C05 hay chạy lại full Linux pytest trên candidate này. Stack/volume C05 được giữ nguyên hoàn toàn.
2. **Backend/API/Acceptance chưa thuộc G05 (`NOT_RUN`):** Không chạy `G6-C03`, `G6-G03`, `G6-G06`, `G6-C07`, live acceptance hay holdout; không sửa `gate-6-c06-post-review-candidate-manifest.json`.
3. **Bàn giao cho Codex:** Tích hợp 4 file đã sửa của G05 vào candidate C06 mới nhất, đối chiếu/refreeze manifest candidate mới, chạy lại kiểm định trên Linux/Docker khi daemon phục hồi, và điều phối các bước tiếp theo. **Gate 6 chưa PASS.**
