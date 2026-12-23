# Đặc tả Yêu cầu Sản phẩm (Product Requirements Document — PRD)

> **Trạng thái**: Chuẩn hiện hành (đồng bộ với Chương 2 khóa luận và mã nguồn thực tế)

---

## 1. Tầm nhìn và mục tiêu sản phẩm

Hệ thống **Text-to-SQL Self-Service Analytics AI Agent** cho phép nhân sự nghiệp vụ doanh nghiệp trực tiếp đặt câu hỏi phân tích bằng tiếng Việt tự nhiên để khai thác dữ liệu từ kho dữ liệu phân tích mà không cần viết truy vấn SQL thủ công hoặc chờ đợi quy trình tạo phiếu yêu cầu sang bộ phận kỹ thuật dữ liệu. Đồng thời, hệ thống cung cấp không gian làm việc SQL chuyên sâu và hàng rào quản trị dữ liệu tất định cho đội ngũ phân tích dữ liệu và quản trị viên.

---

## 2. Phân nhóm vai trò người dùng (Actors & RBAC)

| Vai trò | Đối tượng | Quyền hạn chức năng & Dữ liệu |
| :--- | :--- | :--- |
| **Chuyên viên phân tích (`Analyst`)** | Nhân sự kinh doanh, tài chính, vận hành, chuỗi cung ứng | Đặt câu hỏi tiếng Việt đa lượt, tương tác làm rõ yêu cầu, xem tiến trình suy luận SSE, khai thác KPI/biểu đồ/bảng kết quả, chạy truy vấn trên SQL Workbench, lưu truy vấn cá nhân, tra cứu từ điển dữ liệu TPC-H và xác nhận HITL cho truy vấn của chính mình. **Bị chặn hoàn toàn (`BLOCKED_RBAC`) mọi truy vấn tham chiếu tới 6 cột PII nhạy cảm**. |
| **Quản trị viên (`Admin`)** | Quản trị hệ thống, trưởng nhóm dữ liệu | Kế thừa toàn bộ quyền của `Analyst`; được phép truy vấn đầy đủ các trường dữ liệu phục vụ đối soát quản trị, theo dõi Bảng điều khiển KPI vận hành hệ thống (`/dashboard`), tra cứu nhật ký kiểm toán toàn hệ thống (`audit_logs`), lịch sử truy vấn toàn cục và kiểm tra/kết nối lại kho dữ liệu. |

---

## 3. Yêu cầu chức năng theo 4 phân hệ (`UC-01` – `UC-04`)

### Phân hệ 1: Quản lý người dùng và xác thực (`UC-01`)
- **`UC-1.1` Đăng nhập và xác thực**: Xác thực mật khẩu băm an toàn, cấp phát JWT (`HS256`, thời hạn mặc định 24 giờ) và ghi nhận lịch sử hoạt động tài khoản (`account_activity`).
- **`UC-1.2` Đăng ký tài khoản**: Khởi tạo tài khoản mới với vai trò mặc định `Analyst`.
- **`UC-1.3` Phân quyền người dùng**: Áp dụng chính sách phân quyền dựa trên vai trò (`Analyst` / `Admin`) gắn với ngữ cảnh bảo mật `UserContext` và hạn mức tài nguyên tương ứng ở tầng Backend.
- **`UC-1.4` Quản lý hồ sơ cá nhân**: Cập nhật thông tin hiển thị, tùy chọn giao diện (Sáng/Tối), ngôn ngữ (Việt/Anh) và đổi mật khẩu.

### Phân hệ 2: Truy vấn và phân tích dữ liệu bằng AI Agent (`UC-02`)
- **`UC-2.1` Tiếp nhận câu hỏi phân tích**: Hỗ trợ hội thoại tiếng Việt nhiều lượt có kế thừa ngữ cảnh và truyền phát tiến trình xử lý từng bước qua SSE.
- **`UC-2.2` Làm rõ yêu cầu phân tích**: Phát hiện sớm câu hỏi mơ hồ hoặc thiếu phạm vi lọc trọng yếu ngay tại tầng tiền kiểm và hiển thị 2–4 gợi ý chọn nhanh.
- **`UC-2.3` Tự động sinh truy vấn SQL (Đơn bước & Đa bước)**: Phân luồng thích ứng `DIRECT` hoặc lập kế hoạch `MULTI_STEP` (tối đa 3 nhiệm vụ), liên kết lược đồ TPC-H 8 bảng kèm tìm đường nối BFS và đối khớp mờ giá trị danh mục (`rapidfuzz`).
- **`UC-2.4` Tự động chẩn đoán và sửa lỗi truy vấn**: Tự động phân tích lỗi cú pháp/lược đồ và tái sinh SQL tối đa 3 lần cho mỗi nhiệm vụ (không thử lại với lỗi vi phạm chính sách bảo mật).
- **`UC-2.5` Xác minh số liệu và tổng hợp trực quan hóa**: Kiểm chứng hậu thực thi (Gate 4 Verification) và đóng gói `ResponsePackage` định kiểu mạnh gồm thẻ KPI, biểu đồ Recharts, bảng dữ liệu và nhận xét điều hành.

### Phân hệ 3: Kiểm soát an toàn và rủi ro truy vấn (`UC-03`)
- **`UC-3.1` Kiểm duyệt an toàn cú pháp AST**: Chặn đa câu lệnh và 100% lệnh DDL/DML bằng `sqlglot`, chỉ cho phép `SELECT` và tự động gắn `LIMIT 1000`.
- **`UC-3.2` Kiểm soát truy cập không tin cậy và bảo vệ PII**: Áp dụng **Fail-Closed Zero-Trust RBAC** trên cây AST, từ chối thực thi ngay khi vai trò `Analyst` tham chiếu trực tiếp hoặc gián tiếp (qua `*`) tới 6 cột PII (`c_phone`, `c_address`, `c_acctbal`, `s_phone`, `s_address`, `s_acctbal`).
- **`UC-3.3` Ước tính chi phí quét trước thực thi**: Phân tích kế hoạch thực thi qua `EXPLAIN (FORMAT JSON)` với timeout 5 giây để ước tính số dòng và dung lượng byte quét.
- **`UC-3.4` Đánh giá rủi ro đa tiêu chí và phê duyệt con người (HITL)**: Chấm điểm rủi ro tổng hợp 4 tiêu chí; tạm dừng chờ người dùng phê duyệt khi điểm rủi ro $\ge 45$ và kiểm tra tính bất biến của câu lệnh/nguồn dữ liệu trước khi chạy tiếp.

### Phân hệ 4: Quản lý hội thoại, tri thức dữ liệu và giám sát (`UC-04`)
- **`UC-4.1` Quản lý phiên hội thoại và lịch sử**: Tạo mới, đổi tên, xóa phiên hội thoại và xem lại lịch sử phân tích theo `thread_id`.
- **`UC-4.2` Trình soạn thảo SQL Workbench và lưu trữ truy vấn**: Hỗ trợ chạy SQL viết tay qua cùng đường ống kiểm soát an toàn (`sql_runs`) và lưu trữ các câu truy vấn/phân tích quan trọng (`saved_queries`).
- **`UC-4.3` Khám phá lược đồ và từ điển dữ liệu**: Trình duyệt trực quan cấu trúc 8 bảng TPC-H, kiểu dữ liệu, khóa chính/khóa ngoại, cột PII và trạng thái kết nối kho dữ liệu.
- **`UC-4.4` Giám sát vận hành và nhật ký kiểm toán**: Bảng điều khiển thống kê dành cho `Admin` và tra cứu chi tiết toàn bộ nhật ký kiểm toán (`audit_logs`).

---

## 4. Tổng hợp 12 yêu cầu phi chức năng (`NFR-01` – `NFR-12`)

- **`NFR-01` (Thời gian phản hồi)**: $\le 10$ giây cho truy vấn đơn bước (`DIRECT`); $\le 20$ giây cho kế hoạch phân tích đa bước (`MULTI_STEP`) trong điều kiện tải mạng chuẩn; trần ngân sách phiên tối đa 120 giây xử lý chủ động.
- **`NFR-02` (Truyền phát tiến trình SSE)**: Phát sự kiện tiến trình suy luận đầu tiên qua SSE trong vòng $\le 1,5$ giây kể từ khi tiếp nhận yêu cầu.
- **`NFR-03` (Giới hạn thực thi kho dữ liệu)**: Timeout mỗi câu lệnh SQL là `30 giây`; giới hạn kết quả mặc định `1.000 dòng`.
- **`NFR-04` (Chỉ đọc ở tầng AST)**: Chặn 100% lệnh DDL/DML và đa câu lệnh bằng AST `sqlglot` kết hợp kết nối DuckDB `read_only=True`.
- **`NFR-05` (Bảo vệ PII theo vai trò)**: Chặn 100% truy vấn của `Analyst` chạm vào 6 cột PII theo nguyên tắc Fail-Closed Zero-Trust RBAC.
- **`NFR-06` (Kiểm soát chi phí & HITL)**: Chạy `EXPLAIN (FORMAT JSON)` trước thực thi; kích hoạt phê duyệt HITL khi vượt ngưỡng điểm rủi ro tổng hợp.
- **`NFR-07` (Nhật ký kiểm toán toàn diện)**: Lưu vết 100% lượt truy vấn vào `audit_logs`.
- **`NFR-08` (Chất lượng SQL)**: Hướng tới tỷ lệ SQL hợp lệ (VSR) $\ge 95\%$ và độ chính xác thực thi (EX) $\ge 82\%$ trên tập đánh giá TPC-H tiếng Việt.
- **`NFR-09` (Tự phục hồi có chặn ngưỡng)**: Tự sửa lỗi tối đa $k \le 3$ lần/nhiệm vụ và tổng cộng không quá 5 lượt gửi SQL/lượt hỏi.
- **`NFR-10` (Định kiểu dữ liệu đầu ra)**: Đóng gói toàn bộ phản hồi qua mô hình Pydantic v2 (`ResponsePackage`), không bóc tách JSON/SQL hiển thị bằng Regex thô trên giao diện.
- **`NFR-11` (Khả dụng & đa ngôn ngữ giao diện)**: Tương tác hỏi đáp tiếng Việt tự nhiên, giao diện hỗ trợ song ngữ Việt/Anh và chế độ Sáng/Tối.
- **`NFR-12` (Cô lập phiên & khả năng mở rộng CSDL)**: Cô lập trạng thái theo `thread_id` trên `StateBackend` + `SqliteSaver`; hỗ trợ chuyển đổi phương ngữ SQL (`sqlglot`) và mở rộng kết nối kho dữ liệu qua `BaseWarehouseConnector`.
