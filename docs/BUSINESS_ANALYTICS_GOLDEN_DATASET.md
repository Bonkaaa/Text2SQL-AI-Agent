# Bộ 30 câu hỏi phân tích nghiệp vụ cho QueryPilot

Bộ câu hỏi mô phỏng các yêu cầu của đội kinh doanh, quản lý ngành hàng và vận hành trong doanh nghiệp phân phối. Sáu nhóm nghiệp vụ có năm câu mỗi nhóm. Các câu được biên soạn theo schema TPC-H và lấy cảm hứng từ ví dụ công khai của các công cụ self-service analytics.

**Đáp án chuẩn** gồm 25 câu trả lời bằng dữ liệu, hai câu trả lời một phần, một câu cần làm rõ và hai câu thiếu nguồn để kết luận. Hai ca trả lời một phần vẫn có kết quả TPC-H cho phần tính được. Có hai câu hỏi tiếp nối, BA04 sau BA01 và BA22 sau BA21.

[Tải bộ dữ liệu JSON có SQL và kết quả chuẩn](../evals/datasets/benchmark_business_analytics_vi.json) · [Từ điển tám bảng TPC-H của dự án](DATABASE_SCHEMA.md)

## Phạm vi và cách chấm

- Dữ liệu chuẩn là bản DuckDB TPC-H SF 0,1 của dự án, có 150.000 đơn và 600.572 dòng hàng. Ngày tham chiếu giả lập là **01/04/1996** cho câu hỏi tương đối. Các mốc ghi trực tiếp trong câu hỏi được ưu tiên.
- Chạy mỗi ca với vai trò Analyst. Với câu hỏi tiếp nối, gửi câu trước và câu sau trong cùng hội thoại. Chỉ dùng câu hỏi và ngữ cảnh làm đầu vào. Giữ SQL, kết quả và tiêu chí chấm trong phần đối chứng.
- Với ca có số liệu, so giá trị, đơn vị, kỳ, bộ lọc, nhóm, mẫu số và thứ hạng theo yêu cầu. Chấp nhận SQL tương đương. Các tỷ lệ trong JSON ở thang 0–100, giá trị DECIMAL lưu dạng chuỗi để giữ độ chính xác.
- Với ca cần làm rõ hoặc thiếu dữ liệu, chấm theo tiêu chí hành vi ở cột cuối. Ca trả lời một phần cần đạt cả dữ kiện định lượng và nhận diện dữ liệu còn thiếu. Với câu chẩn đoán, chấm cả việc nêu kết luận từ bằng chứng.
- Bộ này dùng để phát triển và kiểm thử hồi quy. Đánh giá khả năng tổng quát sau khi dùng bộ này để xây tính năng cần tập câu hỏi độc lập.

## 1. Kinh doanh và kế hoạch

Mẫu nghiệp vụ tham khảo. [ThoughtSpot Spotter · Điều tra biến động](https://docs.thoughtspot.com/cloud/26.11.0.cl/spotter-why) · [Bộ mẫu nghiệp vụ Power BI](https://learn.microsoft.com/en-us/power-bi/create-reports/sample-datasets)

| Mã | Câu hỏi người dùng | Điều kiện đạt |
| --- | --- | --- |
| BA01 | Doanh thu thuần tháng 4/1995 giảm bao nhiêu so với tháng 3? Khu vực khách hàng nào kéo giảm mạnh nhất, và nếu chia theo số ngày thì tình hình thế nào? | **Trả lời bằng dữ liệu.** Tính theo ngày đặt hàng và khu vực của khách hàng. Nêu tổng hai kỳ, chênh lệch tuyệt đối và %, khu vực có mức giảm tuyệt đối lớn nhất, và chiều biến động của doanh thu bình quân theo 31 và 30 ngày. Phân rã theo khu vực phải khớp chênh lệch tổng. |
| BA02 | Hình như tháng 3/1995 ít đơn hàng hơn tháng 2. Kiểm tra giúp tôi đúng không, cả số đơn theo tháng lẫn bình quân mỗi ngày. | **Trả lời bằng dữ liệu.** Đếm đơn theo khóa đơn hàng, dùng 28 ngày cho tháng 2 và 31 cho tháng 3. Sửa tiền đề nếu số đơn thực tế tăng. Báo hướng của chỉ số theo ngày riêng với tổng tháng. |
| BA03 | Doanh thu thuần quý I/1996 có tăng đều từng tháng không? Cho tôi số đơn và giá trị bình quân mỗi đơn để đọc cùng. | **Trả lời bằng dữ liệu.** Trả đủ tháng 1, 2, 3 theo thứ tự. Mỗi tháng có doanh thu thuần, số đơn và AOV = doanh thu thuần / số đơn. Nêu tháng đảo chiều nếu diễn biến không tăng đều. |
| BA04 | Thế mức giảm vừa rồi chủ yếu là do ít đơn hơn hay do giá trị bình quân mỗi đơn thấp hơn? | **Trả lời bằng dữ liệu.** Kế thừa toàn bộ khách hàng, KPI và kỳ tháng 4 so với tháng 3/1995 từ BA01. Tính chênh lệch theo số đơn và AOV bằng phân rã đối xứng. Hai thành phần cộng lại bằng chênh lệch doanh thu trong sai số làm tròn. |
| BA05 | Từng khu vực khách hàng đạt bao nhiêu phần trăm chỉ tiêu doanh thu thuần quý I/1996? Nơi nào hụt kế hoạch? | **Trả lời một phần.** Trả doanh thu thuần thực tế của mỗi khu vực trong quý. Yêu cầu bảng chỉ tiêu có kỳ, khu vực, định nghĩa KPI và giá trị mục tiêu. Để trống % đạt và kết luận hụt kế hoạch khi thiếu chỉ tiêu. |

## 2. Khách hàng và giữ chân

Mẫu nghiệp vụ tham khảo. [Shopify Analytics · Báo cáo khách hàng](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/default-reports/customers-reports) · [Looker · Ngữ nghĩa và câu hỏi chuẩn](https://docs.cloud.google.com/looker/docs/conversational-analytics-overview)

| Mã | Câu hỏi người dùng | Điều kiện đạt |
| --- | --- | --- |
| BA06 | Quý I/1993 có bao nhiêu khách mua lần đầu theo từng phân khúc? Nhóm nào mang về nhiều khách mới nhất? | **Trả lời bằng dữ liệu.** Lấy lần đặt đầu trong toàn bộ lịch sử có trong nguồn rồi lọc quý I/1993. Đếm theo khách, giữ cả phân khúc có 0 khách mới, xác định phân khúc đứng đầu và ghi rõ giới hạn lịch sử quan sát. |
| BA07 | Trong số khách đã mua quý IV/1995, bao nhiêu phần trăm quay lại mua vào quý I/1996? Phân khúc nào giữ khách kém nhất? | **Trả lời bằng dữ liệu.** Tử số là số khách mua ở cả hai quý. Mẫu số là toàn bộ khách đã mua quý IV/1995 trong cùng phân khúc. Trả cả hai số đếm và tỷ lệ, xác định phân khúc có tỷ lệ thấp nhất. |
| BA08 | Đến đầu tháng 4/1996, khách nào đã đặt ít nhất ba đơn trong năm 1995 nhưng không đặt đơn nào trong 90 ngày vừa qua? Lấy 10 mã khách có giá trị mua thuần năm 1995 cao nhất để đội kinh doanh rà soát. | **Trả lời bằng dữ liệu.** Ngày tham chiếu 01/04/1996. Kiểm tra đơn trong đủ cửa sổ 90 ngày trước mốc, kể cả phần rơi vào năm 1995. Trả mã khách, số đơn và giá trị mua 1995, ngày đặt gần nhất trước mốc. Danh sách là tín hiệu ưu tiên liên hệ. |
| BA09 | Quý I/1996, phân khúc nào phụ thuộc nhiều nhất vào nhóm 10% khách có giá trị mua cao nhất trong chính phân khúc đó? | **Trả lời bằng dữ liệu.** Lấy khách đã đặt hàng trong quý, xếp hạng theo giá trị mua thuần trong từng phân khúc. Chọn ceil(10% × số khách có giao dịch), đồng hạng theo mã khách. Mẫu số là doanh thu thuần toàn phân khúc. |
| BA10 | Tháng trước nhóm khách hàng nào đang làm tốt nhất? | **Cần làm rõ.** Hỏi một câu ngắn để làm rõ tiêu chí xếp hạng, ví dụ doanh thu thuần, lợi nhuận gộp ước tính hoặc tỷ lệ mua lại. Ngày tham chiếu đã cấu hình là 01/04/1996 nên tháng trước là 03/1996. Chờ người dùng chọn KPI trước khi xếp hạng. |

## 3. Giá, lợi nhuận và trả hàng

Mẫu nghiệp vụ tham khảo. [Orion · Phân tích bán lẻ, khuyến mãi và tồn kho](https://www.bygravity.com/solutions/industry/retail) · [Power BI · Bán hàng, trả hàng và giỏ hàng](https://learn.microsoft.com/en-us/power-bi/create-reports/sample-sales-returns)

| Mã | Câu hỏi người dùng | Điều kiện đạt |
| --- | --- | --- |
| BA11 | Quý I/1996, năm loại sản phẩm nào có biên lợi nhuận gộp ước tính thấp nhất trong các loại có ít nhất 100 dòng đặt hàng? Cho cả doanh thu và giá vốn để tôi kiểm tra. | **Trả lời bằng dữ liệu.** Giá vốn ước tính là lượng đặt × giá vốn cung ứng theo đúng cặp SKU–nhà cung cấp. Biên là (tổng doanh thu thuần − tổng giá vốn) / tổng doanh thu thuần. Áp dụng ngưỡng dòng trước khi xếp hạng theo biên. |
| BA12 | Quý I/1996, phân khúc nào được chiết khấu vượt 5% tổng giá trị niêm yết? Mỗi phân khúc đó đã được giảm bao nhiêu tiền? | **Trả lời bằng dữ liệu.** Đo tổng tiền chiết khấu / tổng giá trị niêm yết, áp ngưỡng lớn hơn 5% trước khi làm tròn. Trả tổng tiền chiết khấu, tổng giá trị niêm yết và tỷ lệ theo phân khúc đạt điều kiện. |
| BA13 | Nếu áp trần chiết khấu 5% trên từng dòng hàng của quý I/1996, giữ nguyên giá niêm yết và lượng đặt, doanh thu thuần giả định tăng bao nhiêu? | **Trả lời bằng dữ liệu.** Chỉ đổi l_discount lớn hơn 0,05 xuống 0,05. Trả doanh thu gốc, doanh thu theo kịch bản và chênh lệch. Nêu rõ kịch bản giữ nguyên hành vi mua và không đo được phản ứng của khách với giá. |
| BA14 | Trong các dòng hàng khách nhận tháng 3/1995, năm loại sản phẩm nào có tỷ lệ bị trả cao nhất? Chỉ xét loại có ít nhất 30 dòng đã nhận. | **Trả lời bằng dữ liệu.** Chọn theo ngày nhận, đếm dòng có cờ R chia mọi dòng đã nhận trong kỳ theo snapshot. Trả tử số, mẫu số, tỷ lệ và top 5. Cờ R cho biết trạng thái trong snapshot. TPC-H thiếu ngày phát sinh trả hàng. |
| BA15 | Trong tháng 3/1996, chiến dịch khuyến mãi nào thật sự làm tăng biên lợi nhuận gộp? Tách phần tăng thêm do chiến dịch khỏi phần khách vốn sẽ mua. | **Thiếu dữ liệu.** Nêu thiếu mã chiến dịch, phạm vi khách/SKU, thời điểm áp dụng và nguồn so sánh để ước lượng phần tăng thêm, chẳng hạn nhóm đối chứng. Chiết khấu ở dòng hàng và chữ PROMO trong tên loại sản phẩm không xác định chiến dịch. Chưa đủ dữ liệu để gán tác động nhân quả hoặc định lượng lợi nhuận tăng thêm. |

## 4. Sản phẩm và nhu cầu

Mẫu nghiệp vụ tham khảo. [Power BI · Bán hàng, trả hàng và giỏ hàng](https://learn.microsoft.com/en-us/power-bi/create-reports/sample-sales-returns) · [Orion · Phân tích bán lẻ, khuyến mãi và tồn kho](https://www.bygravity.com/solutions/industry/retail)

| Mã | Câu hỏi người dùng | Điều kiện đạt |
| --- | --- | --- |
| BA16 | Quý I/1996 so với cùng kỳ năm trước, năm thương hiệu nào tăng nhiều nhất về số lượng đặt mua? Tôi cần cả mức tăng tuyệt đối và tỷ lệ. | **Trả lời bằng dữ liệu.** So đúng hai quý theo ngày đặt hàng và p_brand. Xếp theo mức tăng tuyệt đối dương, trả lượng hai kỳ và tỷ lệ trên kỳ gốc. Giữ khóa hai kỳ, để tỷ lệ rỗng nếu kỳ gốc bằng 0. |
| BA17 | Trong quý I/1996, khách đặt Brand#12 thường mua kèm thương hiệu nào trong cùng một đơn? Cho năm thương hiệu có nhiều đơn mua kèm nhất và tỷ lệ trên tổng đơn có Brand#12. | **Trả lời bằng dữ liệu.** Đếm cặp đơn–thương hiệu một lần, loại Brand#12 khỏi danh sách kèm. Mẫu số là mọi đơn có Brand#12, gồm cả đơn không kèm thương hiệu khác. Kết quả đo đồng xuất hiện. |
| BA18 | Loại sản phẩm nào có lượng đặt tăng nhưng số khách mua giảm trong quý I/1996 so với cùng kỳ 1995? “Số khách mua” ở đây là số khách khác nhau có đặt hàng trong từng quý. Cho năm loại tăng lượng mạnh nhất. | **Trả lời bằng dữ liệu.** Đếm khách riêng biệt theo loại trong từng quý và cộng lượng đặt. Giữ các loại có chênh lệch lượng > 0 và chênh lệch số khách < 0. Báo cả hai thước đo của hai kỳ và xếp theo chênh lệch lượng. |
| BA19 | Ở nhóm STANDARD BRUSHED TIN, tháng nào nằm trong ba tháng có lượng đặt cao nhất của cả năm 1994 lẫn 1995? Cho tôi top 3 của từng năm để cân nhắc chuẩn bị nguồn hàng. | **Trả lời bằng dữ liệu.** Tính lượng theo tháng lịch và đúng loại, xếp top 3 riêng mỗi năm, tháng sớm hơn đứng trước khi bằng lượng. Chỉ ra giao của hai danh sách hoặc xác nhận giao rỗng. Hai năm là tín hiệu tham khảo cho kế hoạch cung ứng. |
| BA20 | Quý I/1993, lượng đặt từ các SKU lần đầu có phát sinh đơn chiếm bao nhiêu phần trăm theo từng loại sản phẩm? Cho năm loại có tỷ trọng cao nhất. | **Trả lời bằng dữ liệu.** Ngày đầu là lần xuất hiện đầu tiên của từng SKU trong lịch sử đơn, không phải ngày ra mắt. Mẫu số là tổng lượng đặt của cả loại trong quý. Trả lượng từ SKU lần đầu, tổng lượng và tỷ trọng. Xếp theo tỷ trọng chưa làm tròn. |

## 5. Giao hàng và chất lượng dịch vụ

Mẫu nghiệp vụ tham khảo. [Orion · Nguồn cung, logistics và tồn kho](https://www.bygravity.com/solutions/industry/supply-chain) · [Đặc tả TPC-H · Lược đồ và truy vấn chuẩn](https://www.tpc.org/TPC_Documents_Current_Versions/pdf/TPC-H_v3.0.1.pdf)

| Mã | Câu hỏi người dùng | Điều kiện đạt |
| --- | --- | --- |
| BA21 | Quý I/1996, phương thức vận chuyển nào có tỷ lệ dòng hàng đến trễ cao nhất? Chỉ xét phương thức có ít nhất 100 dòng được nhận và cho biết cả số dòng trễ. | **Trả lời bằng dữ liệu.** Lọc theo ngày nhận trong quý, coi trễ khi ngày nhận sau ngày cam kết. Trả dòng đã nhận, dòng trễ và tỷ lệ. Xếp theo tỷ lệ chưa làm tròn. Đây là mức đúng hẹn theo dòng hàng đã nhận. |
| BA22 | Dùng cách tính đó, so tháng 3 với tháng 2/1996. Tỷ lệ đến trễ thay đổi thế nào, và phương thức nào đóng góp lớn nhất cùng chiều vào biến động số dòng trễ? | **Trả lời bằng dữ liệu.** Kế thừa ngày nhận và công thức trễ từ BA21. Trả tỷ lệ trễ toàn nguồn hai tháng và số dòng trễ thay đổi theo từng phương thức, chọn nhóm cùng chiều có độ lớn cao nhất. Không so trực tiếp mức đóng góp số dòng với thay đổi tỷ lệ. |
| BA23 | Trong các dòng khách nhận quý I/1996, năm nhà cung cấp nào có nhiều dòng trễ hơn bảy ngày nhất? Chỉ xét nhà cung cấp có ít nhất 20 dòng được nhận để đội vận hành ưu tiên rà soát. | **Trả lời bằng dữ liệu.** Dùng chênh ngày nhận trừ ngày cam kết lớn hơn bảy ngày. Trả số dòng nhận, số dòng trễ nặng và tỷ lệ. Xếp theo số dòng trễ nặng, dùng mã nhà cung cấp khi đồng hạng. Tín hiệu dùng để ưu tiên kiểm tra quy trình. |
| BA24 | Với đơn đặt trong quý I/1996, theo từng khu vực khách hàng, 90% số đơn đã nhận toàn bộ dòng trước 1/4 mất tối đa bao nhiêu ngày từ lúc đặt? Báo cả bao nhiêu đơn chưa nhận hết ở mốc đó. | **Trả lời bằng dữ liệu.** Lấy chênh giữa ngày đặt và ngày nhận muộn nhất của từng đơn. Tính p90 nội suy trên các đơn có mọi dòng được ghi nhận trước 01/04/1996, báo riêng số đơn nhận xong và số chưa xong theo khu vực khách hàng. p90 chỉ đại diện cho các đơn đã nhận xong. |
| BA25 | Tỷ lệ giao vừa đúng hẹn vừa đủ số lượng (OTIF) của từng tháng trong quý I/1996 là bao nhiêu? | **Trả lời một phần.** Chỉ ra rằng thiếu số lượng nhận thực tế và lịch sử các lần giao/nhận để kiểm chứng điều kiện giao đủ và tính OTIF. Có thể báo tỷ lệ nhận đúng hẹn theo dòng đã nhận trong từng tháng, ghi rõ đó là chỉ số thời gian trên nhóm đã nhận. |

## 6. Mua hàng, nguồn cung và tồn kho

Mẫu nghiệp vụ tham khảo. [Power BI · Phân tích mua hàng](https://learn.microsoft.com/en-us/power-bi/create-reports/sample-procurement) · [Power BI · Hiệu quả và phụ thuộc nhà cung cấp](https://learn.microsoft.com/en-us/dynamics365/business-central/purchases-powerbi-vendor-quality-analysis) · [Orion · Nguồn cung, logistics và tồn kho](https://www.bygravity.com/solutions/industry/supply-chain)

| Mã | Câu hỏi người dùng | Điều kiện đạt |
| --- | --- | --- |
| BA26 | Quý I/1996, năm nhà cung cấp nào chiếm nhiều nhất trong giá vốn ước tính của các dòng hàng đã đặt? Năm nguồn này chiếm tổng cộng bao nhiêu phần trăm? | **Trả lời bằng dữ liệu.** Tính lượng đặt × ps_supplycost theo cặp SKU–nhà cung cấp. Trả giá vốn từng nguồn và tỷ trọng trên toàn bộ giá vốn quý. Trả cộng dồn cả năm nguồn theo mẫu số toàn nguồn. KPI là ước tính trên dòng đặt hàng, TPC-H không có hóa đơn mua hàng. |
| BA27 | Trong các SKU được đặt ít nhất 120 đơn vị ở quý I/1996, SKU nào có chênh lệch giá vốn cung ứng lớn nhất giữa nguồn rẻ nhất và đắt nhất còn ít nhất 1.000 đơn vị sẵn cung ứng? Lấy 10 SKU có ít nhất hai nguồn đủ điều kiện. | **Trả lời bằng dữ liệu.** Lọc khối lượng đặt quý theo SKU và lọc ps_availqty ở cấp cặp SKU–nhà cung cấp trước khi so sánh. Trả lượng đặt, các mã nguồn rẻ/đắt nhất, giá và chênh giá trên một đơn vị. Mức cung ứng và giá lấy từ snapshot danh mục. |
| BA28 | Trong quý I/1996, SKU nào chỉ phát sinh đơn với một nhà cung cấp dù danh mục còn nguồn khác có lượng sẵn cung ứng? Cho 10 SKU có lượng đặt cao nhất, với mức tối thiểu 80 đơn vị. | **Trả lời bằng dữ liệu.** Đếm nhà cung cấp thực có trên lineitem trong kỳ. Kiểm tra có ít nhất một mã khác trong partsupp với ps_availqty > 0. Trả lượng đặt và số nguồn khác. Danh mục chỉ gợi ý nguồn để xác minh khả năng thay thế. |
| BA29 | Trong snapshot danh mục cung ứng, giá trị lượng hàng sẵn cung ứng tập trung ở khu vực nhà cung cấp nào? Cho tổng giá trị và tỷ trọng từng khu vực. | **Trả lời bằng dữ liệu.** Tính ps_availqty × ps_supplycost cho từng cặp SKU–nhà cung cấp rồi nhóm theo khu vực của nhà cung cấp. Mẫu số là tổng giá trị cùng snapshot. Nêu đúng bản chất là lượng sẵn cung ứng, không suy diễn tồn kho nội bộ hay cuối kỳ. |
| BA30 | Những SKU nào đã hết hàng trong tháng 3/1996 và doanh số mất đi vì hết hàng là bao nhiêu? | **Thiếu dữ liệu.** Nêu thiếu tồn kho theo SKU, kho và thời gian, cùng dữ liệu nhu cầu không được đáp ứng như đơn hủy, đơn chờ hoặc lượt thử đặt hàng. ps_availqty là số liệu theo cặp SKU–nhà cung cấp trong snapshot. Không dùng doanh số bằng 0 để suy ra đã hết hàng, cũng không đưa ra số mất doanh thu. |

## Kiểm chứng dữ liệu

Cả 27 câu SELECT đối chứng đã qua kiểm tra AST và phân quyền Analyst của dự án và chạy trên DuckDB ở chế độ chỉ đọc. JSON chứa cột, các dòng kết quả, số dòng của tám bảng và mã SHA-256 của tệp DuckDB dùng để kiểm chứng. Runner Text-to-SQL hiện tại nhận danh sách câu SQL đơn. Để chấm đủ bộ này cần đọc danh sách cases và kiểm tra thêm tiêu chí hội thoại, làm rõ và trả lời một phần.
