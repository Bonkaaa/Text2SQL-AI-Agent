# Kế hoạch triển khai giao diện chung và truy vấn SQL

**Nhánh** `feature/additional-functions` · **Ngày lập** 2026-11-17 · **Trạng thái** Đã triển khai; kiểm thử tự động còn chờ

Kế hoạch dựa trên [feedback và kiểm kê frontend](FRONTEND_FEEDBACK_AND_HARDCODE_AUDIT.md), [ADR-0004](decisions/0004-chat-first-self-service-mvp.md) và [kế hoạch tài khoản, dữ liệu và thông báo](chat-first/plan/PHASE_8_IMPLEMENTATION_PLAN.md). Feedback mới cập nhật quyết định về menu trong ADR-0004. Chat vẫn là màn hình mở sau đăng nhập.

## Kết quả cần đạt

| Mục | Trải nghiệm sau thay đổi |
| --- | --- |
| Không gian làm việc | Chatbot hiện tại nằm trong khung sidebar và header của template Nguồn dữ liệu. Danh sách hội thoại thu gọn được bên trong Workspace. |
| Nguồn dữ liệu | Tiếp tục xem và đồng bộ schema. Nút **Hỏi về bảng này** điền câu hỏi vào chat trong cùng tab trình duyệt, để người dùng quyết định khi nào gửi. |
| Lịch sử truy vấn | Hiển thị các lượt chat và SQL viết tay của tài khoản đang đăng nhập. Tài khoản mới thấy trạng thái trống. |
| SQL | Mục riêng trong sidebar. Người dùng tự nhập SQL, chạy trên DuckDB và xem bảng kết quả hoặc lỗi. |
| Cài đặt | Giữ chức năng tài khoản đang hoạt động. Đổi ngôn ngữ tại một vị trí ở header. Bỏ công tắc và nút bảo trì chỉ thao tác với dữ liệu cũ trong trình duyệt. |
| Truy vấn đã lưu | Gỡ mục điều hướng, trang và các thao tác lưu khỏi giao diện. Dữ liệu truy vấn đã lưu ở backend được giữ lại. |

## 1. Đưa Workspace vào khung giao diện chung

**Điểm sửa** [layout của nhóm route](<../src/frontend/app/(app)/layout.tsx>), [Workspace](<../src/frontend/app/(app)/workspace/page.tsx>), `AppSidebar`, `AppHeader`, `ConversationDrawer`.

- Bỏ nhánh đặc biệt của `/workspace` trong layout. Dùng chung `AuthGuard`, sidebar, header, bộ đổi ngôn ngữ và chuông thông báo. Giữ đường dẫn riêng cho Workspace, Nguồn dữ liệu, Lịch sử, SQL và Cài đặt. Dashboard tiếp tục giới hạn theo vai trò Admin.
- Đưa `ConversationPanel` và luồng xử lý qua `useWorkspace` vào vùng nội dung. Đặt **Hội thoại** làm nút mở hoặc thu gọn panel riêng của Workspace. Trên màn hình nhỏ, dùng drawer hiện có và trả focus về nút mở khi đóng. Giữ vùng cuộn dành cho tin nhắn và ô nhập ở cuối khung chat.
- Giữ tạo, mở, đổi tên, xóa và tải thêm hội thoại. Khi mở lại hội thoại, khôi phục đúng tin nhắn, kết quả đã lưu và lượt đang chờ. Giữ đường dẫn `/workspace?conversation=…`; chỗ nhận deep link cần cập nhật khi tham số đổi ngay trên cùng route. Chuông ở header chung vẫn mở đúng hội thoại. Giữ hành vi mở đúng lượt từ toast trong Workspace.
- Giữ `/workspace?draft=…` cho câu hỏi gợi ý từ schema. Chuyển route trong cùng tab, điền bản nháp một lần và chờ người dùng gửi. Khi người dùng chuyển sang trang khác lúc truy vấn đang chạy, lần mở lại Workspace lấy trạng thái đã lưu từ backend.

**Nghiệm thu bước 1.** Duyệt trực tiếp trên trình duyệt luồng **Nguồn dữ liệu → Hỏi về bảng này → Workspace → Back**, cả desktop và màn hình nhỏ. Header và sidebar giữ cùng bố cục. Kiểm tra thêm deep link của một hội thoại đã có kết quả, đổi ngôn ngữ qua hai màn hình, và mở thông báo khi đang ở Workspace hoặc Nguồn dữ liệu.

## 2. Gỡ tính năng thừa và chỉnh những tín hiệu gây hiểu nhầm

**Điểm sửa** [Cài đặt](<../src/frontend/app/(app)/settings/page.tsx>), `AppSidebar`, `AppHeader`, `useSettings`, `useSavedQueries`, `storage.ts`, `DatabaseSwitcher`, các component kết quả và bản dịch VI/EN.

- Gỡ mục chọn ngôn ngữ trong Settings. Giữ `LanguageSwitcher` trên header, hồ sơ, đổi tên và đổi mật khẩu theo quyền hiện tại.
- Gỡ các control SELECT-only, HITL, giới hạn dòng và Agent Trace đang chỉ ghi localStorage. Nếu cần nêu cơ chế an toàn, giữ mô tả ngắn về chính sách áp dụng ở backend. Giữ phần xem trace ở những kết quả có dữ liệu trace. Gỡ nút reset các khóa demo và thông báo thành công viết sẵn.
- Gỡ badge `3`, mục Truy vấn đã lưu, trang danh sách và mọi nút lưu còn được render. Chuyển link cũ `/saved-queries` về Workspace. Dọn các hook, fixture, bản dịch và API client phía frontend hết người dùng. Giữ bảng và API backend hiện có để bảo toàn dữ liệu đã lưu trong đợt này.
- Đổi database switcher thành nhãn nguồn DuckDB TPC-H vì ứng dụng có một nguồn. Trạng thái kết nối, số bảng và số cột hiển thị ở Nguồn dữ liệu dựa vào API schema. Giữ mô tả, quan hệ nghiệp vụ và câu hỏi gợi ý TPC-H dưới dạng nội dung biên tập. Bỏ tuyên bố cố định như `100% Verified` trên màn đăng nhập và chỉ hiển thị xác nhận AST trong kết quả khi backend cung cấp trạng thái tương ứng.

**Nghiệm thu bước 2.** Menu và kết quả chat hết thao tác lưu. Link cũ dẫn về Workspace. Đổi ngôn ngữ ở header áp dụng cho các mục và giữ sau tải lại. Hồ sơ và đổi mật khẩu vẫn gọi API. Khi schema tải lỗi, trang hiển thị lỗi và cho thử lại.

## 3. Thay lịch sử mẫu bằng lịch sử tài khoản

**Điểm sửa** [lịch sử hiện tại](<../src/frontend/app/(app)/history/page.tsx>), `useQueryHistory`, `storage.ts`, `api-client.ts`, API lịch sử mới và lớp đọc `Conversation` / `Message`.

- Đề xuất `GET /api/v1/query-history`. Lấy danh tính từ dependency xác thực, lọc theo chủ sở hữu ngay trong truy vấn DB và trả kết quả mới nhất trước. Dùng giới hạn trang ở server và thứ tự có khóa phụ ổn định, chẳng hạn thời gian và ID. Bộ lọc/tìm kiếm phải áp dụng trên toàn bộ lịch sử trước khi phân trang.
- Dùng các lượt chat đã lưu trong `Conversation` / `Message`. Một dòng cho một lượt, lấy câu hỏi và trạng thái từ đúng lượt, cập nhật cùng dòng khi xác nhận tài nguyên chuyển trạng thái. Dùng ID tin nhắn cho bản ghi cũ có dữ liệu thực thi nhưng thiếu `turn_id`. Chỉ đưa các lượt có dấu vết truy vấn hoặc trạng thái xử lý truy vấn vào danh sách. Các lần tạo chat rỗng hay hỏi làm rõ chưa có SQL tiếp tục xuất hiện trong Hội thoại.
- Lưu các lượt SQL viết tay trong một bảng thuộc database ứng dụng ở bước 4. Khi đó bổ sung nguồn SQL vào cùng API lịch sử. Giữ thống nhất thứ tự, bộ lọc và phân trang giữa hai nguồn. Nhật ký kiểm toán Admin tiếp tục phục vụ vận hành. Dữ liệu lỗi nội bộ, token và nội dung debug chỉ nằm ở backend.
- Mỗi dòng trả về nguồn, ID, thời gian, câu hỏi hoặc SQL, trạng thái và số dòng/thời gian thực thi khi có. Với chat có nhiều SQL, mở đúng lượt để xem chi tiết. Khi thiếu số liệu, hiển thị trạng thái phù hợp. Mở lượt cũ chỉ để xem, và chạy lại phải do người dùng chủ động.
- Dùng API làm nguồn dữ liệu của trang. Gỡ bốn dòng mẫu và mọi đường đọc lịch sử từ localStorage, kể cả trên trình duyệt còn dữ liệu cũ. Giữ giao diện bảng, tìm kiếm và bộ lọc hữu ích. Hiển thị trạng thái đang tải, trống và lỗi với nút thử lại. Khi tài khoản thay đổi, xóa dữ liệu cũ khỏi UI và bỏ qua phản hồi đến muộn của phiên trước.

**Nghiệm thu bước 3.** Tài khoản mới thấy trang trống dù trình duyệt còn fixture cũ. Hai tài khoản cùng dùng một trình duyệt chỉ thấy lượt của mình. Tải lại vẫn thấy lượt đã ghi nhận. Một lượt từ chờ xác nhận chuyển thành hoàn tất chỉ xuất hiện một dòng. Chọn xem lại trong lịch sử mở đúng lượt chat.

## 4. Thêm mục SQL viết tay có bảo vệ

**Điểm sửa** route frontend `/sql` trong layout chung, API mới, database ứng dụng và [LangGraph Control Pipeline](../src/agents/control_pipeline/builder.py). Tận dụng component bảng kết quả hiện tại và hợp đồng lỗi của API.

1. **Giao diện.** Dùng ô soạn nhiều dòng với font monospace và nhãn rõ, nút **Chạy** và bảng kết quả. Hiển thị đang chạy, chưa chạy, kết quả không có dòng, lỗi, thời gian và số dòng khi có. Giữ nội dung đã gõ nếu lần chạy báo lỗi. Lần chạy từ lịch sử chỉ điền lại SQL để người dùng sửa hoặc nhấn chạy.
2. **API và lưu trữ.** Đề xuất `POST /api/v1/sql/runs` nhận SQL và ID yêu cầu để nhận diện lần gửi lại. Tạo bản ghi theo tài khoản trong database ứng dụng, thêm index theo người dùng và thời gian để đọc lịch sử. `GET /api/v1/sql/runs/{id}` lấy trạng thái và bản xem trước số dòng đã giới hạn cho người sở hữu. Dùng kiểu dữ liệu và quy trình tạo schema hiện có để database cũ nhận bảng mới. Khi đọc lại kết quả đã lưu, kiểm tra quyền hiện tại đối với dữ liệu liên quan.
3. **Kiểm soát trước thực thi.** Đưa SQL trực tiếp vào nhánh tất định của Control Pipeline. Dùng lại các node AST của `sqlglot`, RBAC, dry run, HITL, thực thi có timeout/limit và audit. Điều chỉnh đường đi của lỗi cho SQL viết tay để trả lỗi kiểm duyệt rồi ghi audit, vì nhánh diagnostic hiện tại có thể gọi LLM. Xác thực đúng một câu `SELECT` theo dialect DuckDB và giới hạn nguồn đọc trong warehouse TPC-H được phép. Kiểm tra cả quyền cột nhạy cảm khi dùng alias, CTE hoặc wildcard. Ràng buộc connector cho SQL viết tay ở chế độ chỉ đọc và giới hạn truy cập tài nguyên ngoài warehouse. Nếu cấu hình an toàn thiếu, backend từ chối chạy.
4. **Xác nhận tài nguyên.** Áp dụng quy tắc người gửi tự xác nhận của ADR-0004. Truy vấn dưới ngưỡng cảnh báo chạy trực tiếp, truy vấn vượt giới hạn cứng bị chặn, còn truy vấn chạm ngưỡng cảnh báo hiển thị ước tính và **Tiếp tục / Hủy**. API quyết định đề xuất là `POST /api/v1/sql/runs/{id}/decision`. Route duyệt chat hiện phụ thuộc vào hội thoại và tin nhắn, vì vậy định danh quyết định SQL bằng lượt chạy của chính nó. Dùng thời hạn từ backend, gắn xác nhận với đúng SQL đã kiểm tra và kiểm tra lại các giới hạn trước khi chạy. Sửa SQL tạo lần chạy mới.
5. **Đồng thời và khôi phục.** Cập nhật trạng thái theo điều kiện và kiểm tra chủ sở hữu để một quyết định chỉ có thể chuyển sang chạy một lần. Gửi lại cùng ID hoặc tải lại trang lấy trạng thái của lượt đã tạo. Nếu tiến trình mất khi chưa lưu kết quả cuối, áp dụng quy tắc hết hạn hoặc kết thúc lỗi rõ ràng để người dùng có thể chủ động chạy lại. Ghi audit với user ID, run ID và trạng thái ở mỗi mốc cần truy vết. Lịch sử người dùng vẫn có một dòng cho mỗi lượt SQL.

**Nghiệm thu bước 4.** Nhập một truy vấn `SELECT` tổng hợp trên bảng TPC-H và nhận dữ liệu DuckDB thật. Kiểm tra các trường hợp câu hợp lệ nhưng không có dòng, lỗi cú pháp, truy vấn ngoài quyền, timeout hoặc vượt giới hạn, xác nhận/hủy/hết hạn, gửi trùng, tải lại và truy cập lượt của tài khoản khác. Cả luồng thành công lẫn lỗi của SQL viết tay hoạt động khi không cấu hình LLM.

## 5. Kiểm tra tích hợp trước khi hoàn tất

| Luồng | Tiêu chí |
| --- | --- |
| Điều hướng và giao diện | Workspace, Nguồn dữ liệu, Lịch sử, SQL và Settings dùng cùng khung. Back, reload, các link trực tiếp và mobile drawer hoạt động. |
| Chat hiện có | Câu đầu, hỏi tiếp, chuyển hội thoại đang chạy, xác nhận tài nguyên, thông báo và hiển thị kết quả từng lượt vẫn hoạt động. |
| Tài khoản và quyền | Hai tài khoản không đọc được lịch sử, kết quả SQL hoặc thao tác duyệt của nhau. Analyst bị chặn với các cột bị hạn chế. Dashboard vẫn giới hạn cho Admin. |
| DuckDB và audit | SQL đi qua kiểm duyệt trước dry run/thực thi, kèm giới hạn tài nguyên và audit. Truy vấn bị chặn không tới bước thực thi. |
| Dữ liệu cũ | Hội thoại đã tồn tại vẫn mở được. Lịch sử mẫu trong browser không xuất hiện lại. Cơ sở dữ liệu cũ khởi động với schema được bổ sung và giữ dữ liệu hiện có. |

Triển khai tuần tự theo bốn bước trên để có thể duyệt khung giao diện trước khi thêm API. Khi thực hiện từng bước, chạy các suite liên quan đến layout, workspace, settings, data sources, lịch sử và phân quyền. Trước khi hoàn tất, chạy `ruff check .`, `pytest tests/`, `npm --prefix src/frontend run type-check`, `npm --prefix src/frontend test` và kiểm tra các luồng trên UI đang chạy với backend. Sau thay đổi code, cập nhật graph theo quy ước repo.

## Kết quả triển khai

- Workspace dùng chung header/sidebar với template; bỏ Settings giả, mục Truy vấn đã lưu khỏi menu, và thay badge lịch sử mẫu bằng dữ liệu tài khoản.
- Lịch sử chat và lượt SQL viết tay được hợp nhất bằng truy vấn có projection, lọc, đếm và phân trang phía database. Kết quả được giới hạn theo quyền hiện tại của tài khoản.
- Trình soạn SQL gọi Control Pipeline, giới hạn truy vấn chỉ đọc, bảo vệ PII, chặn nguồn ngoài DuckDB, áp dụng HITL/audit và lưu trạng thái theo user. Link `active` khôi phục lượt đang chạy/chờ xác nhận; link lịch sử chỉ điền SQL vào editor.
- Đã rà trực tiếp giao diện Workspace, History và SQL trên server local. Ruff và TypeScript type-check đạt. Không chạy test tự động trong lượt này.
