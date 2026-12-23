# Kế hoạch triển khai Text-to-SQL trên Oracle Always Free

Ngày cập nhật 23/12/2026. Trạng thái lựa chọn dịch vụ đã chốt, chưa tạo tài nguyên cloud.

<a id="chosen-stack"></a>

## Quyết định triển khai

Release 1 dùng **OCI Always Free cho backend**, **Vercel Hobby cho frontend**, **SQLite cho dữ liệu ứng dụng** và **bản sao nguyên vẹn của data/tpch.duckdb local** cho warehouse. LLM dùng Gemini Free Tier với billing tắt.

| Thành phần | Lựa chọn đã chốt |
| --- | --- |
| Backend | Một VM Oracle Cloud VM.Standard.E2.1.Micro, AMD x86, trong home region, chỉ khi Console đánh dấu Always Free Eligible |
| Tài nguyên VM | 1 GB RAM, 1/8 OCPU, một boot volume mặc định trong tổng hạn mức Block Volume Always Free |
| Dữ liệu | SQLite và DuckDB đặt trên filesystem bền vững của VM. Không dùng filesystem trong container làm nơi lưu dữ liệu |
| HTTPS và DNS | DuckDNS subdomain miễn phí trỏ tới public IPv4 của VM, Caddy reverse proxy và tự gia hạn TLS |
| Frontend | Vercel Hobby cho dự án cá nhân, phi thương mại |
| Phát hành ban đầu | Build image linux/amd64 từ SHA đã kiểm thử, chuyển image qua SSH tới VM. Không cần mua registry |
| Release 2 | Chưa chọn PostgreSQL miễn phí bền vững. Giữ SQLite đến khi có lựa chọn không phát sinh phí |

Oracle công bố tối đa hai VM E2.1.Micro Always Free, mỗi VM có 1 GB RAM và 1/8 OCPU. Hạn mức Block Volume là 200 GB tổng cộng cho boot volume và data volume, cộng tối đa năm volume backup trong home region. Hạn mức và điều kiện có thể đổi, nên kiểm tra lại ngay trước khi tạo tài nguyên. Xem [Oracle Always Free Resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm).

### Điều kiện giữ chi phí bằng 0

- Dùng OCI Free Tier và chỉ chọn tài nguyên có nhãn **Always Free Eligible**. Không nâng lên Pay As You Go. Nếu Console hiện chi phí hoặc không còn capacity cho shape miễn phí, dừng lại và chờ, không chọn shape trả phí.
- Oracle có thể xác minh thẻ bằng một khoản authorization 1 USD rồi đảo ngược khoản đó. Ngân hàng có thể mất thêm thời gian mới hiển thị khoản hoàn. Xem [Oracle payment verification](https://docs.oracle.com/en-us/iaas/Content/Billing/Tasks/changingpaymentmethod.htm).
- Oracle có chính sách thu hồi VM Always Free bị xem là nhàn rỗi trong cửa sổ bảy ngày. Vì vậy đây là demo miễn phí, không có SLA và không phù hợp nếu cần uptime được bảo đảm. Xem chính sách trong [Always Free Resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm).
- Vercel Hobby miễn phí và giới hạn cho mục đích cá nhân, phi thương mại. Đây là phạm vi phù hợp cho demo đồ án. Xem [Hobby plan](https://vercel.com/docs/plans/hobby) và [Vercel Terms](https://vercel.com/legal/terms).
- Không tạo Render Persistent Disk, Render Postgres, S3, Load Balancer trả phí hay dịch vụ thử có thời hạn.
- Không đưa file .env, database SQLite của máy local, backup, khóa Gemini hay token DuckDNS vào Git, image hoặc frontend.

<a id="release-1"></a>

## Release 1 với SQLite

Release 1 đưa demo lên mạng và giữ nguyên SQLite. Phải kiểm tra backend dưới giới hạn bộ nhớ và khôi phục dữ liệu trước khi công khai.

### Bước 1. Đóng băng bản phát hành

1. Chạy Ruff, toàn bộ pytest, kiểm tra frontend và build Next.js. Tắt LangSmith tracing trong test để tránh gửi trace ra ngoài. Giữ benchmark riêng ngoài nghiệm thu deploy.
2. Đường khởi động production không sinh lại dữ liệu TPC-H. Khi DuckDB thiếu, thiếu `DUCKDB_EXPECTED_SHA256`, sai checksum hoặc sai schema, backend phải fail readiness. Backend chỉ dùng artifact đã xác minh, mở DuckDB read-only và không gọi seeder trong production. Hash cấu hình phải khớp manifest ở Bước 2.
3. Kiểm tra .env.example và workflow để CI không đòi secret thật. Tạo secret runtime riêng trên VM.
4. Dùng một worker Uvicorn với giới hạn Docker tối đa 512 MiB. Đo trước đây đạt peak 246,69 MiB, không dùng swap và không có OOM. Smoke test image production hiện tại đạt readiness, đọc 15.000 khách hàng, restart không đổi hash, mức dùng RAM sau truy vấn là 195 MiB và không OOM. Đo lại trên VM 1 GB vì Linux host, Docker và Caddy cũng dùng RAM.
5. Sau khi các kiểm tra local hoàn tất, mở PR, chờ CI và review xanh, rồi merge vào `main`. Lưu merge SHA và dùng đúng SHA đó để build image.

**Điều kiện đạt tại máy phát triển** là Ruff, toàn bộ pytest, kiểm tra frontend và build Next.js xanh; image khởi động được sau khi cài warehouse; restart không thay hash DuckDB; API không tự tạo database TPC-H synthetic trên production; và kiểm thử dưới giới hạn RAM 512 MiB đạt.

**Cửa kiểm soát PR và merge `main`**. Chủ repo thực hiện push, mở PR và merge. Không tạo VM hoặc tài nguyên cloud trước mốc merge. Ghi lại merge SHA rồi chỉ build và triển khai đúng SHA đó.

### Bước 2. Đóng băng warehouse local

Nguồn duy nhất là data/tpch.duckdb local. Bản thử gần nhất có 27.799.552 byte và SHA-256 C759F7CA4E6915B1DAD85A6417D584C291373B7A8A99678DEE0D991071E1EDA3.

1. Dừng các tiến trình có thể ghi warehouse và xác nhận không có file WAL.
2. Tạo bản sao độc lập trong thư mục tạm. So hash nguồn trước và sau khi copy với hash bản sao.
3. Ghi manifest gồm tên file, kích thước, SHA-256, phiên bản DuckDB và số dòng tám bảng.
4. Giữ bản gốc local làm nguồn phục hồi. Không commit warehouse vào Git.

### Bước 3. Tạo tài khoản và VM OCI

1. Tạo tài khoản OCI Free Tier. Ghi rõ đây là Free Tier, không bấm nâng cấp trả phí.
2. Chọn home region có capacity phù hợp. Chỉ dùng VM.Standard.E2.1.Micro AMD x86 và image Ubuntu hoặc Oracle Linux được đánh dấu Always Free Eligible.
3. Nếu gặp out-of-host-capacity, dừng và thử lại sau. Không đổi sang paid shape.
4. Dùng SSH key, tắt xác thực SSH bằng password, cài cập nhật bảo mật và tạo một user vận hành không dùng root cho Docker.
5. Tạo VCN public subnet và Internet Gateway. Cho phép ingress SSH port 22 chỉ từ IP quản trị. Mở TCP 80 và 443 cho web. Không công khai port 8000.
6. Giữ boot volume trong hạn mức miễn phí. Nếu tạo data volume riêng, tổng dung lượng boot và data volume phải không vượt 200 GB và volume phải nằm trong home region.

### Bước 4. DNS, HTTPS và firewall

1. Tạo hai DuckDNS subdomain nếu có staging và production. Token DuckDNS chỉ lưu trên máy vận hành và VM, không dán vào chat hoặc commit.
2. Cập nhật DNS A record tới public IPv4 của VM. Nếu IP đổi sau khi stop/start, cập nhật DNS trước khi khởi động reverse proxy.
3. Cài Caddy trên VM hoặc chạy Caddy container. Đặt proxy từ domain backend tới 127.0.0.1:8000. Mở port 80 và 443 trong VCN security list và firewall hệ điều hành.
4. Caddy có thể tự lấy và gia hạn chứng chỉ cho public DNS name khi domain đã trỏ đúng VM và port 80/443 truy cập được. Xem [Caddy Automatic HTTPS](https://caddyserver.com/docs/automatic-https) và [DuckDNS](https://www.duckdns.org/).

### Bước 5. Tạo persistent data directory và chép TPC-H

1. Tạo thư mục state trên boot volume hoặc data volume bền vững. Cấu hình Docker mount thư mục này vào /app/data/state.
2. Chép bản sao DuckDB từ máy local qua SSH vào file tạm nằm trên volume bền vững. Trên VM, tính lại SHA-256 trước khi đổi tên file sang tpch.duckdb.
3. So hash trên VM với manifest. Đặt quyền file để app chỉ đọc warehouse. Chặn readiness nếu hash hoặc schema không đúng.
4. Các file SQLite app.db, checkpoints.sqlite và pending_approvals.sqlite được tạo mới trong thư mục state. Không chép lịch sử hoặc SQLite local lên cloud.

### Bước 6. Cấu hình và khởi chạy backend

Tạo file môi trường chỉ đọc được bởi user vận hành, ví dụ /etc/querypilot/backend.env. Không lưu file này trong repo.

Các biến chính gồm APP_ENV=production, DEBUG=false, API_HOST=0.0.0.0, API_PORT=8000, DATABASE_URL=sqlite+aiosqlite:////app/data/state/app.db, CHECKPOINTS_DB_PATH=/app/data/state/checkpoints.sqlite, PENDING_APPROVALS_DB_PATH=/app/data/state/pending_approvals.sqlite, DUCKDB_PATH=/app/data/state/tpch.duckdb, DUCKDB_EXPECTED_SHA256 lấy từ manifest Bước 2, LLM_PROVIDER=gemini, ENABLE_DEMO_AUTH=false, PUBLIC_REGISTRATION_ENABLED=false, RATE_LIMITS_ENABLED=true, CORS_ORIGINS chứa đúng origin frontend, JWT_SECRET_KEY và GEMINI_API_KEY. Tắt LANGCHAIN_TRACING_V2 nếu không chủ động dùng tracing.

1. Sinh JWT_SECRET_KEY riêng cho deployment. Không dùng secret development hoặc password demo cũ.
2. Cài một tài khoản Admin và một Analyst riêng bằng scripts/provision_user.py. Dùng password dài, chỉ lưu trong password manager.
3. Build image linux/amd64 từ SHA đã đóng băng trên máy tin cậy. Dùng docker save, truyền tar qua SSH và docker load trên VM. Xóa tar tạm sau khi xác minh image.
4. Chạy một container API với restart policy unless-stopped, một worker, RAM cap 512 MiB và bind port host 127.0.0.1:8000. Giữ Caddy là cổng công khai duy nhất.
5. Kiểm tra /health và /ready trước khi nối frontend.

### Bước 7. Đưa frontend lên Vercel Hobby

1. Tạo project cá nhân trên Hobby. Đặt root directory là src/frontend.
2. Dùng phiên bản Node khớp lockfile và workflow CI. Chạy npm ci, type-check, Vitest và Next.js build trước khi deploy.
3. Đặt NEXT_PUBLIC_API_URL bằng URL HTTPS DuckDNS backend. Đặt NEXT_PUBLIC_ENABLE_DEMO_AUTH=false.
4. Thêm đúng origin Vercel vào CORS_ORIGINS của backend. Không dùng wildcard. Build lại frontend sau mỗi lần đổi biến NEXT_PUBLIC.
5. Xác minh frontend và backend chạy HTTPS. Vercel Hobby chỉ dùng cho mục đích cá nhân, phi thương mại.

### Bước 8. Nghiệm thu staging

Chạy kiểm tra không LLM trước. Dùng scripts/deployment_smoke.py với HTTPS origin và tài khoản thử để kiểm tra health, login, vai trò, conversation ownership, SQL request, HITL và PII denial.

Sau smoke, kiểm tra có giới hạn một lượt Gemini Free Tier để xác nhận câu hỏi khách hàng trả COMPLETED và SSE phát trực tiếp. Không thực hiện benchmark live trong production.

Ghi lại bằng chứng cho các mục sau:

- Analyst bị chặn khi truy vấn c_phone. Admin chỉ được cấp quyền cần thiết.
- Người khác không đọc hội thoại và không phê duyệt SQL thay chủ sở hữu.
- SQL COUNT(c_custkey) trả 15.000. Kết quả giữ nguyên sau restart.
- Câu hỏi Gemini có trạng thái hoàn tất, không PARTIAL. SSE gửi event đầu trước khi request hỏi kết thúc.
- SHA-256 DuckDB trên VM khớp manifest sau restart.
- RAM container dưới 512 MiB, host không OOM, swap và disk usage được ghi lại.
- Public signup tắt, port 8000 không truy cập trực tiếp và HTTPS certificate hợp lệ.

### Bước 9. Backup, khôi phục và chuyển sang production

1. Dùng scripts/backup_state.py để tạo backup nhất quán của SQLite, checkpoint, approvals và DuckDB. Đọc help của script để chọn thư mục backup ngoài thư mục nguồn.
2. Tải backup mã hóa về máy local qua SSH. OCI volume backups có giới hạn số lượng, nên không xem snapshot là bản backup duy nhất.
3. Restore thử vào một thư mục hoặc volume cô lập. Đối chiếu số user, conversation, message, SQL run và checksum warehouse.
4. Nếu có capacity Always Free, tạo VM production riêng trong cùng home region và lặp lại các bước 3–8. Nếu không có, không tạo paid VM. Chỉ chuyển staging VM sang production sau khi đã backup, xác nhận downtime và đổi origin/CORS theo kế hoạch.
5. Sau deploy, kiểm tra /ready, login, SSE, approval, checksum và RAM qua HTTPS. Giữ image trước đó để rollback ứng dụng mà không thay data volume.
6. Theo dõi Oracle email và usage page. Sao lưu định kỳ, lưu ý chính sách reclaim VM nhàn rỗi. Không có uptime guarantee.

<a id="release-2"></a>

## Release 2 và điều kiện mở lại

Chưa chọn dịch vụ PostgreSQL bền vững, miễn phí và không buộc chuyển sang billing có thể phát sinh phí. Vì vậy Release 2 đang hoãn. Giữ SQLite cho đến khi có provider phù hợp và đã xác minh quota, thời hạn lưu trữ, backup, billing và phương án quay lui. Không dùng Free Postgres có thời hạn như nơi lưu dữ liệu production lâu dài.

## Nguồn dịch vụ

- [Oracle Always Free Resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)
- [Oracle payment verification](https://docs.oracle.com/en-us/iaas/Content/Billing/Tasks/changingpaymentmethod.htm)
- [OCI public subnet and security rules](https://docs.oracle.com/en-us/iaas/Content/Network/Tasks/scenarioa.htm)
- [Vercel Hobby plan](https://vercel.com/docs/plans/hobby)
- [Vercel Terms](https://vercel.com/legal/terms)
- [DuckDNS](https://www.duckdns.org/)
- [Caddy Automatic HTTPS](https://caddyserver.com/docs/automatic-https)
