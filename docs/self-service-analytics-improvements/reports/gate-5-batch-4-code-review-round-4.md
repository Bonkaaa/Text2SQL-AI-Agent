# Gate 5 Batch 4 — Code review vòng 4

**REQUEST CHANGES · 14/12/2026 · G5-G3 và G5-G4**

Cả ba ca của [vòng 3](gate-5-batch-4-code-review-round-3.md) đều đã đạt khi chạy lại trên Chrome. Còn **một lỗi Important ở R4**. Khi so sánh 1997 với 1995 bằng trường `baseline` của backend, Line và Area nối hai điểm qua năm 1996 dù không có quan sát cho năm đó. Chưa approve Batch 4 sang C5.

[PDF Chrome vòng 4, trang 8–9](/C:/Users/kinng/.codex/visualizations/2026/12/12/01a268db-cb15-7200-9f8a-cf3056a379c1/gate-5-batch-4-round-4-2026-12-14.pdf) ghi lại lỗi trên bản đang review. Trang 1–7 là các ca đối chứng đã đạt. PDF nằm ngoài checkout trên máy review. Fixture bên dưới đủ để tái hiện khi chỉ có file Markdown.

## Lỗi cần sửa trước khi approve

[ChartView.tsx dòng 165](../../../src/frontend/components/workspace/views/ChartView.tsx#L165) lấy giới hạn năm từ `ctx.period` và `ctx.comparison_period`. [AnalysisContext](../../../src/models/analysis.py#L360) và [frontend](../../../src/frontend/components/analyses/analysis-contract.ts#L372) dùng `ctx.baseline` cho kỳ so sánh. Với kỳ chính là riêng năm 1997, [isConfirmedTemporalAxis](../../../src/frontend/components/workspace/views/ChartView.tsx#L203) chỉ thấy khoảng 1997–1997 và trả về false. [ChartView](../../../src/frontend/components/workspace/views/ChartView.tsx#L608) chuyển thẳng hai dòng vào Recharts, bỏ qua bước ngắt đường.

[Handoff](gate-5-batch-4-handoff.md#L154) đã nêu sai khác tên trường và xếp Minor. Review vòng 4 nâng lên Important vì Chrome thực sự vẽ đường liên tục trái với [tiêu chí biểu đồ của Gate 5](../plan/gate-5-implementation-plan.md#L78). Người xem có thể hiểu nhầm đây là một chuỗi quan sát liên tục. Hai số gốc vẫn đúng.

### Tái hiện bằng dữ liệu hợp lệ

Dùng phần dữ liệu sau trong fixture QueryResponse, lần lượt chọn Line và Area. Các trường phạm vi lấy từ kết quả `resolved` của [hàm kiểm thử gọi resolver thật](../../../tests/agents/verification/_support.py#L72). Hai số đo là dữ liệu tổng hợp đã qua model `ChartArtifact`.

```json
{
  "analysis_context": {
    "period": { "kind": "range", "start": "1997-01-01", "end_exclusive": "1998-01-01", "grain": "year" },
    "baseline": { "kind": "explicit", "source": "explicit", "start": "1995-01-01", "end_exclusive": "1996-01-01", "grain": "year" },
    "dimensions": []
  },
  "response_package": {
    "artifacts": [{
      "type": "chart", "chart_type": "line", "title": "Yearly revenue",
      "x_key": "year", "y_keys": ["value"],
      "data": [{ "year": 1995, "value": 100 }, { "year": 1997, "value": 75 }]
    }]
  }
}
```

| Kiểm trên Chrome | Trục X | Khoảng ngắt | Hình vẽ |
| --- | --- | --- | --- |
| Bản hiện tại, Line và Area | 1995, 1997 | 0 | SVG `M74,10L594,72` nối hai điểm |
| Bản thử trong bộ nhớ có đọc thêm `ctx.baseline` | 1995, 1996, 1997 | 1 | Hai đoạn riêng, không nối qua 1996 |
| Bản thử với mã sản phẩm ở vòng 3 | 1003, 1001 | 0 | Thứ tự giữ nguyên qua Bar → Line → Area |

Bản thử chỉ thay danh sách nguồn trong bundle tạm thành `[ctx.period, ctx.baseline, ctx.comparison_period]` để kiểm tra nguyên nhân. Chưa sửa source trong repo. Có thể giữ hỗ trợ tên cũ nếu có nhu cầu tương thích. Không cần đổi hợp đồng backend.

### Vì sao test hiện tại vẫn xanh

[Ca năm kiểu số](../../../src/frontend/components/workspace/views/ChartView.test.tsx#L608) dùng một `period` từ 1995-01-01 đến trước 1998-01-01 với `grain = "year"`. [Ca Area hỗn hợp](../../../src/frontend/components/workspace/views/ChartView.test.tsx#L757) cũng dùng một kỳ kéo dài nhiều năm. Các fixture này hữu ích để kiểm SVG. Tuy nhiên [resolver](../../../src/agents/analytics/intent_resolution/period_baseline.py#L95) yêu cầu một kỳ lịch trọn vẹn theo grain. Khi chạy thử khoảng 1995–1997, resolver trả `invalid_draft` với lỗi `Period boundaries do not match the declared calendar grain`. So sánh 1997 với baseline 1995 trả `resolved`. Đây là ca cần bổ sung để kiểm nhánh thực tế.

### Điều kiện đóng cho Gemini

1. Viết regression đỏ trước sửa, dùng `period` và `baseline` như trên với trục `year` thật. Kiểm cả thứ tự dữ liệu đảo ngược.
2. Đọc kỳ so sánh đúng hợp đồng khi xét phạm vi năm. Giữ điều kiện phân biệt trục thời gian với mã danh mục. Không gỡ toàn bộ kiểm tra phạm vi.
3. Trên Line và Area phải thấy đúng hai điểm, không nối qua 1996, không vẽ giá trị 0 và không sửa dữ liệu gốc. Kiểm đường SVG thực hoặc bằng chứng trình duyệt, tránh phụ thuộc vào tọa độ pixel cụ thể.
4. Giữ các ca mã sản phẩm và tooltip bên dưới xanh. Chạy lại type-check, 14 suite và `graphify update .` sau khi sửa code. Cập nhật handoff cùng ảnh hoặc PDF dùng đúng trường `baseline` rồi review lại.

## Các ca đã đạt và phạm vi kiểm tra

| Ca | Kết quả trên Chrome |
| --- | --- |
| Area mất điểm cô lập | 2 dấu chấm ở 1995 và 1997, ngắt tại 1996 trong ca đối chứng không đặt giới hạn năm. PDF trang 2–3. |
| Mã sản phẩm bốn chữ số | Bar, Line và Area đều giữ 1003 → 1001. Không sinh 1002. PDF trang 6. |
| Tooltip trùng nhãn với key | Hover nhóm A cho `revenue = 50.000120` và `Gross revenue = 75.678900`, khớp legend. PDF trang 7. |
| Các ca vòng trước | Decimal một chuỗi giữ nguyên chính xác, legacy data rỗng không lấy nhầm bảng, SQL LIMIT 10 hiện cả khi có và không có descriptor. PDF trang 1, 4–5. |

- Type-check `npm --prefix src/frontend run type-check -- --incremental false` pass. [Lệnh 14 suite bàn giao](gate-5-batch-4-code-review-round-2.md#yêu-cầu-remediation-và-bàn-giao-lại) pass **111/111 test**. Suite multiturn còn cảnh báo React `act(...)`.
- GPT-6.1 Sol xhigh review độc lập cũng phát hiện sai trường kỳ so sánh. Codex đã xác minh tác động bằng resolver và Chrome với hai kỳ một năm hợp lệ. Không dùng một kỳ chính nhiều năm để kết luận lỗi.
- Review working tree tại HEAD `82573df39bda285f69027b8fe76e79da55f70290`. SHA-256 của ChartView.tsx là `82B0FE3BDCCB8721081AA98A5174B11FC0A6A8317AE2EA838E4DAE678503FA7A`, khớp handoff.
- Chrome chạy component thật với fixture cục bộ. Chưa chạy toàn luồng từ truy vấn đến saved analysis với LLM/warehouse. Full regression, production build, Docker, zoom trình duyệt thật và hai persona vẫn thuộc C5.
