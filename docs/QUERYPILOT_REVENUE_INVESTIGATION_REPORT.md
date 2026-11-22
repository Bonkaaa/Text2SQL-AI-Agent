# QueryPilot · Đề xuất tự động điều tra biến động doanh thu

**Ngày 22/11/2026 · Báo cáo khảo sát và đề xuất phát triển**

## Tóm tắt

QueryPilot nên chọn **điều tra biến động doanh thu tháng cho bộ phận kinh doanh của doanh nghiệp phân phối** làm nghiệp vụ trọng tâm. Một câu hỏi như “Doanh thu tháng trước là bao nhiêu và vì sao giảm?” sẽ kích hoạt cả quy trình phân tích. Hệ thống xác định KPI và hai kỳ, kiểm tra doanh thu thực sự tăng hay giảm, so sánh tổng với bình quân theo ngày, tìm nhóm kéo giảm và nhóm bù đắp, rồi chỉ ra dữ liệu cần kiểm tra tiếp. Người dùng có thể mở bằng chứng ngay từ từng kết luận.

QueryPilot đã có tác nhân chạy nhiều truy vấn, hội thoại nhiều lượt, truy vết và kiểm soát SQL. Ca chạy ngày 19/11 cho thấy hệ thống đã xử lý được tiền đề sai, nhưng từng dùng trạng thái dòng hàng thay cho loại sản phẩm, bỏ mất kết quả phân rã đã chạy và đưa ra số liệu mâu thuẫn khi hỏi về nguyên nhân. Phần cần phát triển là **quy trình nghiệp vụ với KPI cố định, phép phân rã đối soát được và bằng chứng bắt buộc cho từng nhận định**. [Báo cáo chạy thử ngày 19/11](SELF_SERVICE_ANALYTICS_TRACE_REPORT_2026-11-19.md) · [Kiến trúc phân tích v4](decisions/0003-agentic-analytics-architecture-v4.md)

Ca kiểm chứng cho đề xuất này đọc trực tiếp dữ liệu DuckDB của dự án. Doanh thu tháng 4/1995 giảm **3,20%** so với tháng 3, trong khi doanh thu bình quân mỗi ngày tăng **0,03%**. Riêng phân khúc **AUTOMOBILE** vẫn giảm **9,94%** theo ngày. Ba con số này dẫn tới hai quyết định nghiệp vụ cụ thể. Mức giảm toàn nguồn cần được đọc trong bối cảnh tháng 4 ngắn hơn một ngày. Nhóm phụ trách AUTOMOBILE vẫn có lý do để kiểm tra số lượng đặt hàng và cơ cấu sản phẩm. Mục 6 trình bày số liệu và phụ lục cung cấp SQL để chạy lại.

## 1. Nghiệp vụ, người dùng và quyết định cần hỗ trợ

Người dùng chính là trưởng nhóm kinh doanh hoặc chuyên viên Sales Operations tại doanh nghiệp phân phối. Sau khi chốt số tháng, họ cần tìm nhanh phần doanh thu thay đổi đủ lớn để giao người kiểm tra. Quy trình thường bắt đầu từ báo cáo tháng, sau đó đi qua các lượt yêu cầu bổ sung theo phân khúc khách hàng, loại sản phẩm, lượng bán và chiết khấu. QueryPilot sẽ đưa các bước đó vào một lượt hỏi ban đầu, kèm các câu hỏi tiếp nối đã mang sẵn ngữ cảnh.

| Câu hỏi người dùng | Đầu ra cần có | Quyết định được hỗ trợ |
| --- | --- | --- |
| Doanh thu tháng trước là bao nhiêu? | Tổng doanh thu thuần, ngày bắt đầu/kết thúc, nguồn dữ liệu, công thức KPI | Xác nhận con số dùng trong cuộc họp |
| Vì sao giảm? | So sánh đúng hai kỳ, mức thay đổi tổng và theo ngày, nhóm kéo giảm và bù đắp | Chọn phân khúc cần kiểm tra trước |
| Riêng phân khúc đó thì dòng sản phẩm nào đáng chú ý? | Phân rã theo loại sản phẩm trong đúng phân khúc và hai kỳ đã chọn | Chuyển đúng phạm vi cho người phụ trách ngành hàng |
| Có phải do hết hàng hoặc khuyến mãi? | Tín hiệu có thể kiểm tra, dữ liệu nào còn thiếu và bước xác minh cụ thể | Yêu cầu bổ sung đúng nguồn dữ liệu trước khi quyết định |

Trong bản đầu, phạm vi nghiệp vụ là một nguồn DuckDB, một KPI doanh thu thuần theo ngày đặt hàng, so sánh hai tháng đã chốt và hai chiều phân tích chính là phân khúc khách hàng và loại sản phẩm. Phạm vi này phù hợp với schema và Workspace ưu tiên chat đang có. [Từ điển dữ liệu TPC-H](DATABASE_SCHEMA.md) · [Quyết định sản phẩm ưu tiên chat](decisions/0004-chat-first-self-service-mvp.md)

## 2. Khảo sát sản phẩm tương tự

Khảo sát dựa trên tài liệu công khai của nhà cung cấp. Phần áp dụng cho QueryPilot là suy luận thiết kế từ các tính năng được mô tả. Số liệu về độ chính xác, hiệu năng hay hiệu quả kinh doanh giữa các sản phẩm cần một phép thử chung để so sánh.

| Sản phẩm | Năng lực được công bố | Ý tưởng áp dụng cho QueryPilot |
| --- | --- | --- |
| **Orion by Gravity** | Kết nối kho dữ liệu với kho tri thức nghiệp vụ, thực hiện phân tích theo yêu cầu và theo lịch. Trong ca DMi Partners do Gravity công bố, LuminAI kết hợp số liệu affiliate với kinh nghiệm của đội tư vấn để người dùng tự tra cứu và hỏi tiếp. [Orion](https://www.bygravity.com/orion) · [Ca DMi Partners](https://www.bygravity.com/blog/dmi-partners-self-service-analytics) | Mô hình hóa cách đội kinh doanh điều tra doanh thu tháng, gồm cách chọn kỳ, người phụ trách và dữ liệu cần khi kiểm tra từng giả thuyết. Theo dõi KPI theo lịch là bước mở rộng sau khi quy trình chạy theo yêu cầu đạt nghiệm thu. |
| **Microsoft Power BI** | Explain increase/decrease phân tích chênh lệch từ điểm trước đó trên biểu đồ và thường trình bày bằng waterfall. Decomposition Tree cho phép đi sâu theo nhiều chiều. [Explain fluctuations](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-insights) · [Decomposition Tree](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-decomposition-tree) | Dùng waterfall có số gốc, số cuối và phần bù đắp. Cho phép bấm vào một phân khúc để mở đúng phạm vi điều tra. Hiển thị rõ hai kỳ thay vì để người dùng tự suy ra từ vị trí trên biểu đồ. |
| **ThoughtSpot Spotter** | Có luồng câu hỏi “why”, phân tích biến động theo nhiều thuộc tính và trình bày kế hoạch, biểu đồ, tóm tắt. Tài liệu nêu các giới hạn với một số công thức và biểu đồ. [Why questions in Spotter](https://docs.thoughtspot.com/cloud/26.11.0.cl/spotter-why) · [Spotter capabilities](https://docs.thoughtspot.com/cloud/26.11.0.cl/spotter-capabilities) | Đây là đối chiếu gần nhất với luồng hỏi của QueryPilot. Chuẩn hóa một quy trình điều tra cho KPI cộng được, với danh sách chiều hợp lệ và kết quả một phần khi thiếu bằng chứng. |
| **Tableau Pulse** | Dùng định nghĩa metric tập trung, phát hiện biến động giữa các kỳ, nhóm cùng chiều và nhóm ngược chiều. Tài liệu mô tả việc tính các dữ kiện bằng mô hình thống kê tất định trước khi tạo tóm tắt. [Metric definitions](https://help.tableau.com/current/online/en-us/pulse_create_metrics.htm) · [Insight types](https://help.tableau.com/current/online/en-us/pulse_insights_platform_insight_types.htm) | Tính các dữ kiện bằng SQL và Python. Hiển thị riêng nhóm kéo giảm và nhóm bù đắp, kể cả khi biểu đồ chỉ lấy một số nhóm lớn nhất. |
| **Snowflake Cortex Analyst** | Dùng Semantic Views để cung cấp ngữ nghĩa và kho câu hỏi–SQL đã kiểm tra để hỗ trợ các câu tương tự. [Cortex Analyst](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst) · [Verified Query Repository](https://docs.snowflake.com/en/user-guide/views-semantic/verified-query-repository) | Dùng mẫu truy vấn có tham số cho KPI đã duyệt. Gắn phiên bản công thức, bộ lọc và đường nối bảng vào kết quả để Finance có thể đối soát. |
| **Databricks Genie** | Có dữ liệu ngữ nghĩa, mẫu SQL đã xác minh, chế độ phân tích nhiều bước và benchmark. Chế độ chat có thể chấm theo tập kết quả SQL, còn tài liệu mô tả chế độ agent dùng bộ chấm bằng LLM. [Genie concepts](https://docs.databricks.com/aws/en/genie-agents/concepts) · [Test and monitor](https://docs.databricks.com/aws/en/genie-agents/monitor) | Giữ benchmark Text-to-SQL và thêm bộ chấm riêng cho điều tra. Các tiêu chí như tổng đúng, phân rã khớp và nhận định có nguồn được kiểm tra bằng mã. |

Câu hỏi “vì sao doanh thu giảm?” đã có trên thị trường. Đóng góp của đồ án nên được phát biểu theo phạm vi kiểm chứng được. **QueryPilot triển khai quy trình điều tra doanh thu bằng tiếng Việt, kiểm tra độ dài kỳ trước khi diễn giải, đối soát phân rã về đúng mức thay đổi và truy được từng nhận định đến dữ liệu đã thực thi.** Đóng góp được đo bằng thực nghiệm đối chiếu với luồng hiện tại của dự án.

## 3. Hiện trạng và phần cần bổ sung

| Phần việc | Hiện trạng đã đối chiếu | Phần phát triển đề xuất |
| --- | --- | --- |
| Điều phối truy vấn | Analytics Graph có luồng trực tiếp và đa bước. Planner trả về `AnalysisPlan`, Executor chạy từng task qua quy trình kiểm soát. [Graph](../src/agents/analytics/graph.py) · [Planner](../src/agents/analytics/planner.py) · [Executor](../src/agents/analytics/task_executor.py) | Bổ sung nhánh điều tra biến động trong cùng Graph. Các bước chuẩn được tạo từ KPI, kỳ và chiều đã xác thực. |
| Ngữ nghĩa | `SemanticMetric` đã lưu mã, tên tiếng Việt, công thức, mô tả và bảng cần thiết. Tài liệu schema có cột ngày và quan hệ TPC-H. [Danh mục chỉ số](../src/utils/schema_context.py) · [Schema TPC-H](DATABASE_SCHEMA.md) | Mở rộng mục doanh thu thuần với cột thời gian, mức chi tiết, đơn vị, phiên bản, từ đồng nghĩa và các đường nối/chiều được duyệt. |
| Bằng chứng và kết quả một phần | `QueryArtifact` có mã, SQL, bảng/cột và trạng thái. `ResponseSynthesizer` đã lấy dữ liệu đã chạy cho các bảng/biểu đồ và có trạng thái `PARTIAL`. Trường câu trả lời và nhận định của `ResponsePackage` là văn bản. [Mô hình artifact](../src/models/artifacts.py) · [Synthesizer](../src/agents/analytics/response_synthesizer.py) | Mỗi nhận định định lượng trong nhánh này tham chiếu trực tiếp giá trị dẫn xuất đã đối soát và artifact gốc. Những chiều bắt buộc được kiểm tra độc lập với phần diễn giải. |
| Hội thoại và truy vết | Workspace và API hội thoại đã có luồng trả về trace. Báo cáo chạy thử ghi nhận nhiều truy vấn được lưu cùng lượt và một số điểm lệch giữa trace, câu trả lời và file debug sau phê duyệt. [Báo cáo 19/11](SELF_SERVICE_ANALYTICS_TRACE_REPORT_2026-11-19.md) | Lưu phạm vi phân tích có cấu trúc theo lượt, đưa liên kết bằng chứng lên từng nhận định và kiểm thử lại khi tiếp tục truy vấn sau HITL. |
| Đánh giá | Runner có chế độ kiểm tra SQL chuẩn chạy được và chế độ đánh giá có gọi agent. EX hiện đo độ tương đương tập kết quả SQL. [Benchmark runner](../evals/benchmark_runner.py) · [Báo cáo smoke](../evals/reports/benchmark_smoke_report.json) | Chấm đáp án theo cả nhiệm vụ kinh doanh. Ví dụ, đúng tổng mà thiếu chiều `p_type` vẫn là lượt chưa đạt. |

## 4. Quy trình điều tra đề xuất

### 4.1. Xác định KPI và kỳ đối chiếu

KPI là `net_revenue`, tính bằng `SUM(l_extendedprice * (1 - l_discount))` ở mức dòng hàng. Ngày ghi nhận của bản demo là `orders.o_orderdate`. Công thức loại thuế khỏi KPI và sử dụng giá trị sau chiết khấu ở thời điểm đặt hàng. Khi dùng dữ liệu doanh nghiệp, chủ sở hữu KPI cần chốt riêng cách xử lý hủy, hoàn, thuế, đơn vị tiền và mốc ghi nhận kế toán. Các chiều đầu tiên là `customer.c_mktsegment` qua khóa khách hàng của đơn và `part.p_type` qua `lineitem.l_partkey`. [Từ điển dữ liệu](DATABASE_SCHEMA.md)

“Tháng trước” là tháng lịch trọn vẹn ngay trước ngày tham chiếu của nguồn. Kỳ gốc mặc định là tháng liền trước kỳ mục tiêu. Dùng khoảng ngày dạng `[đầu kỳ, đầu kỳ kế tiếp)`. Nguồn thật cung cấp múi giờ nghiệp vụ và ngày đã chốt dữ liệu. Demo lịch sử công bố rõ ngày tham chiếu. Nếu kỳ mục tiêu hoặc kỳ gốc chưa đủ dữ liệu, hệ thống nêu phạm vi khả dụng và hỏi người dùng chọn kỳ. Khi người dùng ghi rõ hai kỳ, lấy đúng hai kỳ đã yêu cầu. Mốc kỳ, số ngày và bộ lọc luôn xuất hiện trên kết quả.

### 4.2. Chạy tối đa ba nhiệm vụ theo thứ tự

1. **Kiểm tra tổng và tiền đề.** Tính doanh thu, số ngày lịch, bình quân/ngày, lượng đặt mua, giá trị trước chiết khấu và mức chiết khấu có trọng số. Trả kết quả đúng chiều biến động quan sát được, kể cả khi câu hỏi mặc định sai. Nếu kỳ gốc bằng 0, hiển thị chênh lệch tuyệt đối và để tỷ lệ tăng trưởng ở trạng thái không xác định.
2. **Phân rã theo chiều ưu tiên.** Xếp nhóm theo thay đổi doanh thu có dấu. Khi người dùng chỉ định một chiều, ưu tiên đúng chiều đó. Với câu hỏi mở, bắt đầu theo phân khúc khách hàng. So sánh đủ tập khóa của hai kỳ để giữ nhóm mới xuất hiện và nhóm biến mất.
3. **Đi sâu hoặc hoàn tất yêu cầu.** Khi người dùng chỉ định thêm một chiều, chạy chiều thứ hai đúng phạm vi đã yêu cầu. Với câu hỏi mở, đi sâu theo `p_type` trong phân khúc kéo giảm lớn nhất. Nếu thiếu chiều bắt buộc, ngân sách truy vấn hoặc quyền dữ liệu, giữ phần đã xác minh và nêu phần còn thiếu.

Ba nhiệm vụ là ngân sách của một lượt phân tích. Mỗi nhiệm vụ có tối đa ba lần sửa lại truy vấn sau lần đầu theo cấu hình hiện có. Nhiệm vụ mẫu và truy vấn sinh tự do đều đi qua AST `SELECT`-only, RBAC, kiểm tra chi phí, HITL khi đạt ngưỡng, giới hạn thực thi và audit. Phiên phân tích và dữ liệu kết quả gắn với quyền của người gọi, nguồn dữ liệu, `session_id` và `turn_id`. Tiếp tục sau HITL dùng đúng tham số và phiên bản KPI đã lưu của lượt đang chờ. [ADR về ngân sách phân tích](decisions/0003-agentic-analytics-architecture-v4.md) · [ADR về xác nhận tài nguyên](decisions/0004-chat-first-self-service-mvp.md)

### 4.3. Đối soát và kiểm tra cách diễn giải

Với kỳ gốc 0, kỳ mục tiêu 1 và nhóm g, lấy `ΔR_g = R_g,1 − R_g,0`. Một chiều phân hoạch hợp lệ thỏa `sum(ΔR_g) = ΔR_total` trước khi làm tròn. Chiều con phải khớp với tổng nhóm cha, từng kỳ cũng phải đối chiếu được. Hai phân rã song song như phân khúc và loại sản phẩm đều giải thích cùng một chênh lệch tổng, do đó mỗi phân rã có waterfall riêng. Top N là lựa chọn trình bày sau đối soát. Các nhóm bị gộp thành “Khác” vẫn mang tổng có dấu. Nhóm `NULL` hay thiếu ánh xạ cần được hiện rõ hoặc báo lỗi chất lượng dữ liệu. Khi kết quả bị cắt, có fan-out hoặc tổng không khớp, hệ thống giữ tổng đã xác minh và đánh dấu phần phân rã chưa đủ.

Để kiểm tra ảnh hưởng của độ dài kỳ, dùng `R = số ngày lịch × doanh thu bình quân/ngày`. Chênh lệch tổng bằng chênh lệch số ngày nhân với mức doanh thu/ngày trung bình của hai kỳ, cộng với chênh lệch doanh thu/ngày nhân với số ngày trung bình. Hai số hạng cho biết mỗi yếu tố đóng góp bao nhiêu theo đẳng thức này. Chuẩn hóa theo ngày làm việc, ngày nghỉ hoặc cùng thứ trong tuần cần lịch nghiệp vụ phù hợp.

Có thể dùng cùng phép phân rã đối xứng với `R = Q × P`, trong đó `Q = SUM(l_quantity)` và `P = R / Q`. Hai số hạng lần lượt phản ánh thay đổi lượng và thay đổi doanh thu thuần bình quân trên một đơn vị. Số hạng thứ hai có thể chịu ảnh hưởng đồng thời của cơ cấu sản phẩm, giá và chiết khấu. Kỳ có lượng bằng 0 cần hiển thị trạng thái thiếu cơ sở tính bình quân. Khi người dùng hỏi về chiết khấu, so mức có trọng số `SUM(l_extendedprice * l_discount) / SUM(l_extendedprice)` trong đúng phạm vi.

### 4.4. Trình bày kết quả và chứng cứ

Phần kết luận được dựng từ dữ liệu có cấu trúc đã qua đối soát. Mỗi nhận định định lượng lưu loại phép tính, giá trị, đơn vị, kỳ so sánh, nhóm, bộ lọc, phiên bản KPI, mã lượt và mã các artifact nguồn. Ở MVP, backend chèn số từ các trường này vào câu trả lời tiếng Việt theo mẫu. LLM nhận diện ý định và các chiều người dùng yêu cầu. Hệ thống dùng chung `QueryArtifact` và `ResponsePackage` để Workspace hiển thị kết quả, bổ sung trường có cấu trúc cho phần nhận định.

Trong chat, thẻ KPI hiển thị mức thay đổi, kỳ và số ngày. Waterfall cho thấy nhóm kéo giảm và nhóm bù đắp. Người dùng có thể bấm một nhóm để mở câu hỏi tiếp nối cùng phạm vi hoặc bấm **Xem bằng chứng** để mở số liệu gốc, công thức, bảng và SQL đã chạy theo quyền hiện có. Khi mở lại hội thoại, các nhận định giữ đúng tham chiếu của lần chạy trước. Sau khi nguồn cập nhật, thao tác chạy lại tạo kết quả mới kèm thời điểm và phiên bản dữ liệu mới.

Với câu hỏi về hết hàng, chiến dịch hoặc quyết định giá, hệ thống có thể trả lời đến mức dữ liệu hiện có. TPC-H có `l_discount`, `l_commitdate`, `l_receiptdate` và `ps_availqty`. Những cột này lần lượt hỗ trợ kiểm tra chiết khấu trên dòng hàng, ngày cam kết/nhận hàng và lượng cung ứng sẵn có. Xác minh từng đợt hết hàng cần dữ liệu tồn theo thời điểm và SKU. Xác minh chiến dịch cần thời gian, phạm vi SKU/khách hàng và dữ liệu áp dụng chiến dịch. [Schema TPC-H của dự án](DATABASE_SCHEMA.md) · [Đặc tả TPC-H](https://www.tpc.org/TPC_Documents_Current_Versions/pdf/TPC-H_v3.0.1.pdf)

## 5. Tích hợp vào QueryPilot

```mermaid
flowchart TD
    A["Chat và phạm vi hội thoại"] --> B["Analytics Graph"]
    B --> C["KPI đã duyệt và kế hoạch điều tra"]
    C --> D["Task Executor và Control Pipeline"]
    D --> E["Kết quả SQL và truy vết"]
    E --> F["Tính chênh lệch và đối soát"]
    F --> G["Kết luận có bằng chứng trong Workspace"]
    G --> A
```

| Vị trí hiện có | Thay đổi ưu tiên |
| --- | --- |
| `src/utils/schema_context.py` | Mở rộng mục doanh thu thuần và cấu hình chiều. Ánh xạ “loại sản phẩm” và “phân khúc” vào ID chuẩn. Hỏi rõ khi người dùng nói “mặt hàng” và có thể đang muốn lọc theo SKU hoặc theo loại sản phẩm. |
| `src/agents/analytics/` | Nhận diện câu hỏi so sánh/điều tra. Khóa KPI và kỳ trước khi tạo task. Mẫu SQL chỉ nhận tham số đã kiểm tra và tên chiều từ danh sách cho phép. Chạy tuần tự qua Task Executor. Tính và đối soát bằng Python, dùng `Decimal` ở các phép tính tiền. |
| `src/models/artifacts.py` và API hội thoại | Mở rộng hợp đồng hiện tại bằng trường tùy chọn cho phạm vi, mức hoàn tất và bằng chứng. Dùng mã artifact/lượt để giữ truy vết khi lưu, tải lại hoặc hỏi tiếp. |
| Workspace Next.js | Thêm phần đọc kết quả trong đúng tin nhắn. Dùng bảng phân rã nếu waterfall chưa sẵn sàng. Mở từng nhóm và bằng chứng từ các thành phần chi tiết hiện có. |
| `evals/` | Lưu hội thoại mẫu, số liệu chuẩn và điều kiện bắt buộc về kết luận, bằng chứng và quyền truy cập. Chạy cùng bộ câu hỏi trước và sau thay đổi. |

## 6. Ca kiểm chứng trên DuckDB

Ngày tham chiếu cho kịch bản demo là **15/05/1995**. “Tháng trước” tương ứng với 01–30/04/1995, so với 01–31/03/1995. Số liệu sau đây được tính bằng hai truy vấn `SELECT` trực tiếp trên `data/tpch.duckdb`, mở ở chế độ chỉ đọc. Một truy vấn tổng độc lập trên `orders` và `lineitem` được so với tổng từ truy vấn phân rã có thêm `customer` và `part`. Kết quả khớp chính xác ở hai kỳ, kể cả số dòng hàng (7.616 và 7.512). Đây là đối chứng dữ liệu để nghiệm thu tính năng đề xuất. Phần hội thoại bên dưới là mẫu hiển thị.

| Chỉ tiêu | Tháng 3/1995 | Tháng 4/1995 | Chênh lệch |
| --- | ---: | ---: | ---: |
| Doanh thu thuần, đơn vị tiền TPC-H | 263.822.125,5251 | 255.384.350,4015 | −8.437.775,1236 (−3,20%) |
| Doanh thu thuần/ngày lịch | 8.510.391,15 | 8.512.811,68 | +0,03% |
| Lượng đặt mua | 196.207 | 191.034 | −2,64% |
| Tỷ lệ chiết khấu có trọng số | 5,08% | 4,98% | −0,10 điểm phần trăm |

| Phân khúc | Chênh lệch doanh thu thuần tháng 4 so với tháng 3 |
| --- | ---: |
| AUTOMOBILE | −7.507.875,8902 |
| MACHINERY | −2.570.894,8487 |
| FURNITURE | −847.108,1316 |
| HOUSEHOLD | +492.043,1619 |
| BUILDING | +1.996.060,5850 |
| **Tổng** | **−8.437.775,1236** |

Theo phép phân rã độ dài kỳ, chênh lệch số ngày đóng góp khoảng **−8,51 triệu** và thay đổi doanh thu/ngày bù khoảng **74 nghìn** đơn vị tiền. Kết quả ở mức toàn nguồn che khuất một biến động trong phân khúc. AUTOMOBILE giảm 12,85% theo tổng tháng và 9,94% theo bình quân ngày. Trong phân khúc này, `SMALL POLISHED STEEL` giảm nhiều nhất, khoảng **503 nghìn**, còn `ECONOMY PLATED BRASS` bù lại khoảng **422 nghìn**.

Phép phân rã lượng × doanh thu thuần/đơn vị cho toàn nguồn cho kết quả tương ứng khoảng **−6,94 triệu** và **−1,50 triệu**. Tỷ lệ chiết khấu có trọng số ở mức toàn nguồn cũng giảm giữa hai tháng. Nếu cần kiểm tra chiết khấu trong nhóm kéo giảm, bước tiếp theo là tính lại trên đúng nhóm. Phân rã theo độ dài kỳ, theo lượng và theo phân khúc đều sử dụng cùng mức chênh lệch tổng.

> Tháng 4/1995 đạt 255,38 triệu, giảm 8,44 triệu (3,20%) so với tháng 3. Bình quân mỗi ngày gần như đi ngang (+0,03%). Riêng AUTOMOBILE giảm 9,94% ngay cả khi tính theo ngày. Trong phân khúc này, SMALL POLISHED STEEL là loại sản phẩm giảm nhiều nhất, khoảng 503 nghìn. Bước tiếp theo là kiểm tra số lượng đặt mua và đơn giá thuần của nhóm này. Nếu cần xác minh hết hàng, hãy đối chiếu thêm lịch sử tồn theo SKU và ngày.

**Kịch bản trình bày trong khoảng 3 phút.** Hỏi một câu gộp về doanh thu và lý do giảm. Mở nguồn của kết luận bình quân ngày, rồi chọn AUTOMOBILE để xem loại sản phẩm. Hỏi tiếp “có phải hết hàng không?” để kiểm tra giới hạn dữ liệu. Chạy thêm “vì sao tháng 3 giảm so với tháng 2?” để kiểm tra hệ thống sửa tiền đề. Lần chạy 19/11 đã quan sát tháng 3 thực tế tăng 7,79%. [Ca kiểm tra tiền đề](SELF_SERVICE_ANALYTICS_TRACE_REPORT_2026-11-19.md#lượt-2--điều-tra-biến-động-và-phân-rã)

## 7. Đánh giá, triển khai thử và mở rộng

### 7.1. Bộ đánh giá nghiệp vụ

Đề xuất 30 hội thoại tiếng Việt, có câu hỏi một lượt và nhiều lượt. Bao phủ giảm/tăng/đi ngang, kỳ khác độ dài, tháng chưa chốt, kỳ gốc bằng 0, nhóm mới/mất, hai chiều bắt buộc, Top N, câu hỏi thiếu dữ liệu sự kiện, phân quyền và tiếp tục/hủy sau HITL. Chia tập theo kịch bản và cặp kỳ để giữ riêng tập nghiệm thu với ví dụ dùng phát triển. Dùng TPC-H lịch sử cho các số liệu đối chứng và dữ liệu kiểm thử dựng có chủ đích cho hợp đồng tính toán. Ví dụ, nhóm A từ 60 xuống 38 và nhóm B từ 40 lên 46 tạo mức giảm ròng 16 với một nhóm bù đắp 6. Đáp án chuẩn được tạo bằng SQL đối chứng và đối chiếu công thức.

Giữ EX/VSR cho truy vấn đơn. So sánh **A** là luồng truy vấn rồi tổng hợp một lần, **B** là luồng đa bước hiện tại, **C** là luồng đề xuất. Dùng cùng dữ liệu, quyền, câu hỏi và LLM cố định khi phù hợp. Có thể thêm phép thử bỏ kiểm tra bằng chứng để đo số nhận định không truy được nguồn. Ghi token, số nhiệm vụ, p50/p95 thời gian và thời gian chờ người dùng duyệt riêng. Các lượt xác minh số cần chấm từ dữ liệu chuẩn. Dùng người có chuyên môn nghiệp vụ để chấm bước kiểm tra tiếp có cụ thể và đúng phạm vi hay không. Spider 2.0 là tiền lệ về đánh giá luồng làm việc SQL doanh nghiệp đa bước. Bộ kiểm thử của QueryPilot bổ sung tiêu chí về biến động KPI và chất lượng nhận định trong nghiệp vụ phân phối. [Spider 2.0, ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/file/46c10f6c8ea5aa6f267bcdabcb123f97-Paper-Conference.pdf)

| Chỉ số | Cách chấm | Mốc nghiệm thu đề xuất |
| --- | --- | --- |
| Đúng KPI, kỳ, chiều biến động | Đối chiếu công thức, ngày, bộ lọc, tổng và dấu với đáp án chuẩn | 100% ở các ca trọng yếu |
| Phân rã khớp tổng | Tổng theo chiều và tổng nhóm con khớp trước làm tròn, giữ toàn bộ nhóm ngoài Top N | 100% các phân rã được công bố |
| Đủ chiều được yêu cầu | So ID chiều thực hiện với yêu cầu, trường hợp thiếu phải hiện đúng lý do | 100% ca có chiều chỉ định |
| Nhận định có bằng chứng | Mỗi nhận định định lượng khớp trường kết quả/artifact trong đúng phạm vi | 100% |
| Xử lý thiếu dữ liệu và quyền | Ca thiếu sự kiện, truy vấn bị chặn hoặc bị hủy chỉ công bố phần đủ chứng cứ và được phép | 100% ca bắt buộc |
| Hoàn thành nhiệm vụ | Tỷ lệ hội thoại đáp ứng đồng thời các tiêu chí áp dụng | ≥ 90% trên tập nghiệm thu |
| Hiệu năng và giá trị sử dụng | So p50/p95, số truy vấn và thời gian người dùng cần để xác định nhóm ưu tiên | Báo cáo theo A/B/C và đối chiếu luồng tra cứu thủ công trước khi đặt SLA |

### 7.2. Lộ trình đề xuất

Ước lượng **13–18 ngày công kỹ thuật** cho một người quen repository, có sẵn dữ liệu demo và môi trường chạy. Các mốc là đầu ra nghiệm thu, thời gian có thể thay đổi sau lần chạy lại baseline.

| Giai đoạn | Ước lượng | Đầu ra |
| --- | ---: | --- |
| Chốt quy tắc nghiệp vụ và ca đối chứng | 2–3 ngày | Định nghĩa KPI, quy tắc kỳ đã chốt, SQL đối chứng và ca lỗi hồi quy từ ngày 19/11 |
| Luồng điều tra từ câu hỏi đến bằng chứng | 5–7 ngày | Kế hoạch chuẩn, phân rã hai cấp, kiểm tra lịch, số liệu có nguồn và trạng thái một phần, chạy qua kiểm soát hiện tại |
| Tích hợp Workspace và hội thoại | 3–4 ngày | Thẻ biến động, bảng/waterfall, drill-down, mở bằng chứng, giữ phạm vi giữa các lượt |
| Đo và chuẩn bị demo | 3–4 ngày | Kết quả A/B/C, ca dữ liệu thiếu, ca HITL, kịch bản trình bày và danh sách lỗi còn lại |

Sau MVP, triển khai thử với một đội kinh doanh dùng một data mart chỉ đọc và tối thiểu 13 tháng đã chốt nếu cần so cùng kỳ năm trước. Finance xác nhận định nghĩa KPI và đối chiếu với báo cáo tháng. Sales Operations xác nhận chiều phân tích, người phụ trách và các câu hỏi lặp lại. Đội dữ liệu cung cấp thời điểm chốt, lịch nghiệp vụ và dữ liệu theo quyền. Dùng các câu hỏi thật trong hai vòng chốt tháng để đo tỷ lệ tự phục vụ và thời gian xác định nhóm cần xử lý. TPC-H là benchmark hỗ trợ quyết định với dữ liệu sinh theo đặc tả, phù hợp để tái lập demo và kiểm thử kỹ thuật. Mức độ hữu ích trên dữ liệu doanh nghiệp cần đo ở đợt triển khai thử. [TPC-H](https://tpc.org/tpch/)

Hai phần mở rộng có liên hệ trực tiếp với nghiệp vụ. **Đối chiếu sự kiện vận hành** nối dữ liệu tồn kho hoặc chiến dịch theo SKU, thị trường và thời gian. Báo độ phủ và mẫu so sánh trước khi diễn giải trùng hợp thời gian. **Theo dõi KPI chủ động** dùng lại cùng quy trình phân tích sau khi dữ liệu chốt, với ngưỡng do chủ KPI quy định. Ưu tiên đối chiếu sự kiện nếu người dùng thường xuyên hỏi về hết hàng hoặc khuyến mãi và có nguồn dữ liệu phù hợp.

## Phụ lục · SQL đối chứng cho ca demo

Chạy các truy vấn đọc sau trên `data/tpch.duckdb` ở chế độ chỉ đọc. Truy vấn đầu lấy tổng độc lập. Truy vấn thứ hai là truy vấn đối chứng ngoại tuyến cho tổng, phân khúc, loại sản phẩm và giao của hai chiều. Các nhiệm vụ của ứng dụng vẫn chạy tuần tự theo quy trình ở mục 4. Hai trường `segment_grouped` và `product_grouped` bằng 1 khi cột tương ứng được tổng hợp qua tất cả nhóm. Tính chênh lệch tháng 4 trừ tháng 3 trên các khóa giống nhau. Dùng 31 và 30 ngày cho bình quân của từng tháng.

```sql
SELECT date_trunc('month', o.o_orderdate)::DATE AS period,
       SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue,
       COUNT(*) AS line_count,
       COUNT(DISTINCT o.o_orderkey) AS order_count
FROM orders AS o
JOIN lineitem AS l ON o.o_orderkey = l.l_orderkey
WHERE o.o_orderdate >= DATE '1995-03-01'
  AND o.o_orderdate <  DATE '1995-05-01'
GROUP BY period
ORDER BY period
```

```sql
WITH facts AS (
    SELECT date_trunc('month', o.o_orderdate)::DATE AS period,
           c.c_mktsegment AS segment,
           p.p_type AS product_type,
           l.l_quantity AS quantity,
           l.l_extendedprice AS gross_value,
           l.l_extendedprice * (1 - l.l_discount) AS net_value
    FROM orders AS o
    JOIN lineitem AS l ON o.o_orderkey = l.l_orderkey
    JOIN customer AS c ON o.o_custkey = c.c_custkey
    JOIN part AS p ON l.l_partkey = p.p_partkey
    WHERE o.o_orderdate >= DATE '1995-03-01'
      AND o.o_orderdate <  DATE '1995-05-01'
)
SELECT period,
       GROUPING(segment) AS segment_grouped,
       GROUPING(product_type) AS product_grouped,
       segment, product_type,
       SUM(quantity) AS quantity,
       SUM(gross_value) AS gross_value,
       SUM(net_value) AS net_revenue,
       COUNT(*) AS line_count
FROM facts
GROUP BY GROUPING SETS (
    (period),
    (period, segment),
    (period, product_type),
    (period, segment, product_type)
)
ORDER BY period, segment_grouped DESC, product_grouped DESC, segment, product_type
```
