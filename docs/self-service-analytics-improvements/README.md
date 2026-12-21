# Bộ implementation plan self-service analytics

Nguồn chuẩn: [self-service-analytics-generalization.md](../plans/self-service-analytics-generalization.md). Giữ nguyên số và phạm vi gate trong plan tổng. G0 là bước chuẩn bị đã có; **sáu plan tiếp theo tương ứng G1–G6**, không gộp hoặc đánh lại số.

| Gate | Plan chi tiết | Phạm vi |
| --- | --- | --- |
| G0, chuẩn bị | [Gate 0](plan/gate-0-implementation-plan.md) | Baseline, oracle, harness cô lập, lifecycle |
| G1 | [Gate 1](plan/gate-1-implementation-plan.md) | Semantic metadata, hợp đồng ý định, source/version, precision |
| G2 | [Gate 2](plan/gate-2-implementation-plan.md) | Context và clarification trước dispatch, follow-up/reload |
| G3 | [Gate 3](plan/gate-3-implementation-plan.md) | Budget, deadline, retry/probe, approval/resume và cancellation |
| G4 | [Gate 4](plan/gate-4-implementation-plan.md) | Planner, verification, facts và completion mọi đường xử lý |
| G5 | [Gate 5](plan/gate-5-implementation-plan.md) | Workspace, SavedAnalysis, briefing/KPI/export, projection toàn app |
| G6 | [Gate 6](plan/gate-6-implementation-plan.md) | Regression, ba lượt live, holdout/rubric, UI, tài liệu và candidate review |

Trạng thái duyệt và triển khai được ghi riêng trong từng plan. Gate 5 đã được duyệt; đợt 1 C0–C2 và đợt 2 G1–G2 đã được review Ready. [Handoff đợt 2](reports/gate-5-batch-2-handoff.md) xác nhận R1–R6/R3b đã đóng, sẵn sàng chuyển C3 → C4. Trạng thái batch không chứng minh toàn Gate 5 hoàn tất. Chỉ triển khai gate tiếp theo khi điều kiện đầu vào có report trước làm bằng chứng; `reports/gate-N-report.md` chỉ ghi kết quả thực tế, không dựng report DONE từ plan.

G2 phải bảo vệ context/conversation/replay mà nó đọc bằng quyền hiện tại; G5 hợp nhất và kiểm toàn bộ đường persisted-read/export. G1 giữ canonical numeric transport, G3 cấp budget cho probe, G4 mới cấp verification từ bằng chứng. Không có registry BA/Phase trong runtime; dataset chỉ dùng eval.
