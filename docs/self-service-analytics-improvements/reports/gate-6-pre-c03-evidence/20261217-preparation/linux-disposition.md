# Đối chiếu lỗi Linux

So sánh 13 ID với baseline C06 cho thấy không có ID mới. Full suite vẫn exit 1 và có một teardown error. Review độc lập đã kiểm tra nguyên nhân theo nhóm sau.

| Nhóm | Số lỗi | Nguyên nhân và ảnh hưởng |
| --- | ---: | --- |
| Graph settings mock | 1 | Fixture thiếu max_analysis_tasks. Wrapper và kiểm thử graph hiện hành đạt. |
| Planner | 1 | Test kỳ vọng AnalysisPlan tại provider, hiện provider nhận PlanDraft. Gate 4 kiểm contract mới. |
| Synthesis | 2 | Test kỳ vọng layout cũ và KPI từ dòng đầu của dữ liệu nhiều nhóm. Gate 4 kiểm cấm fallback thiếu fact_id. |
| RBAC benchmark | 1 | Các assertion quyền đạt, mock vẫn đòi gọi diagnostic dù policy từ chối trước. |
| Benchmark CLI | 6 | Mock thiếu headers và response tạo conversation. CLI cũ còn lỗi xử lý exception khi tạo chat. C03 dùng self_service_runner và worker riêng, có xử lý exception. |
| Supervisor | 1 và 1 teardown | Fixture thiếu intent_draft và thiếu stub cho truy cập provenance. Gate 2 kiểm preflight hợp lệ. |
| Trace ownership | 1 | Fixture thiếu SQL provenance. Gate 5 kiểm fail-closed cho trace thiếu provenance và role downgrade. |

Các lỗi này được giữ trong báo cáo. Chưa sửa các test và CLI cũ. Chúng không được tính là pass và cần theo dõi riêng. Lỗi staging thiếu demo file chỉ xuất hiện ở lượt đầu, đã sửa staging và chạy lại.
