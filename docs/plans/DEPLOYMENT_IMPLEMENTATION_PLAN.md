# Kế hoạch triển khai Text-to-SQL trên Railway Free

Ngày cập nhật 23/12/2026. Railway Free được chọn thay OCI do không đăng ký được OCI. Chưa tạo service cloud.

<a id="chosen-stack"></a>

## Quyết định triển khai

Release 1 dùng **Railway Free cho backend**, **Vercel Hobby cho frontend**, **SQLite cho dữ liệu ứng dụng** và **bản sao nguyên vẹn của data/tpch.duckdb local** cho warehouse. LLM dùng Gemini Free Tier với billing tắt.

| Thành phần | Lựa chọn đã chốt |
| --- | --- |
| Backend | Một service Railway Free từ GitHub, giới hạn tối đa 0.5 GB RAM và 1 vCPU |
| Ngân sách | $0 phí gói và $5 usage credit mỗi chu kỳ tháng, không cần thẻ. Khi hết credit, service dừng đến chu kỳ tiếp theo |
| Dữ liệu | Một persistent volume 0.5 GB gắn vào `/app/data` chứa SQLite và bản sao DuckDB. Không lưu dữ liệu trên filesystem ephemeral của container |
| HTTPS và domain | Railway domain `*.up.railway.app` với SSL tự cấp và gia hạn |
| Frontend | Vercel Hobby cho dự án cá nhân, phi thương mại |
| Phát hành ban đầu | Railway kết nối với GitHub branch `main`, build từ Dockerfile trong repo và deploy sau khi PR merge qua CI gate |
| Release 2 | Chưa chọn PostgreSQL miễn phí bền vững. Giữ SQLite đến khi có lựa chọn không phát sinh phí |

Railway Free hiện cho một project tối đa ba services, mỗi service tối đa 0.5 GB RAM và 1 vCPU, cùng một volume 0.5 GB. $5 usage credit được cấp lại mỗi tháng. Credit tính cho CPU, RAM, egress và volume. Với workload này, service phải bật sleep khi idle. Kiểm tra usage trong dashboard vì tải liên tục có thể dùng hết credit.

### Điều kiện giữ chi phí bằng 0

- Railway Free có phí gói $0 và không yêu cầu thẻ. Free account có $5 usage credit mỗi tháng. Khi credit hết, services dừng và volume được giữ lại. Không chọn Hobby hoặc Pro.
- Tài khoản mới được trial 30 ngày với $5 credit một lần. Hết trial, chuyển workspace sang Free plan và redeploy. Trial $5 không thay thế $5 credit định kỳ của Free plan.
- Service Free ngủ sau khoảng 5–10 phút không có outbound traffic. Request đầu có cold start và đôi khi có thể trả 502. Đây là demo, không có uptime SLA.
- Railway volume tối đa 0.5 GB trong Free plan. DuckDB khoảng 27.8 MB, SQLite và checkpoint cũng phải nằm trong hạn mức này. Theo dõi disk usage.
- Google Cloud e2-micro không được chọn vì Free Tier cần billing account và usage vượt hạn mức có thể bị tính phí.
- Vercel Hobby miễn phí và giới hạn cho mục đích cá nhân, phi thương mại. Đây là phạm vi phù hợp cho demo đồ án. Xem [Hobby plan](https://vercel.com/docs/plans/hobby) và [Vercel Terms](https://vercel.com/legal/terms).
- Workflow `.github/workflows/cd.yaml` hiện là manual webhook flow và chưa triển khai lên Railway. Không dùng workflow đó cho auto deploy. Cấu hình Railway và Vercel chỉ auto deploy từ `main` sau khi GitHub required checks đã bật.
- Không đưa file `.env`, SQLite local, backup hoặc khóa Gemini vào Git, image hay frontend.

<a id="release-1"></a>

## Release 1 với SQLite

Release 1 đưa demo lên mạng và giữ nguyên SQLite. Phải kiểm tra backend dưới giới hạn bộ nhớ và khôi phục dữ liệu trước khi công khai.

### Bước 1. Đóng băng bản phát hành

1. **Gate local đã qua ngày 23/12/2026.** Ruff pass; backend CI pass với 1,298 passed, 8 skipped và 1 warning; frontend type-check pass, 266 test pass và Next.js build pass. Giữ benchmark riêng ngoài nghiệm thu deploy.
2. Đường khởi động production không sinh lại dữ liệu TPC-H. Khi DuckDB thiếu, thiếu `DUCKDB_EXPECTED_SHA256`, sai checksum hoặc sai schema, backend phải fail readiness. Backend chỉ dùng artifact đã xác minh, mở DuckDB read-only và không gọi seeder trong production. Hash cấu hình phải khớp manifest ở Bước 2.
3. Kiểm tra `.env.example` và workflow để CI không đòi secret thật. Tạo secrets runtime riêng trên Railway và Vercel.
4. Dùng một worker Uvicorn. Smoke test local với giới hạn Docker 512 MiB đạt readiness, đọc đủ 15.000 khách hàng, restart không đổi hash, chạy API dưới UID 10001 sau khi sửa quyền volume, và không OOM. Mức dùng quan sát sau readiness là 185.8 MiB. Đo lại trên Railway sau truy vấn vì runtime có thể khác local.
5. Sau khi các kiểm tra local hoàn tất, mở PR, chờ CI và review xanh, rồi merge vào `main`. Lưu merge SHA. Railway và Vercel chỉ được cấu hình auto deploy từ `main` sau khi required checks được bật.

**Điều kiện đạt tại máy phát triển** là Ruff, toàn bộ pytest, kiểm tra frontend và build Next.js xanh; image khởi động được sau khi cài warehouse; restart không thay hash DuckDB; API không tự tạo database TPC-H synthetic trên production; và kiểm thử dưới giới hạn RAM 512 MiB đạt.

**Cửa kiểm soát PR và merge `main`**. Chủ repo thực hiện push, mở PR và merge. Railway và Vercel chỉ theo dõi `main`. Ghi lại merge SHA rồi xác minh cả hai nền tảng deploy đúng phiên bản đó.

### Bước 2. Đóng băng warehouse local

**Đã hoàn tất local ngày 23/12/2026.** Nguồn duy nhất là `data/tpch.duckdb`. Bản copy độc lập nằm tại `data/deployment/release-1/tpch.duckdb` và bị Git ignore. Manifest được lưu trong `deployment/manifests/release-1-tpch.json`.

Kích thước `27,799,552` byte, SHA-256 `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`, DuckDB `1.5.5`. Hash nguồn trước copy, nguồn sau copy và bản copy đều khớp. Không có WAL. Row count gồm region 5, nation 25, supplier 1,000, customer 15,000, part 20,000, partsupp 80,000, orders 150,000 và lineitem 600,572.

Giữ `data/tpch.duckdb` làm nguồn phục hồi. Không commit warehouse vào Git.

### Bước 3. Tạo Railway project Free

1. Tạo hoặc đăng nhập Railway, liên kết GitHub và chọn Free plan. Không chuyển sang Hobby hoặc Pro.
2. Tài khoản mới có thể bắt đầu bằng trial 30 ngày với credit một lần. Sau khi trial kết thúc, chuyển workspace sang Free plan và redeploy. Xác nhận dashboard hiển thị phí gói $0 và usage credit định kỳ $5.
3. Tạo một project, một backend service và một volume 0.5 GB. Chỉ dùng một replica vì service có volume.
4. Chọn region gần người dùng nếu lựa chọn region có sẵn cho volume. Free service sẽ sleep khi idle, nên không đặt uptime kỳ vọng như VM always-on.
5. Kết nối source với repo và Dockerfile gốc. Chỉ bật auto deploy từ `main` sau khi `backend-ci` và `frontend-ci` đã được đặt thành required checks trên GitHub.

### Bước 4. Domain và HTTPS

1. Trong service backend, mở Networking → Public Networking và tạo Railway domain `*.up.railway.app`.
2. Cho service lắng nghe `0.0.0.0:8000`, sau đó cấu hình public networking trỏ tới port 8000. Railway tự cấp và gia hạn SSL.
3. Không cần VM, public IP, DuckDNS, Caddy, VCN hay firewall riêng. Không đưa port 8000 thành domain trực tiếp khác ngoài Railway networking.
4. Dùng URL HTTPS Railway làm `NEXT_PUBLIC_API_URL` ở Vercel và thêm đúng origin Vercel vào `CORS_ORIGINS` backend.

### Bước 5. Gắn volume và chép TPC-H

1. Gắn volume Railway vào `/app/data`. Volume chỉ được mount lúc container chạy, không phải lúc build image.
2. Tạo `/app/data/state` trên volume. Khi CLI đã liên kết với đúng Railway project, upload file bằng `railway volume files --volume <volume-name> upload data/deployment/release-1/tpch.duckdb /state/tpch.duckdb`. Đích CLI tính từ gốc volume, tương ứng chính xác với `/app/data/state/tpch.duckdb` trong container.
3. Tính SHA-256 của file local và file trên volume. Chỉ tiếp tục khi khớp manifest. Không commit warehouse vào Git hoặc đóng gói vào layer image.
4. SQLite `app.db`, `checkpoints.sqlite` và `pending_approvals.sqlite` được tạo mới trong `/app/data/state`. Không chép lịch sử hoặc SQLite local lên cloud.
5. Theo dõi tổng dung lượng để giữ cả DuckDB, SQLite, WAL và checkpoint trong 0.5 GB. Tạo backup ngoài Railway định kỳ.

### Bước 6. Cấu hình và khởi chạy backend

Tạo secrets và variables trong Railway service settings. Không lưu file `.env` hay secrets trong repo.

Các biến chính gồm `APP_ENV=production`, `DEBUG=false`, `API_HOST=0.0.0.0`, `API_PORT=8000`, `DATABASE_URL=sqlite+aiosqlite:////app/data/state/app.db`, `CHECKPOINTS_DB_PATH=/app/data/state/checkpoints.sqlite`, `PENDING_APPROVALS_DB_PATH=/app/data/state/pending_approvals.sqlite`, `DUCKDB_PATH=/app/data/state/tpch.duckdb`, `DUCKDB_EXPECTED_SHA256` lấy từ manifest Bước 2, `LLM_PROVIDER=gemini`, `ENABLE_DEMO_AUTH=false`, `PUBLIC_REGISTRATION_ENABLED=false`, `RATE_LIMITS_ENABLED=true`, `CORS_ORIGINS` là JSON array như `["https://<frontend-origin>"]`, `JWT_SECRET_KEY` và `GEMINI_API_KEY`. Tắt `LANGCHAIN_TRACING_V2` nếu không chủ động dùng tracing.

1. Sinh `JWT_SECRET_KEY` riêng cho deployment. Không dùng secret development hoặc password demo cũ.
2. Railway volume mặc định có quyền root. Set `RAILWAY_RUN_UID=0` để entrypoint chạy bước chuẩn bị volume, chown dữ liệu sang `appuser` rồi hạ quyền trước khi chạy Uvicorn. Không chạy tiến trình API dưới UID 0.
3. Build từ Dockerfile repo qua Railway. Chạy một worker Uvicorn, một replica và giới hạn RAM Free 0.5 GB. Không thêm background worker hoặc poller vì outbound traffic có thể ngăn service sleep và tiêu hao usage credit.
4. Kiểm tra `/health` và `/ready` sau khi volume đã chứa đúng file và checksum.
5. Tạo một tài khoản Admin và một Analyst bằng `scripts/provision_user.py`. Dùng password dài, chỉ lưu trong password manager.

### Bước 7. Đưa frontend lên Vercel Hobby

1. Tạo project cá nhân trên Hobby. Đặt root directory là src/frontend.
2. Dùng phiên bản Node khớp lockfile và workflow CI. Chạy npm ci, type-check, Vitest và Next.js build trước khi deploy.
3. Đặt `NEXT_PUBLIC_API_URL` bằng URL HTTPS Railway backend. Đặt `NEXT_PUBLIC_ENABLE_DEMO_AUTH=false`.
4. Thêm đúng origin Vercel vào CORS_ORIGINS của backend. Không dùng wildcard. Build lại frontend sau mỗi lần đổi biến NEXT_PUBLIC.
5. Xác minh frontend và backend chạy HTTPS. Vercel Hobby chỉ dùng cho mục đích cá nhân, phi thương mại.

### Bước 8. Nghiệm thu demo

Chạy kiểm tra không LLM trước. Dùng `scripts/deployment_smoke.py` với HTTPS origin và tài khoản thử để kiểm tra health, login, vai trò, conversation ownership, SQL request, HITL và PII denial.

Sau smoke, kiểm tra có giới hạn một lượt Gemini Free Tier để xác nhận câu hỏi khách hàng trả COMPLETED và SSE phát trực tiếp. Không thực hiện benchmark live trên Free service.

Ghi lại bằng chứng cho các mục sau:

- Analyst bị chặn khi truy vấn c_phone. Admin chỉ được cấp quyền cần thiết.
- Người khác không đọc hội thoại và không phê duyệt SQL thay chủ sở hữu.
- SQL COUNT(c_custkey) trả 15.000. Kết quả giữ nguyên sau restart.
- Câu hỏi Gemini có trạng thái hoàn tất, không PARTIAL. SSE gửi event đầu trước khi request hỏi kết thúc.
- SHA-256 DuckDB trên Railway volume khớp manifest sau restart.
- RAM container dưới giới hạn Railway Free 0.5 GB, usage credit còn đủ và volume còn chỗ.
- Public signup tắt, API chỉ truy cập qua Railway HTTPS domain và certificate hợp lệ.
- Service sleep sau thời gian idle, request đầu có thể cold start, sau đó readiness và SSE hoạt động.

### Bước 9. Backup và vận hành

1. Dùng `scripts/backup_state.py` để tạo backup nhất quán của SQLite, checkpoint, approvals và DuckDB. Lưu backup mã hóa ngoài Railway.
2. Restore thử về thư mục local cô lập. Đối chiếu số user, conversation, message, SQL run và checksum warehouse.
3. Sau mỗi deploy trên `main`, kiểm tra `/ready`, login, SSE, approval và checksum. Giữ service ở một replica để tránh nhiều writer vào SQLite.
4. Theo dõi Railway usage và dung lượng volume. Khi $5 usage credit hết, Free services dừng đến chu kỳ kế tiếp, volume được giữ lại. Không nâng gói để khôi phục service nếu vẫn phải giữ chi phí bằng 0.
5. Lưu ý service sleep, cold start và khả năng Railway trả 502 cho request đầu sau khi thức. Vercel frontend và Railway backend cần kiểm tra lại bằng HTTPS sau mỗi deploy.

<a id="release-2"></a>

## Release 2 và điều kiện mở lại

Chưa chọn dịch vụ PostgreSQL bền vững, miễn phí và không buộc chuyển sang billing có thể phát sinh phí. Vì vậy Release 2 đang hoãn. Giữ SQLite cho đến khi có provider phù hợp và đã xác minh quota, thời hạn lưu trữ, backup, billing và phương án quay lui. Không dùng Free Postgres có thời hạn như nơi lưu dữ liệu production lâu dài.

## Nguồn dịch vụ

- [Railway Free plan](https://docs.railway.com/pricing/free-plan)
- [Railway plans and resource pricing](https://docs.railway.com/pricing/plans)
- [Railway volume reference](https://docs.railway.com/volumes/reference)
- [Railway volume usage and permissions](https://docs.railway.com/volumes)
- [Railway serverless sleep behavior](https://docs.railway.com/deployments/serverless)
- [Railway public networking and SSL](https://docs.railway.com/networking/public-networking)
- [Railway GitHub service deployment](https://docs.railway.com/services)
- [Google Cloud Free Tier billing and usage limits](https://docs.cloud.google.com/free/docs/free-cloud-features)
- [Vercel Hobby plan](https://vercel.com/docs/plans/hobby)
- [Vercel Terms](https://vercel.com/legal/terms)
