# Gate 0 — Bàn giao kết quả và lỗi cho các gate sau

**Quyết định ngày 04/12/2026:** người dùng chốt G0 ở mức baseline có lỗi đã biết và tiếp tục roadmap G1 → G2 → G3 → G4 → G5 → G6. Không tiếp tục mở rộng runtime G0 để làm xanh các ca DEV.

**Trạng thái bàn giao:** CLOSED_ACCEPTED_WITH_KNOWN_ISSUES. Đây là chấp nhận baseline và phạm vi remediation đã triển khai. Điểm rubric narrative chưa được người review nhập; các `review.json` và numeric verdict gốc được giữ nguyên, không tự chuyển `pending_review`/`not_assessed` thành PASS. Yêu cầu chấm đủ narrative trước khi đóng G0 trong bản plan trước được hoãn theo quyết định chốt baseline này; vẫn phải hoàn thành trước nghiệm thu chất lượng G6.

## Bằng chứng đã đóng băng

- [Report G0](gate-0-report.md) ghi test, manifest, oracle, provenance và integrity/cleanup.
- Ba run trên code cuối: `20261204T131727Z-592b8876`, `20261204T132121Z-6eb80fe4`, `20261204T132456Z-95242db2`. Mỗi run capture đủ sáu ca, reload HTTP 200, oracle execution/integrity/cleanup passed; 0 provider errors/fallback, 9 provider warnings.
- Code reviewer `gpt-6.1-sol` / `xhigh` APPROVE raw diff SHA-256 `d737a4e9b58792b8b3f48fa49d4ea5030d9d84f38b1dacc91c8897e992bdd7ad`.
- Focused regression 45 passed; wrapper API 121 / HITL 31 / evals 53 passed; Ruff và diff check passed. Đây là evidence đã có, không phải các lệnh chạy lại khi chốt tài liệu.
- Giữ nguyên dataset, oracle, warehouse và artifacts. Holdout chưa chạy live. Báo cáo Word trước thời điểm chốt được giữ làm bản lịch sử; trạng thái đóng và backlog hiện hành lấy từ tài liệu này và report Markdown.

## Kết quả từng ca và phần còn lại

| Ca | Bằng chứng ở ba run cuối | Phần đã đạt hoặc đã sửa | Lỗi/giới hạn bàn giao |
| --- | --- | --- | --- |
| DEV-01 | Completed 3/3; có riêng task tổng hai quý và task phân khúc. Quarter oracle `not_assessed` 3/3; segment oracle pass 1/3, `not_assessed` 2/3. | Đã lấy được Q1/Q2 và các nhóm đóng góp; không còn căn cứ kết luận thiếu task tổng quý trong ba run này. | Hai run có KPI nhãn Q2 nhưng dùng số Q1. Lời giải thích và KPI không nhất quán; nhãn giả định chưa phân biệt tốt kỳ user đã nêu với default. Next checks/completeness và numeric mapping cần review. Xem K01/K04/K05/K06. |
| DEV-02 | Completed 3/3, `needs_review` 3/3. | SQL có numerator/denominator, điều kiện trễ và ngưỡng tối thiểu 100 dòng. | Run 1 sort theo tổng dòng thay vì tỷ lệ, KPI cao nhất hiển thị 58.68% trong khi câu trả lời nêu 73.79%. Run 2 sort theo tỷ lệ, dùng order date nhưng chưa công khai rõ vai trò ngày. Run 3 lọc receipt date HOẶC ship date, tạo tập nền khác; không phải chỉ biến thiên diễn đạt. Xem K01/K02/K03/K04. |
| DEV-03 | January revenue oracle pass 3/3, khoảng 260.32M. | Đối chứng truy vấn đơn chạy và có numeric evidence. | Giữ làm regression cho DIRECT, metric/kỳ và chi phí; không suy từ một ca rằng mọi truy vấn đơn đều đạt. |
| DEV-04 | January/MACHINERY oracle pass 3/3, khoảng 50.87M; metadata source turn persisted, SQL đúng kỳ/filter. | Lỗi không đưa context của lượt hoàn tất tới Preflight đã được sửa trong phạm vi G0. | Giữ regression reload/restart, đổi kỳ, thêm/bỏ filter, đổi chủ đề và session/owner/role. Những tổ hợp ngoài evidence hiện có còn thuộc nghiệm thu G2. |
| DEV-05 | Completed 3/3; công khai March baseline cho April. Totals/segment/region oracles `not_assessed` cả ba run. | Đã bỏ việc buộc user chọn dimension trước khi điều tra; có lưu/truyền giả định baseline. | Chưa xác nhận numeric toàn bộ breakdown, coverage hoặc kết luận nguyên nhân. Cần review premise, contribution, causal caution và next checks. Xem K04/K05. |
| DEV-06 | Clarification 3/3 ở chat mới, 0 SQL. | Hành vi hỏi kỳ khi thiếu context đúng expected behavior. | Giữ regression cùng câu trong conversation có kỳ rõ; câu hỏi làm rõ cần nhắm đúng phần thiếu, không biến dimension thành yêu cầu bắt buộc. |

## Backlog theo nguyên nhân chung

| ID | Vấn đề và bằng chứng | Gate sở hữu / phụ thuộc | Acceptance tổng quát |
| --- | --- | --- | --- |
| K01 | KPI chọn sai dòng/cột hoặc nhãn sai kỳ/rank. `_hydrate_artifacts` lấy `source.data[0]` và fallback sang giá trị số đầu tiên; model context có thể lấy mẫu/đổi thứ tự so với result gốc. DEV-01 và DEV-02 đều có sai lệch hiển thị. | G1 cung cấp metadata/precision; G4 gắn fact và tham chiếu nguồn; G5 dựng/persist/reload/export cùng giá trị và nhãn đã kiểm. | Đổi thứ tự dòng/cột, nhiều kỳ/filter cùng bảng, thiếu cột, selector 0/nhiều kết quả, stale artifact và context lấy mẫu: không chọn số theo vị trí hoặc fallback tùy ý. Nhãn/đơn vị và giá trị cùng gắn một nguồn; không đủ căn cứ thì bỏ KPI hoặc báo partial rõ ràng. |
| K02 | SQL xếp theo một chỉ tiêu khác chỉ tiêu user yêu cầu; DEV-02 run 1 `ORDER BY total_shipments DESC`. | G1 biểu diễn sort metric/direction/ties/sample floor; G2 truyền scope; G4 kiểm SQL/kết quả theo requirements. | Đổi metric, nhóm, asc/desc, top/bottom, threshold và ties vẫn giữ đúng mục tiêu. Có bộ dữ liệu cố ý làm ranking theo count khác ranking theo rate để phát hiện lỗi. SQL không kiểm được có trạng thái unverified. |
| K03 | Vai trò ngày lọc kỳ không được chọn/công khai nhất quán; run 3 DEV-02 tự dùng receipt OR ship. | G1 định nghĩa ngày hợp lệ/default có nguồn; G2 resolve explicit/context/default và lưu provenance; G4 đối chiếu phạm vi đã chọn. | Explicit thắng default; mặc định có metadata và disclosure; thiếu căn cứ hoặc xung đột thì hỏi đúng phần thiếu. Phân biệt nhiều predicate ngày hợp lệ với tự đổi tập nền bằng OR. Không fix cứng một cột cho mọi câu hỏi. |
| K04 | Evaluator chưa nhận dạng hết alias, output long/wide, period label, ratio/percent và disclosure đầy đủ. DEV-01/05 `not_assessed`; DEV-02 có lý do khác nhau: hai run thiếu disclosed date role, run 3 có SQL date role xung đột. | Cập nhật bộ đo cùng contract tương ứng ở G1/G4; G6 nghiệm thu toàn bộ bằng oracle độc lập. Đây là hạ tầng kiểm chứng, không thay phạm vi chính của G1. | Mapping có căn cứ, precision/units rõ; không lấy artifact thuận lợi đầu tiên để bỏ qua artifact mâu thuẫn. Không đổi expected/oracle theo candidate; không nâng lỗi SQL thật thành PASS chỉ vì sửa disclosure selector. |
| K05 | Có dữ liệu/SQL không đồng nghĩa câu trả lời đủ mục tiêu hoặc giải thích đúng nguyên nhân. DEV-01 cần next checks; DEV-05 cần kiểm premise và contribution/causal caution. | G1 requirements; G3 ngân sách cho bước kiểm; G4 fact/verification/completion cho DIRECT/MULTI_STEP/resume; G6 rubric. | Có evidence cho từng yêu cầu, kiểm biến động trước khi điều tra, không coi tương quan là nhân quả; thiếu coverage/zero denominator/no data phải nói rõ. Narrative được người review chấm, không dùng model tự sinh tự cấp PASS. |
| K06 | Nhãn giả định có thể mô tả kỳ đối chiếu user đã nêu như một default được suy ra; DEV-01 user đã yêu cầu so Q2 với Q1 nhưng phản hồi có nhãn “kỳ đối chiếu giả định”. | G1 field provenance; G2 phân biệt explicit/inherited/derived; G4/G5 công khai đúng nguồn của scope. | Cùng phép so sánh với kỳ explicit, inherited hoặc default phải có provenance/nhãn phù hợp; không biến giả định thành xác nhận của user hoặc ngược lại. |

## Cách đưa vào các gate sau

1. Review và triển khai [G1](../plan/gate-1-implementation-plan.md) trên baseline G0 đã chấp nhận; không đợi tất cả ca DEV đạt chất lượng hoàn chỉnh.
2. [G2](../plan/gate-2-implementation-plan.md) kế thừa bản sửa context G0 và thay dần bằng contract G1; không mất khả năng follow-up đã có evidence.
3. [G3](../plan/gate-3-implementation-plan.md) giữ ngân sách chung cho mọi dispatch/retry/probe/resume; không tăng trần để đạt DEV.
4. [G4](../plan/gate-4-implementation-plan.md) xử lý verification/completion và binding bằng chứng; [G5](../plan/gate-5-implementation-plan.md) giữ nhất quán các bề mặt hiển thị/lưu/xuất; [G6](../plan/gate-6-implementation-plan.md) nghiệm thu chất lượng.

Các case DEV là regression evidence của lỗi chung. Acceptance phải có biến thể ngoài nguyên văn hai câu hỏi: hoán vị dòng/cột, date role khác, metric/dimension khác, thứ tự xếp hạng khác, nguồn thiếu/không rõ và approval/reload. Mã runtime không import case ID, oracle hay giá trị kỳ/nhà cung cấp từ bộ đánh giá.

## Trạng thái nghiệm thu

- [x] Người dùng chấp nhận đóng G0 với lỗi nghiệp vụ đã ghi nhận và tiếp tục roadmap theo gate.
- [x] Evidence/code approval/test/run IDs được giữ nguyên, backlog được phân công vào gate và có acceptance tổng quát.
- [ ] Human rubric scores chưa nhập; `review.json` vẫn pending và được bàn giao rõ ràng.
- [ ] G1–G6 chưa triển khai theo quyết định đóng tài liệu này; từng gate vẫn cần review/proceed và bằng chứng riêng.
