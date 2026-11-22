# Biên bản nghiệm thu Phase 7 · Bản demo dùng chung

## Cập nhật nghiệm thu cục bộ ngày 2026-11-17

Phạm vi đợt này là bản build Compose cục bộ vì chưa có staging HTTPS. Build từ cây làm việc hiện tại trên HEAD `60f80cd43e9f30d9a68f0d8e7b94f4724b81cf85`, gồm các thay đổi Phase 6–7 có sẵn chưa commit. Dùng project `querypilot-phase7-nov17`, volume mới và cổng chỉ bind loopback. Image backend `sha256:28ab89465bc35ad97fd2695b429482eba21a8d1c01475fe13735ff9387e02c38`, frontend `sha256:52cda1e678be384a7afc867081833984cedd2442eddd26fbe01536b15348fd41`.

| Hạng mục | Kết quả đợt này |
| --- | --- |
| Build và cấu hình | `docker compose build` qua cho cả hai image. Browser đăng ký qua origin API cục bộ được đưa vào lúc build. `/ready` trả 200 cho cả bốn dependency và `/health` trả healthy. Ca 503 và phục hồi riêng từng dependency chạy qua test API cô lập. |
| Hồi quy | Ruff và type-check qua. Backend runner có 102 ca API và 29 ca HITL đạt, xác nhận dữ liệu thường ngày giữ nguyên. Vitest có 129 ca qua trong 29 file. DuckDB connector có 10 ca qua khi chạy lại sau khi cài xong extension TPC-H. Lần chạy trước đó tranh chấp file extension trên Windows và có 9 lỗi setup. |
| Hai tài khoản | API tạo hai Analyst. U2 nhận 404 khi đọc, đổi tên, xóa và gửi tiếp bằng ID của U1, cũng như khi xác nhận approval thật của U1. Browser Edge đăng ký Analyst, mở hội thoại, đăng xuất hai tab và đăng nhập U2 trên image này. Đã kiểm focus bàn phím và chiều rộng 375 px. Browser mở bảng lượt đầu, tải lại thấy cả hai lượt và chuyển Anh sang Việt vẫn giữ đúng hội thoại. |
| Gemini và TPC-H | Lần đầu Gemini trả 401 vì khóa bị từ chối. Sau khi người vận hành thay khóa và tạo lại container thử, model `gemini-3.5-flash-lite` hoàn tất hai lượt thật trong cùng chat. SQL lượt đầu dùng `SELECT`, lọc `o_orderdate` và tính doanh thu thuần sau chiết khấu. Kết quả 1995 và 1996 khớp truy vấn DuckDB read-only độc lập sau khi làm tròn hai chữ số. |
| HITL và audit | Hai lượt thật có cảnh báo. API tiếp tục thành công và trả lại kết quả đã lưu khi gửi lại quyết định. Audit có sự kiện thành công gắn đúng hai `turn_id` và đúng một thực thi cho mỗi approval. Đăng nhập lại và đọc lịch sử không thêm audit thực thi. Hủy, hết hạn, cạnh tranh và timeout có test cô lập. |
| Phục hồi | Tạo thêm một cảnh báo thật còn chờ. Dừng backend thử trước khi archive cả hai volume và giải nén vào project restore riêng. Backend restore đạt readiness. Đăng nhập lại, đọc được hai lượt hoàn tất, giữ nguyên checkpoint và đọc được cảnh báo còn chờ với ID gốc. Gửi lại quyết định đã xử lý không ghi thêm sự kiện thực thi. |

Staging HTTPS, ca đồng thời có đảo thứ tự và timeout qua toàn bộ stack, cùng các tương tác trình duyệt còn lại vẫn cần bằng chứng theo ma trận Phase 7. Báo cáo chưa xác nhận bản demo sẵn sàng dùng chung.

Ngày 2026-11-14. Kết quả đối chiếu theo [Kế hoạch Phase 7](../plan/PHASE_7_IMPLEMENTATION_PLAN.md). Ngoài OPS-01/OPS-02 và regression test, lượt browser kiểm tra build Compose cục bộ với hai tài khoản thử, TPC-H, resource confirmation, lịch sử và đăng xuất.

## Kết quả triển khai

- Frontend Docker nhận `NEXT_PUBLIC_API_URL` dưới dạng build arg và nhúng URL vào bundle; Compose yêu cầu giá trị này thay vì dựa vào biến runtime không có tác dụng với Next.js client bundle. `.env.example` mô tả cấu hình URL có thể truy cập từ trình duyệt.
- `/ready` và `/api/v1/ready` trả readiness riêng với kiểm tra database ứng dụng, đủ tám bảng TPC-H có dữ liệu, checkpoint store và pending-approval store. `/health` giữ hành vi tương thích cũ, không kiểm tra dependency.
- Readiness kiểm tra application DB có thể kết nối, đủ bảng schema và chạy `SELECT 1`; hai kho SQLite có probe ghi rồi rollback. Probe đồng bộ được đưa khỏi event loop và transaction probe luôn rollback, kể cả khi task bị hủy.
- Sửa đồng bộ DuckDB: estimate dùng cursor độc lập; timeout ngắt đúng cursor của truy vấn và đợi worker kết thúc trước khi đóng cursor. Thay đổi này được giữ tối thiểu quanh nguyên nhân gây tranh chấp/timeout.
- Khi đổi tài khoản qua đăng xuất, AuthGuard trước đó đưa query string `conversation` vào URL đăng nhập. Tài khoản mới vì vậy thử tải chat của tài khoản cũ và hiện lỗi 404. Context đánh dấu đăng xuất chủ động; AuthGuard điều hướng về `/login` sạch. Deep link vẫn được giữ khi phiên hết hạn ngoài ý muốn.
- Không đổi giao diện trực quan Workspace trong Phase 7; sửa luồng auth và giữ nguyên các thay đổi UI sẵn có từ Phase 6.

## Ma trận nghiệm thu

| Hạng mục | Kết quả | Bằng chứng và giới hạn |
| --- | --- | --- |
| OPS-01: URL API được đưa vào lúc build | Đạt ở cấu hình/build cục bộ | Build Docker sản xuất frontend thành công với URL API cục bộ `http://localhost:18081`; trình duyệt xác nhận build chạy. Đây không phải URL public của demo. |
| OPS-02: readiness phản ánh database thật | Đạt trên backend Docker cục bộ | `/ready` trả HTTP 200 với `application_database`, `warehouse`, `checkpointer`, `pending_store` đều `ready`; `/health` trả `healthy` và `database: not_checked`. Container và volume thử nghiệm đã được dọn sau khi kiểm tra. |
| Readiness trả 503 khi dependency không sẵn sàng; phục hồi sau khi sửa schema Application DB | Đạt ở regression tests | ASGI tests kiểm mã 503 khi probe báo lỗi; API tests kiểm schema Application DB thiếu/được phục hồi và lỗi warehouse. Read-only được kiểm cho checkpointer/pending store; chưa có test riêng cho Application DB, probe này chỉ yêu cầu `SELECT 1`. Chưa nghiệm thu trên demo public. |
| Timeout đồng thời không chặn truy vấn độc lập | Đạt ở test connector | Test DuckDB cục bộ/in-memory xác nhận truy vấn thứ nhất timeout trong khi truy vấn thứ hai vẫn thành công; thêm 160 lần estimate tổng cộng trên 8 luồng. Không phải tải đồng thời từ hai tài khoản trên demo public. |
| Phục hồi database ứng dụng và dữ liệu TPC-H | Đạt một phần ở test/API và restore Docker cô lập | API test dùng database tạm để tạo lỗi rồi phục hồi schema; tình huống TPC-H lỗi/phục hồi được bao phủ bởi test. Đã dừng backend đúng Compose project, archive hai volume, restore vào project/volume mới và nhận `/ready` HTTP 200 với bốn dependency ở trạng thái `ready`. Chưa xác nhận lịch sử, HITL/pending hoặc checkpoint cũ sau restore; chưa chạy trên demo public. |
| SELECT-only, RBAC và quyền sở hữu hội thoại | Đạt một phần trên build Compose cục bộ | Hai tài khoản thử được tạo qua form; U1 đọc C1 trả 200, U2 đọc/đổi tên/xóa C1 đều trả 404. U2 không thấy nội dung C1 trên UI. Chưa kiểm API cho turn ID và approval ID; chưa chạy trên demo public. |
| HITL/resource confirmation qua browser | Đạt một lượt | UI hiển thị `29,907,456 B`, `650,572` rows và SQL preview trước khi chạy; sau Continue, truy vấn chỉ đọc hoàn tất một lần. Chưa kiểm hết hạn 900 giây, hủy, lặp approval hoặc U2 duyệt approval của U1 qua API. |
| TPC-H qua model và Control Pipeline | Đạt một phần trên build Compose cục bộ | Runtime provider là Gemini, tier-1 model cấu hình `gemini-3.5-flash-lite`; câu hỏi aggregate TPC-H sinh `SELECT`, resource guard yêu cầu xác nhận, sau đó DuckDB trả đủ 10 rows. Query details đánh dấu AST Verified/Read-only Guaranteed. Chưa đối chiếu kết quả độc lập với DuckDB read-only và chưa xác nhận audit event gắn đúng turn như yêu cầu 7C. Không ghi API key hoặc câu hỏi vào báo cáo. |
| Hai tài khoản và lưu lịch sử | Đạt một phần trên build Compose cục bộ | U1 là Analyst, tạo C1, refresh/đăng xuất/đăng nhập lại vẫn đọc được câu trả lời; U2 không có C1 trong danh sách và không đọc được C1 qua API. Chưa kiểm tra hỏi tiếp và hai lượt đã lưu như ca 7C. Tài khoản/dữ liệu chỉ tồn tại trong volume smoke test đã dọn. |
| Đăng xuất khỏi chat có query string | Đạt một phần trên build Docker mới nhất và integration test | Browser thật: hai tab cùng phiên, đăng xuất ở tab đầu đưa cả hai về `/login` sạch. Integration test với AuthProvider, AuthGuard và LoginPage kiểm tra cả U2 đã có trước khi tới sự kiện logout lẫn đăng nhập U2 sau khi URL được làm sạch; cả hai đường đi kết thúc ở `/workspace` sạch. Chưa lặp lại thao tác đăng nhập U2 bằng trình duyệt trên image mới nhất. |
| Tiếng Việt/Anh, bàn phím, nhãn và viewport 375 px | Đạt trong phần đã kiểm | Đổi EN→VI→EN hoạt động; form login có label và Tab đi theo thứ tự nút/field/submit; ở 375 px không tràn document ngang. Bảng kết quả có vùng cuộn ngang. Kiểm desktop viewport 1280 px không tràn document. |
| Theme tối và reduced motion | Chưa nghiệm thu đầy đủ | Không thấy điều khiển theme; browser báo `prefers-color-scheme: dark` nhưng giao diện vẫn sáng. `prefers-reduced-motion` của browser là false; chưa mô phỏng setting reduce. |
| Đồng thời, hủy/hết hạn và phục hồi trên volume triển khai | Chưa nghiệm thu | Connector concurrency và recovery có regression tests cục bộ, nhưng chưa chạy hai session live hay snapshot/restore trên volume bản demo. |

## Kiểm tra chất lượng

| Kiểm tra | Kết quả |
| --- | --- |
| Backend API runner cô lập | 102 test qua. |
| Backend HITL runner cô lập | 29 test qua. |
| `tests/utils/test_db_connector.py` | 10 test qua. |
| `ruff check . --no-cache` | Qua. |
| Frontend type-check | Qua. |
| Vitest | 29 file, 129 test qua, gồm AuthGuard và AuthProvider/storage-event logout/deep-link regressions. |
| Frontend production build | Qua; có cảnh báo dependency effect `scrollToTurnId` tại `ConversationPanel.tsx:63` từ phần UI hiện có. |
| Docker image backend và frontend | Build frontend production trên mã cuối qua; chạy build mới nhất ở `localhost:13000` cùng backend restore cục bộ tại `localhost:18081`; browser thật xác nhận logout đồng bộ trên hai tab. |
| `docker compose config --quiet` | Qua khi có `NEXT_PUBLIC_API_URL`; Compose báo thiếu cấu hình nếu không cấp URL. |
| Readiness/health trên backend Docker đang chạy | Qua; kết quả API nêu trong ma trận nghiệm thu. |
| `git diff --check` | Qua với `core.whitespace=cr-at-eol`; báo cáo cũng không có whitespace thừa. |
| `graphify update .` | Qua sau các sửa đổi code cuối; graph có 2.858 node và 7.969 edge. |
| Review theo `requesting-code-review` | Hoàn tất với `gpt-6.1-sol`, xhigh: không có Critical/Important/Minor, verdict Ready to merge. Reviewer replay độc lập luồng storage event trễ và xác nhận các phát hiện cũ đã đóng; kết quả Docker được đối chiếu với bằng chứng đã ghi. |

Frontend dependency installation/build đã báo 17 npm audit advisories (9 moderate, 5 high, 3 critical); Phase 7 không cập nhật dependency để xử lý chúng. Đây là mục cần đánh giá riêng trước khi đưa demo ra môi trường rộng hơn.

## Quy trình bàn giao, tái triển khai và khôi phục

Các bước dưới đây là thủ tục đề xuất, chưa chạy trên môi trường public. Chỉ dùng bản sao lưu ngoài repository và giữ secrets trong cấu hình triển khai riêng.

### Rebuild frontend khi đổi API origin

Chạy PowerShell từ thư mục chứa `docker-compose.yml`; origin phải truy cập được từ trình duyệt:

```powershell
$project = "<compose-project-name>"
$composeEnv = "<deployment-env-file>"
$env:NEXT_PUBLIC_API_URL = "https://<public-api-origin>"
docker compose --env-file $composeEnv -p $project build frontend
docker compose --env-file $composeEnv -p $project up -d --no-deps frontend
Remove-Item Env:NEXT_PUBLIC_API_URL
```

Sau build, kiểm tra đăng nhập, hội thoại, gửi câu hỏi và duyệt HITL từ một máy khách khác; không dùng `localhost` làm origin của bản demo dùng chung.

### Backup, restore và rollback cùng schema

1. Ghi lại Compose project name và image/version đang chạy; chuẩn bị thư mục backup tuyệt đối nằm ngoài repository và ngoài Docker volume. Dừng ghi dữ liệu với đúng project/env file. Xác minh mọi backend container của project đã dừng trước khi archive:

   ```powershell
   $project = "<compose-project-name>"
   $composeEnv = "<deployment-env-file>"
   $backup = "<absolute-backup-dir>"
   docker compose --env-file $composeEnv -p $project stop backend
   $backendContainers = docker compose --env-file $composeEnv -p $project ps -a -q backend
   if (-not $backendContainers) { throw "Backend container not found for project $project" }
   foreach ($container in $backendContainers) {
     if ((docker inspect --format '{{.State.Running}}' $container) -ne "false") { throw "Backend is still running: $container" }
   }
   ```

2. Sao lưu cả hai volume. Dùng cùng `$project`, `$composeEnv` và `$backup` đã khai báo:

   ```powershell
   docker run --rm --mount "type=volume,source=${project}_app_data,target=/data,readonly" --mount "type=bind,source=$backup,target=/backup" alpine sh -c "tar -czf /backup/app_data.tgz -C /data ."
   docker run --rm --mount "type=volume,source=${project}_trace_outputs,target=/data,readonly" --mount "type=bind,source=$backup,target=/backup" alpine sh -c "tar -czf /backup/trace_outputs.tgz -C /data ."
   ```

   `app_data` chứa application DB, DuckDB, checkpoint và pending store; `trace_outputs` chứa trace cần giữ. Lưu thêm checksum và bảo vệ thư mục theo chính sách quyền truy cập của demo.
3. Restore vào volume mới của một Compose project riêng, không ghi đè volume đang dùng:

   ```powershell
   $restoreProject = "<unique-restore-project>"
   docker volume create "${restoreProject}_app_data"
   docker volume create "${restoreProject}_trace_outputs"
   docker run --rm --mount "type=volume,source=${restoreProject}_app_data,target=/data" --mount "type=bind,source=$backup,target=/backup,readonly" alpine sh -c "tar -xzf /backup/app_data.tgz -C /data"
   docker run --rm --mount "type=volume,source=${restoreProject}_trace_outputs,target=/data" --mount "type=bind,source=$backup,target=/backup,readonly" alpine sh -c "tar -xzf /backup/trace_outputs.tgz -C /data"
   ```

   Chạy backend đã biết dùng cùng schema trên port thử riêng chỉ bind loopback, cùng env file nhưng project restore; sau đó kiểm readiness:

   ```powershell
   docker compose --env-file $composeEnv -p $restoreProject run -d --publish 127.0.0.1:18081:8000 backend
   Invoke-RestMethod -Uri "http://127.0.0.1:18081/ready"
   ```

   Kiểm `/ready`, đăng nhập U1, mở lại hội thoại và kết quả cũ, xác nhận dữ liệu đủ tám bảng TPC-H và kiểm trạng thái pending/expired theo thời gian server. Chỉ đọc lại lịch sử, không chạy lại SQL do restore.
4. Nếu cần rollback, dùng image đã ghi nhận trước deploy hoặc build đã biết dùng cùng schema trên chính bản restore cô lập; kiểm tra các bước trên rồi mới chuyển traffic. Giữ volume và backup cũ tới khi xác nhận xong; không dùng `docker compose down --volumes` trong quy trình rollback. Nếu hai build không cùng schema, dừng lại và kiểm thử migration/rollback trên bản sao riêng trước.

Lệnh dừng/archive/restore ở trên đã được chạy trên Compose project thử nghiệm riêng: backend được xác minh đã dừng trước khi archive, volume được restore sang project mới, cổng backend clone chỉ bind `127.0.0.1:18081`, và `/ready` trả HTTP 200 với đủ bốn dependency `ready`. Bài kiểm tra này chưa xác nhận khôi phục lịch sử hội thoại, trạng thái approval hoặc checkpoint cụ thể.

## Kết luận

**Chưa đủ điều kiện kết luận bản demo sẵn sàng dùng chung.** OPS-01/OPS-02, một lượt TPC-H qua Gemini, resource confirmation, tách lịch sử U1/U2 và thử restore volume/readiness đã đạt một phần trên Compose cục bộ. Còn thiếu URL public và nghiệm thu trên bản triển khai, API quyền với turn/approval ID, ranh giới hủy/hết hạn, đồng thời hai session, xác nhận lịch sử/HITL/checkpoint sau restore và kiểm tra theme tối.

Để hoàn tất cổng này, cần dựng bản build trên origin public cùng cấu hình provider/JWT production, rồi lặp lại các ca còn thiếu trên đó. Không ghi URL kết nối có secret hoặc API key vào repository. Không thể thay những bằng chứng triển khai bằng fixture hoặc API mock.

## Môi trường và thay đổi có sẵn

- Python 3.12.4 chạy từ cài đặt hệ thống và temporary venv riêng ở `%LOCALAPPDATA%\Temp\text2sql-phase7-py312`; `.venv` hiện tại không bị sửa. Lệnh `.venv\Scripts\python.exe` trỏ tới WindowsApps launcher và trả Access Denied trong môi trường này.
- Smoke test browser dùng hai tài khoản local-only và Compose/JWT thử; provider Gemini có cấu hình trong runtime nhưng không ghi giá trị key. Tài nguyên test project `querypilot-phase7` đã được dọn sau nghiệm thu.
- SHA nền khi bắt đầu review: `60f80cd43e9f30d9a68f0d8e7b94f4724b81cf85`. Các diff Phase 6 và thay đổi sẵn có khác được giữ nguyên; không reset hoặc dọn các file người dùng đã sửa.
