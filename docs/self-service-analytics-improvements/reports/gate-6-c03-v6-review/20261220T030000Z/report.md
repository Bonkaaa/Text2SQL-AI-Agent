# G6-C03 — Bổ sung xử lý narrative, candidate v6

## Finding và sửa

Replay offline DEV-02 từ evidence v4 cho thấy câu trả lời có dữ liệu đã xác minh nhưng thiếu công bố vai trò ngày nhận hàng. Bộ chọn oracle yêu cầu bằng chứng vai trò khi có nhiều oracle ngày.

Đã bổ sung công bố vai trò ngày của kỳ sau bước sửa nội dung câu trả lời. Công bố yêu cầu fact đã xác minh, hash ngữ cảnh hiện tại và lineage thành công khớp task, attempt, SQL. Vai trò ngày mâu thuẫn trong scope bị loại. Không công bố cho dữ liệu thiếu bằng chứng.

Replay DEV-02 cho thấy evaluator nhận đúng `receipt_date` sau sửa. Đây là replay offline trên evidence cũ, không tính PASS acceptance.

## Kiểm tra

Sol 6.1 xhigh duyệt thay đổi cuối. 204 test liên quan và Ruff qua. Test bao gồm sửa câu trả lời sai số, chạy lại không lặp nội dung và từ chối provenance mâu thuẫn.

V5 chưa chạy live và được giữ nguyên. V6 dùng holdout đã rotate của v5, giữ ngày tham chiếu, model và cấu hình. Manifest mới nằm trong `20261220T030000Z-v6/`. Không chuyển kết quả PASS từ candidate trước.

## Trạng thái

Quota ngày của key hiện tại đã được Gemini báo hết ở v4. Chưa gọi API cho v5 hoặc v6. Cần key mới hoặc quota ngày reset trước khi chạy ba vòng acceptance v6. C03 vẫn chưa PASS.
