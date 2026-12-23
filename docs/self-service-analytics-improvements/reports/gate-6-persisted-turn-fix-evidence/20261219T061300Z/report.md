Lỗi mất `persisted_turn_id` đã được tái hiện offline và sửa tại lớp projection của response bị hạn chế. Subagent **Sol 6.1 xhigh đã APPROVED** bản cuối, không còn finding Critical/Important. 49 kiểm thử tập trung và Ruff đạt. Regression bản cuối không phát sinh failure mới so với baseline; full suite vẫn FAIL do lỗi có sẵn. Đây chưa phải verdict PASS cho G6-C03.

`save_response` lưu `QueryResponse.turn_id` vào JSON của message. Khi RBAC hoặc provenance không cho phép xem kết quả, `redact_restricted_payload` dựng lại payload an toàn nhưng bản trước sửa bỏ trường `turn_id`. `/query/ask` gán lại `request.turn_id` sau projection; GET conversation không có bước này. Vì `QueryResponse.turn_id` là optional, payload reload thiếu trường vẫn hợp lệ và được parse thành `None`. Worker sau đó báo `persisted_turn_mismatch:persisted_turn_id`.

Kiểm thử mới dùng API thật trong process, auth/ownership thật và SQLite tạm; chỉ mock supervisor. Ma trận gồm kết quả được phép, SQL bị RBAC chặn, artifact thiếu liên kết provenance, replay cùng request, reload và tài khoản khác. Bản trước sửa tái hiện lỗi identity ở hai nhánh restricted. Các kiểm thử riêng cho worker tái hiện việc mất response/reload khi kiểm tra identity, schema, content hoặc reload timeout thất bại. Log `reproduction-before.log` có một lỗi bootstrap test ban đầu về đối số `startup_timeout`; lỗi bootstrap đã sửa và log `capture-reproduction-before.log` ghi đúng bốn failure do thiếu capture.

Bản sửa chỉ giữ UUID hợp lệ trong envelope của payload restricted. Giá trị không hợp lệ trở thành `None`, không được chép tùy ý qua lớp redaction. Chính sách RBAC/provenance và phần xóa SQL, dữ liệu, narrative, trace, metadata nội bộ giữ nguyên. Worker giữ JSON response và reload đã nhận trong phạm vi từng case, đưa vào observation nếu kiểm tra identity/schema/content thất bại hoặc có timeout sau khi đã nhận response; mọi event tiếp tục qua bộ lọc secret hiện có. Worker vẫn báo failure và dừng chain theo quy tắc cũ.

Review vòng đầu tìm một Important về JSON sai kiểu gốc chưa được capture. Bản cuối đã giữ decoded ask/approval và status trước shape guard, thêm kiểm thử array/string/null, đồng thời chặn nested `approval.turn` sai kiểu trước khi gán normalized response. Có 20 test mới trong tổng 49 test tập trung. Reviewer độc lập chạy 12 worker test của bản cuối và xác minh cả bốn hash; test API giữ nguyên hash bản đã review. [Review đầu](review-initial.md) và [review cuối](code-review.md) đều được giữ lại.

Lượt live cũ `20261219T014951Z-b4b03c13` chỉ giữ error signature, không giữ raw response/reload trước khi worker cleanup. Vì vậy exact projection reason và giá trị inner ID của lượt live đó vẫn UNKNOWN. Tái hiện offline xác nhận một lỗi tổng quát tạo đúng signature này; chưa chứng minh nhánh RBAC hay điều kiện provenance cụ thể nào đã kích hoạt ở lượt live cũ. Cần capture của candidate mới để đối soát nội dung phân tích khi chạy lại.

Không gọi model/API live trong lần sửa này. Không đổi key, billing, retry hoặc RPM limiter. Không sửa dataset, warehouse hay oracle. Toàn bộ 546 tệp của freeze trước sửa khớp baseline trước khi bắt đầu. Holdout v3 chưa được chạy trong lượt live bị dừng và không được dùng để phát triển bản sửa này; không phát sinh rotation từ lỗi chỉ xuất hiện ở development DEV-01.

Kết quả kiểm tra đã chốt:

| Kiểm tra | Kết quả |
| --- | --- |
| Focused API/projection/worker/dependency | **49 passed** |
| Full regression bản cuối | **1.203 passed, 16 failed, 8 skipped, 1 teardown error** |
| Full regression baseline freeze trước sửa | **1.183 passed, cùng 16 failed, 8 skipped, cùng 1 teardown error** |
| Failure mới / failure được bỏ qua để đạt điểm | **0 / 0** |
| Ruff toàn repo | **PASS** |
| Graphify AST update | **PASS** |
| Code review Sol 6.1 xhigh | **APPROVED**, 0 Critical/Important |
| Live/API calls | **0** |

Regression chạy trên snapshot nguồn/warehouse riêng, credential rỗng và mạng ngoài bị chặn. Sau mỗi bổ sung từ review, current được chạy lại trên bản mới; baseline vừa xác minh được tái sử dụng và ghi rõ trong comparison. Log/XML/inventory của cả phiên bản đầu, giữa và cuối được giữ riêng, không gộp thành một candidate. [Đối soát regression](regression-comparison.json) liệt kê toàn bộ failure/error và xác nhận `new_failures=[]`. Full suite chưa đạt PASS; các lỗi có sẵn không được sửa trong phạm vi lần này.

Candidate acceptance cũ vẫn dừng. Bản nguồn được code-review và revalidate offline trong lần này có 548 tệp, gồm hai test mới; chỉ hai tệp đã có trong freeze trước thay đổi là projection và evaluation worker. [Revalidation manifest](revalidation-manifest.json) và [inventory](candidate-inventory.json) khóa hash của bản đã kiểm tra; chưa tạo freeze acceptance mới. Bất kỳ vòng live mới nào phải refreeze, chạy acceptance trên cùng candidate và không cộng các lượt PASS từ candidate cũ. Evidence/verdict cũ, dataset, oracle và warehouse được giữ nguyên; worker capture là thành phần harness đã thay đổi và được ghi hash mới.

Một lệnh dọn thư mục test tạm của reviewer bị bộ duyệt tự động chặn với lý do `blocked by policy`; các thư mục đó được giữ lại, xem [review vòng đầu](review-initial.md). Những lần kiểm thử độc lập cuối sau đó đã hoàn tất và dọn temp thành công. Việc này không tạo thêm finding code.

Evidence: [baseline trước sửa](baseline-check.json), [diff phạm vi lần sửa](change.diff.txt), [hash bốn file](changed-files.json), [reproduction trước/sau dạng JSON](reproduction.json), [script tái hiện](reproduce.py.txt), [reproduction identity](reproduction-before.log), [reproduction capture](capture-reproduction-before.log), [focused tests cuối](focused-final.log), [Ruff](ruff.log), [script regression cô lập](validate.py.txt), [script đối soát](closeout.py.txt), [secret scan](redaction-check.json), [SHA-256 từng artifact](artifact-index.json).
