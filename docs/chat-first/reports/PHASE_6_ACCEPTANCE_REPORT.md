# Biên bản nghiệm thu Phase 6 · Thông báo trong ứng dụng

Ngày 2026-11-14. Kết quả đối chiếu theo [Kế hoạch Phase 6](../plan/PHASE_6_IMPLEMENTATION_PLAN.md). Phase này bổ sung toast và dấu chưa xem cho Workspace, dùng trạng thái lượt từ API hiện có.

## Kết quả triển khai

- Hook Workspace phân loại bốn nhóm sự kiện: kết quả, cần làm rõ, cần xác nhận tài nguyên và lỗi. Toast chỉ phát từ trạng thái server đã được chấp nhận cho đúng hội thoại/lượt; khóa chống lặp gồm hội thoại, lượt và `approval_id` khi cần. Trạng thái khi đang xem được cập nhật trong hội thoại, không phát toast cũ khi hydrate lịch sử.
- Thêm toast xếp dưới header, góc phải desktop và gần toàn chiều rộng trên mobile. Toast tự ẩn sau 10 giây và tạm dừng khi hover hoặc focus. Mỗi loại có icon, màu token và nhãn chữ; nội dung dùng nhãn hội thoại chung, không hiển thị câu hỏi hoặc tiêu đề có thể lấy từ câu hỏi đầu.
- Dấu chưa xem tồn tại đến khi tải đúng hội thoại thành công. Toast đóng hoặc tự ẩn không xóa dấu. Từ toast, Workspace tải hội thoại rồi cuộn và focus lượt assistant đích; lỗi tải hoặc lượt không còn được xử lý riêng.
- Sidebar thu gọn và nút mở drawer mobile hiển thị trạng thái chưa xem. Nhãn và trạng thái được bổ sung cho tiếng Việt và tiếng Anh.
- Bổ sung hàng rào cho response đến muộn, chat bị xóa hoặc Workspace unmount, GET/POST trả lệch thứ tự, approval kế tiếp `a1 → a2`, metadata có `turn_id` không khớp, và lỗi duyệt trong khi GET đang chạy.
- Không đổi kiểu dữ liệu công khai backend, không thêm endpoint, bảng hay dependency.

## Ma trận nghiệm thu

| Hạng mục | Kết quả | Mức kiểm chứng |
| --- | --- | --- |
| Bốn loại sự kiện, không báo khi đang xem chính chat | Đạt | Vitest hook với API mock. |
| Hai hội thoại trả ngược thứ tự, toast và dấu gắn đúng ID | Đạt | Vitest hook với promise điều khiển. |
| Đóng/tự ẩn toast giữ dấu chưa xem; mở chat xóa dấu sau khi tải thành công | Đạt | Vitest component và hook. |
| Mở đúng lượt, không focus nội dung cache khi GET còn chờ | Đạt | Integration test DOM với GET trì hoãn; kiểm focus sau khi tải thành công. |
| Approval `a1 → a2`, GET cũ và response duyệt trùng/lỗi khi đang mở toast | Đạt | Vitest hook với response GET/POST trì hoãn. |
| Mismatch ID, mở bị thay thế, lỗi tải, response sau xóa/unmount | Đạt | Vitest hook; API được mock. |
| Tiếng Việt/Anh, nhãn truy cập và trạng thái nút sidebar | Đạt | Vitest locale/component. |
| API/HITL backend runner | Chưa xác minh | Runner không khởi chạy được vì Python khả dụng thiếu module `duckdb`. |
| Browser đã đăng nhập, bàn phím và viewport 375 px | Chưa xác minh | Smoke local chuyển đến màn hình đăng nhập; phiên hiện có không được xác thực. |

Các ca frontend là mock/DOM, không phải kiểm thử API thật. Vì vậy báo cáo không kết luận về tích hợp backend đang chạy hoặc trải nghiệm browser sau đăng nhập.

## Kiểm tra chất lượng

| Kiểm tra | Kết quả |
| --- | --- |
| `npm.cmd --prefix src/frontend run type-check -- --incremental false` | Qua. |
| `npm.cmd --prefix src/frontend test -- --reporter=dot` | 27 file, 125 test qua. Vitest còn cảnh báo Vite CJS, React `act` và kích thước biểu đồ trong jsdom. |
| `ruff check . --no-cache` | Qua. |
| `git diff --check` với `core.whitespace=cr-at-eol` | Qua; cấu hình tính đến CRLF của repository. |
| `graphify update .` | Cập nhật thành công. |
| Review code bằng subagent theo `code-reviewer.md` | Không còn phát hiện Critical, Important hoặc Minor. |

## Bàn giao

Thay đổi chính nằm trong [hook Workspace](../../../src/frontend/hooks/useWorkspace.ts), [component toast](../../../src/frontend/components/workspace/WorkspaceNotifications.tsx), [Workspace page](../../../src/frontend/app/(app)/workspace/page.tsx), sidebar, panel, message anchor và locale. Các regression test nằm cạnh những hook/component tương ứng.

Các thay đổi có sẵn trước Phase 6 ở `.vscode/settings.json` và `agent_architecture.mmd` được giữ nguyên. Phase 6 đạt cổng kiểm frontend và review; runner backend và browser đã đăng nhập vẫn cần môi trường phù hợp để xác minh.
