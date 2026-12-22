# Báo cáo nghiệm thu QueryPilot

## Phạm vi

Thực hiện [kế hoạch](./AGENT_FIX_NOTES.md) về xác minh phép đếm và trình bày câu trả lời tiếng Việt.

## Kết quả triển khai

- Catalog hỗ trợ số lượng khách hàng và nhà cung cấp. Bộ xác minh kiểm tra khóa chính, bảng nguồn và phạm vi; từ chối phép đếm có JOIN, lọc chưa chứng minh, lấy mẫu hoặc làm tròn.
- Fact số đếm dùng đơn vị số nguyên. Bộ đối soát kiểm tra đơn vị và số liệu kể cả khi văn bản dùng Markdown. Lỗi diễn giải có mã riêng.
- Prompt ưu tiên kết luận trực tiếp và tối đa ba nhận xét có bằng chứng. Giả định ngày được trình bày bằng ngôn ngữ nghiệp vụ, hạn chế lặp và bỏ ghi chú snapshot nội bộ.
- Bảng dùng nhãn tiếng Việt từ catalog, giữ nguyên khóa và dữ liệu. Bí danh chưa xác định được nghĩa dùng tên dễ đọc. Cả bảng do mô hình chọn và bảng tự bổ sung đều có nhãn. Giao diện định dạng số theo ngôn ngữ, hiển thị tên vùng TPC-H tiếng Việt và cho mở toàn bộ bảng.
- Giao diện dùng React Markdown và GFM, bỏ HTML thô và ảnh ngoài. Số đếm có đơn vị rõ ràng và khớp fact được định dạng lại trước bước xác minh cuối.
- CLI dùng checkpoint SQLite bất đồng bộ như API và mã phiên ngẫu nhiên.

## Kiểm thử thực tế

Hai câu hỏi đã chạy qua CLI với Gemini và qua trình duyệt trên Docker.

| Câu hỏi | Kết quả |
|---|---|
| Đếm số lượng khách hàng trong cơ sở dữ liệu | Hoàn thành, 15.000 khách hàng. [JSON CLI](../outputs/acceptance_customer_count_final_v2.json) |
| Khu vực nào có nhiều đơn hàng nhất năm 1995? | Hoàn thành, châu Phi có 4.686 đơn. Bảng hiển thị nhãn tiếng Việt và 3/5 dòng. [JSON CLI](../outputs/acceptance_region_final_v2.json) · [Ảnh trình duyệt](../outputs/acceptance_browser_turn_1.png) |

[Nhật ký trình duyệt bản cuối](../outputs/acceptance_browser_smoke_verified.log) ghi trạng thái và nhãn của hai lượt. Dữ liệu câu trả lời do mô hình sinh có thể khác cách diễn đạt giữa các lượt.

## Môi trường Docker

Warehouse cũ trong volume không đọc được vì phiên bản tệp không hợp lệ. Tệp cũ được giữ nguyên. Bản kiểm tra dùng bản sao dữ liệu TPC-H local tại `/app/data/tpch_acceptance.duckdb`. [Cấu hình bổ sung](../outputs/acceptance-compose.override.yml) bật môi trường development cho HTTP localhost và giữ đăng ký công khai tắt. Backend và frontend đã được build, khởi động lại trên cổng 8000 và 3000. Đây là cấu hình kiểm tra cục bộ.

Tài khoản QA riêng đã được vô hiệu hóa sau mỗi lượt thử. Nhật ký kiểm toán được giữ lại.

## Review

GPT-6.3 Astra mức high đã review các thay đổi. Các lỗi về làm tròn phép đếm, đơn vị trong Markdown, nhãn cột, định dạng số và dữ liệu giả lập đã được sửa và kiểm thử lại. Lượt review cuối không còn lỗi chặn.

## Kiểm thử tự động

- Frontend đạt 266/266 test, kiểm tra kiểu và build thành công.
- Ruff trên `src`, `tests` và `scripts/test_agent.py` đạt. Ruff toàn repository còn lỗi có sẵn ở các script báo cáo cũ dưới `docs/evaluations`.
- `npm audit --omit=dev` báo 0 lỗ hổng. Audit đầy đủ báo 17 mục trong cây phụ thuộc phát triển, gồm 4 mức nghiêm trọng cao nhất. Chưa nâng phiên bản các công cụ kiểm thử trong phạm vi này.
- [Kiểm thử xác minh cuối](../outputs/acceptance_localization_review.log) đạt 17 ca.
- Hồi quy backend toàn bộ đạt 1.291 ca, bỏ qua 8 ca, có 15 cảnh báo. [Nhật ký](../outputs/acceptance_pytest_final_pass3.log).
- [Graphify](../outputs/acceptance_graphify_last.log) chạy thành công sau thay đổi mã cuối.

## Kết luận

Hai phần đã triển khai và kiểm thử thành công. Backend Docker báo sẵn sàng, hai lượt hỏi trên trình duyệt đều hoàn thành. Các công cụ phát triển còn cảnh báo bảo mật như ghi trên.
