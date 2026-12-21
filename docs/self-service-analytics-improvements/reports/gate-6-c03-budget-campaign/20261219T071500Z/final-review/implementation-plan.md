# Kế hoạch sửa G6-C03

1. Sửa binder địa lý theo đường nối hợp lệ từ grain thực tế, giữ kiểm tra khóa, cardinality và vai trò customer/supplier.
2. Kiểm tra proof của bảng suy diễn bằng nguồn SQL, attempt, hash và lineage đã xác minh. Từ chối proof giả và nguồn lỗi.
3. Hỗ trợ alias ngày thông dụng; phân biệt snapshot theo catalog với ngày giao dịch. Giữ chặn bằng chứng mâu thuẫn.
4. Đưa thứ tự đóng góp vào hợp đồng đầu ra, kiểm tra thứ tự bảng và tie-breaker từ dữ liệu đã xác minh.
5. Giữ lỗi kỹ thuật trong envelope an toàn và lưu chẩn đoán đã lọc. Giữ fail-closed cho RBAC.
6. Pacing request theo cửa sổ phút, giới hạn replay và tôn trọng retry timing. Test quota ngày, key lỗi, budget và resume.
7. Thêm regression tổng quát, chạy Ruff và test liên quan. Gọi Sol 6.1 xhigh review bản sửa, xử lý mọi Important.
8. Revalidate, rotate holdout đã dùng để phát triển và freeze candidate, dataset, oracle, config, hash. Chạy ba vòng acceptance độc lập với ngân sách còn lại; lưu evidence và checkpoint.
