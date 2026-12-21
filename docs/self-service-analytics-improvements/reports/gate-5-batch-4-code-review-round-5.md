# Gate 5 Batch 4 — Code review vòng 5

**APPROVE Batch 4 (G5-G3 và G5-G4) · 14/12/2026 · Sẵn sàng bàn giao sang G5-C5**

Đã đóng lỗi R4 duy nhất còn mở trong [review vòng 4](gate-5-batch-4-code-review-round-4.md). Không phát hiện lỗi Critical hoặc Important còn chặn bàn giao trong phạm vi kiểm tra. Không cần thêm vòng sửa Batch 4. Nghiệm thu toàn Gate 5 vẫn thuộc C5 theo [kế hoạch](../plan/gate-5-implementation-plan.md#L155).

## Xác minh bản sửa

[ChartView.tsx dòng 165](../../../src/frontend/components/workspace/views/ChartView.tsx#L165) tính phạm vi năm từ cả `period` và `baseline`, đồng thời giữ tương thích với `comparison_period`. [Dòng 596](../../../src/frontend/components/workspace/views/ChartView.tsx#L596) dùng `baseline.grain` khi kỳ chính thiếu grain. Điều kiện phân biệt trục thời gian với trục danh mục vẫn được giữ.

Resolver của ứng dụng trả `resolved` cho kỳ chính 1997 và kỳ đối chiếu 1995, mỗi kỳ một năm. Tôi dùng các trường này cùng hai số đo tổng hợp 1995 = 100 và 1997 = 75 để chạy component thật trên Chrome headless.

| Ca kiểm tra | Kết quả vòng 5 |
| --- | --- |
| Line và Area với `period` 1997, `baseline` 1995 | Cả hai có ba nhãn năm, đúng hai điểm và một khoảng ngắt. SVG gồm hai đoạn rời. Không vẽ giá trị 0 hay đường nối qua 1996. |
| Đảo thứ tự hai dòng | Cả hai biểu đồ vẫn xếp năm tăng dần. Mảng dữ liệu gốc giữ nguyên thứ tự và giá trị. |
| Chỉ `baseline` có grain năm | Cả Line và Area vẫn ngắt tại 1996. |
| Hai năm liền kề 1996 và 1997 | Có đường nối giữa hai điểm, không sinh khoảng ngắt giả. |
| Mã sản phẩm và nhãn tooltip | Bar → Line → Area giữ 1003 → 1001. Hover giữ đúng hai cặp `revenue = 50.000120` và `Gross revenue = 75.678900`. |
| Các ca đã đóng trước đó | Giữ chính xác Decimal, không hiện bảng thay thế sai khi dữ liệu biểu đồ legacy rỗng, giữ SQL LIMIT 10 dù có hay không có thông tin export. |

[Regression so sánh năm](../../../src/frontend/components/workspace/views/ChartView.test.tsx#L977) kiểm hai thứ tự đầu vào, dấu chấm, đường SVG và tính bất biến của dữ liệu. [Ca đối chứng](../../../src/frontend/components/workspace/views/ChartView.test.tsx#L1082) kiểm mã danh mục có baseline và phạm vi đơn kỳ không có baseline. Hai ca bổ sung về grain dự phòng và năm liền kề được kiểm riêng trên Chrome trong lượt review này.

## Bằng chứng và phạm vi phê duyệt

- [PDF đối chiếu vòng 5 trên máy review](/C:/Users/kinng/.codex/visualizations/2026/12/12/01a268db-cb15-7200-9f8a-cf3056a379c1/gate-5-batch-4-round-5-2026-12-14.pdf) có 9 trang. Trang 8–9 ghi lại kết quả Line và Area với dữ liệu phạm vi từ resolver. PDF lưu ngoài repo. Trong repo có [ảnh Area](gate-5-batch-4-screenshots/18-r4-numeric-year-gap-1440.png) và [ảnh Line](gate-5-batch-4-screenshots/21-r4-baseline-line-1440.png) của Gemini, đã đối chiếu trực quan.
- Đã chạy `npm --prefix src/frontend run type-check -- --incremental false` và [14 suite bàn giao](gate-5-batch-4-handoff.md#L83). Type-check pass và **113/113 test pass**, gồm 17 test ChartView. Suite multiturn còn cảnh báo React `act(...)` đã có từ trước.
- Reviewer độc lập GPT-6.1 Sol xhigh kết luận **Ready for C5 handoff** sau khi đọc code, test và handoff. Codex chạy riêng resolver, Vitest và Chrome. Kết quả Graphify sau sửa và bước TDD đỏ trước sửa do [Gemini ghi nhận](gate-5-batch-4-handoff.md#L153).
- Đã kiểm working tree tại HEAD `82573df39bda285f69027b8fe76e79da55f70290`. SHA-256 của ChartView.tsx là `6DC1675C13087DE0BADF04A7895441FB3DE46296B0797CD98261558F68294FA2`, khớp handoff. Lượt review chỉ thêm báo cáo vào repo.
- Chưa chạy full regression, production build, Docker smoke, workflow hai persona với LLM/warehouse hay zoom trình duyệt thật 200%. Các mục này và các ghi chú còn lại trong [handoff](gate-5-batch-4-handoff.md#L161) tiếp tục được theo dõi ở C5.
