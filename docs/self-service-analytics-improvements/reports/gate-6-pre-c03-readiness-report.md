# Chuẩn bị G6-C03 / T2

Trạng thái **BLOCKED**. Chưa freeze candidate cuối. Chưa chạy C03, provider live hoặc holdout live. Gate 6 chưa PASS.

## Candidate được kiểm tra

Runtime SHA-256 `c21113f9538f4030f6eb1bbb75a2c23dad7c4c4af42c7b13e09fd7f30a56374e`, 534 mục. Các byte runtime và warehouse khớp G05. Docker đã kết nối và chạy được image ghim trong mạng tắt, warehouse copy chỉ đọc. C05 giữ nguyên.

## Kết quả

- Windows wrapper đạt 809 lượt thực thi theo nhóm, exit 0. Canary và storage được wrapper xác nhận nguyên vẹn.
- Linux lần đầu 1.130 pass, 14 fail, 8 skip, 1 teardown error. Một lỗi do thiếu file demo trong staging. Sau bổ sung đúng file nguồn, lượt hai 1.131 pass, 13 fail, 8 skip, 1 error, exit 1. Cả 13 ID trùng baseline C06. [Đối chiếu](gate-6-pre-c03-evidence/20261217-preparation/linux-baseline-comparison.json).
- Review độc lập xác định các lỗi cũ thuộc mock planner, synthesizer, supervisor, trace và benchmark CLI. CLI cũ còn lỗi xử lý lỗi tạo chat, nằm ngoài đường C03. Các test tương ứng của Gate 4/5 và wrapper đạt. Full suite vẫn có lỗi. Cần duy trì disposition theo từng nhóm và không ghi full Linux PASS.
- Preflight development và holdout đạt oracle, integrity và cleanup. Quality `pending_review`. Không gọi provider. [Development](gate-6-pre-c03-evidence/20261217-preparation/preflight-development-summary.json) và [holdout](gate-6-pre-c03-evidence/20261217-preparation/preflight-holdout-summary.json).
- Sol 6.1 High APPROVE review tĩnh scorer và bảy hash thành phần khớp C02. Reviewer narrative cần được xác định riêng trước C03.
- Ruff đạt. Bốn bộ test frontend liên quan đạt 47 test. G05 đã kiểm browser account/login trên candidate tích hợp. C06 có bằng chứng probe binding, replay, expiry và cleanup; runtime backend không đổi từ C06.

## Phần còn thiếu

Ma trận browser G04 còn restricted, legacy, stale, expired, export error và time-series gap. Test component/API cung cấp bằng chứng từng phần cho restricted, legacy, export error và gap. Chưa có đủ bằng chứng browser trên sandbox hiện hành cho toàn bộ sáu trạng thái. Cần tái hiện bằng dữ liệu fixture cô lập, ghi screenshot/trace và phân biệt time-series do model sinh sẽ chờ C03.

Sau khi hoàn tất ma trận, xác định reviewer narrative độc lập, rà lại disposition Linux và chốt manifest có hash source, code, settings, dependencies, dataset, oracle và storage. Review readiness trước khi cấp READY_FOR_C03. Những thay đổi runtime cần regression tương ứng và fingerprint mới.

## Bằng chứng

[Thư mục run](gate-6-pre-c03-evidence/20261217-preparation/) chứa log Windows, Linux, JUnit, preflight, frontend, Ruff và kiểm tra fingerprint. Candidate hiện vẫn là bản tích hợp G05. Không thay đổi dữ liệu hay code sản phẩm trong lượt này.

- [Lệnh Linux chạy lại](gate-6-pre-c03-evidence/20261217-preparation/linux-retry-command.json) và [log](gate-6-pre-c03-evidence/20261217-preparation/linux-retry.log).
- [Phân loại lỗi](gate-6-pre-c03-evidence/20261217-preparation/linux-disposition.md), [skip và teardown](gate-6-pre-c03-evidence/20261217-preparation/linux-skips-and-errors.json). Tám skip là các test chat-first được chạy qua wrapper cô lập trên Windows.
- [Review](gate-6-pre-c03-evidence/20261217-preparation/reviews.md), [fingerprint](gate-6-pre-c03-evidence/20261217-preparation/candidate-check.json), [frontend](gate-6-pre-c03-evidence/20261217-preparation/frontend-affected.log).
- [G05 browser](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/browser-verification-summary.json) và [C06 probe](gate-6-c06-evidence/20261217T030849Z-c06-post-review/windows-probes/) là bằng chứng kế thừa sau khi đối chiếu hash. Chúng không bao phủ toàn bộ sáu trạng thái browser nêu trên.
- Review readiness độc lập xác nhận BLOCKED. Cần hoàn tất ma trận browser, xác định reviewer narrative và lập manifest đầy đủ trước khi có thể cấp READY_FOR_C03.
