# Biên bản triển khai Phase 2

Ngày 2026-11-12. Phạm vi gồm vòng đời hội thoại, lưu lượt chat và phần nối API với Workspace hiện tại. [Kế hoạch Phase 2](../plans/PHASE_2_IMPLEMENTATION_PLAN.md)

## Hợp đồng bàn giao

- Workspace tạo hội thoại trước khi gọi `POST /api/v1/query/ask`. Gửi `session_id`, UUID `turn_id` và `question`. Khi mất kết nối hoặc gặp lỗi lưu, gửi lại với cùng ID để đọc kết quả đã lưu hoặc nhận lỗi của lượt cũ. Token phiên cũ có thể có trong request chuyển tiếp. JWT và chủ sở hữu trong Application DB xác định quyền. [Query API](../../../src/api/routes/query.py)
- `GET /api/v1/conversations/{id}` trả `messages` cùng `turn_id` khi có và `active_turn_id` khi hội thoại đang xử lý hoặc chờ duyệt. Lịch sử cũ có thể thiếu ID lượt. Lỗi nghiệp vụ của ask được lưu vào metadata của tin nhắn assistant. Danh sách hỗ trợ `limit` và `offset`. [Conversation API](../../../src/api/routes/conversations.py)
- Duyệt trong Phase 2 vẫn cần Admin. Workspace gửi `approval_id` hiện hành cùng `turn_id` để gắn quyết định vào đúng nguồn pending hoặc interrupt. Phase 4 phụ trách quyền tự xác nhận, thời hạn cảnh báo và xử lý kết quả nhiều bước. [Trạng thái và phục hồi lượt](../../../src/api/conversation_turns.py) · [Workspace hook](../../../src/frontend/hooks/useWorkspace.ts)

## Kiểm tra đã chạy

| Kiểm tra | Kết quả |
| --- | --- |
| `ruff check . --no-cache` và `git diff --check` | Qua. |
| `python -B scripts/run_chat_first_backend.py` | 75 ca API/auth/hội thoại và 29 ca HITL/control pipeline/response assembler qua. Runner xác nhận dữ liệu thường ngày trong `data/` và `outputs/` giữ nguyên. |
| `npm.cmd --prefix src/frontend run type-check -- --incremental false` | Qua. |
| `npm.cmd --prefix src/frontend test -- --reporter=dot` | 97 ca trong 26 file qua. Có cảnh báo Vite CJS, React `act` và kích thước biểu đồ trong jsdom. |
| `graphify update .` | Cập nhật graph AST thành công. |
| Smoke trong trình duyệt | Đăng ký Analyst, hỏi từ Workspace trống, xác nhận tên tự động, tải lại, mở lịch sử, hỏi tiếp, đổi tên và xóa. Next.js và FastAPI chạy thật trên loopback, dùng SQLite tạm và Supervisor stub. |

Bộ backend kiểm hai tài khoản, request cạnh tranh trong một chat, hai chat trả ngược thứ tự, xóa rồi dùng lại ID, lỗi commit sau khi agent chạy, phục hồi lượt dở từ một tiến trình Python mới và migration SQLite chạy hai lần. Ca duyệt đi qua pending store với DuckDB và graph thử có LangGraph interrupt. Smoke trình duyệt chưa chạy với mô hình LLM thật.

## Nâng cấp và phục hồi

Migration kiểm cột và chỉ mục khi khởi động. Với database đã có người dùng, dừng tiến trình ghi và sao lưu Application DB, pending store và checkpoint cùng mốc trước khi nâng cấp. Bản demo dùng một tiến trình FastAPI để phát hiện invocation còn sống. Lượt bỏ dở được xử lý khi đọc hoặc ghi hội thoại, với lỗi được lưu nếu kết quả thực thi chưa xác định. Khi quay về bản trước, dùng bộ sao lưu đồng nhất. Việc nâng cấp đã được kiểm trên fixture schema cũ.
