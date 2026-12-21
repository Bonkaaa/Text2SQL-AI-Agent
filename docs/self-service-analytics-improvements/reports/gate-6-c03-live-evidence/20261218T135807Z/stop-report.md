# G6-C03 / T2 — Live bị gián đoạn

**Chưa nghiệm thu.** Development 1 dừng ở DEV-02 do guard phát hiện văn bản khớp mẫu rate limit/quota. Run ID `20261218T140003Z-a60d0847`. Chưa chạy holdout hoặc vòng tiếp theo.

- 1/12 lượt capture hoàn tất, 1 lượt bị ngắt khi đang chạy, 10 lượt chưa bắt đầu.
- Chưa xác nhận hết quota ngày hoặc key không hợp lệ. Guard đã dừng worker trước khi lưu riêng thông điệp kích hoạt. Runner xóa luồng sự kiện tạm khi cleanup, nên không thể phân biệt chắc chắn giới hạn tốc độ và quota ngày từ evidence còn lại.
- Checkpoint xác nhận worker đã cleanup và canary nguyên vẹn. Hash runtime và warehouse còn khớp. Chưa có điểm narrative hay verdict acceptance.
- Không đổi key, bật billing hoặc tự chạy lại. Người dùng có thể kiểm tra quota của tài khoản hiện tại và đổi key nếu đã hết quota.

Trước lượt mới cần lưu thông điệp provider đã lọc secret ngay khi guard kích hoạt. Giữ nguyên run gián đoạn và provenance của lượt mới. Các lượt còn lại chưa có PASS.
