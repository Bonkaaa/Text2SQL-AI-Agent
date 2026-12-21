# Báo cáo nghiệm thu Phase 4 · Xác nhận tài nguyên ở backend

Ngày lập 2026-11-14. Phạm vi nghiệm thu là API xác nhận tài nguyên, vòng đời cảnh báo và lưu kết quả theo lượt chat. Kết quả dưới đây lấy từ đợt kiểm thử Phase 4 trên dữ liệu cô lập. [Kế hoạch Phase 4](../plans/PHASE_4_IMPLEMENTATION_PLAN.md) · [ADR-0004](../../decisions/0004-chat-first-self-service-mvp.md)

## Kết quả nghiệm thu

| Hạng mục | Kết quả quan sát |
| --- | --- |
| Quyền và định danh | Chủ lượt Analyst xác nhận được bằng JWT. Admin của tài khoản khác nhận `404`. API yêu cầu đủ ID hội thoại, lượt và cảnh báo. |
| Kiểm soát truy vấn | Các ca hồi quy kiểm chặn AST, RBAC, giới hạn chi phí và timeout. Ca xác nhận chạy qua Control Pipeline và DuckDB thật, với SQL generator giả lập. |
| Hết hạn và quyết định cạnh tranh | Đồng hồ giả xác nhận có thể hủy ngay trước hạn và cảnh báo hết hạn đúng 900 giây. Trong ca dùng worker giả lập có barrier, yêu cầu hủy đến sau khi yêu cầu tiếp tục đã được nhận nhận lại trạng thái `PROCESSING`. |
| Nhiều task và gửi lại quyết định | Một task nhẹ chạy trước cảnh báo đầu. Xác nhận cảnh báo đầu chạy task thứ hai và sinh ID mới cho task thứ ba. Gửi lại ID đầu rồi hủy ID mới giữ bộ đếm thực thi ở 2 và giữ kết quả hai task đã chạy. |
| Lỗi và kết quả từng phần | Bộ API kiểm lỗi thực thi và trạng thái đã lưu khi gửi lại quyết định. Reviewer kiểm riêng ca task sau bị chặn, xác nhận lượt trả `PARTIAL` và chỉ liệt kê kết quả cùng SQL chuẩn hóa của task đã chạy thành công. |

Reviewer chỉ đọc dùng `gpt-6.1-sol` với reasoning `xhigh`. Ca kiểm với Supervisor thật và mô hình giả lập gọi hai Analytics tool song song xác nhận chỉ một lời gọi Analytics được chạy và đúng ngữ cảnh người dùng được chuyển tiếp. Sau khi kiểm lại các bản sửa, reviewer không còn phát hiện Critical hoặc Important.

## Kiểm tra đã chạy

| Lệnh | Kết quả |
| --- | --- |
| `ruff check . --no-cache` và `git diff --check` | Qua. |
| `python -B scripts/run_chat_first_backend.py` | 78 ca API và 29 ca HITL qua. Runner xác nhận `data/` và `outputs/` giữ nguyên. |
| `npm.cmd --prefix src/frontend run type-check -- --incremental false` | Qua. |
| `npm.cmd --prefix src/frontend test -- --reporter=dot` | 102 ca trong 26 file qua. |
| `graphify update .` | Đã cập nhật đồ thị mã nguồn. |

## Bàn giao Phase 5

- Đọc cảnh báo hiện hành từ `approval` trong phản hồi `/query/ask` hoặc metadata của tin nhắn khi mở lại hội thoại. Dùng `expires_at` do server cấp và gửi lại đúng `session_id`, `turn_id`, `approval_id` cùng quyết định `approved`. [Schema API](../../../src/models/api_schemas.py)
- Dùng `status` cấp ngoài của `/query/approve` cho quyết định vừa gửi và `turn.status` cho trạng thái cả lượt. Cảnh báo tiếp theo nằm trong `turn.approval` với ID mới. Khi `is_partial` bật, dùng `tasks` để giải thích các bước và `artifacts` để hiển thị phần kết quả đã chạy. [Ví dụ phản hồi](../plans/PHASE_4_IMPLEMENTATION_PLAN.md#ví-dụ-cho-phase-5)
- Kết quả kiểm thử áp dụng cho backend một tiến trình với dữ liệu thử. Giao diện cảnh báo và kết quả từng phần được nghiệm thu ở Phase 5. Luồng với mô hình thật chưa được chạy trong đợt này.
