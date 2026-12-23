# Implementation plan — Tính đúng của scope, xếp hạng và KPI

**Trạng thái:** SUPERSEDED_BY_GATE_ROADMAP ngày 04/12/2026. Người dùng chốt G0 với lỗi đã biết và chuyển việc sửa sang các gate sau. Tài liệu này giữ làm ghi chú nghiên cứu; không dùng để proceed một bản sửa bổ sung G0 hoặc luồng remediation riêng. Nguồn bàn giao hiện hành là [backlog G0](../reports/gate-0-known-issues.md) và các gate plan đã có.

Kế hoạch này nhằm giữ yêu cầu phân tích nhất quán từ câu hỏi tới SQL, dữ liệu và phản hồi. Các lỗi quan sát trong DEV-01/02 là bằng chứng đầu vào; giải pháp phải áp dụng cho metric, kỳ, dimension, ngưỡng và cách biểu diễn kết quả khác nhau.

## Các nhóm lỗi cần đưa vào roadmap

- Chuẩn hóa và truyền chỉ tiêu, kỳ, vai trò ngày, bộ lọc, ngưỡng và yêu cầu xếp hạng xuyên suốt luồng phân tích.
- Phát hiện SQL hoặc kết quả lệch yêu cầu có thể kiểm chứng; giữ trạng thái chưa xác minh khi không đủ căn cứ.
- Gắn KPI và kết luận số với dữ liệu nguồn xác định được, giữ nhất quán metric, kỳ, bộ lọc và đơn vị.
- Cải thiện evaluator để đối soát các cách biểu diễn tương đương qua mapping có căn cứ; không đổi expected/oracle để làm xanh kết quả.
- Giữ SELECT-only, AST/RBAC/cost/HITL/audit và retry tối đa 3 ở control pipeline tất định; không thêm nhánh theo DEV ID hoặc giá trị nghiệp vụ của hai câu mẫu.
- Chỉ lập kế hoạch trong giai đoạn này. Thực thi cần yêu cầu proceed sau khi người dùng review plan.

## Bằng chứng và điểm cần xác minh

- DEV-01: ba run cuối có riêng task tổng hai quý và task phân khúc; hai run tạo KPI nhãn quý II nhưng dùng số quý I. Cần xác minh đường chọn nguồn/dòng/cột ở bước hydrate artifact trước khi chốt thiết kế sửa.
- DEV-02: có run sắp theo số dòng thay vì tỷ lệ; có run lọc bằng ngày nhận HOẶC ngày gửi; KPI có thể khác tỷ lệ cao nhất trong câu trả lời. Cần phân biệt lỗi phạm vi, SQL, chọn dòng và disclosure của agent với giới hạn của evaluator.
- `ResponseSynthesizer._hydrate_artifacts` hiện lấy `source.data[0]` cho KPI và có fallback sang số đầu tiên trong dòng. Đây là nguồn rủi ro chung cần xử lý trong thiết kế liên kết KPI với nguồn dữ liệu.
- Scope và date role từ ngôn ngữ tự nhiên không tự trở thành sự thật đã xác minh chỉ vì đúng schema. Kiểm cấu trúc, nguồn dữ liệu và mức độ kiểm chứng cần được tách rõ.
- Tham chiếu: [Gate 0 report](../reports/gate-0-report.md), [plan tổng](../../plans/self-service-analytics-generalization.md).

## Hướng kiến trúc đang đề xuất

1. Resolver giữ yêu cầu có cấu trúc cùng nguồn và giả định; Planner/SQL Generator nhận cùng contract đó.
2. Bước kiểm tra đối chiếu những yêu cầu có thể chứng minh bằng SQL/kết quả; lỗi đưa về luồng sửa có ngân sách, phần không chứng minh được giữ giới hạn rõ ràng.
3. Bộ dựng phản hồi chọn task, cột và dòng nguồn qua tham chiếu đã kiểm tra; KPI không dùng vị trí dòng hoặc số bất kỳ làm căn cứ cho nhãn nghiệp vụ.
4. Evaluator có mapping metric/period/unit/output shape rõ ràng và ghi evidence độc lập với trạng thái hoàn tất của agent.

Các hướng trên được bàn giao vào gate có trách nhiệm tương ứng. Chi tiết file/contract/breakdown được review trong từng gate plan theo thứ tự, thay vì hoàn thiện một implementation plan riêng cho hai ca DEV.

## Quyết định về thứ tự triển khai

Người dùng đã chốt G0 ở mức baseline với lỗi đã biết và yêu cầu ghi rõ lỗi cho các gate sau. G0 không tiếp tục mở rộng runtime; G1 → G2 → G3 → G4 → G5 → G6 giữ đúng dependencies và mỗi gate có review/proceed riêng. Quyết định đóng baseline không tự cấp điểm narrative hoặc quality PASS.

- G0 giữ bằng chứng lỗi SQL/KPI và trạng thái narrative review; baseline không đòi sáu ca DEV phải hết lỗi nghiệp vụ.
- G1 là semantic metadata và hợp đồng ý định: định nghĩa metric, vai trò ngày, đơn vị, requirements và scope. Evaluator là phần hỗ trợ kiểm chứng, không phải toàn bộ mục tiêu của G1.
- G2 đưa contract đã có vào context resolution, Preflight và luồng lập kế hoạch/sinh SQL.
- G4 kiểm requirements, verified facts và liên kết số liệu với bằng chứng nguồn; phần projection/UI tiếp tục theo phạm vi G5 của plan tổng.
- Các phát hiện DEV-01/02 được dùng bổ sung acceptance của đúng gate, tránh tạo một pipeline sửa riêng hoặc kéo các contract của gate sau vào G0.

## Bàn giao

- Câu hỏi về phạm vi đã được người dùng chốt; không còn một plan sửa độc lập cần lựa chọn G0 hay G1–G4.
- [Backlog K01–K06 và kết quả sáu ca](../reports/gate-0-known-issues.md) chứa evidence, gate sở hữu, dependencies và acceptance tổng quát.
- [Gate 1](gate-1-implementation-plan.md) là plan tiếp theo để review; G1–G6 chưa được triển khai trong công việc chốt G0.

## Nghiên cứu hỗ trợ

Requirements researcher đã xác nhận KPI cần liên kết nguồn/dòng/cột rõ ràng; chỉ số dòng do LLM chọn từ context lấy mẫu không an toàn vì context có thể đổi thứ tự so với result gốc. Numeric narrative và KPI hiện độc lập, nên sửa hydration đơn lẻ chưa chứng minh toàn bộ phản hồi đúng. Nghiên cứu chỉ đọc; chưa sửa code, chạy test hay live evaluation.
