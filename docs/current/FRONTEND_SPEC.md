# Đặc tả Thiết kế Giao diện Người dùng (Frontend Specification)

> **Trạng thái**: Chuẩn hiện hành (khớp `src/frontend/app/`, `src/frontend/components/`, `src/frontend/context/`)

---

## 1. Nền tảng công nghệ và nguyên tắc thiết kế UI/UX

Giao diện người dùng được phát triển bằng **Next.js 14 (App Router)**, **React 18**, **TypeScript**, **Tailwind CSS** và **Recharts**, tuân thủ bốn nguyên tắc thiết kế hướng phân tích dữ liệu doanh nghiệp:

1. **Bố cục không gian làm việc đa vùng**: Thanh điều hướng bên trái tách biệt rõ các phân hệ chức năng; vùng nội dung chính tối ưu diện tích hiển thị cho chuỗi hội thoại phân tích, biểu đồ trực quan tương tác và bảng dữ liệu có phân trang/xuất tệp.
2. **Minh bạch hóa suy luận (Explainable AI UI)**: Kết nối trực tiếp luồng **SSE (`streamTurnTrace`)** để hiển thị trực quan từng bước xử lý đang diễn ra của tác nhân theo thời gian thực, đồng thời cho phép người dùng mở xem câu lệnh SQL chuẩn hóa đã chạy đi kèm mọi biểu đồ và thẻ KPI.
3. **Tương tác an toàn có hướng dẫn**: Hiển thị các nút gợi ý chọn nhanh khi câu hỏi cần làm rõ (`UC-2.2`) và hộp thoại phê duyệt **HITL** nổi bật (trình bày rõ câu lệnh SQL, điểm/lý do rủi ro, dung lượng và số dòng quét ước tính) trước khi người dùng quyết định *Phê duyệt* hoặc *Từ chối*.
4. **Cá nhân hóa và phân quyền hiển thị**: Quản lý trạng thái xác thực và vai trò qua `AuthContext` (ẩn/khóa các màn hình đặc quyền quản trị đối với `Analyst`), hỗ trợ chuyển đổi chế độ **Sáng / Tối (`Light` / `Dark` theme)** đồng bộ với hồ sơ người dùng và hỗ trợ song ngữ **Tiếng Việt / Tiếng Anh (`LanguageContext`)**.

---

## 2. Danh mục 8 màn hình chức năng chính

| STT | Nhóm định tuyến (`src/frontend/app/`) | Đường dẫn URL | Vai trò truy cập | Chức năng cốt lõi |
| :-: | :--- | :--- | :---: | :--- |
| 1 | `(auth)/login` | `/login` | Công khai | Đăng nhập, đăng ký tài khoản mới và khởi tạo phiên làm việc JWT. |
| 2 | `(app)/workspace` | `/workspace` | `Analyst`, `Admin` | Không gian hội thoại phân tích tự phục vụ trung tâm: đặt câu hỏi tiếng Việt đa lượt, xem tiến trình SSE trực tiếp, chọn gợi ý làm rõ, duyệt HITL và khai thác thẻ KPI, biểu đồ Recharts, bảng kết quả. |
| 3 | `(app)/sql` | `/sql` | `Analyst`, `Admin` | **SQL Workbench**: Trình soạn thảo và thực thi câu lệnh SQL thủ công dùng chung `Control Pipeline` (có kiểm tra AST, RBAC, ước lượng chi phí, phê duyệt HITL và xem bảng kết quả). |
| 4 | `(app)/data-sources` | `/data-sources` | `Analyst`, `Admin` | Quản lý trạng thái kết nối kho dữ liệu DuckDB TPC-H và trình duyệt Từ điển dữ liệu (danh sách 8 bảng, thuộc tính cột, khóa chính/ngoại, nhãn cảnh báo cột PII). |
| 5 | `(app)/saved-queries` | `/saved-queries` | `Analyst`, `Admin` | Thư viện lưu trữ, gắn nhãn phân loại (`tag`), tìm kiếm và tái sử dụng nhanh các câu truy vấn/phân tích quan trọng của cá nhân. |
| 6 | `(app)/history` | `/history` | `Analyst`, `Admin` | Tra cứu lịch sử các lượt truy vấn và trạng thái thực thi (`Analyst` xem phạm vi cá nhân; `Admin` tra cứu được nhật ký kiểm toán và lịch sử toàn hệ thống). |
| 7 | `(app)/dashboard` | `/dashboard` | Chỉ `Admin` | Bảng điều khiển giám sát vận hành hệ thống: thống kê lưu lượng truy vấn, tỷ lệ thành công, số lượt bị chặn bởi AST/RBAC/Cost và thời gian phản hồi trung bình. |
| 8 | `(app)/settings` | `/settings` | `Analyst`, `Admin` | Quản lý hồ sơ tài khoản, đổi mật khẩu, cấu hình giao diện Sáng/Tối và ngôn ngữ hiển thị Việt/Anh. |
