# G6-C03 / T2 — Dừng Holdout 1

**C03 chưa PASS.** Lượt thử mới qua DEV-06. Development 2 và 3 hoàn tất capture. Holdout 1 dừng tại R2-03 do oracle báo `result_values_mismatch`. Holdout 2–3 chưa chạy.

## Đối soát

- Development 1 là lượt bổ sung DEV-06 đến DEV-12. Lỗi DEV-06 của lượt trước vẫn giữ nguyên và không được tính lại thành PASS.
- Development 2 có một kết quả `needs_review`; narrative vẫn cần review độc lập.
- Holdout 1 có 3/38 capture. R2-03 trả đủ 25 dòng và cùng tập khóa với oracle. Đối chiếu theo khóa cho thấy 25/25 giá trị lệch quá một cent, vượt mức precision bốn chữ số thập phân. Đây là sai lệch số liệu, không chỉ do thứ tự dòng hoặc làm tròn.
- Integrity và cleanup của các run đạt. Không đổi code, dataset, oracle, model, key hoặc billing trong lượt này.

## Hướng xử lý

Giữ nguyên evidence và dừng nghiệm thu. Cần phân loại finding theo Gate 6 trước khi sửa. Nếu dùng ca holdout này để phát triển, phải chuyển ca sang development, bổ sung holdout độc lập và freeze lại trước vòng final mới. Chưa chấm narrative và không cộng PASS của lượt cũ.
