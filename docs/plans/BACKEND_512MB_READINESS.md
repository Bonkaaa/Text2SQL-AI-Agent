# Kết quả kiểm tra backend với giới hạn 512 MiB

Ngày chạy 23/12/2026. Mã nguồn đối chiếu `70d16f3`. Thử trên Docker Desktop Linux, một CPU, một worker Uvicorn, SQLite và bản sao độc lập của warehouse local.

Lượt đo ban đầu và lượt kiểm tra lại sau sửa lỗi đều chạy dưới cgroup 512 MiB. Ở lượt kiểm tra lại mới nhất, câu hỏi đếm khách hàng qua Gemini hoàn tất với `turn.status=COMPLETED`, `is_partial=false` và kết quả 15.000. SSE phát tiến trình trong khi lượt hỏi còn chạy. Đỉnh RAM mới nhất là **246,69 MiB**, không ghi nhận OOM hoặc swap. Đây là kiểm thử local, chưa phải nghiệm thu Railway.

## Cấu hình thực tế

| Mục | Giá trị |
| --- | --- |
| Image build từ Dockerfile hiện tại | `text2sql-ram512:20261223-114459` |
| Image ID | `sha256:0b8c177b9645dd5c4d592932cd5758158dc01ab69a907fc2a58b40f557114035` |
| Cgroup memory.max | 536.870.912 byte qua `--memory=512m` |
| Swap | `--memory-swap=512m`, cgroup swap.max và swap.current đều bằng 0 |
| CPU | `--cpus=1` |
| Worker | Một tiến trình Uvicorn, CMD của Dockerfile |
| Chính sách runtime | `APP_ENV=production`, demo auth và đăng ký tắt, rate limit bật |
| Dữ liệu ứng dụng | Ba file SQLite mới trong volume thử, không chép SQLite local |
| Warehouse | DuckDB 1.5.5, chỉ đọc, 27.799.552 byte |
| SHA-256 warehouse | `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` |
| LLM | Gemini, `gemini-3.5-flash-lite`, hai câu hỏi thực được người dùng xác nhận dùng gói miễn phí |
| HITL cho phép thử | Ngưỡng số dòng bằng 0 để chủ động kiểm tra phê duyệt. Đây là cấu hình thử nghiệm. |

Giới hạn Docker là 512 **MiB**, lớn hơn 512 triệu byte. Đỉnh đo được vẫn thấp hơn cả hai cách tính. Đây là phép mô phỏng tài nguyên trên máy local, chưa phải phép đo trên hạ tầng Railway.

Docker Desktop được khởi động để thực hiện phép thử. Các container của phép thử có tên và volume riêng, cổng HTTP chỉ bind loopback. Chỉ khóa Gemini được đưa vào môi trường container, tracing ra nhà cung cấp ngoài bị tắt. Không đưa toàn bộ `.env` vào build context.

## RAM và thời gian

Đọc `memory.current`, `memory.peak`, `memory.max`, `memory.swap.*`, `memory.events` của cgroup mỗi khoảng hai giây và tại các mốc kết thúc. Dùng `memory.peak` để ghi nhận đỉnh giữa các mẫu. Bộ đếm peak reset khi container khởi động lại, nên lấy giá trị lớn nhất trên tất cả các đoạn chạy. Số liệu bao gồm bộ nhớ cgroup, file cache và tiến trình phụ phục vụ phép đo hoặc CLI.

| Mốc | Kết quả |
| --- | --- |
| Cold start đến `/ready` | 7,62 giây |
| RAM tại mốc sau startup | 196,52 MiB |
| Peak bao gồm CLI tạo tài khoản | 247,13 MiB |
| RAM tại mốc sau SQL/HITL | 202,74 MiB |
| RAM tại mốc sau hai HTTP SQL đồng thời | 212,54 MiB |
| Peak của đoạn chạy câu hỏi AI thứ hai | 232,74 MiB |
| Các lần restart đến readiness | Khoảng 7–8 giây |
| OOM / OOM kill | 0 / 0 |

Đỉnh 247,13 MiB không có nghĩa mọi lượt hỏi đều dùng mức này. Chưa kiểm tra tải dài ngày, nhiều lượt AI đồng thời, context lớn, dữ liệu lớn hơn hoặc mức RAM tăng dần qua hàng trăm lượt.

## Các luồng đã thực hiện

- Khởi động production với `/ready` trả 200 và đủ năm check ready.
- Cấp tài khoản Analyst và Admin bằng CLI trong cùng container bị giới hạn RAM, đăng nhập và xác minh vai trò qua API.
- Xác nhận đăng ký công khai tắt, request thiếu xác thực bị chặn, tài khoản khác không đọc được hội thoại.
- Analyst truy vấn `c_phone` bị chặn tại API. Chỉ gửi các truy vấn SELECT trong phép thử warehouse.
- Đếm 600.572 dòng lineitem qua SQL Workbench, chờ duyệt, chặn tài khoản khác phê duyệt, duyệt bằng chủ sở hữu và nhận SUCCESS.
- Gửi đồng thời hai request SQL gồm xếp hạng doanh thu theo quốc gia năm 1995 và tổng hợp giao hàng theo năm. Cả hai SUCCESS, khoảng 0,9–1 giây mỗi request trong môi trường thử.
- Khởi động lại khi còn một SQL run chờ duyệt, đọc lại rồi duyệt thành công.
- Hai câu hỏi thực qua API chat và Gemini, có phê duyệt sau sinh SQL. Có một request hỏi tiếp bị từ chối 409 vì câu trước đang chờ duyệt, request này chưa gọi LLM. Sau khi duyệt câu đầu mới gửi câu thứ hai. Tổng cộng có hai câu hỏi được agent thực sự xử lý.
- Restart sau AI giữ bốn tin nhắn. Thay container bằng container mới dùng cùng image và volume vẫn đọc lại được lịch sử.
- Dừng sạch writer, chạy công cụ backup, verify rồi restore vào volume mới và khởi động container mới. Giữ đúng hai user, một conversation, bốn message, năm SQL run và 32 checkpoint. Các số lượng được đối chiếu giữa bản trước và sau phục hồi.
- Hash warehouse trước và sau sao chép, restart, thay container và restore đều khớp nguồn local. Không sinh mới TPC-H.

Tám bảng tham chiếu có 15.000 customer, 150.000 orders, 600.572 lineitem, 20.000 part, 80.000 partsupp, 1.000 supplier, 25 nation và 5 region. Doanh thu thuần năm 1995 theo ngày đặt hàng là `3144243655.7244` trên bộ dữ liệu này.

## Hai vấn đề phát hiện trong lượt đo đầu

### Câu hỏi đếm khách hàng trả PARTIAL

SQL trả đúng 15.000 khách hàng nhưng bộ xác minh chưa xác nhận đầy đủ biểu thức chỉ số `user_expr_47ad5ddca3c4`. Endpoint phê duyệt trả lớp ngoài `SUCCESS`, trong khi `turn.status=PARTIAL`. Vì vậy không tính đây là một câu trả lời đã được xác minh đầy đủ.

Câu hỏi xếp hạng năm quốc gia có doanh thu thuần cao nhất năm 1995 hoàn tất với `turn.status=COMPLETED`. Thời gian tới lúc chờ duyệt khoảng 28,77 giây, tiếp tục sau duyệt khoảng 3,67 giây. Kết quả khớp truy vấn SQL tham chiếu đã chạy riêng trong phép thử.

### SSE ban đầu chưa chứng minh phát tiến trình trực tiếp

Lượt hỏi thứ hai trả HTTP 200 nhưng stream ban đầu đóng rỗng. Client thử đã nối lại 101 lần rồi nhận 12 sự kiện đã lưu khi lượt hỏi tới PENDING_APPROVAL, với 0 sự kiện nhận được trước khi request hỏi hoàn tất. Luồng tiếp tục sau phê duyệt ở cả hai câu nhận được bảy sự kiện trực tiếp, gồm sự kiện terminal, trước khi request approve hoàn tất.

Ở thời điểm lượt đo đầu, mã chưa được sửa và chưa kết luận vấn đề xuất phát từ giới hạn RAM. Kết quả sửa và kiểm tra lại được ghi ở phần cuối. Không nới RBAC để xử lý SSE.

## Giới hạn và điều kiện thử Railway

- Phép thử chỉ có hai câu hỏi AI được chấp nhận, chạy tuần tự. Hai request đồng thời là SQL, chưa phải hai agent cùng chạy.
- Không thay đổi giới hạn bộ nhớ DuckDB hay tối ưu mô hình để đạt kết quả này.
- Số liệu trên disk chỉ khoảng 28,7 MB cho trạng thái đang dùng, chưa tính backup tăng dần và log lâu dài. Backup bốn file nằm riêng. Cần giới hạn việc tích lũy log và bản sao trong volume nhỏ.
- Snapshot bảng ORM `audit_logs` hiện là 0. Bản đo này không nghiệm thu việc đồng bộ audit JSONL sang bảng ORM, nên không khẳng định toàn bộ luồng audit đã đạt.
- Thử nghiệm chưa kiểm tra quyền cấp phát thực tế, outbound LLM, sleep/wake, filesystem, cold start qua HTTPS hoặc hạn mức tiền tài nguyên trên Railway.
- Xác nhận Free thay vì nhầm với Trial, kiểm tra quota trong tài khoản thật và giữ backup ngoài volume trước khi công bố bản demo.
- Hai vấn đề chức năng được sửa và kiểm tra lại ở phần cuối. Câu đếm qua agent Gemini thật vẫn cần thêm một lượt thử để xác nhận trạng thái cuối.

## Bằng chứng và sai sót trong công cụ đo

Các script và bằng chứng nằm trong [thư mục phép thử](../../outputs/ram512/20261223-114459/attempt2). [results.json](../../outputs/ram512/20261223-114459/attempt2/results.json), [memory.jsonl](../../outputs/ram512/20261223-114459/attempt2/memory.jsonl), [memory-summary.json](../../outputs/ram512/20261223-114459/attempt2/memory-summary.json) và log đã che khóa được giữ local. `outputs/` bị Git ignore, các liên kết bằng chứng chỉ dùng trên máy đã thực hiện phép thử.

Lần chạy đầu dừng do lỗi nhãn trùng trong script đo, đã sửa trước khi chạy các tình huống chính. Script ban đầu chưa tiếp tục phê duyệt nên gắn FAIL vào lượt chờ duyệt và request 409. Script bổ sung tiếp tục đúng checkpoint đã có. Một helper lấy token cũng gặp lỗi thứ tự import, đã thay bằng helper chỉ dùng thư viện JWT và dữ liệu của tài khoản thử. Các dấu vết trung gian vẫn được giữ trong JSON, kết luận của báo cáo dựa trên kết quả cuối và `turn.status` bên trong phản hồi.

Sau phép thử đã xuất backup sang `outputs/ram512/20261223-114459/attempt2/backup-export` và verify lại trên host. Đã quét 138 file bằng chứng dạng text, không tìm thấy các giá trị khóa hoặc mật khẩu từ `.env` và không còn file môi trường thử dạng `*.private.env`. Bốn container và ba volume thử đã được gỡ. Image và bản sao bằng chứng còn trên máy, các container ứng dụng có sẵn vẫn được giữ.

Ở thời điểm phép thử đầu, mã ứng dụng trong `src/` chưa bị sửa. Chưa deploy cloud và chưa commit.

## Kết quả kiểm tra sau khi sửa

Đã nhận diện lỗi đếm khách hàng ở hai điểm. Metric resolver chỉ đăng ký `COUNT(DISTINCT khóa chính)`, trong khi SQL sinh ra dùng `COUNT(khóa chính)`. Bộ chứng minh metric cũng chỉ chấp nhận dạng `DISTINCT`. Resolver và verifier hiện chấp nhận cả hai dạng trên đúng khóa chính, đồng thời vẫn từ chối khóa khác, JOIN, bộ lọc và phép đếm không xác định. Một lần chạy Gemini tiếp theo cho thấy model có thể sinh `COUNT(*)`, vốn chưa có cột để suy ra bảng. Resolver hiện chỉ gắn `COUNT(*)` vào metric customer hoặc supplier khi lượt đếm không có chiều, bộ lọc hay ngữ cảnh kế thừa và câu hỏi gọi đúng một thực thể. Câu mơ hồ nhắc cả hai thực thể tiếp tục bị từ chối.

SSE ban đầu bị đóng vì lượt `RUNNING` chưa có SQL nên phép chiếu quyền từ chối provenance. Lượt chat mới ghi nhận vai trò lúc tạo. Endpoint chỉ cho mở bootstrap trace khi vai trò hiện tại khớp vai trò ghi nhận và nguyên nhân từ chối duy nhất là chưa có SQL. Khi SSE nhận sự kiện tiếp theo hoặc heartbeat, endpoint đọc lại metadata và dừng stream nếu phép chiếu quyền không còn cho phép. Lượt legacy thiếu provenance và lượt đổi vai trò tiếp tục bị chặn.

Các test đã chạy trong runner có storage tạm biệt lập.

- `tests/agents/verification/test_customer_count_presentation.py` có 3 test PASS, gồm `COUNT(*)`, câu hỏi khách hàng có nêu rõ bảng và trường hợp câu hỏi nhập nhằng.
- `tests/api/test_stored_result_projection.py` có 30 test PASS, gồm sự kiện đến trong lúc stream đang mở và trường hợp provenance khác vai trò.
- `tests/test_turn_trace.py` có 10 test PASS, gồm kiểm tra lại phép chiếu trước khi phát event trực tiếp.
- `tests/agents/test_analysis_intent.py` có 81 test PASS.
- Lệnh pytest gộp bốn nhóm trên có 124 test PASS.
- Ruff và `git diff --check` đều PASS. `graphify update .` hoàn tất sau các sửa đổi.

Đã build image runtime từ mã nguồn mới và thử trong production configuration với volume SQLite riêng.

- Giới hạn cgroup là 536.870.912 byte, swap bằng 0 và CPU giới hạn 1 core.
- Peak trước restart là 258.662.400 byte, tương đương 246,68 MiB. Peak backend sau restart là 198.053.888 byte, tương đương 188,88 MiB.
- Các bộ đếm `memory.events` trước và sau restart đều bằng 0, gồm `oom` và `oom_kill`.
- `/health`, `/ready`, đăng nhập Analyst/Admin, cô lập hội thoại, chặn `c_phone`, SQL count có HITL, từ chối phê duyệt chéo tài khoản và tải lại kết quả đều PASS.
- SQL `COUNT(c_custkey)` trả 15.000 qua API. Kết quả còn nguyên sau restart.
- Trong cùng container giới hạn 512 MiB, chạy thêm SSE handler để nhận event đầu, event phát trong lúc stream đang mở và event kết thúc. Payload có SQL đọc `c_phone` không phát trace cho Analyst.
- SHA-256 bản warehouse local, bản sao test trên host và file trong volume khớp `C759F7CA4E6915B1DAD85A6417D584C291373B7A8A99678DEE0D991071E1EDA3`.
- Image kiểm tra dùng `sha256:36197717063bbd24c2cc7c46fe1f756c615c2ccbf0c4bc923693f6d44062bb2`.

Peak tổng thể trước restart là 258.662.400 byte, tương đương 246,68 MiB. Khi đo SSE sau restart, cgroup đạt 378.359.808 byte, tương đương 360,83 MiB. Lượt SSE được kích hoạt bằng một process Python phụ trong cùng cgroup với backend, nên số 360,83 MiB gồm cả backend và test harness. `memory.events` vẫn có `oom=0`, `oom_kill=0`, `max=0` và swap hiện dùng bằng 0.

## Tái kiểm thử agent thật dưới 512 MiB

Trước lần kiểm tra này, một câu hỏi đầy đủ về tổng số khách hàng đã trả `CLARIFICATION_REQUIRED` do metric resolver không suy ra được bảng từ `COUNT(*)`. Sau khi bổ sung fallback có giới hạn và test cục bộ, người dùng cho phép thêm đúng một lượt Gemini. Lượt này chạy trên image mới và hoàn tất như kỳ vọng.

- Câu hỏi yêu cầu đếm toàn bộ khách hàng trong bảng `customer` mà không lọc thời gian.
- Trạng thái ban đầu là `PENDING_APPROVAL`. Sau khi chủ sở hữu duyệt, trạng thái phê duyệt là `SUCCESS` và `turn.status=COMPLETED`.
- `is_partial=false`, kết quả đếm là 15.000.
- SSE ban đầu nhận 14 event. Event đầu tiên tới sau khoảng 0,187 giây, trong khi request hỏi hoàn tất sau 10,672 giây.
- Sau phê duyệt, SSE nhận 7 event. Event đầu tới sau khoảng 0,204 giây và stream kết thúc ở trạng thái `completed`.
- SQL count trực tiếp qua API trả 15.000 và vẫn đọc lại được sau khi backend restart.
- Đỉnh cgroup trước restart là 258.674.688 byte, tương đương 246,69 MiB. Sau restart là 197.423.104 byte, tương đương 188,23 MiB.
- Giới hạn cgroup là 536.870.912 byte. Swap dùng bằng 0, mọi bộ đếm trong `memory.events` bằng 0 và container không bị OOM kill.
- Bản sao `data/tpch.duckdb` và file trong volume thử cùng SHA-256 `C759F7CA4E6915B1DAD85A6417D584C291373B7A8A99678DEE0D991071E1EDA3`.
- Image là `text2sql-ram512:20261223-122245-fix2` với ID `sha256:60a325fbb75490a3838ae415d30bca575d0e6d57cbc37dfe8b22e7aabffe9fb8`.

Bằng chứng đã lọc thông tin nhạy cảm nằm local trong [`outputs/ram512/20261223-122245-fix2`](../../outputs/ram512/20261223-122245-fix2), gồm kết quả câu hỏi, số liệu cgroup, script và bản sao warehouse. File môi trường tạm đã bị xóa. Container và volume kiểm thử được dọn sau khi thu thập số liệu. Chưa deploy cloud và chưa commit.
