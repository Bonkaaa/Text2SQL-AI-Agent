# Báo cáo nghiệm thu Phase 3 · Workspace ưu tiên chat

Ngày lập 2026-11-14. Phase 3 chuyển Workspace sang giao diện một cột chat, cho phép gửi độc lập giữa các hội thoại và mở lại kết quả của từng lượt từ lịch sử đã lưu. [Kế hoạch Phase 3](../plans/PHASE_3_IMPLEMENTATION_PLAN.md) · [Biên bản Phase 2](PHASE_2_IMPLEMENTATION_REPORT.md)

## Hạng mục bàn giao

- `/workspace` là đích mặc định sau đăng nhập. Sidebar có tạo mới, tải thêm, thu gọn, đổi tên và xóa có xác nhận. Màn hình nhỏ mở danh sách từ thanh đầu trang. Bộ chuyển Việt/Anh giữ nguyên câu hỏi đang soạn và nội dung đã lưu. Các trang phụ vẫn truy cập được qua đường dẫn trực tiếp có xác thực. [Workspace](../../../src/frontend/app/%28app%29/workspace/page.tsx)
- Workspace theo dõi trạng thái tải, gửi và duyệt theo từng hội thoại. Phản hồi dùng `session_id` và `turn_id` tại thời điểm gửi. Lỗi mạng hoặc lỗi lưu có thể thử lại bằng ID lượt cũ. Khi API báo `TURN_ACTIVE`, Workspace đọc lại hội thoại để lấy trạng thái đang xử lý. [Hook Workspace](../../../src/frontend/hooks/useWorkspace.ts)
- **Xem chi tiết** mở bảng, biểu đồ và SQL của câu trả lời tương ứng. Lượt lưu theo định dạng cũ dùng ID tin nhắn khi thiếu `turn_id` và đọc các trường kết quả cũ khi thiếu artifact. Luồng duyệt hiện hành vẫn dùng quyền Admin và gửi `approval_id` cùng định danh lượt theo hợp đồng Phase 2. [Kết quả theo lượt](../../../src/frontend/components/workspace/TurnResult.tsx)

## Kết quả kiểm tra

| Kiểm tra | Kết quả |
| --- | --- |
| `ruff check . --no-cache` và `git diff --check` | Qua. |
| `python -B scripts/run_chat_first_backend.py` | 75 ca API và 29 ca HITL qua. Runner xác nhận dữ liệu thường ngày trong `data/` và `outputs/` giữ nguyên. |
| `npm.cmd --prefix src/frontend run type-check -- --incremental false` | Qua. |
| `npm.cmd --prefix src/frontend test -- --reporter=dot` | 102 ca trong 26 file qua. Các ca hồi quy kiểm lần đọc trả ngược thứ tự, callback sau xóa, lần đọc cũ đến sau kết quả ask, thử lại cùng ID khi lỗi mạng hoặc HTTP 503, và đọc lại lịch sử khi gặp `TURN_ACTIVE`. |
| `graphify update .` | Cập nhật graph AST thành công. |
| Smoke trình duyệt | Next.js và FastAPI chạy trên loopback với dữ liệu cô lập và Supervisor stub. Kiểm hai tài khoản, gồm API trả 404 khi tài khoản B đọc chat của A. Kiểm B trả trước A, đọc lại lịch sử sau refresh, mở SQL, đổi locale và truy cập trang lịch sử cũ. Ở độ rộng 375 px, kiểm focus quay về nút mở sidebar khi đóng và quay về nút xóa khi hủy xác nhận. Có ảnh kiểm tra ở 1440 px và 375 px. |
| Review mã | Reviewer độc lập `gpt-6-astra` với reasoning `xhigh` kiểm lại các bản sửa và không còn phát hiện Critical hoặc Important. |

## Giới hạn và bàn giao

Smoke trình duyệt dùng Supervisor stub. Hai tài khoản thử được tạo qua API. Chưa có kết quả smoke với mô hình thật hoặc ca hồi quy riêng cho lỗi gửi ở hội thoại đang ẩn và phản hồi đọc cũ đến sau approve.

Phase 4 tiếp tục hợp đồng xác nhận tài nguyên. Phase 5 mở rộng cách trình bày cảnh báo và kết quả từng phần. Phase 6 dùng định danh hội thoại và lượt để điều hướng từ thông báo về đúng câu hỏi. [Kế hoạch tổng](../CHAT_FIRST_IMPLEMENTATION_PLAN.md)
