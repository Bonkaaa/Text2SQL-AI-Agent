# Rà soát Astra 6.3 High

Astra rà soát tĩnh code và đối chiếu inventory C06. Hai lỗi ưu tiên cao là TTL không được kiểm lại khi claim và attempt ID được đối chiếu với chính giá trị vừa đọc. Rà soát cũng phát hiện các đường khôi phục chat, KPI, nhãn kỳ, HTML và kết nối DuckDB cần kiểm tra thêm.

Tác nhân chính sửa các đường này và chạy kiểm thử độc lập. [Báo cáo](../../gate-6-c06-review-fix-report.md) phân biệt test thực, fixture và các giới hạn. Astra không chạy acceptance và không chỉnh code.
