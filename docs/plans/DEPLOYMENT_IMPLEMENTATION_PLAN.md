# Kế hoạch triển khai Text-to-SQL theo hai release

> **Ràng buộc ngân sách mới — 0 đồng cho dịch vụ.** Tạm dừng triển khai cấu hình Render trả phí, Persistent Disk, S3 và model có tính phí trong các bước bên dưới. Chưa có tài nguyên cloud nào được tạo trong phiên này. Cần chọn lại cách host backend miễn phí trước khi tiếp tục bước 1. Giữ yêu cầu SQLite bền vững, bản sao TPC-H local và SSE. Các hướng đang xem xét gồm máy local qua Tailscale Funnel hoặc VM Oracle Always Free nếu đăng ký và cấp phát được. Phần setup Render phía dưới là phương án cũ, chưa được thay thế bằng hướng dẫn miễn phí.

Render Free không có persistent disk và mất thay đổi file sau restart, redeploy hoặc sleep. Cloudflare Quick Tunnel không hỗ trợ SSE nên không đáp ứng luồng tiến trình hiện tại. Oracle thường yêu cầu thẻ để xác minh và tài nguyên phụ thuộc khả năng cấp phát. Nếu dùng Gemini Free Tier, chỉ chọn model và quota miễn phí của tài khoản, giữ billing tắt. Tham khảo [Render Free](https://render.com/docs/free), [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), [Oracle Free Tier](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm), [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel), [Tailscale Personal](https://tailscale.com/pricing) và [Gemini billing](https://aistudio.google.com/docs/billing).

**Ưu tiên hiện tại là Release 1.** Đưa bản demo lên Vercel và Render với SQLite và DuckDB, kiểm tra độ ổn định trên staging rồi mới mở production. Mốc đối chiếu mã nguồn là `70d16f3`. Các ô bên dưới ghi việc cần làm và bằng chứng cần thu thập.

| Release | Phạm vi | Khi nào hoàn thành |
| --- | --- | --- |
| [1 · Triển khai với SQLite](#release-1) | Tạo mới ba kho SQLite trên disk riêng mỗi môi trường. Phát hành bản sao độc lập của `data/tpch.duckdb` local cho cả staging và production. | Người dùng đăng nhập, hỏi AI, xem SSE và duyệt truy vấn qua HTTPS. Checksum warehouse khớp local trước và sau restart, redeploy và diễn tập phục hồi. |
| [2 · Chuyển Application DB sang PostgreSQL](#release-2) | Chuyển dữ liệu ứng dụng từ `app.db` sang Render Postgres. Giữ checkpoint và kho chờ duyệt trên SQLite, TPC-H trên DuckDB. | Hai cấu hình qua CI. Dữ liệu đã đối soát, staging đã chuyển đổi và quay lại thành công, production đã được xác nhận. |

**Điểm dừng cho đợt này là cuối bước 9.** Có thể vận hành Release 1 độc lập. Hoãn việc thuê Postgres, thêm driver và triển khai Alembic đến Release 2.

<a id="release-1"></a>

## Release 1 · Deploy ổn định với SQLite

- [1. Chuẩn bị mã nguồn](#buoc-1) · [2. GitHub và image](#buoc-2) · [3. Disk và dữ liệu](#buoc-3)
- [4. Backend Render](#buoc-4) · [5. Frontend Vercel](#buoc-5) · [6. Tài khoản và nghiệm thu](#buoc-6)
- [7. Sao lưu và khôi phục](#buoc-7) · [8. Production](#buoc-8) · [9. Vận hành và rollback](#buoc-9)

Dùng đúng bản sao của `data/tpch.duckdb` local đã đóng băng ở bước 1.3 và cấp trước tài khoản demo. Tạo mới dữ liệu ứng dụng trên cloud. Nếu cần giữ lịch sử cũ, dùng bản sao đồng bộ ở bước 7 và diễn tập trên môi trường cô lập trước khi mở API.

## Kiến trúc và ngân sách

| Thành phần | Lựa chọn | Phạm vi |
| --- | --- | --- |
| Web | Hai project Vercel, mỗi môi trường một project | Next.js trong `src/frontend`. Mỗi project có một domain ổn định và một URL API riêng. |
| API và agent | Render Web Service, Docker từ GitHub Container Registry (GHCR) | FastAPI, LangGraph, xác thực JWT, SQL, SSE. Một instance, một worker Uvicorn. |
| Dữ liệu ứng dụng | SQLite qua SQLAlchemy và `aiosqlite` | `app.db` lưu tài khoản, hội thoại, lịch sử, phân tích đã lưu và các bảng nghiệp vụ. |
| Trạng thái và kho phân tích | Render Persistent Disk tại `/app/data` | Checkpoint LangGraph và kho chờ duyệt dùng SQLite riêng. DuckDB là bản sao của file local đã chốt checksum, mở chỉ đọc. |
| Mô hình | Một provider đã có quyền dùng cả hai model | Backend gọi trực tiếp. Ví dụ cấu hình bên dưới dùng OpenAI. Auth vẫn do FastAPI quản lý. |
| Phát hành | GitHub Actions, GHCR, Render và Vercel CLI | Cùng Git SHA cho web và API. Giữ nguyên digest của image backend từ staging đến production. |

```mermaid
flowchart LR
  B[Trình duyệt] -->|HTTPS| V[Vercel · Next.js]
  B -->|HTTPS · JWT · SSE| A[Render · FastAPI và Agent]
  A --> D[(Disk riêng của API)]
  D --- S[SQLite · app.db, checkpoint, phê duyệt]
  D --- W[DuckDB · TPC-H]
  A -->|API có giới hạn chi phí| L[Nhà cung cấp LLM]
```

**Chi phí cần duyệt trước khi tạo tài nguyên.** Phương án này có phí. Với mỗi môi trường, bắt đầu dự toán bằng một web service 2 GB RAM và disk 5 GB. Đây là cấu hình để đo thử. Tính tổng hai môi trường theo [giá Render](https://render.com/pricing), cộng [Vercel](https://vercel.com/pricing), lưu trữ backup, lưu lượng, GHCR/Actions và token LLM. Chỉ tạo production sau khi đo staging. Vercel Hobby dành cho [cá nhân hoặc phi thương mại](https://vercel.com/legal/terms). Nếu ngân sách bắt buộc bằng 0, xem lại [phương án demo Railway/SQLite](DEPLOYMENT_PLAN.md) trước khi mua dịch vụ.

Disk gắn với một instance và gây gián đoạn khi đổi phiên bản. Bộ đếm giới hạn hiện nằm trong bộ nhớ tiến trình. Dự kiến thông báo bảo trì khi deploy. Muốn tăng số instance cần chuyển checkpoint, pending, khóa phiên, bộ đếm và việc phân phối sự kiện sang kiến trúc dùng chung. Xem [giới hạn disk](https://render.com/docs/disks) và [các vùng Render](https://render.com/docs/regions).

### Phiếu cấu hình

Thay tên gợi ý nếu đã bị đăng ký. Chép **URL thực trên dashboard** vào phiếu vận hành riêng, chỉ ghi tên secret. Dùng domain do nền tảng cấp để chạy lần đầu.

| Mục | Staging | Production |
| --- | --- | --- |
| GitHub Environment | `staging` | `production` |
| Disk riêng của backend | `querypilot-stg-data` | `querypilot-prod-data` |
| Render Web Service | `querypilot-stg-api` | `querypilot-prod-api` |
| Vercel project | `querypilot-stg-web` | `querypilot-prod-web` |
| Origin API | `https://<api-stg>.onrender.com` | `https://<api-prod>.onrender.com` |
| Origin web | `https://<web-stg>.vercel.app` | `https://<web-prod>.vercel.app` |
| `APP_ENV` của FastAPI | `production` | `production` |

`staging` là tên môi trường phát hành. [Settings](../../src/config.py) chấp nhận `development`, `testing`, `production`. Chạy staging với chính sách production và tách DB, disk, tài khoản, JWT, khóa LLM, quota và backup.

<a id="buoc-1"></a>

## 1. Chuẩn bị bản phát hành SQLite

### 1.1. Kiểm tra trước khi thay đổi hạ tầng

- [ ] Chọn Git SHA sạch. Ghi lại phiên bản đã chạy ổn và kết quả [CI](../../.github/workflows/ci.yaml). Giữ phần benchmark đang làm dở ngoài bản phát hành.
- [ ] Dùng [Compose mặc định](../../docker-compose.yml) với volume thử riêng. Giữ cấu hình SQLite của [session.py](../../src/database/session.py). Đối chiếu thủ tục khởi tạo schema trên DB trống và trên bản sao của DB cũ nếu có. Tránh chạy thử với file gốc.
- [ ] Giữ user UID 10001, port 8000 và một worker như Dockerfile. Tạo `/app/data/logs` sau khi gắn volume. Khi khởi động, kiểm tra quyền ghi của user và quyền đọc DuckDB. Kiểm tra CI với volume mới và volume đã có dữ liệu.
- [ ] Sửa đường production của [startup](../../src/api/main.py). Hiện `_initialize_warehouse()` có thể gọi [seeder](../../src/utils/tpch_seeder.py) khi kho chưa sẵn sàng. Bản phát hành phải dùng artifact local ở bước 1.3. Nếu đích chưa có, chép artifact đã xác minh vào file tạm cùng thư mục, kiểm tra SHA-256, mở chỉ đọc kiểm tra schema và dữ liệu rồi đổi tên nguyên tử khi đích vẫn còn trống. Nếu đích đã có, giữ nguyên và xác minh checksum. Nếu thiếu artifact, sai hash, sai phiên bản định dạng, thiếu bảng hoặc dữ liệu hỏng, chặn readiness và báo lỗi để phục hồi. Không tự gọi `dbgen`, nạp Parquet hoặc ghi đè kho trong production. Development và CI có thể dùng dữ liệu sinh riêng cho kiểm thử.
- [ ] Trước production, chuẩn bị cách dừng ghi và truy cập disk để chạy công cụ backup ở bước 7. Kiểm tra SHA qua metadata image và deploy ID vì `/health` hiện trả version cố định.
- [ ] Loại file môi trường riêng, database người dùng, backup, cache, `graphify-out/` và `.vercel/` khỏi build context và Git. Đưa riêng artifact TPC-H đã xác minh vào image theo bước 1.3. Kiểm tra [file mẫu](../../.env.example) khi tạo cấu hình. Để trống secret trong mẫu và tắt tracing bên ngoài theo mặc định cho lần phát hành đầu.

### 1.2. Chuẩn bị image và CI/CD

[CD hiện tại](../../.github/workflows/cd.yaml) build hai image, [smoke](../../scripts/smoke_container_images.py) yêu cầu cả hai digest rồi gửi JSON cho webhook chung. **Cần bổ sung bước xuất image riêng** để có thể xuất image backend khi chưa có URL của Render.

- [ ] Giữ CI frontend, đồng bộ Node 22.x trong CI, môi trường build và Vercel sau khi kiểm tra lockfile. CI hiện dùng Node 20. Chạy `npm ci`, type-check, Vitest và Next.js build từ [src/frontend](../../src/frontend/package.json). Xem [phiên bản Node trên Vercel](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions).
- [ ] Bổ sung chế độ thủ công `publish-only` trong CD. Chạy CI cùng SHA, lấy đúng artifact local theo bước 1.3, xác minh hash rồi đóng gói backend `linux/amd64`. Push GHCR, pull lại đúng digest, chạy smoke backend độc lập với kho đã đóng gói và không cần tải extension TPC-H. Tách việc kiểm tra frontend khỏi script hai image và cập nhật [kiểm tra phát hành](../../tests/test_ci_release.py). Giữ dọn container khi lỗi. Lưu SHA, digest, manifest dataset và kết quả xác minh làm artifact. Chế độ này kết thúc trước khi gọi nhà cung cấp.

**Tự động hóa sau lần deploy thủ công đầu tiên** có thể làm thành PR riêng. Nếu các job dưới đây chưa có, tiếp tục dùng dashboard Render và Vercel CLI như bước 4–5.

- [ ] Thêm hai chế độ `staging` và `production` nhận bản ghi phát hành đã qua kiểm tra. Xác minh repository image, SHA và digest. Dùng [Render API](https://api-docs.render.com/reference/create-deploy) với `imageUrl` là tham chiếu GHCR theo digest. Theo dõi đúng deploy ID tới khi live, kiểm tra SHA và `/ready` có timeout. Nếu thất bại, dừng trước bước web. Tránh trỏ `DEPLOY_WEBHOOK_URL` hiện tại thẳng tới Render vì hợp đồng payload khác nhau.
- [ ] Build Vercel từ thư mục frontend tại cùng SHA theo bước 5. Kiểm tra URL API với [validator](../../scripts/validate_public_api_url.py) và đối chiếu giá trị build thực. Bỏ phụ thuộc vào job đẩy frontend image trong đường deploy Vercel. Giới hạn một lượt deploy mỗi môi trường, tránh trùng lịch backup. Chỉ cho phép phát hành production từ `main` với bằng chứng staging cùng SHA và digest.

**Đạt khi** CI trên PR thành công, image khởi động bằng bản sao local trên volume mới, mở lại volume cũ với đúng checksum và có thể xuất riêng backend. Nếu merge tạo SHA mới, dùng SHA mới đó cho staging và production.

### 1.3. Đóng băng và phát hành dataset local

Nguồn duy nhất cho dataset Release 1 là `data/tpch.duckdb`. Khi rà soát, file có 27.799.552 byte và SHA-256 `C759F7CA4E6915B1DAD85A6417D584C291373B7A8A99678DEE0D991071E1EDA3`. Đây là giá trị tham khảo lúc lập kế hoạch. Chốt lại từ bản sao đóng băng thực tế và lưu theo từng bản phát hành.

Chín thư mục `data/.warehouse-snapshot-*` hiện là hard link tới cùng file vật lý với file chính. Một bản phát hành phải là bản sao byte độc lập. Dùng `Copy-Item` như bên dưới, tránh tạo thêm hard link hoặc symlink.

1. Dừng sạch backend local, các CLI và tiến trình có thể ghi warehouse. Xác nhận file nguồn tồn tại và không có `tpch.duckdb.wal`. Nếu còn WAL, xử lý đóng sạch kết nối trước khi tiếp tục. Giữ file gốc để đối chiếu.
2. Trong PowerShell tại gốc repo, tạo thư mục tạm mới và chép riêng warehouse. Lệnh chỉ ghi vào thư mục tạm vừa tạo, không thay đổi nguồn.

```powershell
$warehouseSource = (Resolve-Path -LiteralPath 'data/tpch.duckdb').Path
if (Test-Path -LiteralPath ($warehouseSource + '.wal')) { throw 'Close warehouse writers cleanly before copying' }
$datasetDir = Join-Path $env:TEMP ('querypilot-dataset-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $datasetDir | Out-Null
$warehouseCopy = Join-Path $datasetDir 'tpch.duckdb'
$sourceHashBefore = (Get-FileHash -LiteralPath $warehouseSource -Algorithm SHA256).Hash
Copy-Item -LiteralPath $warehouseSource -Destination $warehouseCopy
$sourceHashAfter = (Get-FileHash -LiteralPath $warehouseSource -Algorithm SHA256).Hash
$copyHash = (Get-FileHash -LiteralPath $warehouseCopy -Algorithm SHA256).Hash
if ($sourceHashBefore -ne $sourceHashAfter -or $sourceHashBefore -ne $copyHash) { throw 'Warehouse changed or copy mismatch' }
Get-Item -LiteralPath $warehouseCopy | Select-Object Length, LinkType
$copyHash
```

3. Mở **bản sao** bằng DuckDB ở chế độ chỉ đọc với đúng phiên bản của image Linux dự định phát hành. Ghi manifest `dataset-manifest.json` gồm tên file, kích thước, SHA-256, mốc UTC, phiên bản DuckDB local và Linux, schema, số dòng từng bảng TPC-H. Ghi thêm kết quả tham chiếu từ bản sao cho số khách hàng, số đơn và doanh thu thuần của năm 1995. Nếu khác phiên bản không mở được định dạng file, chọn phiên bản runtime tương thích rồi kiểm tra lại. Mọi chuyển đổi file cần chốt checksum và đối soát mới, không âm thầm thay artifact.
4. Chuẩn bị kho artifact private, dùng bucket S3 đã cấu hình theo bước 7 nếu chọn phương án đó. Trên S3 Console tải `tpch.duckdb` và manifest vào tiền tố `datasets/tpch/<SHA256>/`. Giữ bộ này cố định theo hash, bật versioning và ghi lại object VersionId. Không đưa ba kho SQLite local hay toàn bộ thư mục `data/` vào artifact. Tránh áp dụng quy tắc xóa backup ngắn hạn cho dataset còn được image hỗ trợ.
5. Bổ sung cho workflow `publish-only` các biến `DATASET_BUCKET`, `DATASET_PREFIX`, `DATASET_SHA256` và hai VersionId. Cấp quyền đọc đúng hai object qua credential hoặc role của Actions, lưu thông tin xác thực trong GitHub Secrets hoặc OIDC. Tải file vào thư mục build tạm, so hash với giá trị đã chốt độc lập trong bản ghi phát hành, rồi mới đưa vào image tại `/app/seed/tpch.duckdb` cùng manifest. Điều chỉnh Dockerfile để chỉ COPY hai artifact đã xác minh. Giữ dữ liệu người dùng và credential ngoài image.
6. Dùng image vừa build để khởi động trên disk mới. Xác minh file tại `/app/data/state/tpch.duckdb` trùng SHA-256 trong manifest, đủ tám bảng, đúng số dòng và kết quả tham chiếu. Chặn egress khi thử để chứng minh startup dùng file đã đóng gói. Thử thiếu artifact, sai hash, warehouse hỏng và restart để xác nhận hệ thống chặn lỗi, giữ nguyên file đích và không tự sinh dữ liệu mới.

Staging và production dùng cùng bộ artifact và cùng digest backend đã nghiệm thu. Thay đổi dataset là một lần phát hành có kiểm soát, cần sao lưu, đối soát và xem xét các phê duyệt đang chờ vì định danh nguồn có thể thay đổi.

<a id="buoc-2"></a>

## 2. Thiết lập GitHub và phát hành image đầu tiên

Từ đây người vận hành thực hiện **staging trước**. Các lệnh PowerShell chạy tại gốc repo trên Windows trừ khi ghi rõ Render Shell. Cần quyền quản lý GitHub Actions/Packages, workspace Render, project Vercel, Python 3.11, Node 22, npm, Git và một tài khoản LLM có hạn mức. Dùng trình quản lý mật khẩu lưu secret theo từng môi trường.

1. GitHub → repository → **Settings → Actions → General**. Cho phép các action dùng trong workflow. Cấp `contents: read` cho job đọc mã và `packages: write` cho job push image. Dùng `GITHUB_TOKEN` do Actions cấp. Nếu package đã tồn tại, kiểm tra quyền Actions của repo trong Package settings.
2. Vào **Settings → Environments** tạo `staging` và `production`. Giới hạn production ở `main`. Bật Required reviewers nếu gói hỗ trợ. Nếu thiếu tính năng, giữ bước phát hành production thủ công do người có quyền thực hiện và ghi xác nhận vào biên bản. Xem [GitHub Environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).
3. Mở PR vào `main`, xem kết quả CI backend và frontend. Sau review và merge, ghi SHA đầy đủ từ GitHub. Chạy **Actions → Continuous Deployment → Run workflow → main → publish-only** sau khi chế độ mới ở bước 1.2 đã có trên nhánh mặc định. Kiểm tra SHA trong run trùng SHA đã chọn.
4. Mở summary và mục **Packages**. Ghi lại tham chiếu dạng `ghcr.io/bonkaaa/text2sql-ai-agent/backend@sha256:<64 ký tự hex>`. Giữ cả image trước đó để rollback. Nếu image private, tạo GitHub PAT classic có `read:packages` từ tài khoản có quyền đọc package, đặt hạn sử dụng và lưu trong Render → Workspace Settings → Registry Credentials. Xem [GHCR](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) và [Render Existing Image](https://render.com/docs/deploying-an-image).
5. Xác nhận summary của `publish-only` có manifest và hash trùng bản local đã đóng băng. Lần đầu tạo tài nguyên bằng dashboard theo bước 3–5. Khi đã có ID của từng service và project, điền bảng sau để tự động hóa các lần sau. Tách secret của từng Environment, giới hạn token theo quyền cần thiết. Không cấp secret deploy cho job PR.

| Nơi đặt | Tên đề xuất cho workflow mới | Lấy từ đâu |
| --- | --- | --- |
| GitHub Environment → Variables | `RENDER_SERVICE_ID`, `PUBLIC_API_ORIGIN`, `PUBLIC_WEB_ORIGIN` | Render service ID, URL API và domain Vercel thực tế |
| GitHub Environment → Secrets | `RENDER_API_KEY` | Render Account Settings → API Keys của tài khoản triển khai |
| GitHub Environment → Variables | `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` | Giá trị `orgId` và `projectId` của project đã link ở bước 5 |
| GitHub Environment → Secrets | `VERCEL_TOKEN` | Vercel Account Settings → Tokens, giới hạn scope và thời hạn |
| Chỉ GitHub Environment staging → Secrets | `SMOKE_ANALYST_EMAIL`, `SMOKE_ANALYST_PASSWORD`, `SMOKE_ADMIN_EMAIL`, `SMOKE_ADMIN_PASSWORD` | Tài khoản thử tại bước 6 nếu chạy smoke trong Actions |

Workflow mới cần khai báo `environment` đúng trên job sử dụng các biến này. Cấu hình cũ dùng `STAGING_PUBLIC_API_URL`, `PRODUCTION_PUBLIC_API_URL` và `DEPLOY_WEBHOOK_URL`. Sau chuyển đổi, rà để không còn hai đường phát hành chạy đồng thời.

<a id="buoc-3"></a>

## 3. Chuẩn bị disk và đường dẫn dữ liệu

1. Tại [Render Dashboard](https://dashboard.render.com/), chọn workspace và project staging. Chuẩn bị một Web Service trả phí tại Singapore. Gắn disk trong lúc tạo service ở bước 4, trước khi tạo tài khoản hay gửi câu hỏi.
2. Với **disk mới**, mount tại `/app/data`. Dùng thư mục con `state` để tách bốn file khỏi log và thư mục backup. [Công cụ backup](../../scripts/backup_state.py) yêu cầu đích nằm ngoài thư mục nguồn. Staging và production dùng cùng đường dẫn trong container, mỗi bên có disk riêng.
3. Nếu disk cũ đã có bốn file trực tiếp dưới `/app/data` như Compose, giữ nguyên cả bốn đường dẫn cũ. Điều chỉnh biến ở bước 4 và thư mục nguồn ở bước 7 tương ứng. Nếu đổi đường dẫn, ứng dụng có thể tạo DB trống hoặc làm mất hiệu lực yêu cầu duyệt. Không chuyển riêng một file.

| File trên disk mới | Nội dung cần xác nhận sau restart |
| --- | --- |
| `/app/data/state/app.db` | Tài khoản, hội thoại, lịch sử, phân tích đã lưu |
| `/app/data/state/checkpoints.sqlite` | Ngữ cảnh phiên và trạng thái LangGraph |
| `/app/data/state/pending_approvals.sqlite` | Chủ sở hữu và lượt chờ phê duyệt |
| `/app/data/state/tpch.duckdb` | Bản sao độc lập của warehouse local, SHA-256 trùng manifest Release 1 |

<a id="buoc-4"></a>

## 4. Tạo API và agent trên Render

### 4.1. Tạo Web Service

1. **New → Web Service → Existing Image**. Dán tham chiếu có digest từ bước 2, chọn credential đọc GHCR nếu cần. Chọn đúng workspace, vùng Singapore và tên staging. Chọn một instance, tắt autoscaling và dùng Docker CMD có sẵn.
2. Trong Advanced, gắn Persistent Disk 5 GB tại `/app/data`. Đặt **Health Check Path** thành `/ready`. Để trống **Pre-Deploy Command**. Sau khi disk được mount, backend cài bản sao warehouse đã đóng gói theo bước 1.3 và khởi tạo riêng ba kho SQLite. Cơ chế cài artifact cần được triển khai và kiểm tra ở bước 1 trước khi tạo service.
3. Thêm biến bên dưới trong **Environment**. Các ký hiệu `<...>` cần thay bằng giá trị thật. Nhập từng cặp tên và giá trị, giữ nguyên cú pháp JSON của CORS. Dùng `PORT=8000` đồng bộ với CMD và Docker healthcheck. Xem [cổng Web Service](https://render.com/docs/web-services) và [health check](https://render.com/docs/health-checks).

```dotenv
APP_ENV=production
DEBUG=false
LOG_LEVEL=INFO
PORT=8000
API_HOST=0.0.0.0
API_PORT=8000
API_PREFIX=/api/v1
ENABLE_DEMO_AUTH=false
PUBLIC_REGISTRATION_ENABLED=false
RATE_LIMITS_ENABLED=true
CORS_ORIGINS=[]
DATABASE_URL=sqlite+aiosqlite:////app/data/state/app.db
CHECKPOINTS_DB_PATH=/app/data/state/checkpoints.sqlite
PENDING_APPROVALS_DB_PATH=/app/data/state/pending_approvals.sqlite
DUCKDB_PATH=/app/data/state/tpch.duckdb
ENABLE_TRACE_LOGGING=false
LANGCHAIN_TRACING_V2=false
HITL_ENABLED=true
MAX_RETRIES=3
DEFAULT_ROW_LIMIT=1000
QUERY_TIMEOUT_SECONDS=30
LLM_PROVIDER=openai
TIER1_MODEL=<model-lap-ke-hoach-da-kiem-tra>
TIER2_MODEL=<model-phan-loai-da-kiem-tra>
```

| Secret tại Render | Giá trị cần cấp |
| --- | --- |
| `JWT_SECRET_KEY` | Chuỗi ngẫu nhiên riêng cho từng môi trường. Sinh bằng trình quản lý mật khẩu hoặc lệnh dưới đây trong terminal riêng. Giữ ổn định qua các lần deploy. |
| `OPENAI_API_KEY` | Khóa backend có quyền gọi cả hai model. Khi đổi provider, đổi đồng thời `LLM_PROVIDER`, tên khóa và hai model. |

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Chỉ chạy lệnh sinh khóa trên máy tin cậy, tránh log CI và bản ghi màn hình. Nếu dùng Gemini, DeepSeek hoặc Mistral, cặp tương ứng là `gemini` / `GEMINI_API_KEY`, `deepseek` / `DEEPSEEK_API_KEY`, `mistral` / `MISTRAL_API_KEY`. Đặt giới hạn chi phí ở provider và kiểm tra tên model với tài khoản đang dùng. Tránh sao chép nguyên cấu hình development từ file mẫu.

### 4.2. Khởi động và kiểm tra

Bấm **Create Web Service** và theo dõi Events và Logs. Kiểm tra digest, đường dẫn disk, quyền ghi và việc cài warehouse từ artifact local. Ghi URL HTTPS do Render cấp, bỏ dấu gạch chéo cuối. CORS tạm để trống đến khi có domain web.

Trong Render Shell của instance đang chạy, kiểm tra bốn file và UID. Chuỗi `DATABASE_URL` phía trên có **bốn dấu gạch chéo** trước `app` để chỉ đường dẫn tuyệt đối trên Linux.

```sh
id
ls -lh /app/data/state
test -w /app/data/state && echo "State directory writable"
sha256sum /app/seed/tpch.duckdb /app/data/state/tpch.duckdb
```

Trở lại PowerShell trên máy vận hành.

```powershell
$apiOrigin = Read-Host 'Nhap origin HTTPS cua API staging'
Invoke-RestMethod -Uri "$apiOrigin/health"
$readiness = Invoke-RestMethod -Uri "$apiOrigin/ready"
$readiness.checks
Invoke-RestMethod -Uri "$apiOrigin/api/v1/auth/options"
```

**Đạt khi** `/health` và `/ready` trả 200. Cả `application_database`, `warehouse`, `checkpointer`, `pending_store`, `llm_configuration` đều là `ready`. Auth options trả `registration_enabled=false`. Cả hai hash trên phải trùng `DATASET_SHA256` đã chốt từ local. Đối chiếu số dòng và kết quả truy vấn tham chiếu trong manifest trước khi mở UI. Kiểm tra lại ở bước 6 sau restart và redeploy. Readiness hiện tại chưa chứng minh warehouse giống local, phần xác minh artifact cần bổ sung ở bước 1. Readiness LLM chỉ kiểm tra cấu hình, cần gọi thật ở bước 6.

<a id="buoc-5"></a>

## 5. Đưa Next.js lên Vercel và nối CORS

Để kiểm soát thời điểm phát hành, dùng **Vercel CLI từ mã nguồn đã commit** và hai project riêng. Cả hai dùng scope biến **Production** của chính project đó. Project staging trỏ tới API staging. Vercel có thể dùng cấu hình Production ngay [lần deploy đầu tiên](https://vercel.com/docs/deployments/environments). Giữ một cơ chế deploy cho mỗi project, tránh để Git auto-deploy chạy trước khi API sẵn sàng.

1. Trên Windows tại gốc repo, lấy đúng thư mục web từ SHA đã xuất image. Mỗi lần chạy dùng thư mục tạm mới để tránh upload file local và link nhầm project. Xác nhận SHA tồn tại local sau khi fetch.

```powershell
git fetch origin main
$releaseSha = Read-Host 'Nhap Git SHA day du cua ban phat hanh'
if ($releaseSha -notmatch '^[a-fA-F0-9]{40}$') { throw 'Invalid Git SHA' }
$publishDir = Join-Path $env:TEMP ("querypilot-web-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $publishDir | Out-Null
$archivePath = Join-Path $publishDir 'frontend.zip'
git archive --format=zip --output=$archivePath "${releaseSha}:src/frontend"
if ($LASTEXITCODE -ne 0) { throw 'Could not export frontend' }
Expand-Archive -LiteralPath $archivePath -DestinationPath (Join-Path $publishDir 'web')
Push-Location (Join-Path $publishDir 'web')
npx vercel login
npx vercel link
```

2. Trong `vercel link`, chọn tài khoản/team, tạo project staging ở lần đầu hoặc liên kết đúng project đã có. Root là `.` vì bản xuất chỉ chứa `src/frontend`. Chọn Next.js, Node 22.x, install `npm ci`, build `npm run build` và output mặc định. Nếu sau này import nguyên monorepo qua Git, Root Directory phải là `src/frontend`. File `vercel.json` ở gốc repo hiện rỗng. Tham khảo [Vercel link](https://vercel.com/docs/cli/link) và [monorepo](https://vercel.com/docs/monorepos).
3. Vercel → Project → **Settings → Environment Variables**. Đặt `NEXT_PUBLIC_API_URL` bằng origin HTTPS từ Render, ví dụ `https://querypilot-stg-api.onrender.com`, bỏ `/api/v1` và dấu `/` cuối vì [API client](../../src/frontend/lib/api-client.ts) tự nối đường dẫn. Đặt `NEXT_PUBLIC_ENABLE_DEMO_AUTH=false`. Chỉ đưa giá trị công khai vào `NEXT_PUBLIC_*`. Mỗi lần đổi phải build lại.
4. Vẫn ở thư mục vừa link, xem ID dự án, đối chiếu phiếu cấu hình rồi phát hành vào project staging.

```powershell
Get-Content -LiteralPath .vercel/project.json
npx vercel deploy --prod
Pop-Location
```

5. Trong **Settings → Domains** lấy domain ổn định của project vừa deploy. Trên Render sửa `CORS_ORIGINS` thành mảng JSON chỉ chứa origin đúng môi trường, ví dụ `["https://querypilot-stg-web.vercel.app"]`. Lưu, chờ service live và kiểm tra lại `/ready`. Tránh wildcard và URL preview thay đổi theo từng commit.
6. Kiểm tra preflight từ PowerShell. Giá trị trả về phải trùng chính xác `$webOrigin`. Mở trang đăng nhập và xem Network để xác nhận request đi đúng API, không có URL localhost.

```powershell
$webOrigin = Read-Host 'Nhap origin HTTPS cua web staging'
$headers = @{
    Origin = $webOrigin
    'Access-Control-Request-Method' = 'POST'
    'Access-Control-Request-Headers' = 'authorization,content-type'
}
$check = Invoke-WebRequest -UseBasicParsing -Method Options -Uri "$apiOrigin/api/v1/query/ask" -Headers $headers
$check.Headers['Access-Control-Allow-Origin']
```

Trong Actions, ghim phiên bản CLI đã kiểm chứng. Cấp `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` và `VERCEL_TOKEN` của đúng Environment qua biến môi trường theo [hướng dẫn Vercel cho GitHub Actions](https://vercel.com/guides/how-can-i-use-github-actions-with-vercel). Chạy từ cùng thư mục nguồn đã tách. Đối chiếu deployment ID với Git SHA trong biên bản vì thư mục export không mang theo lịch sử Git.

<a id="buoc-6"></a>

## 6. Cấp tài khoản và nghiệm thu staging

### 6.1. Tạo hai tài khoản thử

Render → service staging → [Shell](https://render.com/docs/ssh). Chạy từ `/app`, thay hai email ví dụ bằng địa chỉ thử do nhóm quản lý. Nhập mật khẩu riêng qua lời nhắc, ít nhất 12 ký tự và tối đa 72 byte UTF-8. CLI giữ nguyên mật khẩu tài khoản đã tồn tại cùng vai trò.

```sh
python -m scripts.provision_user --email analyst-stg@example.com --name "Staging Analyst" --role Analyst
python -m scripts.provision_user --email admin-stg@example.com --name "Staging Admin" --role Admin
```

### 6.2. Chạy smoke trên API thực

[Script smoke](../../scripts/deployment_smoke.py) tạo dữ liệu thử và không gọi LLM. Chạy trên máy vận hành với dependency Python của repo và đúng SHA, hoặc qua Actions staging. Bốn biến `SMOKE_*` ở bước 2 phải có trong tiến trình chạy. Trên Windows, dùng cửa sổ PowerShell riêng, xác nhận hostname staging trước khi gửi mật khẩu.

```powershell
$apiOrigin = Read-Host 'Nhap lai origin API staging da doi chieu tren Render'
$analyst = Get-Credential -Message 'Analyst staging - dung email lam username'
$admin = Get-Credential -Message 'Admin staging - dung email lam username'
try {
    $env:SMOKE_ANALYST_EMAIL = $analyst.UserName
    $env:SMOKE_ANALYST_PASSWORD = $analyst.GetNetworkCredential().Password
    $env:SMOKE_ADMIN_EMAIL = $admin.UserName
    $env:SMOKE_ADMIN_PASSWORD = $admin.GetNetworkCredential().Password
    python -m scripts.deployment_smoke --origin $apiOrigin
    if ($LASTEXITCODE -ne 0) { throw 'Staging smoke failed' }
} finally {
    Remove-Item Env:SMOKE_ANALYST_EMAIL, Env:SMOKE_ANALYST_PASSWORD, Env:SMOKE_ADMIN_EMAIL, Env:SMOKE_ADMIN_PASSWORD -ErrorAction SilentlyContinue
    Remove-Variable analyst, admin -ErrorAction SilentlyContinue
}
```

- [ ] Kiểm tra các dòng PASS cho hai vai trò, đăng nhập, tạo và mở lại hội thoại, cách ly chủ sở hữu, Analyst bị từ chối PII và SQL hợp lệ hoàn tất.
- [ ] Chỉ trên staging, tạm đặt `HITL_ROWS_THRESHOLD=0` và `DUCKDB_HITL_ROWS_THRESHOLD=0` để kích hoạt duyệt với truy vấn `lineitem` của smoke. Giữ `HITL_ENABLED=true`. Đợi redeploy xong rồi chạy lại cả khối trên, thêm `--require-approval` cuối dòng Python. Cần thấy PASS cho cách ly phê duyệt, duyệt đúng người và đọc lại kết quả. Nếu chưa kích hoạt, xem [bộ tính rủi ro](../../src/agents/control_pipeline/hitl_evaluator.py) và cấu hình hiệu lực.
- [ ] Với ngưỡng thử, tạo thêm lượt chờ duyệt trong UI, restart API và duyệt bằng đúng tài khoản trước khi hết TTL. Xác nhận thực thi đúng một lần. Thử từ chối ở lượt mới. Khôi phục các ngưỡng như trước, chờ `/ready` và chạy lại luồng thường. Không đưa ngưỡng thử vào production.

### 6.3. Nghiệm thu qua trình duyệt

| Việc cần làm | Bằng chứng đạt |
| --- | --- |
| Mở URL staging qua HTTPS trong hai hồ sơ trình duyệt, đăng nhập hai vai trò | Không có quick login hoặc đăng ký công khai. Tài khoản chỉ thấy dữ liệu của mình theo quyền. |
| Hỏi “Có bao nhiêu khách hàng trong dữ liệu?” rồi hỏi một câu phân tích theo khu vực trong năm 1995 | Gọi được model thật trong ngân sách. So khớp số đếm với kho cùng phiên bản, kiểm tra bảng, nhãn, biểu đồ và câu trả lời. |
| Mở Network, theo dõi request `/turns/{turnId}/trace`, thử ngắt và kết nối lại | Sự kiện SSE xuất hiện khi lượt hỏi còn chạy, UI hoàn tất đúng lượt và không gửi trùng câu hỏi. |
| Thử làm rõ câu hỏi, lưu phân tích, mở lại và xuất dữ liệu | Ngữ cảnh được giữ qua nhiều lượt. File xuất khớp kết quả hiển thị. |
| Restart rồi redeploy cùng digest | Người dùng, lịch sử và checkpoint còn nguyên. Warehouse vẫn trùng SHA-256 local trong manifest, số dòng và kết quả tham chiếu khớp. Kiểm tra audit cho lượt hợp lệ, bị chặn và phê duyệt. |
| Thử một người rồi hai người đồng thời, theo dõi Render Metrics và quota LLM | Ghi thời gian startup, thời gian trả lời, RAM đỉnh, CPU, dung lượng disk và chi phí. Không OOM, không xuất hiện lỗi `database is locked`, không mất session, không vượt ngân sách đã chọn. |

Chỉ lưu bằng chứng đã che email, token, nội dung nhạy cảm và DSN. Khi thiếu quyền model hoặc ngân sách, ghi rõ mục AI chưa đạt. Smoke HTTP không xác nhận chất lượng câu trả lời.

<a id="buoc-7"></a>

## 7. Sao lưu và diễn tập phục hồi SQLite

[backup_state.py](../../scripts/backup_state.py) đã có trong image backend. Công cụ sao lưu và kiểm tra trong cùng một lần chạy `app.db`, `checkpoints.sqlite`, `pending_approvals.sqlite`, `tpch.duckdb` cùng một manifest. Nó không tự dừng ứng dụng, tải bản sao ra ngoài disk hay lưu log. Các lệnh dưới đây dùng đường dẫn disk mới ở bước 3.

### 7.1. Đưa service vào bảo trì

1. Chọn cửa sổ bảo trì, chặn lượt mới và chờ các lượt chạy xong. Chuẩn bị chế độ khởi động bảo trì cho image trước production. Chế độ này phải phục vụ health check của Render, chặn API nghiệp vụ, giữ quyền truy cập Shell và không khởi tạo các kho dữ liệu. Đây là việc cần bổ sung ở bước 1.
2. Chuyển service sang chế độ đó để tiến trình cũ đóng sạch. Xác nhận đã dừng mọi writer, gồm CLI cấp tài khoản. Dùng Shell của chính service đang gắn disk. Pre-deploy và one-off job không đọc được disk này.
3. `--offline` là xác nhận của người vận hành. Nếu công cụ báo còn WAL, SHM hoặc journal, dừng thao tác, kiểm tra tiến trình và xử lý đóng DB sạch. Giữ nguyên các file phụ để tránh mất giao dịch.

### 7.2. Tạo và kiểm tra bản sao

Trong Render Shell tại `/app`, chạy từng lệnh và dừng nếu có lỗi. Thư mục đích phải mới, nằm ngoài thư mục nguồn và có thư mục cha đã tồn tại.

```sh
umask 077
mkdir -p /app/data/backups
snapshot="/app/data/backups/$(date -u +%Y%m%dT%H%M%SZ)"
python -m scripts.backup_state backup /app/data/state "$snapshot" --offline
python -m scripts.backup_state verify "$snapshot" --offline
```

**Thiết lập nơi giữ backup.** Nếu chọn Amazon S3, vào S3 → Buckets → Create bucket. Tạo bucket riêng từng môi trường, bật cả bốn tùy chọn [Block Public Access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html), chọn mã hóa mặc định và bật versioning. Trong Management → Lifecycle rules, cấu hình [thời hạn lưu](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html) cho cả các phiên bản cũ. Tách quyền ghi backup khỏi quyền đọc phục hồi. Cấp thông tin xác thực qua secret riêng cho tác vụ tương ứng. Ghi tên bucket, vùng và tiền tố lưu trữ vào phiếu vận hành. Thử tải lên rồi đọc lại một file mẫu bằng đúng hai quyền trước khi sao lưu DB.

Sao chép cả thư mục vừa tạo ra kho ngoài disk bằng công cụ truyền file đã cấu hình. Lưu mã bản sao, mốc UTC, SHA, digest và phiên bản cấu hình trong biên bản. Tải lại từ kho ngoài rồi chạy `verify`. Lưu riêng audit JSONL trong `/app/data/logs`. Đề xuất sao lưu mỗi ngày và trước khi deploy, giữ bảy bản ngày cùng một bản trước phát hành. Theo dõi dung lượng disk và thời gian gián đoạn.

### 7.3. Phục hồi thử

Trên service cô lập dùng cùng digest, gắn disk mới, khởi động ở chế độ bảo trì trước khi API tạo DB. Tải bản sao từ kho ngoài vào `/app/data/incoming` sao cho `manifest.json` nằm trực tiếp trong đó. Đích `/app/data/state` phải chưa tồn tại.

```sh
python -m scripts.backup_state verify /app/data/incoming --offline
python -m scripts.backup_state restore /app/data/incoming /app/data/state --offline
```

Khởi động lại ở chế độ thường, giữ đường dẫn của cả bốn file như bản gốc. Kiểm tra `/ready`, đăng nhập, lịch sử, phân tích đã lưu, số dòng TPC-H và phê duyệt còn hạn. Hash của warehouse phục hồi phải trùng manifest dataset của image đang chạy. Xác nhận yêu cầu hết hạn hoặc thay đổi nguồn bị từ chối. Ghi thời gian phục hồi. Giữ disk nguồn cho đến khi đối soát hoàn tất.

<a id="buoc-8"></a>

## 8. Phát hành production với SQLite

1. Kiểm tra CI, biên bản staging, lần phục hồi thử và ngân sách. Chốt SHA, digest đã thử, ID backup SQLite nếu đã có dữ liệu, manifest dataset local và SHA-256, người phụ trách, thời gian bảo trì và phiên bản có thể quay lại. Nếu SHA thay đổi, nghiệm thu lại bản mới. Dùng nguyên artifact đã qua staging để cài production.
2. **Lần đầu**, thực hiện lại bước 3–5 với tài nguyên production riêng, dùng chính digest staging. Dùng `vercel link` trong bản export sạch và kiểm tra project ID production trước khi deploy. Chỉ cấp tài khoản vận hành và người dùng được chỉ định. Thay email, tên, vai trò theo bước 6. Không sao chép tài khoản hay lịch sử staging. Khi domain và CORS đã đúng, kiểm tra từ trình duyệt trước khi chia sẻ link.
3. **Các lần tiếp theo**, sao lưu theo bước 7. Chọn đúng digest đã thử trên Render hoặc chạy job `production` sau khi đã tích hợp CD. Kiểm tra bản mới có thể mở dữ liệu cũ trên bản sao trước khi đổi phiên bản thật. Chờ Render live, đối chiếu digest và kiểm tra `/ready`.
4. Trên project Vercel production, tạo bản build cùng SHA với URL API production. Dùng [`vercel deploy --prod --skip-domain`](https://vercel.com/docs/cli/deploy) để tạm giữ domain hiện hành. Kiểm tra bản build và assets. Nếu cần thử đăng nhập từ URL tạm, cho phép đúng origin của deployment đã xác minh trong CORS rồi gỡ sau khi chuyển. Dùng [`vercel promote <deployment-url>`](https://vercel.com/docs/cli/promote) để gắn domain ổn định.
5. Kiểm tra lại từ domain chính bằng tài khoản vận hành. Xác nhận HTTPS, đăng nhập, một câu hỏi mẫu có giới hạn chi phí, tiến trình SSE, mở lịch sử và audit. Theo dõi lỗi, RAM, thời gian phản hồi và chi phí trong 30 phút đầu. Chỉ công bố URL khi đạt. Nếu đổi domain riêng, cập nhật cả DNS, chứng chỉ, URL build frontend và danh sách CORS rồi kiểm tra lại.

### Biên bản phát hành

| Mục | Staging | Production |
| --- | --- | --- |
| Thời gian UTC, người vận hành, link CI | ☐ | ☐ |
| Git SHA, GHCR digest, Render deploy ID | ☐ | ☐ |
| Vercel deployment ID, URL web và API | ☐ | ☐ |
| Bốn đường dẫn trên disk, manifest và SHA-256 TPC-H trùng local, VersionId artifact, ID backup | ☐ | ☐ |
| Readiness 5/5, đăng nhập, CORS, SSE, AI | ☐ | ☐ |
| RBAC, HITL, restart, restore, rollback | ☐ diễn tập | ☐ đối chiếu bằng chứng staging |
| Bản trước, quyết định mở truy cập và người duyệt | ☐ | ☐ |

<a id="buoc-9"></a>

## 9. Vận hành, xử lý lỗi và rollback

Theo dõi `/ready` từ bên ngoài, lỗi HTTP 5xx, 429, kết nối DB, OOM, quota LLM, dung lượng disk và tuổi bản backup mới nhất. Đề xuất cảnh báo khi disk đạt 80%, backup quá 24 giờ hoặc readiness lỗi liên tiếp. Kiểm tra lại giới hạn sau đợt đo đầu.

| Dấu hiệu | Cách xử lý đầu tiên |
| --- | --- |
| GHCR từ chối pull | Kiểm tra đúng namespace chữ thường, digest còn tồn tại, quyền package và hạn PAT trong Registry Credentials. |
| `/health` 200, `/ready` 503 | Xem tên check lỗi. Kiểm tra đường dẫn tuyệt đối, disk, UID 10001 và đủ bốn file. Với LLM, kiểm tra provider, key và hai model. |
| Lịch sử trống sau deploy hoặc `database is locked` | Dừng ghi, kiểm tra đúng disk và đường dẫn. Xác nhận một worker, không có CLI ghi đồng thời và không có tiến trình cũ giữ khóa. Bảo toàn bản gốc trước khi phục hồi. |
| Trang mở được nhưng đăng nhập lỗi | Kiểm tra origin thực trong trình duyệt, URL đã build, preflight CORS và tài khoản đã cấp. Nếu đổi biến frontend, build lại. |
| SSE chỉ hiện khi trả lời xong | Xem request trace trực tiếp tới Render, thời điểm từng sự kiện, buffering và timeout của proxy nếu có. |
| Hỏi AI lỗi dù readiness xanh | Xem quyền model, quota, giới hạn request và log đã che dữ liệu. Tạm ngừng nhận lượt mới nếu chi phí tăng bất thường. |

**Quay lại phiên bản trước** khi bản mới làm mất khả năng đăng nhập, sai quyền, mất trạng thái, readiness lỗi kéo dài hoặc tăng lỗi nghiêm trọng.

1. Dừng phát hành và chặn ghi nếu nghi ngờ sai dữ liệu hoặc phân quyền. Ghi mốc sự cố, lưu bằng chứng và bản sao hiện trạng. Lần triển khai đầu chưa có bản cũ thì giữ dịch vụ ở chế độ bảo trì và hoãn mở truy cập.
2. Nếu chỉ lỗi web, dùng [Vercel Rollback](https://vercel.com/docs/cli/rollback) trên đúng project. Nếu lỗi API và schema SQLite còn tương thích, chọn lại digest GHCR đã biết tốt trên Render, giữ nguyên disk và cấu hình.
3. Nếu schema không tương thích hoặc dữ liệu hỏng, phục hồi đồng bộ theo bước 7 vào tài nguyên mới rồi chuyển cấu hình. Ghi rõ phần dữ liệu sau mốc phục hồi có thể mất. Không ghi đè bản hỏng khi đang điều tra.
4. Kiểm tra lại SHA, readiness, CORS, đăng nhập, lịch sử, quyền và phê duyệt trước khi mở ghi. Ghi thời gian gián đoạn, nguyên nhân và kết quả xử lý vào biên bản.

### Điều kiện kết thúc Release 1

- [ ] Staging và production có disk riêng. Bản demo đã qua các luồng đăng nhập, hỏi AI, SSE, SQL, RBAC, HITL và lưu lịch sử.
- [ ] Có bằng chứng restart và redeploy giữ dữ liệu, không phát sinh lỗi khóa SQLite ở mức tải dự kiến. Warehouse trên cả hai môi trường trùng SHA-256 bản local đã đóng băng, đúng số dòng và kết quả tham chiếu.
- [ ] Có bản sao ngoài disk, đã diễn tập restore và rollback trên môi trường cô lập. Ghi lại cấu hình SQLite và digest có thể dùng để quay lại.
- [ ] Đã đo mức dùng tài nguyên và chi phí. Đề xuất theo dõi ít nhất một buổi demo thực trước khi quyết định thời điểm chuyển DB.

**Có thể dừng tại đây.** Chỉ lên lịch Release 2 khi cần tăng khả năng ghi đồng thời, có yêu cầu quản trị DB hoặc đã chủ động chốt ngân sách nâng cấp.

<a id="release-2"></a>

## Release 2 · Chuyển riêng Application DB sang PostgreSQL

**Thực hiện sau khi Release 1 ổn định.** Tạo nhánh `feature/postgresql-migration` từ phiên bản đã nghiệm thu. Giữ cấu hình SQLite để phát triển local và làm phương án dự phòng. Giữ nguyên API, frontend, JWT, các guardrail SQL, DuckDB và hai file SQLite cho checkpoint và phê duyệt. Tiếp tục chạy một worker vì các kho này, khóa phiên và rate limit vẫn phụ thuộc instance.

### 2A. Thử trên máy local trước khi tạo database cloud

- [ ] Thêm `asyncpg` và Alembic vào [requirements.txt](../../requirements.txt), kiểm tra constraints, đóng gói `alembic.ini` và thư mục migration trong [Dockerfile](../../Dockerfile). Trong [config.py](../../src/config.py), nhận URL nội bộ Render, chuẩn hóa riêng driver sang `postgresql+asyncpg` bằng SQLAlchemy. Giữ nguyên thông tin xác thực đã mã hóa URL, host, port, database và tùy chọn kết nối. Không in DSN trong log hoặc lỗi.
- [ ] Rà [models.py](../../src/database/models.py) và [session.py](../../src/database/session.py). Chuyển kiểu JSON đặc thù SQLite sang kiểu tương thích hai DB. Kiểm tra boolean, timestamp UTC, độ dài chuỗi, khóa ngoại, chỉ mục duy nhất, phân trang và các truy vấn tổng hợp. Giữ đường chạy SQLite local.
- [ ] Tạo migration đầu tiên từ toàn bộ `Base.metadata` trên PostgreSQL trống, review rồi commit. Dùng Alembic async lấy URL qua Settings. Trên PostgreSQL, thay phần tự tạo và nâng cấp schema lúc startup bằng kiểm tra revision. Áp dụng cả khi [CLI cấp tài khoản](../../scripts/provision_user.py) gọi `init_db()`. Chặn sẵn sàng nếu schema sai phiên bản. Tách migration khỏi truy vấn phân tích, giữ nguyên guardrail DuckDB.
- [ ] Chỉnh [Compose](../../docker-compose.yml) bằng file override dành cho PostgreSQL. Profile `with-postgres` hiện vẫn trỏ backend vào SQLite. Cấp mật khẩu từ secret, tránh mở cổng DB ra Internet, dùng hostname dịch vụ trên mạng Compose, đợi DB healthy rồi migrate trước khi khởi động API. Tách volume thử nghiệm.
- [ ] Thêm job PostgreSQL tạm trong [CI](../../.github/workflows/ci.yaml) cùng major với Render. Chạy migration trên DB trống, chạy lại để xác nhận idempotency, kiểm tra revision, khởi động API hai lần. Chứng minh kết nối thực là PostgreSQL bằng dialect của engine. Kiểm tra đăng nhập, phân quyền, hội thoại, lưu/xuất, lịch sử, audit, phê duyệt và giới hạn sử dụng. Giữ suite SQLite riêng vì [runner hiện tại](../../scripts/ci_backend.py) cô lập dữ liệu local.

Lệnh dự kiến cho môi trường thử sau khi bổ sung Alembic, tại thư mục gốc với biến môi trường của DB thử.

```powershell
python -m alembic upgrade head
python -m alembic current
python -m alembic heads
```

**Đạt khi** có một head duy nhất, revision hiện hành trùng head, chạy lại thành công và các luồng ghi/đọc qua API vẫn hoạt động sau restart. Tham khảo [SQLAlchemy asyncpg](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#module-sqlalchemy.dialects.postgresql.asyncpg) và [Alembic async](https://alembic.sqlalchemy.org/en/latest/cookbook.html#using-asyncio-with-alembic).

### 2B. Chuyển dữ liệu thử và kiểm thử song song

1. Dùng bản sao của Release 1 theo [bước 7](#buoc-7) với dữ liệu thử hoặc đã ẩn danh. Giữ bản gốc ở chế độ chỉ đọc. Thử hai trường hợp trên PostgreSQL local, gồm khởi tạo mới và nhập lịch sử từ SQLite.
2. Viết công cụ chuyển dữ liệu có kiểm tra trước, ghi lại kết quả và từ chối nhập trùng. Alembic quản lý phiên bản schema. Công cụ nhập chịu trách nhiệm chuyển bản ghi của các bảng trong `app.db`, giữ ID, quan hệ cha con, mật khẩu đã băm, role, thời gian UTC, JSON và lịch sử audit. Phân biệt bảng ORM với kho chờ duyệt SQLite riêng.
3. Đối soát số dòng từng bảng, khóa chính, quan hệ, trạng thái và các trường quan trọng theo ID. Kiểm tra bản ghi quá độ dài, trùng khóa và giá trị null. Chạy lại kịch bản khi quá trình nhập bị gián đoạn trên DB thử mới.
4. CI chạy độc lập hai cấu hình trên cùng SHA. So sánh đăng nhập, chat nhiều lượt, lưu/xuất, lịch sử, RBAC, HITL, audit, ghi đồng thời, restart và phục hồi. Xác minh từng job thật sự dùng đúng engine.

**Chỉ tạo Render Postgres khi** CI SQLite vẫn đạt, CI PostgreSQL đạt, nhập thử và đối soát thành công. Chốt chi phí DB và lưu trữ bổ sung cho từng môi trường.

### 2C. Chạy thử trên Render staging

1. Trên [Render Dashboard](https://dashboard.render.com/), tạo project cho ứng dụng. Chọn **New → Postgres**, đặt tên `querypilot-stg-db`, chọn Singapore, major PostgreSQL đã qua CI và gói trả phí có backup. Ghi lại tên database, vùng, major và dung lượng. Chờ trạng thái Available.
2. Vào **Connect → Internal**. Sao chép Internal Database URL vào kho secret backend. Dùng đúng thông tin Render cấp, bao gồm database name. Khi bộ chuẩn hóa URL ở mục 2A đã có, nhập nguyên URL cho `DATABASE_URL`. Chỉ backend và tiến trình migration cần quyền vào DB.
3. Trong **Networking** tắt truy cập bên ngoài nếu dùng hoàn toàn mạng riêng. Xác nhận danh sách IP public không còn mở toàn Internet. Chạy migration từ cùng vùng và workspace. Hướng dẫn [kết nối Postgres](https://render.com/docs/postgresql-creating-connecting) và [mạng riêng](https://render.com/docs/private-network).
4. Mở trang **Recovery** ghi nhận cửa sổ khôi phục và vị trí xuất backup. Chưa dùng cấu hình DB này cho frontend hoặc test local.
5. Tạo service staging cô lập cho đợt chuyển đổi và disk riêng từ bản sao đã xác minh. Phục hồi bốn file trước khi mở dịch vụ. Trong cấu hình backend mới, thay `DATABASE_URL` bằng secret Internal URL đã chuẩn hóa và đặt **Pre-Deploy Command** là `python -m alembic upgrade head`. Giữ nguyên ba đường dẫn còn lại. Migration trên Postgres có thể chạy trong pre-deploy. Việc đọc bản sao SQLite để nhập dữ liệu cần thực hiện tại runtime trong chế độ bảo trì có gắn disk.
6. Nhập dữ liệu và đối soát theo 2B. Xác minh engine là `postgresql`, kiểm tra revision và `/ready`. Thử qua frontend staging trỏ đúng API, cập nhật CORS tương ứng. Chạy lại [nghiệm thu](#buoc-6), thử rollback và ghi thời gian gián đoạn.

### 2D. Đổi cách sao lưu trước khi chuyển production

- [ ] Bổ sung quy trình backup kết hợp. Sau chuyển đổi, `app.db` cũ chỉ còn là bản đối chiếu. Công cụ bốn file ở bước 7 không thể sao lưu dữ liệu mới trong PostgreSQL.
- [ ] Dừng ghi trong cùng một khoảng bảo trì. Tạo bản xuất logic PostgreSQL hoặc ghi mốc UTC đã kiểm chứng cho [khôi phục theo thời điểm](https://render.com/docs/postgresql-backups). Đồng thời sao lưu hai file SQLite đang hoạt động và DuckDB đã đóng sạch. Lưu manifest gồm mốc UTC, revision, SHA, digest, đường dẫn, checksum và ID bản xuất.
- [ ] Lưu bản mã hóa ngoài disk. Mỗi bộ file phải có bản DB khớp thời điểm trong suốt thời hạn lưu. Khi cần giữ lâu hơn cửa sổ PITR, lưu bản xuất logic cùng bộ file.
- [ ] Khôi phục thử vào DB và disk mới, chạy lại kiểm tra nghiệp vụ và xác nhận lượt chờ duyệt gắn đúng tài khoản. Ghi rõ thời gian phục hồi và mức mất dữ liệu tối đa chấp nhận được.

### 2E. Chuyển production và quyết định quay lại

1. Tạo `querypilot-prod-db` độc lập theo 2C. Chọn đúng SHA và digest đã thử. Ghi lại cấu hình, image Release 1, thời điểm chuyển và người có quyền quyết định rollback. Chuẩn bị cách đồng bộ ngược nếu cần quay lại sau khi mở ghi.
2. Mở cửa sổ bảo trì, dừng ghi, chụp và xác minh bản sao cuối của cả bốn file Release 1. Bảo toàn disk gốc. Chạy migration, nhập từ bản sao cuối và đối soát trước khi cho phép người dùng truy cập. Chỉ một backend được quyền ghi dữ liệu nghiệp vụ tại một thời điểm.
3. Giữ lưu lượng người dùng đóng trong khi kiểm tra engine, revision, readiness, quyền và dữ liệu. Chỉ mở khi kết quả khớp và đã xác nhận phương án phục hồi. Ghi mốc bắt đầu nhận ghi thực tế.
4. Theo dõi lỗi, thời gian phản hồi, số kết nối, lịch sử và audit. Lưu biên bản như bước 8, thêm revision PostgreSQL, báo cáo đối soát và mã bộ backup kết hợp đầu tiên.

| Thời điểm phát hiện lỗi | Hành động |
| --- | --- |
| Trước khi nhận ghi mới của người dùng | Giữ hệ thống trong bảo trì. Trở lại digest và cấu hình SQLite của Release 1, bỏ pre-deploy Alembic, dùng đúng bộ bốn file cùng mốc. Kiểm tra rồi mở lại. |
| Sau khi PostgreSQL đã nhận ghi mới | Chặn ghi, sao lưu trạng thái mới và xác định phần chênh lệch. Ưu tiên phục hồi với bản ứng dụng tương thích PostgreSQL. Chỉ quay lại SQLite sau khi chuyển ngược, đối soát dữ liệu mới và trạng thái đi kèm thành công. Nếu chưa có công cụ chuyển ngược đã kiểm chứng, giữ bảo trì để xử lý trên PostgreSQL. |

**Hoàn tất Release 2** khi các luồng chính đạt trên production, dữ liệu trước và sau chuyển đổi khớp, có bản backup kết hợp đã thử phục hồi và tài liệu vận hành đã cập nhật. Giữ bản sao Release 1 theo thời hạn đã thống nhất.

## Tài liệu liên quan

- [Kiến trúc hệ thống](../current/SYSTEM_ARCHITECTURE.md), [kiến trúc agent](../current/AGENT_ARCHITECTURE.md) và [yêu cầu sản phẩm](../current/PRD.md) mô tả các luồng cần bảo toàn.
- [Hướng dẫn vận hành hiện tại](../current/SETUP_AND_OPERATIONS.md) mô tả cấu hình, CLI và backup cấu hình SQLite. Cập nhật tài liệu này khi đường PostgreSQL đã chạy thành công.
- [Kế hoạch demo trước đây](DEPLOYMENT_PLAN.md) lưu phương án ưu tiên chi phí thấp. Ghi quyết định kiến trúc mới sau khi chọn ngân sách và nghiệm thu hạ tầng.
