# Attempt bị ngắt do đường dẫn output

Tiến trình bị dừng thủ công vì script trỏ output về thư mục attempt trước. Run `20261218T141230Z-32031c1a` được chuyển vào thư mục này cùng checkpoint dở và sự kiện còn lại. Ledger lúc dừng vẫn ghi `running`.

Hai tệp metadata của attempt trước đã được khôi phục theo SHA-256 trong index gốc. Cả 12 hash gốc khớp sau khôi phục. Không dùng kết quả dở này để tính PASS.
