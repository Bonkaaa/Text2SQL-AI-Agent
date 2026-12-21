# G6-C02 → G6-G02: lệnh và môi trường bàn giao

Codex, 16/12/2026. **Đây là hướng dẫn cho package sau; C02 chưa chạy type-check/test/build G02.** Chỉ chạy khi được giao G02. Dùng [manifest C02](gate-6-c02-candidate-manifest.json) và [report](gate-6-c02-report.md); không dùng manifest C01 cho scorer đã đổi. Không chạy cùng lúc wrapper, runner, hoặc thao tác cập nhật source/storage/graph. Không live, Docker, cài dependencies, tự sửa logic, expected output hoặc bỏ test.

CLI đã kiểm bằng `--help`, package scripts và config thực: Node 24.16.0, npm 12.2.1, Next installed/lock 15.5.29, Vitest 1.6.0. `type-check = tsc --noEmit`, `test = vitest run`, `build = next build`. Next không có `distDir` override trong config hiện tại. `tsconfig` bật incremental; dùng `--incremental false` để không tạo cache. G02 vẫn chạy đủ cả ba lệnh, không dùng kết quả frontend hẹp C01 thay full suite. [CLI evidence](gate-6-c02-evidence/20261216-c02/g02-cli-verification.json).

## Kiểm đầu vào và chuẩn bị

1. So từng path/bytes/SHA-256 trong `candidate-content-inventory.json` được manifest C02 dẫn với checkout, gồm file untracked và file tracked đã xóa. So dependencies, source/WAL, dataset, HEAD/diff và settings với manifest; ghi thời gian/exit code. Nếu drift, dừng để Codex refreeze, không tự coi HEAD giống nhau là đủ. Docs/evidence G02 có thể thêm vào prefix audit riêng; không sửa frozen inputs.
2. Tạo thư mục ngoài checkout, ví dụ `$g02Root = Join-Path ([IO.Path]::GetTempPath()) ('querypilot-g6-g02-' + [guid]::NewGuid())`. Giữ lại đường dẫn trong report, không tự xóa khi lỗi. Log ở `docs/self-service-analytics-improvements/reports/gate-6-g02-evidence/<run-id>` mới, không overwrite.
3. Copy frontend thực (gồm untracked source) và **toàn bộ node_modules đã cài** sang `$g02Root/frontend`. Không junction/symlink node_modules quay về checkout, không `npm install/ci`. Không mang `.env`, `.env.local`, `.next*`, `.vite`, `.turbo`, `.cache`, `*.tsbuildinfo` hoặc các build cũ. Dùng native PowerShell copy có lọc các tên trên, hoặc hai lần robocopy bên dưới. Kiểm copy source/package/lock/dependency package versions/hash tương ứng với manifest. Copy lỗi hoặc junction bị bỏ qua làm thiếu package: báo BLOCKED, không cài/thay version để đi tiếp.

```powershell
# Hai lệnh chỉ copy, không mirror/purge; robocopy exit 0..7 = thành công, >=8 = lỗi.
robocopy D:\Text2SQL-AI-Agent\src\frontend "$g02Root\frontend" /E /XJ /XD node_modules .next* .vite .turbo .cache /XF .env* *.tsbuildinfo /R:1 /W:1
robocopy D:\Text2SQL-AI-Agent\src\frontend\node_modules "$g02Root\frontend\node_modules" /E /XJ /XD .vite .cache /R:1 /W:1
```

Đây là copy staging, chưa được thực thi trong C02. `node_modules/.bin` Windows wrappers phải có trong bản copy. Config Vitest giữ nguyên plugins/setup/alias, không tạo config thay thế hay giới hạn test file. Mọi cache/build/Next-generated changes được giữ ở bản copy và ghi lại, không chép ngược về source.

## Chạy tuần tự, giữ mọi log và mã lỗi

Chạy từ PowerShell child với environment allowlist Windows (`PATH`, `SYSTEMROOT`, `WINDIR`, `TEMP`, `TMP`, `USERPROFILE`, `APPDATA`, `LOCALAPPDATA`, `HOMEDRIVE`, `HOMEPATH`), không kế thừa provider credentials, tracing hoặc app/database URLs. Thêm `CI=true`, `NEXT_TELEMETRY_DISABLED=1`, `PYTHON_DOTENV_DISABLED=1`, `PYTHONDONTWRITEBYTECODE=1`; frontend không có file dotenv. Không đặt secrets trong lệnh/log. Dùng npm Windows shim `npm.cmd`; không gọi backend hay API service.

```powershell
# Lưu riêng stdout+stderr, start/end UTC, argv, cwd, exit code cho từng bước.
D:\Text2SQL-AI-Agent\.venv\Scripts\python.exe -B -m ruff check D:\Text2SQL-AI-Agent --no-cache
npm.cmd --prefix "$g02Root\frontend" run type-check -- --incremental false
npm.cmd --prefix "$g02Root\frontend" run test
npm.cmd --prefix "$g02Root\frontend" run build
```

Ruff chạy read-only trên checkout; frontend chạy trên bản copy ngoài checkout với dependencies hiện có. Không retry tự động che failure; log failed run giữ nguyên và retry có run ID mới. Không `--passWithNoTests`, `--exclude`, `.only`, sửa timeout/budget/rubric hoặc tắt kiểm tra type/lint để đạt. Nếu Next yêu cầu cài package, resolve network/package lỗi hoặc generated config đổi behavior, giữ failure và chuyển Codex.

Sau chạy, rehash frozen inputs và toàn bộ `data/`, `outputs/` gồm WAL/SHM; source fingerprint/counts phải khớp. Ghi số test/files thực, warnings, lỗi và hash logs; không gọi build/HTTP success là quality PASS. Nếu generated Next types chưa có làm type-check lỗi, giữ lần lỗi, chạy build theo lịch, rồi type-check lại có log riêng trên cùng staging; không bỏ lần lỗi. Không chạy acceptance hoặc chuyển C03. G02 bàn giao Codex review kết quả trước bước tiếp theo.
