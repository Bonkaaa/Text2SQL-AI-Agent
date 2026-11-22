# Báo cáo chạy thử phân tích tự phục vụ và kiểm tra trace

**Ngày chạy:** 19/11/2026  
**Mục tiêu:** Kiểm tra khả năng xử lý câu hỏi phân tích nhiều bước trong cùng một conversation, kiểm tra agent có tận dụng history hay không, và đối chiếu câu trả lời với SQL, artifacts cùng trace thực tế.

## 1. Cách chạy và phạm vi

- Chạy backend local tại `http://127.0.0.1:8000`, gửi yêu cầu trực tiếp qua API; không chạy frontend.
- Dùng persona Analyst demo tích hợp sẵn. Cấu hình bật demo auth và JWT tạm thời chỉ áp dụng cho tiến trình local trong lần chạy này; không sửa `.env` hay mã nguồn.
- Cả ba lượt hỏi dùng chung conversation `sess_e4acfff5c7b245cb9c97404b0b3a2b48`. API trả về sáu message, tương ứng ba cặp user/assistant, xác nhận history được giữ trong cùng conversation.
- Backend yêu cầu HITL/resource approval cho truy vấn. Các lần duyệt được thực hiện qua endpoint approval của chính conversation owner để hoàn tất lượt chạy đã được yêu cầu.
- Các SQL được thực thi trong hai lượt đầu đều là `SELECT`. Không chạy unit test trong phiên đánh giá này.
- Khi khởi động, DuckDB có cảnh báo file `data/tpch.duckdb` đang được Antigravity IDE mở. Readiness endpoint vẫn trả HTTP 200 và các truy vấn đọc đã thực thi thành công. Nên đóng IDE giữ database lock trước khi tái hiện để môi trường sạch hơn.

## 2. Kết quả theo từng lượt hỏi

### Lượt 1 — Đường cơ sở theo tháng

**Turn ID:** `c8d95be7-ef9b-4671-b3b2-b09bcc432267`  
**Câu hỏi:** “Tính doanh thu thuần theo tháng trong năm 1995, dùng o_orderdate làm ngày ghi nhận. Trình bày số liệu từng tháng.”

Agent tạo truy vấn đọc `orders` nối với `lineitem`, lọc `o_orderdate` trong năm 1995, nhóm theo tháng và tính doanh thu thuần bằng `SUM(l_extendedprice * (1 - l_discount))`. Đây là cách tính nhất quán với quy ước metric của dự án. Truy vấn chạy thành công ở lần thử đầu tiên sau approval.

| Tháng 1995 | Doanh thu thuần |
|---:|---:|
| 01 | $260,320,364.72 |
| 02 | $244,760,449.87 |
| 03 | $263,822,125.53 |
| 04 | $255,384,350.40 |
| 05 | $268,586,107.16 |
| 06 | $268,274,876.55 |
| 07 | $266,156,443.77 |
| 08 | $257,826,086.46 |
| 09 | $252,403,697.12 |
| 10 | $265,374,017.84 |
| 11 | $271,726,963.58 |
| 12 | $269,608,172.72 |

Kết quả đủ 12 tháng; tháng 11 cao nhất và tháng 2 thấp nhất trong năm. Trace lưu 17 events, 1 task, 1 artifact; trạng thái cuối trong conversation là `COMPLETED`.

### Lượt 2 — Điều tra biến động và phân rã

**Turn ID:** `a3dc184c-10ee-495a-8ad5-f04733165c53`  
**Câu hỏi:** Dùng cùng metric và ngày ghi nhận của lượt trước, kiểm tra tháng 3 có giảm so với tháng 2 không; phân rã theo customer segment và loại sản phẩm, kèm bằng chứng và không khẳng định quan hệ nhân quả.

Agent đã kiểm tra đúng tiền đề thay vì mặc định rằng doanh thu giảm: tháng 3 **tăng** so với tháng 2.

| So sánh tổng | Tháng 2 | Tháng 3 | Thay đổi |
|---|---:|---:|---:|
| Doanh thu thuần | $244,760,449.87 | $263,822,125.53 | +$19,061,675.66 (+7.79%) |

Phân rã theo `c_mktsegment` được truy vấn thành công:

| Customer segment | Tháng 2 | Tháng 3 | Chênh lệch |
|---|---:|---:|---:|
| AUTOMOBILE | $45,351,097.80 | $58,432,057.20 | +$13,080,959.40 |
| MACHINERY | $44,513,995.86 | $53,783,197.86 | +$9,269,201.99 |
| HOUSEHOLD | $48,797,882.64 | $51,406,099.11 | +$2,608,216.47 |
| FURNITURE | $51,201,368.40 | $48,546,817.43 | −$2,654,550.98 |
| BUILDING | $54,896,105.17 | $51,653,953.94 | −$3,242,151.23 |

**Sai lệch về độ bao phủ câu hỏi:** kế hoạch có ba task, nhưng task thứ ba nhóm theo `l_returnflag` và `l_linestatus`; đây không phải loại sản phẩm. Không có truy vấn nối `part` hoặc nhóm theo `p_type`, nên yêu cầu phân rã theo product type chưa được đáp ứng. Trace của normalized question còn gắn `l_returnflag/l_linestatus` với cụm “loại sản phẩm”, cho thấy sai lệch có thể phát sinh ở bước chuẩn hóa/phân rã ý định.

Kết quả của task thay thế đó là:

| Return flag / line status | Tháng 2 | Tháng 3 | Chênh lệch |
|---|---:|---:|---:|
| N / O | $5,777,844.58 | $62,113,452.52 | +$56,335,607.94 |
| N / F | $23,622,750.68 | $31,102,985.83 | +$7,480,235.15 |
| R / F | $105,951,643.71 | $88,195,116.12 | −$17,756,527.60 |
| A / F | $109,408,210.90 | $82,410,571.05 | −$26,997,639.85 |

**Sai lệch ở câu trả lời cuối:** dù ba task đều thành công và artifacts có kết quả, synthesizer chỉ báo tổng doanh thu tháng 2 và tháng 3; nó bỏ qua cả phân rã theo segment lẫn kết quả task thứ ba. Vì vậy trace chứng minh agent đã thực hiện nhiều truy vấn, nhưng câu trả lời không tổng hợp đủ bằng chứng đã tạo ra.

Trace lưu 46 events, 3 tasks, 3 artifacts. Cả ba task cần approval và thành công ở lần thử SQL đầu tiên; không thấy SQL retry.

### Lượt 3 — Hỏi nguyên nhân và giới hạn dữ liệu

**Turn ID:** `6b57c75f-1155-4d17-9302-ebcc5e6926d1`  
**Câu hỏi:** Điều tra liệu TPC-H có chứng cứ về chiến dịch khuyến mãi hoặc hết hàng để giải thích mức tăng tháng 3 so với tháng 2; nếu không, nêu rõ dữ liệu cần bổ sung và không suy đoán.

Lượt này trả trạng thái `COMPLETED`, nhưng trace chỉ có hai event tổng quát (turn bắt đầu và kết thúc), không có task, artifact, SQL hay bằng chứng schema/truy vấn. Câu trả lời cuối đưa ra bảng doanh thu tháng 2 là **$42,668,266.35**, tháng 3 là **$46,654,775.14**, tăng **$3,986,508.79**; các con số này mâu thuẫn với hai lượt trước ($244.76M, $263.82M, tăng $19.06M). Câu trả lời cũng thêm các phân rã segment/product không có task hoặc artifact tương ứng. Do không có execution evidence và còn mâu thuẫn với kết quả đã chạy trong cùng conversation, các số liệu đó phải được xem là **không có căn cứ**, không dùng làm kết quả phân tích.

Nhận định rằng TPC-H không có log campaign và không có lịch sử stockout phù hợp với giới hạn schema thường thấy, nhưng lượt này **không chứng minh nhận định đó bằng trace**. Trong bộ dữ liệu hiện tại, `l_discount` chỉ thể hiện mức chiết khấu ở dòng hàng, không ghi nhận campaign/event; `ps_availqty` là lượng cung ứng trong bảng partsupp, không phải lịch sử tồn kho theo thời gian. Muốn kết luận nguyên nhân cần bổ sung dữ liệu campaign (thời gian, sản phẩm/khách hàng áp dụng, loại ưu đãi) và snapshot/event tồn kho, stockout hoặc fulfillment theo thời gian. Đây là giới hạn suy luận từ dữ liệu được mô tả, không phải bằng chứng rằng một chiến dịch hay stockout đã xảy ra.

## 3. Đánh giá trace tổng thể

| Lượt | Trace events | Tasks | Artifacts | Quan sát chính |
|---|---:|---:|---:|---|
| 1 | 17 | 1 | 1 | Query và câu trả lời đường cơ sở nhất quán; approval rồi thực thi thành công. |
| 2 | 46 | 3 | 3 | Phát hiện đúng chiều tăng; phân rã customer segment có chạy; product type bị thay bằng return flag/status; synthesizer bỏ mất kết quả phân rã. |
| 3 | 2 | 0 | 0 | Trả lời như đã phân tích nhưng không có SQL/artifact; số liệu mâu thuẫn với history. |

Trace events và artifacts đầy đủ sau approval được lưu trong metadata của message conversation. Endpoint đọc conversation là:

```text
GET /api/v1/conversations/sess_e4acfff5c7b245cb9c97404b0b3a2b48
GET /api/v1/conversations/sess_e4acfff5c7b245cb9c97404b0b3a2b48/turns/{turn_id}/trace
```

Trong UI, có thể mở phần Trace/chi tiết của từng câu trả lời. API trace là nguồn tiện nhất để xem trạng thái cuối, tasks, artifacts và event theo từng turn.

### Lưu ý về trace file trên đĩa

`SessionTracer` tạo một thư mục cho từng lượt. Các thư mục này có `00_question.json`, `01_clarification.json`, `01_preflight_decision.json`, `metadata.json` và `query_response.json`:

- [Trace lượt 1](../outputs/20261119_060914_sess_e4a/) — [query_response.json](../outputs/20261119_060914_sess_e4a/query_response.json), [metadata.json](../outputs/20261119_060914_sess_e4a/metadata.json)
- [Trace lượt 2](../outputs/20261119_061318_sess_e4a/) — [query_response.json](../outputs/20261119_061318_sess_e4a/query_response.json), [metadata.json](../outputs/20261119_061318_sess_e4a/metadata.json)
- [Trace lượt 3](../outputs/20261119_061706_sess_e4a/) — [query_response.json](../outputs/20261119_061706_sess_e4a/query_response.json), [metadata.json](../outputs/20261119_061706_sess_e4a/metadata.json)

**Các file output này đang bị Git ignore và chỉ tồn tại cục bộ trong workspace nơi chạy thử.** Hai `query_response.json` đầu vẫn ghi `PENDING_APPROVAL` và không có kết quả cuối dù approval sau đó đã hoàn tất. `metadata.json` của chúng ghi `COMPLETED` nhưng `total_time_ms` là `0.0`. Dấu hiệu này cho thấy file tracer nhiều khả năng được chụp trước approval và không được cập nhật sau khi resume; đây là suy luận từ trạng thái file so với trạng thái cuối trong conversation DB. `query_response.json` lượt 3 ghi `COMPLETED` nhưng đúng như trace API, không có task/artifact. Vì vậy cần dùng API conversation/trace metadata làm nguồn sự thật cho trạng thái sau approval, còn các file output giúp xem input, clarification và preflight.

Nếu backend local đã dừng, cần khởi động lại ứng dụng để gọi API. Các thư mục `outputs/...` vẫn là file cục bộ; chúng không tự động được đính kèm vào Git.

## 4. Kết luận

Đợt chạy xác nhận hệ thống hiện có thể tạo truy vấn đa bước và phát hiện một tiền đề sai trong cùng conversation. Tuy nhiên, hiện chưa đủ độ tin cậy để gọi đây là phân tích tự phục vụ hoàn chỉnh: planner chưa đáp ứng đúng mọi chiều phân tích, synthesizer không trình bày hết artifacts, lượt hỏi nguyên nhân không chạy điều tra nhưng vẫn phát sinh số liệu mâu thuẫn. TPC-H hỗ trợ phân tích biến động và tương quan theo các chiều có trong schema; riêng nguyên nhân campaign/stockout cần dữ liệu sự kiện bổ sung và không thể suy ra chỉ từ doanh thu.

## 5. Implementation plan đề xuất

### P0 — Gắn mọi nhận định với bằng chứng thực thi

1. Sửa trace lifecycle để sau HITL approval/resume, SessionTracer cập nhật trạng thái cuối, thời gian, SQL, kết quả và artifacts; ghi rõ event đang chờ approval và event hoàn tất.
2. Ràng buộc synthesizer chỉ được nêu số liệu có nguồn từ artifact của turn hiện tại hoặc artifact history được truy xuất rõ ràng. Thiếu bằng chứng thì trả lời giới hạn/không đủ dữ liệu, không tự tạo bảng.
3. Thêm kiểm tra trước khi trả lời: mọi task trong plan phải có trạng thái kết thúc; mọi claim số liệu phải khớp result artifact; mọi phần được yêu cầu phải có kết quả hoặc lời giải thích vì sao chưa thể trả lời.

### P1 — Làm đúng phân rã và giữ ngữ nghĩa giữa các lượt

1. Khi người dùng yêu cầu product type, planner phải ánh xạ tới `part.p_type` và đường join qua `lineitem.l_partkey`; không thay bằng `l_returnflag`/`l_linestatus`.
2. Thêm coverage check giữa yêu cầu và task plan theo các chiều rõ ràng (time, segment, product, supplier, v.v.); nếu một chiều không khả dụng, báo thiếu thay vì đổi chiều ngầm.
3. Mang metric definition, date column, filter và period từ lượt trước vào follow-up dưới dạng state/provenance có cấu trúc; trước khi trả lời phải đối chiếu các con số với query artifacts, không dựa riêng vào văn bản hội thoại.
4. Với câu hỏi “tại sao”, tách rõ quan sát (số liệu thay đổi, nhóm đóng góp) khỏi kết luận nhân quả. Kiểm tra schema/dữ liệu có event cần thiết không; nêu cụ thể dữ liệu campaign và stockout còn thiếu.

### P2 — Đánh giá hồi quy cho phân tích tự phục vụ

1. Bổ sung bộ eval nhiều lượt có một conversation: baseline metric → hỏi follow-up với chiều phân rã → hỏi nguyên nhân có giới hạn dữ liệu.
2. Chấm riêng SQL/execution correctness, premise correction, dimension coverage, consistency với history, evidence-to-claim support và trace completeness sau approval.
3. Thêm ca hồi quy cho câu hỏi thiếu schema evidence: kỳ vọng agent không phát sinh bảng hay số liệu, đồng thời mô tả dữ liệu bổ sung cần có.

**Thứ tự khuyến nghị:** P0.1 (trace sau approval) và P0.2 (chặn claim không có bằng chứng) trước; tiếp theo P1.1–P1.3; sau đó đưa các tình huống trên vào eval để xác nhận cải thiện trước khi mở rộng sang thêm dữ liệu sự kiện.
