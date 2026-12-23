# Kế hoạch xác minh phép đếm và cải thiện câu trả lời QueryPilot

Người dùng cần nhận được số đếm đáng tin cậy và đọc được kết luận ngay trong hội thoại. Hai phần đã được triển khai và kiểm thử. Xem [báo cáo nghiệm thu](./AGENT_FIX_ACCEPTANCE.md).

| Tình huống | Hiện tại | Kết quả mong muốn |
|---|---|---|
| Đếm toàn bộ khách hàng | SQL thành công nhưng kết quả là `PARTIAL`. | Trả lời ngắn, đúng số nguyên và đơn vị. Chỉ báo `COMPLETED` khi đủ bằng chứng. |
| Khu vực nào có nhiều đơn hàng nhất năm 1995? | Kết quả đã xác minh nhưng mở đầu bằng thông tin kỹ thuật và liệt kê cả năm hạng. | Nêu ngay khu vực dẫn đầu, trình bày nhận xét dễ đọc và dùng tiêu đề cột tiếng Việt. |

## 1. Xác minh phép đếm theo schema

### Hiện tượng

Câu hỏi “Đếm số lượng khách hàng trong cơ sở dữ liệu” chạy SQL thành công và trả 15000, nhưng kết quả là `PARTIAL`.

```sql
SELECT COUNT(DISTINCT customer.c_custkey) AS customer_count
FROM customer LIMIT 1000
```

Metric được phân loại `definition_source=user`, `verification_status=unverified_expression`. Catalog hiện chưa có `customer_count`. JSON có `SQL_SEMANTICS_UNVERIFIABLE`, `NARRATIVE_NUMERIC_MISMATCH` và `UNRESOLVED_NARRATIVE_MISMATCH`. Fact còn mang `unit=currency` dù giá trị là số khách hàng.

### Chứng minh phép đếm

1. **Xác định đối tượng cần đếm.** Đối chiếu yêu cầu đã chuẩn hóa với bảng và khóa chính đơn trong schema tin cậy. Giữ nguồn biểu thức gốc để truy vết. Tên cột do LLM đặt không đủ để xác định đối tượng. Xem [resolver](../src/agents/analytics/intent_resolution/metrics.py) và [schema TPC-H](../src/utils/schema_context.py).
2. **Kiểm tra SQL.** Dùng AST của SQL thực thi để kiểm tra bảng, khóa, phép tổng hợp, bộ lọc và phạm vi. Ưu tiên xử lý `COUNT(DISTINCT khóa_chính)` trên một bảng. Chỉ công nhận `COUNT(*)` hoặc `COUNT(khóa_chính)` khi chứng minh mỗi dòng ứng với một đối tượng. Phân biệt giới hạn ở kết quả tổng hợp với giới hạn dữ liệu đầu vào.
3. **Dùng chung kết quả xác minh trước và sau thực thi.** Rà [pre_execution.py](../src/agents/analytics/verification_core/pre_execution.py#L1017), [metric_proofs.py](../src/agents/analytics/verification_core/metric_proofs.py) và [artifact_processing.py](../src/agents/analytics/verification_core/artifact_processing.py#L557). Chỉ cho phép ngoại lệ có bằng chứng cụ thể cho phép đếm tương ứng. Giữ trạng thái chưa xác minh nếu JOIN có thể làm mất hoặc nhân bản đối tượng, khóa ghép chưa được xử lý hoặc còn điều kiện chưa chứng minh. Báo đúng lý do thay vì gọi mọi trường hợp là SQL phức tạp.
4. **Tạo fact và đối soát.** Tránh [nhánh mặc định định dạng tiền](../src/agents/analytics/verification_core/artifact_processing.py#L213) cho số đếm. Gắn số nguyên, đơn vị `count`, độ chính xác hiển thị 0 và nguồn kết quả. Chỉ cấp `verified` cho từng chỉ số có đủ bằng chứng và nguồn dữ liệu hợp lệ.
5. **Báo đúng nguyên nhân.** [Bước xác định trạng thái](../src/agents/analytics/verification_core/completion.py#L250) đang nhóm lỗi diễn giải chưa giải quyết chung với lỗi công thức SQL. Tách thông báo theo nguyên nhân. Nếu SQL đúng nhưng lời giải thích còn sai, giữ `PARTIAL` và nêu rõ phần diễn giải chưa khớp. Giữ yêu cầu xác minh đầy đủ cho tất cả chỉ số bắt buộc.

Ví dụ với bộ dữ liệu đã chạy, câu trả lời mong muốn là “Có **15.000 khách hàng** trong cơ sở dữ liệu.” Khi dữ liệu thay đổi, so sánh với số đếm tham chiếu của cùng bộ dữ liệu.

## 2. Câu trả lời tự nhiên và bảng tiếng Việt

### Vì sao phải sửa nhiều chỗ

Lượt hỏi năm 1995 đã đạt `COMPLETED` và `verified`. Bộ xác minh ghi nhận sai lệch về thứ hạng và số, thay câu trả lời bằng mẫu Python và loại bốn nhận xét. Cần tái hiện để phân biệt lỗi diễn giải với lỗi nhận diện của bộ xác minh. API sau đó chèn giả định về `order_date` lên đầu. Bảng xem trước dùng trực tiếp tên cột SQL và chỉ hiện ba dòng.

### Mẫu hiển thị đề xuất

> **Châu Phi dẫn đầu năm 1995 với 4.686 đơn hàng.**
>
> - Châu Á đứng thứ hai với 4.623 đơn hàng.
> - Châu Âu đứng thứ ba với 4.621 đơn hàng.
>
> | Khu vực khách hàng | Số lượng đơn hàng |
> |---|---:|
> | Châu Phi | 4.686 |
> | Châu Á | 4.623 |
> | Châu Âu | 4.621 |
>
> Đang hiển thị 3 trong 5 khu vực · Xem tất cả
>
> *Tính theo ngày đặt hàng trong năm 1995 và khu vực của khách hàng.*

Đây là mẫu minh họa. Tên khu vực tiếng Việt dùng ánh xạ đã kiểm tra với giá trị gốc. Nếu thiếu ánh xạ, giữ tên gốc. Chỉ nêu chênh lệch như 63 đơn khi backend đã tính và xác minh riêng.

### Thiết kế đề xuất

1. **Prompt và đầu ra có cấu trúc.** Chỉnh [prompt trình bày](../src/agents/prompts/analytics_presentation_prompt.py) và [ResponseSynthesizer](../src/agents/analytics/response_synthesizer.py). Trả lời ngay ở câu đầu. Câu hỏi đơn giản có thể không cần nhận xét. Với xếp hạng, nêu người dẫn đầu hoặc đồng hạng, thêm tối đa ba ý hữu ích, mỗi ý là một phần tử `detailed_insight`. Tránh đọc lại cả bảng, tên hàm, tên biến và đề xuất không liên quan. Giữ `fact_refs` để đối chiếu.
2. **Diễn giải sau xác minh.** Sửa [mẫu dựng lại câu trả lời](../src/agents/analytics/verification_core/narrative.py#L28) để dùng cùng quy tắc cho số đếm, xếp hạng và đồng hạng. Kiểm tra số, kỳ, thứ hạng và đối tượng trên nội dung đã bỏ ký hiệu trình bày. Kiểm tra lại sau khi sửa. Nếu vẫn thiếu bằng chứng, giữ cảnh báo và trạng thái phù hợp. Không cho Markdown che sai số.
3. **Giả định và giới hạn.** Điều chỉnh [bước lắp phản hồi](../src/utils/response_assembler.py#L391) để ghi chú giả định thông thường bằng ngôn ngữ nghiệp vụ dưới kết quả. Giữ cảnh báo ảnh hưởng đến độ tin cậy ở vị trí dễ thấy. Duy trì thông tin cho CLI, API và lịch sử hội thoại, tránh chèn hai lần.
4. **Nhãn cột.** Mở rộng [hợp đồng Python](../src/models/artifacts.py) và [kiểu TypeScript](../src/frontend/types/api.ts) bằng `column_labels` tùy chọn. Ưu tiên tên trong catalog theo chỉ số hoặc chiều dữ liệu đã xác định. Với cột động, dùng nhãn do LLM đề xuất trong cùng lần tổng hợp, chỉ nhận khóa tồn tại và nhãn đúng nghĩa, đúng đơn vị. Nếu thiếu nhãn, dùng tên cột dễ đọc hoặc giữ tên gốc khi chưa rõ nghĩa. Giữ nguyên SQL, khóa trong `rows`, kiểu dữ liệu và liên kết biểu đồ.
5. **Giao diện.** Cập nhật [MessageItem](../src/frontend/components/workspace/MessageItem.tsx), [TurnResult](../src/frontend/components/workspace/TurnResult.tsx) và [DataTableView](../src/frontend/components/workspace/views/DataTableView.tsx). Dùng danh sách React cho từng ý, giới hạn Markdown ở định dạng văn bản cần thiết, chặn HTML thô, ảnh ngoài và liên kết nguy hiểm. Đánh giá `react-markdown` trước khi thêm phụ thuộc. Dùng cùng nhãn và định dạng số theo ngôn ngữ trong bảng xem trước và bảng chi tiết. Chỉ ghi tổng số khi biết chắc, phân biệt số dòng trả về với tổng số trong kho.

Ví dụ hợp đồng bổ sung cho một dòng trong bảng

```json
{
  "columns": ["customer_region", "order_count"],
  "column_labels": {
    "customer_region": "Khu vực khách hàng",
    "order_count": "Số lượng đơn hàng"
  },
  "rows": [{"customer_region": "AFRICA", "order_count": 4686}]
}
```

**Quy ước số cần thử.** [Bộ đọc số hiện tại](../src/agents/analytics/verification_core/narrative.py#L520) hiểu `4.686` là số thập phân và `4,686` là 4686. Đề xuất đối soát giá trị chuẩn theo loại chỉ số trước khi định dạng theo ngôn ngữ. Khi nhận văn bản đã định dạng, xét ngôn ngữ và đơn vị, tránh xóa mọi dấu chấm. Chưa đủ bằng chứng để quy lỗi của lượt năm 1995 riêng cho dấu phân cách.

## 3. Thứ tự triển khai và nghiệm thu

| Bước | Việc thực hiện | Điều kiện chuyển bước |
|---|---|---|
| 1. Tái hiện | Tạo dữ liệu kiểm thử tối thiểu cho hai lượt hỏi, bỏ thông tin phiên. Dùng phản hồi LLM giả lập để kiểm soát số và hạng. | Tái hiện được lỗi đếm và đường xử lý thay câu trả lời. Ghi riêng kết quả kiểm thử đã lỗi từ trước. |
| 2. Sửa phép đếm | Thực hiện mục 1 từ resolver đến fact và quyết định hoàn thành. | Đếm đúng được xác minh. Các ca âm không được nâng thành `verified`. |
| 3. Sửa nội dung | Thực hiện mục 2.1–2.3 với cùng dữ liệu. | Cả câu trả lời gốc và câu dựng lại đều tự nhiên, đúng số và hạng. Giả định không lấn át kết luận. |
| 4. Nối API và giao diện | Thực hiện mục 2.4–2.5, thử cả phản hồi cũ và mới. | Bảng và nội dung hiển thị thống nhất sau tải lại. SQL và dữ liệu gốc giữ nguyên. |
| 5. Hồi quy và kiểm thử thực tế | Chạy bộ kiểm thử dưới đây, sau đó chạy lại hai câu qua CLI và giao diện với bản vừa sửa. | Đối chiếu JSON, kết quả SQL tham chiếu và ảnh giao diện. Ghi rõ lỗi còn lại, kết quả từng lệnh và phần chưa kiểm chứng. |

## 4. Kế hoạch kiểm thử

| Nhóm | Ca kiểm thử | Kết quả cần đạt |
|---|---|---|
| Đếm đúng | Khách hàng, nhà cung cấp, bảng rỗng, bí danh khác nhau, giới hạn sau tổng hợp. | Giá trị bằng truy vấn tham chiếu, kể cả 0. Đơn vị `count`, số nguyên, không còn cảnh báo sai. |
| Đếm sai | Đếm nhầm bảng hoặc cột, sai hoặc thiếu bộ lọc, giới hạn trước tổng hợp, JOIN làm mất hoặc nhân dòng, khóa ghép thiếu thành phần. | Phân biệt sai đã chứng minh và chưa đủ bằng chứng. Không xác minh nhầm. |
| Nhiều chỉ số | Một phép đếm đúng đi cùng công thức chưa xác minh, dùng cả tên cột chuẩn và tên tự sinh. | Bằng chứng chỉ áp dụng cho đúng cột. Không công nhận toàn bộ yêu cầu khi còn chỉ số bắt buộc chưa đạt. |
| Dấu phân cách | So sánh 15000, 15.000 và 15,000 theo ngôn ngữ. Thử 4.686 đơn, 4,686 đơn và một số thập phân thật có ba chữ số lẻ. | Số đếm khớp với giá trị chuẩn, giữ đúng độ chính xác của số thập phân. Trường hợp mơ hồ phải được phát hiện. |
| Phân loại lỗi | SQL đúng nhưng lời văn sai sau sửa, SQL sai công thức và SQL thiếu bằng chứng. | Thông báo nêu đúng nguyên nhân trong JSON và giao diện. |
| Hồi quy nghiệp vụ | `order_count`, doanh thu, tỷ lệ, truy vấn có Window hoặc QUALIFY chưa chứng minh được, Analyst truy cập PII. | Giữ công thức và trạng thái dự kiến. PII vẫn bị chặn theo RBAC. |
| Đối soát văn bản | Số đúng, sai một chữ số, sai đơn vị, đảo hạng, đồng hạng, sai kỳ và Markdown chứa số sai. | Chấp nhận câu đúng, sửa hoặc cảnh báo câu sai. Không cho phép kết luận thiếu bằng chứng. |
| Nhãn và dữ liệu | Hai cột trong ảnh, cột động, nhãn lạ hoặc thiếu, giá trị vùng chưa dịch, phản hồi cũ không có nhãn. | Tên dễ đọc, không đổi khóa, không mất dữ liệu. Sắp xếp số và biểu đồ vẫn đúng. |
| Trải nghiệm | Hội thoại mới, tải lại lịch sử, xem chi tiết, màn hình hẹp và rộng, tiếng Việt và tiếng Anh, nội dung HTML không an toàn. | Không lặp kết luận, không lộ ký hiệu Markdown thô, không chạy HTML. Bảng xem trước 3/5 mở đủ 5 dòng. |

### Lệnh dự kiến sau khi được duyệt

Chạy các nhóm liên quan trước, sau đó chạy hồi quy đầy đủ từ thư mục gốc.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/agents/verification tests/agents/test_response_synthesizer.py -q
npm --prefix src/frontend run test -- components/workspace
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest tests/ -q
npm --prefix src/frontend run type-check
npm --prefix src/frontend run test
npm --prefix src/frontend run build
graphify update .
```

Kiểm thử thực tế dùng hai phiên riêng, lưu JSON riêng cho mỗi lượt. Xác nhận CLI và web dùng cùng phiên bản code và cùng dữ liệu trước khi so sánh. Với bản Docker, kiểm tra image đã chứa thay đổi. Nếu Gemini gặp lỗi xác thực hoặc quota, ghi riêng kết quả kiểm thử mô phỏng và phần chạy thật còn thiếu.

Giữ nguyên AST Security, RBAC, Cost Guard, HITL, audit và giới hạn ba lần sửa SQL. Không thêm lượt gọi LLM riêng cho việc dịch tiêu đề cột.
