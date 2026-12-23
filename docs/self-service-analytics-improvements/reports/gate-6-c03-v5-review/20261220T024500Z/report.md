# G6-C03 — Báo cáo sửa và chuẩn bị nghiệm thu v5

## Kết quả hiện tại

Candidate v4 đã dừng khi Gemini trả 429 theo ngày. Ledger ghi 488 request trên key hiện tại, bao gồm 94 request của batch trước. Số đếm phía nhà cung cấp có thể bao gồm các request ngoài ledger. Không thay key hoặc bật billing.

V4 có 45/117 chain được xử lý, còn 72 chain. Kết luận v4 là FAIL. Evidence và verdict v4 được giữ tại `20261220T020000Z-v4/daily-stop-review/`.

## Các lỗi và sửa đổi

| Phần | Finding v4 | Sửa tổng quát và kiểm chứng |
| --- | --- | --- |
| Scope địa lý | R4-02 kết thúc với `UNPROVEN_GEOGRAPHY_LINEAGE` khi SQL bắt đầu từ customer rồi JOIN orders. | Xác minh đường đi theo hướng khóa catalog, độc lập thứ tự FROM. Giữ kiểm tra khóa và vai trò địa lý. |
| Filter | R4-11 lọc tên mặt hàng thay cho loại, trả 0 dòng so với 25 dòng của oracle. | Dùng nhãn chiều được nêu trực tiếp cạnh giá trị để phân giải cột trong cùng bảng. Khi cột được chỉ rõ mâu thuẫn, yêu cầu làm rõ. |
| Date role | R4-13 lọc ngày đặt thay cho ngày xuất, hai kết quả đều 25 dòng nhưng khác giá trị. | Dùng dấu hiệu sự kiện trong catalog để xác định vai trò kỳ. Loại trừ bằng chứng phủ định và điều kiện lọc. Nếu vai trò mặc định bị loại trừ, yêu cầu làm rõ. |
| Narrative | DEV-02 có SQL dùng ngày nhận nhưng bằng chứng công bố vai trò ngày rỗng. | Giữ finding để rà soát nội dung ở acceptance mới. Việc sửa suy luận ngày chưa chứng minh câu trả lời live đã công bố đủ. |

Không thay runtime theo ID ca, câu hỏi hoặc giá trị cụ thể. Các ví dụ trên dùng để kiểm thử hồi quy.

## Review và xác minh

Sol 6.1 xhigh duyệt bản sửa cuối, không còn Critical hoặc Important trong phạm vi review. Review và hash nguồn nằm trong `review.json`. Ruff toàn repository qua, 203 test liên quan qua. Bộ test rộng trước đó có 14 lỗi, trong đó 13 lỗi đã tái hiện trên baseline riêng, một lỗi chưa xác định nguyên nhân trong bộ rộng.

Holdout v5 có 38 ca, 37 truy vấn oracle hợp lệ và có kết quả trên warehouse đóng băng. Đã kiểm tra chạy oracle offline và lưu kết quả cùng hash tại `preflight/` của candidate. Các ca v4 dùng phát triển đã được rotate. Ngày tham chiếu giữ 1995-07-01.

## Candidate và bước tiếp theo

Freeze v5 nằm tại `20261220T024500Z-v5/freeze.json`, SHA-256 `5b3576cceea0d5ed7ea0d5538c40dedbf4b80b2989b7c548f25014aceaed3ada`. Lịch mới gồm ba vòng, 117 chain và 150 lượt, cùng model và cấu hình. Chưa có PASS live cho v5.

Khi key mới được cung cấp hoặc quota ngày đã reset, chạy v5 từ đầu theo manifest. Dừng khi có 429 theo ngày, lỗi xác thực hoặc cần đổi key. Nếu phát hiện lỗi trọng yếu, ghi finding và revalidate, refreeze trước vòng mới. Không cộng PASS từ v4.
