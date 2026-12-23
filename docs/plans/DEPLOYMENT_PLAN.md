# Kế hoạch triển khai Text-to-SQL lên Internet

> Tài liệu này trình bày phương án Railway và SQLite cho demo. Kế hoạch hiện tại gồm [Release 1 dùng Vercel, Render và SQLite](DEPLOYMENT_IMPLEMENTATION_PLAN.md#release-1) và [Release 2 chuyển riêng Application DB sang PostgreSQL](DEPLOYMENT_IMPLEMENTATION_PLAN.md#release-2).

Ngày lập: 10/12/2026. Phạm vi đề xuất: demo đồ án, dữ liệu TPC-H mẫu, ít người dùng đồng thời. Lựa chọn nhà cung cấp và ngân sách cần xác nhận trước khi tạo tài nguyên cloud.

## 1. Phương án đề xuất

Triển khai frontend Next.js lên Vercel Hobby; backend FastAPI/LangGraph lên Railway Free, một instance và một volume bền vững; giữ DuckDB và các cơ sở dữ liệu SQLite trên volume. LLM sử dụng provider và model đã được kiểm chứng, cấu hình thông qua secrets của backend. Domain ban đầu dùng địa chỉ do nền tảng cấp. Vercel Hobby chỉ phù hợp sử dụng cá nhân, phi thương mại.

```text
Trình duyệt --HTTPS--> Vercel / Next.js
     |                       |
     +------ HTTPS + SSE ---> Railway / FastAPI + Agent
                                  |             |
                                  |             +--> LLM API
                                  +--> volume /app/data
                                       ├── app.db
                                       ├── checkpoints.sqlite
                                       ├── pending_approvals.sqlite
                                       └── tpch.duckdb
```

Đây là cấu hình ứng viên cho demo, chưa được xác nhận chạy ổn trong giới hạn Railway Free. Điều kiện quyết định là kiểm thử RAM đỉnh, thời gian chạy, SSE và dữ liệu sau khi dịch vụ ngủ, restart, redeploy. Không lưu thông tin nhạy cảm hoặc dữ liệu doanh nghiệp thật vào bản demo.

## 2. Cơ sở kiểm tra hiện trạng

- Cấu hình Docker Compose hiện tách frontend và backend; backend sử dụng `/app/data` cho SQLite, checkpoint, pending approvals và DuckDB. `src/api/main.py` tạo `AsyncSqliteSaver` trực tiếp; `src/agents/control_pipeline/pending_store.py` dùng SQLite riêng. Chuyển `DATABASE_URL` sang PostgreSQL chỉ chuyển application database, không tự động chuyển checkpoint và pending store.
- Backend container `text2sql-live-backend-1` đang chạy, `/ready` trả HTTP 200, application database, warehouse, checkpointer và pending store đều báo ready. Một lần đo `docker stats` lúc kiểm tra cho thấy backend 236,8 MiB và frontend 56,36 MiB. Backend không bị giới hạn 512 MB; đây chỉ là ảnh chụp tức thời, không phải phép đo đỉnh hoặc benchmark của bản cloud. Image hiện có được tạo ngày 10/12/2026 nhưng chưa chứng minh khớp toàn bộ working tree.
- Chưa thực hiện một lượt AI đầy đủ trong container cô lập 512 MB, chưa đo peak RAM, đồng thời, thời gian startup hay mức tiêu thụ LLM; chưa thể kết luận Railway đủ tài nguyên. `.venv` trên host hiện trỏ tới Python WindowsApps không truy cập được trong môi trường kiểm tra. Docker cho phép đọc trạng thái nhưng lệnh tạo container kiểm thử bị từ chối quyền truy cập Docker API; không có container kiểm thử nào được tạo.
- `data/tpch.duckdb` trên máy khoảng 27.799.552 byte; startup mặc định tạo lại TPC-H scale factor 0,1 nếu chưa có dữ liệu. Dockerfile hiện dùng user không đặc quyền và cố định port 8000. Frontend mặc định gọi `localhost:8000` nếu thiếu `NEXT_PUBLIC_API_URL`. API hiện cấu hình CORS `allow_origins=["*"]`. Chế độ production tắt quick-login demo; đăng ký thông thường tạo Analyst.
- Working tree hiện có nhiều thay đổi sẵn. Bản deploy lấy từ Git cần một revision được chọn rõ ràng; không giả định nội dung chưa commit sẽ tự xuất hiện trên cloud, không ghi đè thay đổi sẵn có.

## 3. Hạn mức và phương án dự phòng

| Thành phần | Hạn mức/điều kiện tại ngày lập | Hệ quả |
|---|---|---|
| Railway Free | $5 credit tài nguyên/tháng; 0,5 GB RAM/service; một volume 0,5 GB; sleep khi nhàn rỗi | Thử tải thực tế; credit hết thì service dừng đến kỳ sau, file volume được giữ. Theo dõi RAM, dung lượng, credit. |
| Vercel Hobby | Free, dành cho cá nhân/phi thương mại, có hạn mức | Dùng Next.js cho demo; đặt biến môi trường build cho từng môi trường. |
| Oracle Cloud Always Free | Tài khoản Always Free có thể dùng tổng 2 OCPU và 12 GB RAM trên Ampere A1 theo điều kiện hiện hành | Phương án miễn phí dự phòng khi Railway thiếu RAM. Phải kiểm tra khả năng tạo VM, tài khoản, ARM64, vận hành, backup và nguy cơ thu hồi VM nhàn rỗi. |
| Railway Hobby | Tối thiểu $5/tháng, $5 tính vào tài nguyên | Phương án dễ vận hành hơn khi chấp nhận trả phí; số tiền thực phụ thuộc mức sử dụng và chưa được ước tính cho workload này. |
| Render Free | 512 MB RAM; không có persistent disk; file local thay đổi bị mất khi restart/sleep | Không chọn với thiết kế SQLite hiện tại. |

Nếu Railway Free không vượt cổng RAM hoặc thời gian, ưu tiên đánh giá Oracle Free nếu giữ mục tiêu $0. Nếu Oracle không khả dụng hoặc không muốn quản trị máy chủ, cân nhắc Railway Hobby sau khi thống nhất ngân sách. Nếu chọn Oracle: cài Docker trên VM ARM64, kiểm tra build phụ thuộc/extension, volume, HTTPS/reverse proxy, firewall và cơ chế backup; có thể vẫn giữ frontend trên Vercel.

## 4. Các giai đoạn thực hiện

### Giai đoạn 0 — Chốt phạm vi và baseline

1. Xác nhận mục tiêu demo, số người đồng thời, thời điểm cần sẵn sàng, giới hạn ngân sách, provider LLM, cách cấp tài khoản và có cần giữ lịch sử sau demo không.
2. Chọn revision Git rõ ràng, tách các thay đổi đang làm dở khỏi bản triển khai theo thỏa thuận; ghi lại image/revision để rollback. Không đẩy secrets hoặc dữ liệu người dùng thật lên Git.
3. Kiểm thử container backend cô lập trên Linux với giới hạn 512 MB: khởi động từ volume trống và volume đã seed; đo thời gian khởi động, RAM nền, peak RAM và OOM trong ít nhất một lượt hỏi AI đơn giản, một lượt phân tích nhiều bước, SQL Workbench và luồng HITL. Đo một người và mức đồng thời theo phạm vi đã chọn. Theo dõi cả memory container/cgroup, không chỉ RSS của process.
4. Dùng dữ liệu và tài khoản test riêng; kiểm soát quota/chi phí LLM. Nếu không thể chạy lượt AI thật, ghi nhận là chưa kiểm chứng, không suy ra từ mức RAM nền. Kiểm tra startup có tải được DuckDB `tpch` extension trên mạng triển khai hoặc chuẩn bị extension/dữ liệu mẫu phù hợp.
5. Cổng quyết định: không OOM, `/ready` đạt, các luồng hoàn tất trong timeout và còn khoảng trống RAM, volume, credit đủ cho demo. Nếu không đạt, chuyển phương án dự phòng.

### Giai đoạn 1 — Chuẩn bị ứng dụng

1. Kiểm tra và chỉnh start command tương thích port do host cấp; đồng bộ healthcheck và cấu hình runtime. Đảm bảo non-root user ghi được volume gắn tại `/app/data` và thử restart/redeploy với volume thực.
2. Cấu hình chính xác `DATABASE_URL`, `CHECKPOINTS_DB_PATH`, `PENDING_APPROVALS_DB_PATH`, `DUCKDB_PATH` trỏ vào volume. Xác định giới hạn lưu trace/outputs và lưu ở đâu; tránh làm đầy volume.
3. Đặt `APP_ENV=production`, `DEBUG=false`, `ENABLE_DEMO_AUTH=false`; tạo JWT secret riêng tối thiểu 32 byte, lưu server-side. Cấp tài khoản Analyst và Admin theo quy trình riêng an toàn, không dựa vào quick-login hoặc mật khẩu mẫu. Kiểm tra chính sách mở đăng ký theo phạm vi demo.
4. Giới hạn CORS theo origin frontend được phép; giữ các kiểm soát SQL read-only, RBAC, chi phí, timeout, retry và audit. Giới hạn truy cập/nhịp gọi LLM và login phù hợp để tránh dùng hết quota; đặt ngân sách và cảnh báo ở provider nếu có.
5. Thiết lập `NEXT_PUBLIC_API_URL` là HTTPS origin của backend tại build time, không chứa secret; xác nhận CORS, auth và luồng SSE qua URL công khai. Kiểm tra timeout thực của nền tảng so với lượt phân tích và hành vi khi kết nối bị ngắt.
6. Chạy Ruff, test liên quan auth, SQL security/RBAC, persistence, approval và frontend; khắc phục lỗi trước khi triển khai. Thiết lập kiểm thử từ revision dự định deploy.

### Giai đoạn 2 — Deploy thử và xác nhận lưu trữ

1. Tạo project Railway, chọn Free, liên kết revision, gắn volume `/app/data`, cấu hình environment/secrets, domain HTTPS và healthcheck phù hợp. Volume chỉ xuất hiện lúc runtime, cần kiểm tra quyền ghi thực tế; không phụ thuộc dữ liệu tạo trong image tại mount point.
2. Khởi tạo hoặc nạp dữ liệu TPC-H mẫu an toàn; xác minh 8 bảng và số dòng, không chép file SQLite của người dùng thật. Kiểm tra `/health` và `/ready`, log không chứa secret.
3. Tạo project Vercel trỏ tới `src/frontend`, cấu hình API URL cho build và deploy từ cùng revision được chọn. Kiểm tra trang truy cập công khai, login và kết nối backend qua HTTPS.
4. Tạo dữ liệu test, restart và redeploy backend, xác minh tài khoản, lịch sử, checkpoint và phê duyệt còn nguyên. Chờ service ngủ rồi mở lại, đo thời gian thức dậy và xác minh không mất dữ liệu. Thử resume sau restart bằng đúng người dùng.

### Giai đoạn 3 — Kiểm thử đầu-cuối

1. Đăng nhập Analyst/Admin; kiểm tra truy cập trái phép, tách dữ liệu giữa tài khoản và UI. Thử câu hỏi tiếng Việt thông thường, hội thoại nhiều lượt, làm rõ và biểu đồ.
2. Kiểm thử SQL Workbench read-only, chặn DDL/DML, Analyst bị chặn cột PII, Admin theo đúng policy; kiểm tra audit. Thử HITL: tạo, duyệt/từ chối, resume và restart khi đang chờ.
3. Kiểm tra SSE hiển thị tiến trình, kết nối lại, timeout và lỗi LLM/quota; đo latency từ khu vực người dùng. Kiểm tra hành vi khi hết tài nguyên, báo lỗi rõ ràng và không bỏ qua guardrail.
4. Ghi kết quả, RAM đỉnh, thời gian thức dậy, dung lượng volume và tiêu thụ quota. Chỉ công bố link demo khi các luồng bắt buộc đạt và phương án backup/khôi phục đã thử thành công.

### Giai đoạn 4 — Vận hành, backup, rollback

1. Theo dõi `/ready`, lỗi API, RAM/OOM, volume và credit hosting/LLM. Kiểm tra dashboard trước ngày demo; với bản free chấp nhận có sleep và gián đoạn theo giới hạn nhà cung cấp.
2. Tạo backup định kỳ theo nhu cầu lưu giữ đã chọn và trước thay đổi schema/deploy quan trọng; lưu bản sao ở nơi khác, bảo vệ quyền truy cập. Dùng SQLite online backup hoặc dừng ghi để tạo snapshot nhất quán, có tính đến WAL; bảo toàn trạng thái liên quan giữa app DB, checkpoint và pending store. DuckDB sao lưu theo quy trình nhất quán của nó. Thử restore trên môi trường cô lập và ghi rõ thời điểm backup mới nhất.
3. Rollback: xác định bản image/revision trước, dừng ghi khi cần, sao lưu hiện trạng, triển khai lại bản trước; nếu schema không tương thích, phục hồi đồng bộ backup tương ứng. Xác nhận `/ready`, đăng nhập và truy vấn sau phục hồi. Không mặc định rollback code sẽ tự rollback database.
4. Khi nâng từ demo: xem xét PostgreSQL managed cho application DB; chuyển checkpoint và pending store cần thiết kế và kiểm thử riêng; xem xét backup, giám sát, tài khoản và scaling trước khi hỗ trợ nhiều người dùng.

## 5. Tiêu chí hoàn thành

- Có URL HTTPS frontend và backend, cấu hình từ revision có thể truy vết, secrets chỉ nằm trong môi trường server.
- `/ready` thành công; các luồng đăng nhập, truy vấn AI, SSE, SQL an toàn, RBAC, HITL và audit vượt kiểm thử đầu-cuối.
- Các tệp cần thiết tồn tại sau sleep/restart/redeploy; đã khôi phục thử từ backup.
- Đã ghi nhận peak RAM, latency, mức sử dụng storage/credit và giới hạn concurrency trong điều kiện demo; không khẳng định SLA hay khả năng phục vụ production từ kết quả demo.
- Có runbook ngắn để mở demo, kiểm tra trạng thái, khắc phục lỗi thường gặp và rollback.

## 6. Nguồn tham khảo

- [Railway Free plan](https://docs.railway.com/pricing/free-plan), [Railway volumes](https://docs.railway.com/volumes), [Railway pricing](https://railway.com/pricing).
- [Vercel Hobby](https://vercel.com/docs/plans/hobby), [Vercel terms](https://vercel.com/legal/terms).
- [Oracle Cloud Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm), [Render Free](https://render.com/docs/free).
- [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing): quota và chính sách sử dụng dữ liệu phụ thuộc tier/model; kiểm tra trước khi chọn.
