# G6-C01 — Rà lại việc cần xử lý trước C02

> **Đã được xử lý ở lượt khép tiếp theo ngày 16/12/2026:** [G2 final sign-off](gate-2-codex-final-review.md), [holdout disposition](gate-6-holdout-disposition.md), [C01 READY_FOR_C02](gate-6-c01-closure-report.md). Phần dưới là kết quả trước khi hai đầu vào được khép.


**Codex · 16/12/2026.** Theo yêu cầu kiểm tra và báo việc cần sửa; vẫn trong phạm vi C01, chưa thực hiện C02. Phụ lục này làm rõ thứ tự xử lý của [report C01](gate-6-c01-report.md), không sửa hoặc thay verdict của snapshot gốc.

## Kết quả kiểm mới

- Rehash **528/528 entries** của snapshot C01: không file nào đổi nội dung so với inventory.
- Chạy thêm **6/6 test hẹp đạt**, exit 0, qua wrapper cô lập: các hồi quy R02, R03, R04, R06–R10 của G2. R01 đã có test pass trong C01 trước. R05 đã kiểm source account-generation/session-version và test hiện có, chưa rerun frontend trong lượt này.
- Hai wrapper đều xác nhận inherited canaries và checkout data/outputs unchanged. Không product/test/harness/oracle/dataset/expected output nào được sửa. Không live, Docker, full regression hoặc subagent.
- [Argv/timestamps/exit codes](gate-6-c01-evidence/20261216-followup/commands.json), [G2 five checks](gate-6-c01-evidence/20261216-followup/g2-open-review-check.log), [R02 prior-artifact check](gate-6-c01-evidence/20261216-followup/g2-prior-artifact-rbac.log), [verification](gate-6-c01-evidence/20261216-followup/verification.json).

Không phát hiện lỗi sản phẩm mới tái hiện được trong các ca đã chạy. Sáu pass không thay external re-review toàn G2, frontend R05 hoặc toàn bộ regression C02.

## Hai đầu vào cần khép

| Việc | Evidence hiện tại | Việc cụ thể cần làm |
| --- | --- | --- |
| **1. G2 chưa khép external review cuối** | `gate-2-report.md` ghi READY_FOR_EXTERNAL_REVIEW và remediation R01–R10; `gate-2-codex-review.md:4` vẫn NEEDS CHANGES trên e9e248af…, không có sign-off cuối trong inventory report G2. Code/test đã có bản sửa và các ca kiểm hẹp đang pass. | Re-review toàn R01–R10 và các caller hiện tại, gồm frontend R05/account-switch, ghi candidate fingerprint và kết luận review. Chỉ sửa logic khi tái hiện được finding còn tồn tại; không coi nhãn NEEDS CHANGES của bản cũ là lỗi chắc chắn của bản hiện tại. Phạm vi G2, cập nhật hồ sơ đầu vào C01 sau review. |
| **2. Chưa chốt xử lý lần đọc holdout và cách chạy test tiếp theo** | `test_self_service_dataset.py:64,76` load toàn holdout, gồm questions và oracle. Wrapper đăng ký nguyên file tại `run_chat_first_backend.py:32–35`, vì vậy `--group all` hiện sẽ đọc lại. G5 chỉ giữ log eval chọn lọc 94 pass và mô tả đã loại hai test; chưa có log trực tiếp đủ kết luận tác động của lần đọc trước. | Lập incident record: lệnh/thời gian/output hoặc failure còn lưu, người/tiến trình thấy nội dung và có dùng để phát triển hay không. Ghi quyết định độc lập giữ hoặc thay/bổ sung holdout theo điều kiện của plan. Chốt cách kiểm cấu trúc holdout trong phần kiểm riêng có kiểm soát, giữ đủ test và chỉ xuất evidence phù hợp. Nếu cần đổi harness, triển khai ở gate sở hữu/C02 rồi refreeze; không loại test và gọi suite còn lại là full pass. |

Việc test load holdout chưa chứng minh đã tuning. Cũng không được lấy byte hash không đổi làm chứng minh tính độc lập. Hiện chưa có căn cứ bắt buộc thay toàn bộ holdout; quyết định phải theo evidence và điều kiện dùng case/failure để phát triển trong plan.

## Hồ sơ cần đính chính, không phải lỗi sản phẩm mới

1. **Diễn giải trạng thái C01:** report gốc gộp các phần freeze/storage/settings chưa hoàn chỉnh vào kết luận chưa đủ. Cần đọc đúng phạm vi: full regression/oracle là đầu ra **C02/G02**; Docker/migrate service/volume/UI là **C05/G04**, không phải công việc phải hoàn thành trước khi cho phép chạy C02 offline. Trước C02 cần xác định môi trường test cô lập và profile/reference clock sẽ dùng; volume service chưa provisioned không tự là blocker C02.
2. **Provenance G4:** `gate-4-report.md:297` gán repeats cho 4a7793b4… trong khi manifest còn lại thuộc 5ed28112… và eace22b5…. Report dòng 116 thừa nhận dọn một số run lỗi. Ba repeat 19e0a9d6/fdceac4f/9b30e30b có provider_errors 2/1/4, fallback 0/0/10. Cần đính chính hoặc thêm erratum, ghi rõ run mất/không phục dựng được và giới hạn mẫu số lịch sử. Giữ raw verdict; không dùng chạy bù để viết lại lịch sử. Đây là việc hoàn thiện hồ sơ, không chứng minh runtime hiện lỗi và không buộc chạy live trước C02.

## Việc bàn giao vào C02 và các bước sau

- **C02:** kiểm oracle độc lập/provenance/mẫu số, mapping DEV-01 comparison và DEV-05 totals/region còn not_assessed, wrapper/isolation và backend regression đầy đủ; mọi thay đổi code/harness phải có manifest mới.
- **G02:** frontend type-check/test/build và Ruff trên candidate thống nhất, sau môi trường/lệnh được C02 xác minh.
- **C04/C05/G04:** security/lifecycle toàn matrix, storage/migration/service rollback, Docker/UI/export thật.
- **C03/T6:** narrative reviewer độc lập và acceptance theo ngưỡng gốc; đồng bộ docs/link/Next thực tế. Không dùng điểm pending hoặc log lịch sử thay quality PASS.

Ưu tiên xử lý là review cuối G2 và hồ sơ/cách kiểm holdout, sau đó cập nhật manifest cùng kết luận bàn giao C02. Lượt này chỉ kiểm và báo kết quả; hai việc trên chưa được tự đánh dấu đã đóng.
