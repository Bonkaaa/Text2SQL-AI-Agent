# Review trước nghiệm thu

## C03R-01 — FAIL, hồi quy scope

`tests/api/test_gate5_scope_integration.py` có 33 test thất bại trong nhóm Gate 5. Hai ca customer và supplier cho thấy `resolve_analysis_intent` trả `clarification_required` với `dimension:region.r_name` vì chưa phân giải vai trò vùng. Các ca lineage, giảm dòng và sample floor cũng thất bại tại bước dựng context. Chưa chứng minh 33 lỗi có cùng nguyên nhân gốc.

Diff ở `intent_resolution/filters.py` thêm phân giải giá trị categorical và có thể thay cột bằng tên trong catalog. Cần kiểm tra việc bảo toàn vai trò `customer_region` và `supplier_region` khi hai vai trò cùng trỏ tới `region.r_name`. Test mới về giá trị categorical không thay thế các assertion scope xuyên gate.

Các thay đổi khác bổ sung yêu cầu chuỗi thời gian, nhãn kỳ, disclosure và kiểm tra nội dung reload. Gate 4 và regression evals đã chạy đạt. Các kết quả này chưa chứng minh chất lượng narrative, reload và oracle khi chạy live.

## C03R-02 — FAIL, chưa có rotation được xác minh

Báo cáo C03 cũ nêu HC-01-T2, H-02, H-10 và H-11 trong các finding scope, completeness và reload. Candidate hiện thay đổi các phần tương ứng. Hash của cả development và holdout vẫn trùng bản freeze cũ. Không tìm thấy dataset self-service mới trong `evals/datasets` hoặc hồ sơ rotation trong thư mục báo cáo đã kiểm tra. Chưa có bằng chứng chuyển các ca dùng để phát triển sang development và bổ sung holdout độc lập theo Gate 6 §3.

## Phạm vi đối chiếu

Runner thêm kiểm tra mapping cho period candidate và worker thêm so sánh nội dung persisted. Chưa có oracle verdict từ lượt live mới. Snapshot ghi hash hiện tại để truy vết, chưa đủ điều kiện freeze. Không sửa runtime, dataset, oracle hay verdict C03 cũ.
