# Gate 5 Batch 4 — Code review vòng 3

**REQUEST CHANGES · 14/12/2026 · G5-G3 và G5-G4**

Chưa approve bàn giao Batch 4 sang C5. Hai lỗi quan trọng còn ảnh hưởng cách đọc biểu đồ. Area có thể trống hoàn toàn dù có dữ liệu. Khi chuyển biểu đồ xếp hạng sang Line hoặc Area, mã sản phẩm có thể bị diễn giải thành năm. Tooltip nhiều chuỗi còn có thể gắn cùng một nhãn cho hai đại lượng khác nhau.

Đối chiếu [review vòng 2](gate-5-batch-4-code-review-round-2.md), [handoff của Gemini](gate-5-batch-4-handoff.md) và [plan Gate 5, mục 6–7](../plan/gate-5-implementation-plan.md#L71). Xem [PDF đối chiếu trên Chrome, 7 trang](/C:/Users/kinng/.codex/visualizations/2026/12/12/01a268db-cb15-7200-9f8a-cf3056a379c1/gate-5-batch-4-round-3-2026-12-14.pdf). PDF nằm ngoài repo trên máy review. Các ca dưới đây đủ để dựng lại khi chuyển báo cáo sang môi trường khác.

## Các việc cần sửa

### 1. Important · R4 · Area không hiển thị hai giá trị thực khi thiếu năm ở giữa

[ChartView.tsx, phần Area](../../../src/frontend/components/workspace/views/ChartView.tsx#L574) · [Test năm kiểu số](../../../src/frontend/components/workspace/views/ChartView.test.tsx#L643) · [Ảnh 18 trong handoff](gate-5-batch-4-screenshots/18-r4-numeric-year-gap-1440.png) · PDF trang 2–3.

Đặt `period.grain = "year"`, trục X là năm, có hai quan sát 1995 = 100 và 1997 = 75. Chọn Area. Bản sửa đã chèn đúng khoảng trống ở 1996. Mỗi đoạn chỉ còn một quan sát, nên vùng tô có chiều rộng bằng 0. Area không vẽ dấu chấm cho hai quan sát đó. Chrome ghi nhận 0 dấu chấm ở Area và 2 ở Line. Ảnh 18 của chính candidate chỉ còn lưới, trục và chú giải.

Handoff đã ghi nhận hiện tượng này và xếp Minor. Review vòng 3 xếp Important vì người xem mất cả hai giá trị trên biểu đồ tĩnh. Bảng thay thế vẫn có dữ liệu. Test đang kiểm số khoảng trống và nhãn trục nên vẫn pass khi phần vẽ trống.

**Điều kiện đóng**

- Vẽ rõ hai quan sát hợp lệ ngay cả khi chưa hover và khi in. Có thể bật `dot={{ r: 3 }}` cho Area hoặc chỉ đánh dấu điểm cô lập.
- Giữ khoảng ngắt, không vẽ điểm tại 1996, không nối hai đầu và không thêm số 0. Giữ nguyên dữ liệu nguồn.
- Kiểm phần tử SVG thực sự hiển thị ở hai vị trí, bên cạnh kiểm số gap. Kiểm cả chuỗi có một đoạn liên tục và một điểm cô lập. Chụp lại ảnh Area với cùng dữ liệu.

### 2. Important · R4 · Mã sản phẩm bốn chữ số bị biến thành chuỗi năm

[ChartView.tsx, nhận dạng năm](../../../src/frontend/components/workspace/views/ChartView.tsx#L114) · [Sắp xếp và chèn khoảng trống](../../../src/frontend/components/workspace/views/ChartView.tsx#L198) · [Nơi áp dụng grain](../../../src/frontend/components/workspace/views/ChartView.tsx#L463) · PDF trang 6.

Dùng báo cáo xếp hạng sản phẩm trong năm 1995 với phạm vi lọc theo năm. Trục X là khóa sản phẩm. Hai dòng đầu vào theo thứ tự xếp hạng là `1003 → 100` và `1001 → 75`.

```json
{
  "analysis_context": {
    "period": { "kind": "range", "start": "1995-01-01", "end_exclusive": "1996-01-01", "grain": "year" },
    "dimensions": ["part.p_partkey"]
  },
  "response_package": {
    "artifacts": [{
      "type": "chart", "chart_type": "bar", "title": "Top products",
      "x_key": "p_partkey", "y_keys": ["value"],
      "data": [{"p_partkey": 1003, "value": 100}, {"p_partkey": 1001, "value": 75}]
    }]
  }
}
```

Chrome hiển thị Bar với `1003, 1001`. Chuyển sang Line hoặc Area làm trục đổi thành `1001, 1002, 1003`. Sản phẩm 1002 không có trong kết quả. Biểu đồ đã thay đổi thứ tự xếp hạng và thêm một danh mục rỗng. Dữ liệu canonical vẫn nguyên vẹn.

**Điều kiện đóng**

- Chỉ sắp theo thời gian và chèn gap khi có căn cứ trục X biểu diễn kỳ tương ứng. Grain của bộ lọc toàn báo cáo cùng giá trị bốn chữ số chưa chứng minh điều đó.
- Nếu trục là danh mục, giữ đúng thứ tự và tập khóa đầu vào khi đổi loại chart. Nếu thiếu thông tin để phân biệt, dùng cách hiển thị bảo toàn dữ liệu và ghi rõ phần hợp đồng cần Codex hỗ trợ.
- Thêm regression khi chuyển Bar → Line → Area với mã sản phẩm bốn chữ số. Dùng cùng bộ kiểm tra để chứng minh trục năm thật vẫn phát hiện 1996 bị thiếu, kể cả input đảo thứ tự. Tránh hardcode tên cột hoặc giá trị của fixture.

### 3. Medium · R2 · Tooltip tra nhãn lần thứ hai nên gắn nhầm đại lượng

[ChartView.tsx, formatChartTooltipEntry](../../../src/frontend/components/workspace/views/ChartView.tsx#L94) · [Tên truyền vào Bar](../../../src/frontend/components/workspace/views/ChartView.tsx#L671) · PDF trang 7.

Tạo Bar với hai cột DECIMAL, `y_keys = ["value", "revenue"]`, `series_labels = {"value": "revenue", "revenue": "Gross revenue"}`. Hover nhóm A có `value = "50.000120"`, `revenue = "75.678900"`.

| Giá trị | Legend và nhãn đúng | Tooltip trên Chrome |
| --- | --- | --- |
| 50.000120 | revenue | Gross revenue |
| 75.678900 | Gross revenue | Gross revenue |

Recharts đã nhận tên hiển thị qua `name={getSeriesLabel(key)}`. Formatter lại tra `seriesLabels[nameStr]` trước khóa dữ liệu, nên nhãn của chuỗi thứ nhất trùng với khóa chuỗi thứ hai và bị đổi tiếp. Số thập phân vẫn chính xác.

**Điều kiện đóng** · Dùng khóa series thực để lấy nhãn một lần cho Bar/Line/Area, giữ cách xử lý tên danh mục riêng của Pie. Thêm interaction test hover nhiều series đối chiếu từng cặp nhãn và giá trị với legend. Giữ các test precision đã pass.

## Đối chiếu các phát hiện cũ

| ID | Kết quả kiểm vòng 3 |
| --- | --- |
| R1, R6 | Giữ kết luận vòng 2. Các regression về in, lựa chọn SQL, sort/filter và beforeprint vẫn pass. |
| R2 | Ca một series tên `value` hiển thị đúng `123,456,789,012,345.678900` trên Chrome. PDF trang 1. Còn ca trùng nhãn ở mục 3. |
| R3 | Ca 10/10 dòng có SQL LIMIT 10 đã hiện đúng nhãn khi có và không có export descriptor. PDF trang 5. Test header, evidence và trường hợp mơ hồ đã pass. |
| R4 | Line ngắt đúng năm thiếu và còn hai điểm. Area và trục danh mục cần sửa theo mục 1–2. |
| R5 | Với `recharts_config.data = []`, bản in không hiện panel chart hay bảng thay thế lấy nhầm từ `response.data`. PDF trang 4. Regression cho data bị bỏ trống cũng pass. |
| R7 | Handoff đã ghi đúng viewport mô phỏng 720×450, DPR 2 và chuyển browser zoom thật 200% sang C5. Đạt yêu cầu tài liệu vòng 2. |

## Phạm vi xác minh và bàn giao lại

- Review working tree tại HEAD `82573df39bda285f69027b8fe76e79da55f70290`, bao gồm file chưa commit. SHA-256 của `ChartView.tsx` là `4599A69B5751D4B984682F776D22A075180E7FC12FF4A730042F7546531A7142`.
- Đã chạy `npm --prefix src/frontend run type-check -- --incremental false` và [lệnh 14 suite của vòng 2](gate-5-batch-4-code-review-round-2.md#yêu-cầu-remediation-và-bàn-giao-lại). Type-check pass, **108/108 test pass**. Vẫn có warning React `act(...)` ở hook multiturn.
- Chrome headless chạy component thật với dữ liệu tổng hợp, kiểm SVG, đổi loại biểu đồ, hover và xuất PDF. Thư mục handoff có 18 ảnh và 2 PDF. Đã kiểm trực quan ảnh 18. Full regression, production build, zoom thật, Docker và workflow hai persona thuộc C5.
- Reviewer độc lập GPT-6.1 Sol xhigh kết luận **REQUEST CHANGES**, xác nhận Area mất toàn bộ điểm. Hai trường hợp mã sản phẩm và trùng nhãn do Codex kiểm thêm trên Chrome. Chưa có bằng chứng từ payload hợp lệ để mở lại R3 khi nhiều attempt cùng task.
- Gemini cần viết regression đỏ trước khi sửa, kiểm xanh sau sửa, chạy lại type-check, 14 suite, `graphify update .` sau thay đổi code và review độc lập. Cập nhật bằng chứng, handoff và trạng thái plan theo kết quả mới. Giữ nguyên public contract và chuyển vướng mắc về ngữ nghĩa trục cho Codex nếu cần.

Chỉ xét lại việc bàn giao G5-G3/G4 sau khi kiểm lại ba ca trên. Toàn Gate 5 vẫn chờ C5.
