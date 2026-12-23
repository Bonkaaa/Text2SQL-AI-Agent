# G6-G04 browser proof — Codex review

## Kết luận

**APPROVE cho phạm vi sửa F-G04-11 đến F-G04-14 ở mức code và kiểm thử tự động.** Sol 6.1 XHigh đã review độc lập và APPROVE. Chưa freeze candidate hoặc tuyên bố `READY_FOR_C03` hay Gate 6 PASS.

## Đối chiếu và xử lý

| Finding | Kết quả |
| --- | --- |
| F-G04-11 | Sửa projection cho ERROR có mã invalidation hợp lệ và EXPIRED khi không có SQL/kết quả warehouse. Kiểm tra quyền scope vẫn chạy. Chỉ trả thông tin kết thúc tối thiểu, loại bỏ trace, narrative và metadata tùy ý. SQL và dữ liệu được bảo vệ theo luồng hiện có. |
| F-G04-12 | Truyền locale vào CSV và scope; giữ số canonical và cơ chế chống CSV injection. |
| F-G04-13 | Bản địa hóa trục, tooltip và nhãn pie; ẩn đơn vị currency/unknown chung. HTML định dạng số theo kiểu cột và locale, giữ chữ số thập phân. |
| F-G04-14 | Giảm chiều cao editor trên mobile, tăng khoảng trống cuối feed và giữ composer không co. Ẩn follow-up trên kết quả bị giới hạn quyền. Cần đo lại vị trí nút bằng trình duyệt trên candidate mới. |

## Bằng chứng

- Evidence Gemini `20261218T033051Z-g04-proof` có 56 tệp khớp kích thước và SHA-256, hash báo cáo cũng khớp. Evidence này gắn với candidate `c21113f9…`.
- Đọc lại hai lượt ERROR/EXPIRED từ bản sao SQLite proof ở chế độ chỉ đọc. Analyst nhận được câu hỏi gốc và trạng thái.
- Backend 30 tests đạt. Ruff cho các tệp thay đổi đạt.
- Frontend 47 files / 262 tests đạt, type-check đạt.
- Next.js production build trong thư mục cô lập đạt. Lần khởi chạy frontend cô lập để đo lại bằng Chrome bị công cụ chặn theo policy, nên chưa có proof trình duyệt mới.
- Sol 6.1 XHigh APPROVE, kiểm tra độc lập 30 backend tests và 31 frontend tests đạt.
- `graphify update .` thành công.
- Runtime hiện tại có 535 entries, SHA-256 `cf0486af52eae9f1678f2219795a711635ca6ce62ba13c5322bea39e2fafa9e5`. Xem [snapshot](gate-6-g04-codex-review-evidence/20261218-g04-review/runtime-snapshot.json) và [diff](gate-6-g04-codex-review-evidence/20261218-g04-review/runtime-diff.json). Đây là fingerprint kiểm tra, chưa phải freeze.

## Còn lại trước freeze

Chạy browser proof trên candidate mới cho mobile 360×800, HITL workspace và SQL, biểu đồ/HTML/CSV tiếng Việt và trạng thái restricted. Xác nhận focus và thao tác phê duyệt sau khi cuộn. Zoom desktop 200% vẫn cần kiểm tra bằng trình duyệt có zoom thực nếu tiêu chí yêu cầu. Proof viewport/DPR chỉ xác nhận reflow mô phỏng.

Sau đó cập nhật checklist và manifest freeze theo quy trình pre-C03. Chưa chạy C03, live acceptance hay holdout. Evidence lịch sử và C05 được giữ nguyên.
