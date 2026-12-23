# ADR-0005 · Trace phân biệt nhiệm vụ phân tích với lần thử SQL

| Thuộc tính | Giá trị |
| --- | --- |
| Ngày ghi nhận | 2026-11-18 |
| Trạng thái | Đã chấp thuận và triển khai (Accepted, Implemented) |
| Phạm vi | Trace tiến độ theo thời gian thực và trace đã lưu theo từng lượt phân tích |
| Tài liệu liên quan | [TurnResult](../../src/frontend/components/workspace/TurnResult.tsx) · [ResultCanvas](../../src/frontend/components/workspace/ResultCanvas.tsx) · [TraceView](../../src/frontend/components/workspace/views/TraceView.tsx) · [AnalysisTask và AnalysisPlan](../../src/models/artifacts.py) · [Task Executor](../../src/agents/analytics/task_executor.py) · [SessionTracer](../../src/utils/session_tracer.py) · [QueryResponse](../../src/models/api_schemas.py) |

## Bối cảnh

Người dùng muốn xem agent đã chia câu hỏi thành những bước nhỏ nào, mỗi bước chạy ra sao và có phải tự sửa SQL hay không. Ảnh tham khảo cho thấy một trace dạng timeline gồm các bước xử lý, thời lượng và trạng thái.

Code hiện có hai khái niệm cần giữ riêng:

- **AnalysisTask** là một nhiệm vụ phân tích con mang ý nghĩa nghiệp vụ; một **AnalysisPlan** hiện giới hạn tối đa ba task.
- Mỗi task có thể đi qua vòng sinh và kiểm tra SQL nhiều lần. **MAX_TASK_RETRIES = 3** là ba lần thử lại sau lần đầu, nên giới hạn hiện tại là tối đa bốn lần sinh SQL cho một task. Trường retry_count hiện có, nhưng không lưu đủ lịch sử từng lần thử để dựng trace chi tiết.

TraceView đang hiển thị danh sách response.tasks và artifact liên quan. Vì vậy một hàng trong danh sách task không nên bị hiểu là một câu SQL đã sinh. Tác vụ có thể gồm nhiều bước; một bước cũng có thể gồm nhiều lần thử SQL.

Backend cũng có SessionTracer ghi artifact theo session để hỗ trợ theo dõi/debug. Đây là trace nội bộ theo file, khác với timeline người dùng xem trong TraceView. Đề xuất giữ hai mục đích này riêng: UI chỉ nhận các sự kiện có cấu trúc đã được chọn lọc, không đọc và hiển thị trực tiếp thư mục trace nội bộ.

Trong chat hiện tại, câu trả lời và bản xem trước kết quả nằm trong tin nhắn của assistant; phần **Chi tiết** gom bảng, biểu đồ và SQL. `ResultCanvas` đã định nghĩa một tab Trace cùng cấp với Answer/Table/Chart/SQL, nhưng luồng chat đang dùng `TurnResult` và chưa có tab Trace cho từng tin nhắn. Vì vậy Trace nên nằm trong **Chi tiết** của đúng câu trả lời, cùng cấp với Bảng/Biểu đồ/SQL; không nối thành một đoạn dài sau câu trả lời hoặc sau nội dung SQL.

Frontend hiện gửi một POST và đợi `QueryResponse` cuối cùng; trong lúc đó chỉ hiện trạng thái đang phân tích. Backend chưa gửi các sự kiện tiến độ của từng task/công đoạn đến UI.

## Đề xuất

### D1 · Giữ riêng subtask, công đoạn pipeline và lần thử SQL

Trace nên thể hiện bốn khái niệm lồng nhau:

1. **Lượt phân tích**: trạng thái tổng thể, thời gian chạy và các mốc cấp lượt như phân loại ý định, lập kế hoạch và tổng hợp câu trả lời.
2. **Nhiệm vụ con (AnalysisTask / todo subtask)**: mục tiêu nghiệp vụ cụ thể agent cần trả lời, ví dụ “xác định nhóm sản phẩm giảm doanh thu” hoặc “so sánh các nhà cung cấp liên quan”. Hiển thị theo thứ tự thực thi; nếu có phụ thuộc, nêu ngắn gọn bước nguồn.
3. **Công đoạn của task**: các thao tác mà một task đi qua, như lấy schema, sinh SQL, kiểm soát chính sách, chạy DuckDB và kiểm tra kết quả.
4. **Lần thử SQL**: các lần sinh/sửa SQL nằm trong task tương ứng. Mỗi lần thử cho biết số thứ tự, kết quả kiểm tra/thực thi và lý do retry nếu có.

Như vậy, các mục như “Intent classification”, “Schema retrieval”, “SQL generation”, “SQL validation”, “Database execution” và “Answer & visualization” trong ảnh là **công đoạn pipeline**. Các todo subtask là các mục tiêu phân tích riêng được planner tạo ra; mỗi mục tiêu có thể đi qua các công đoạn đó. Với câu hỏi đơn giản, chỉ có một subtask và giao diện có thể trông gần giống timeline trong ảnh. Với câu hỏi nhiều bước, hiển thị các subtask trước, rồi mở từng subtask để xem công đoạn và lần thử SQL của nó. Không tạo thêm subtask chỉ để đại diện cho mỗi câu SQL retry.

Ví dụ một lượt nhiều bước có một lần retry:

```text
Lượt phân tích · Hoàn tất · 2.1 s
├─ Phân loại ý định · 12 ms
├─ Task 1: So sánh doanh thu theo năm · Hoàn tất
│  ├─ Lấy schema/context · 42 ms
│  ├─ SQL attempt 1/4 · DB_ERROR · thử lại vì cột không hợp lệ
│  ├─ SQL attempt 2/4 · SQL được kiểm soát và chạy thành công
│  └─ Kiểm tra kết quả · 10 dòng
├─ Task 2: Tìm nhóm sản phẩm đóng góp nhiều nhất · Hoàn tất
│  ├─ Lấy schema/context · 35 ms
│  └─ SQL attempt 1/4 · Hoàn tất
└─ Tổng hợp câu trả lời và biểu đồ · 111 ms
```

Đây chỉ là ví dụ về cách nhóm thông tin; số bước, trạng thái và thời lượng thực tế phải lấy từ trace của lượt chạy.

### D2 · Đặt Trace trong chi tiết của từng lượt chat

- Giữ câu trả lời ngắn hiển thị ngay trong tin nhắn assistant. Bên dưới, **Chi tiết** có các mục ngang hàng: **Bảng**, **Biểu đồ**, **SQL** và **Trace**. Người dùng chọn Trace khi muốn xem cách hệ thống đến kết quả.
- Khi câu hỏi đang chạy, tin nhắn assistant hiện công đoạn/task hiện tại cùng liên kết **Xem tiến độ**. Liên kết mở đúng phần Trace của lượt đang chạy; không tự chuyển tab nếu người dùng đang xem nội dung khác.
- Trace tổng thể và task dùng các trạng thái phù hợp như **Đang chạy**, **Hoàn tất**, **Cần xác nhận**, **Bị chặn**, **Thất bại**, **Đã bỏ qua** hoặc **Một phần**. Mỗi công đoạn có thời lượng nếu có dữ liệu.
- Với nhiều task, người dùng có thể xem tất cả hoặc lọc theo task. Lý do task thất bại hiển thị ngay trong task liên quan.

### D3 · Cập nhật trace theo thời gian thực

Đề xuất đưa tiến độ trực tiếp vào phiên bản triển khai đầu. Đây là mức phức tạp vừa phải và làm được, nhưng cần thêm luồng sự kiện từ backend đến frontend: hiện API đợi xử lý xong mới trả `QueryResponse`, còn UI chỉ có spinner. Phần việc mới gồm phát sự kiện tại các mốc planner/task/công đoạn/lần thử, truyền sự kiện có xác thực theo đúng `session_id` và `turn_id`, rồi cập nhật view đang mở. Có thể dùng một luồng một chiều như SSE; không cần WebSocket hay truyền token nội bộ của LLM.

Phạm vi realtime là thay đổi trạng thái ở các mốc có ý nghĩa — task bắt đầu/kết thúc, công đoạn đổi, SQL bắt đầu retry/thành công/thất bại — không phải stream từng token. Nếu stream tạm ngắt, lượt phân tích vẫn chạy bình thường và trace cuối cùng vẫn được lưu cùng kết quả để người dùng mở lại.

### D4 · Phản ánh đúng giới hạn retry và mặc định mở lỗi hữu ích

- Trace ghi các lần thử thực sự đã diễn ra và lấy giới hạn từ cấu hình pipeline của lượt chạy; không đặt một ngưỡng riêng cho giao diện. Hiển thị dạng **Lần thử 2/4**, trong đó mẫu số lấy từ giới hạn pipeline (ba retry cộng lần đầu ở cấu hình hiện tại). Lưu lại giới hạn tại thời điểm bắt đầu để trace cũ vẫn giải thích đúng nếu cấu hình thay đổi sau này.
- Trong cấu hình task executor hiện tại, ba retry sau lần đầu nghĩa là tối đa bốn lần thử. Nếu pipeline đổi giới hạn, số hiển thị trong trace đổi theo pipeline.
- Lần thử đang chạy hiển thị trực tiếp. Nếu task kết thúc thất bại sau khi hết retry, tự mở phần lần thử lỗi gần nhất để người dùng thấy lý do. Nếu task đã tự sửa thành công, giữ chi tiết lần thử thu gọn và gắn nhãn như **Đã tự sửa 1 lần** để tránh làm rối kết quả.
- Task bị chặn bởi chính sách bảo mật hiển thị riêng là **Bị chặn**, không mô tả như lỗi SQL thông thường. Nếu lượt chỉ hoàn tất một phần, giữ kết quả đã có và chỉ rõ task chưa chạy hoặc bị dừng.

### D5 · Dùng sự kiện có cấu trúc, không đưa suy luận nội bộ của LLM lên UI

Tái sử dụng task_id, artifact và trạng thái đang có; bổ sung sự kiện/lịch sử lần thử có cấu trúc khi triển khai. Mỗi sự kiện cần gắn với lượt và task, có mã công đoạn, số lần thử nếu có, trạng thái, thời lượng, tóm tắt ngắn và mã/lý do lỗi đã chuẩn hóa. Giữ plan_id, task_id và turn_id để chỉ hiển thị sự kiện của đúng người dùng và đúng lượt.

Trace dành cho người dùng chỉ giải thích các thao tác và kết quả quan sát được. Không hiển thị chain-of-thought, prompt nội bộ, toàn bộ schema context hoặc dữ liệu nhạy cảm. SQL chi tiết tiếp tục theo quyền và khu vực SQL hiện có.

## Luồng sử dụng dự kiến

Người dùng đọc câu trả lời trong tin nhắn assistant → mở **Chi tiết → Trace** → xem các mốc của lượt và task đang chạy → mở task để xem công đoạn/lần thử. Khi đang xử lý, **Xem tiến độ** đưa người dùng đến đúng trace đang cập nhật. Sau khi kết thúc, cùng trace vẫn nằm trong chi tiết của tin nhắn đã lưu.

## Tiêu chuẩn nghiệm thu đề xuất

- Người dùng phân biệt được số bước nghiệp vụ với số câu SQL được thử.
- Trace xuất hiện trong phần Chi tiết của đúng tin nhắn assistant, ngang hàng với Bảng/Biểu đồ/SQL.
- Trong lúc chạy, người dùng thấy được task và công đoạn hiện tại; sự kiện không lẫn giữa hội thoại hoặc lượt khác.
- Với task đã retry, trace cho biết từng lần thử theo thứ tự, đúng giới hạn pipeline, và giải thích vì sao chuyển sang lần kế tiếp.
- Task bị chặn, thất bại, bỏ qua và hoàn tất một phần không bị hiển thị như đã thành công.
- Trace chỉ gắn với đúng lượt/hội thoại và không làm lộ prompt nội bộ hay dữ liệu mà người dùng không có quyền xem.
- Tổng thời gian và thời lượng công đoạn không bị cộng trùng với số lần retry.

## Yêu cầu đã ghi nhận và lựa chọn đề xuất

- Giới hạn lần thử đi theo đúng max retry của pipeline; Trace không có cấu hình retry riêng.
- Chọn cập nhật tiến độ theo thời gian thực. Độ khó ở mức vừa vì API/frontend hiện chưa trao đổi sự kiện giữa chừng, nhưng phạm vi sự kiện cần cho UI nhỏ và có thể triển khai theo từng mốc.
- Khi task hết retry và thất bại, tự mở lần thử lỗi gần nhất. Khi task tự sửa thành công, chỉ hiện nhãn số lần retry và để chi tiết thu gọn.

## Trạng thái triển khai

Trace được stream bằng SSE theo đúng hội thoại và lượt, đồng thời lưu trong metadata của kết quả để xem lại. Giao diện đặt Trace trong phần Chi tiết của câu trả lời; các task và lần thử SQL được nhóm riêng, mẫu số lần thử lấy từ retry limit thực tế của pipeline. Trace chỉ chứa trạng thái và thông điệp đã chọn lọc, không chứa prompt hay chain-of-thought.
