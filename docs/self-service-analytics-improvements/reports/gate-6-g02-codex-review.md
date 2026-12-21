# G6-G02 — Codex review và điều kiện trước C03

**Kết luận:** Chấp nhận evidence G6-G02 trong phạm vi lint, frontend type-check/test/build trên candidate C02. **Chưa đủ điều kiện chạy acceptance cuối C03.** Review này không chạy lại test, live, Docker hay package tiếp theo; không sửa candidate. G02 không đồng nghĩa Gate 6 PASS.

## Đối chiếu G02

Đọc [báo cáo Gemini](gate-6-g02-report.md), command metadata, stdout/stderr và [index artifacts](gate-6-g02-evidence/20261216T091857Z-g02/artifact-index.json) run `20261216T091857Z-g02`. Tự kiểm SHA-256 53 entries index, cùng stdout/stderr/combined hash của bốn lệnh: đều khớp. Raw logs và exit codes xác nhận:

| Kiểm tra | Kết quả |
| --- | --- |
| Ruff | exit 0, all checks passed |
| Type-check | exit 0, `tsc --noEmit --incremental false` |
| Frontend test | exit 0, 46 files / 248 tests pass |
| Frontend build | exit 0, Next 15.5.29 compile thành công, 14/14 static pages |

Metadata thể hiện chạy tuần tự trên external staging, environment allowlist; staging verification ghi nhận 125 source inventory files và 126 non-excluded checkout files khớp, node_modules copy, không reparse point. 151 `.next-phase6-clean` và `.env.example` bị loại theo hướng dẫn C02; đây là giới hạn staging và không phải thiếu source ứng dụng đã xác minh. Entry attempt 1 có false-positive process `CNext`; staging attempt 1 có nhầm lẫn cache `.next*`; hai failure có log và attempt 2 được giữ. Không có cơ sở từ log để coi hai lỗi helper đó là lỗi test frontend.

Kiểm độc lập ở lượt review: manifest input SHA-256 `4c0a072c8fc69ef842a33217ca93b501bd2624639a44b826fc699ffd68bfd126`; branch `codex/chat-first-baseline`, HEAD `82573df39bda285f69027b8fe76e79da55f70290`; **529/529 runtime files** khớp, không file runtime bổ sung/thiếu so inventory `7fc0521e96aca3b24d61fa7ca3b311d6473aae5749bd13fabc92214faaff049a`. Warehouse SHA-256 `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`, DuckDB `.wal`/`-wal`/`-shm` không hiện diện. **8.523/8.523** file `data/` và `outputs/` khớp path/bytes/mtime/SHA-256 với G02 before snapshot; không thêm/xóa/đổi. Checklist trước G02 được giữ nguyên byte. Đây là quan sát tại thời điểm review, không phải khóa filesystem hay chứng minh trạng thái tương lai.

Build có năm cảnh báo `react-hooks/exhaustive-deps`: ba callback cảnh báo dependency không cần thiết, hai effect cảnh báo thiếu `run` và `scrollToTurnId`. Test có Vite CJS deprecation và cảnh báo kích thước chart 0 trong jsdom. Các cảnh báo không làm G02 fail, nhưng **chưa có review behavior để phân loại rủi ro**; C04/G04 và triage C06 cần xem tương tác SQL, điều hướng/scroll, account/role trước final; không khẳng định có bug hoặc an toàn chỉ từ lint. Không sửa code trong lượt review này.

## Điều kiện trước C03

| Điều kiện | Trạng thái / việc tiếp theo |
| --- | --- |
| C02 và G02 kỹ thuật | Có evidence C02 và G02 như trên; G02 được chấp nhận phạm vi chạy. |
| Candidate cuối | C02 là **technical snapshot**, `acceptance_eligible=false`, không phải final freeze. Sau các package/fix theo lịch, xác định lại code, untracked, dependencies, dataset/oracle, model/settings, source/WAL, clock, budget và storage; tạo manifest mới nếu frozen inputs đổi, rerun phần bị ảnh hưởng. |
| Reviewer độc lập | Chưa được xác định cho narrative; cần người độc lập với tác nhân sinh câu trả lời và không tự chứng nhận. Scorer `g6-c02-v1` còn cần review code độc lập trước final; tác giả scorer không thể tự thực hiện independent review đó. |
| C04, C05/G04 và triage | Plan §7.2 liệt kê phụ thuộc trực tiếp C03 là C02, G02, candidate freeze và reviewer. Tuy nhiên §7.3 đặt **C05 → G04, C04, rồi triage/sửa lỗi và freeze trước acceptance cuối C03**. Các package này chưa có evidence hoàn tất trong hồ sơ G02. Không mặc nhiên nói chúng là dependency trực tiếp trong bảng; cần thực hiện theo lịch §7.3 trước vòng acceptance cuối. |
| Mẫu số và holdout | C02 có mẫu số dự kiến 37 answer/partial và 6 follow-up mỗi holdout run, ba run 111/18; ngưỡng 100/111, 18/18. C03 phải xác nhận lại dataset/fingerprint và reviewer trước live. Giữ quyết định `RETAIN_FROZEN_WITH_DISCLOSED_STRUCTURAL_EXPOSURE`; không gọi holdout pristine. Nếu failure/case được dùng phát triển, rotation theo plan. |
| Live profile | C02 preflight offline xác nhận source/clock/prospective settings; chưa xác nhận provider dispatch, credentials availability, runtime enforcement hay service/storage thực cho ba lượt live. C03/C05 phải thiết lập và ghi nhận actual profile an toàn trước chạy, không ghi secrets hoặc thay model/budget. |
| Known issues | DEV-05 historical region chưa có artifact nên `not_assessed`; C03 phải đánh giá completeness của candidate mới. Narrative rubric vẫn pending; historical G4 thiếu failed runs không dùng làm denominator final; pre-G5 storage chưa thể khôi phục/chứng minh lịch sử. |

**Kết luận phân biệt:** G02 đạt phần giao việc; C03 chưa sẵn sàng cho vòng acceptance cuối do reviewer độc lập/chốt final freeze và thứ tự C04/C05/G04 cùng triage chưa hoàn tất. User chưa cho phép chạy live hoặc package tiếp theo trong lượt review này; không có run C03 nào được khởi động.
