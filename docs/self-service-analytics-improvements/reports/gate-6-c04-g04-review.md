# G6-C04 — Codex đối chiếu G04

Run C04 `20261216T141000Z-c04`; G04 được kiểm `20261216T131935Z-g04`. Đây là đối chiếu artifact và các phép kiểm kỹ thuật cô lập, không phải một vòng chạy UI hoặc narrative mới. Không sửa [báo cáo G04](gate-6-ui-review.md), verdict, screenshot, export hay log gốc.

[Input verification](gate-6-c04-evidence/20261216T141000Z-c04/input-verification.json) xác nhận **105/105** entry khớp SHA-256 và kích thước; mọi link local trong báo cáo tồn tại. Tự đếm các dòng verdict được **29 PASS / 7 FAIL / 6 BLOCKED**, tổng 42. Manifest C05 khớp SHA bàn giao, source Python trong image khớp checkout. Hash đúng xác nhận tính toàn vẹn artifact, không tự chứng minh assertion trong artifact đúng.

## Findings

Mức độ dưới đây là triage Codex cho tác động đã thấy; không ghi đè mức độ Gemini. `Xác nhận artifact` nghĩa là đã đọc log/export/ảnh gốc, không phải đã hỏi lại LLM. Không có lần chạy provider mới trong C04.

| Finding | Kết quả đối chiếu | Mức Gemini → Codex / tác động | Gate và package đề nghị sau C04 |
| --- | --- | --- | --- |
| F-G04-01 | **Xác nhận**: `phase3b-details.json` ghi hai HTTP403; `phase3-sql-resp-a11y.json` và ảnh `sql-rbac-blocked-1440-light.png` hiện lỗi mạng. Source `sql/page.tsx` catch chung tại execute/decide; locale `sql.requestError` khớp ảnh. Probe C04 PII có **0 dispatch**, enforcement vẫn hoạt động. | High → **Medium**: hướng dẫn phục hồi sai, chưa có bằng chứng bypass hoặc lộ PII. | G5 API/UI error contract; **C06**. |
| F-G04-02 | **Xác nhận artifact/source**: `mobile_sidebar_check.acctBtnVisible=false`, `signOutVisibleCount=0`; `AppSidebar.tsx` ẩn menu theo breakpoint. Chưa chạy trình duyệt mới. Đường quay về workspace vẫn được report nêu. | High → **Medium**: cản đăng xuất/chuyển account trên mobile ở các route đó; không phải bằng chứng account isolation thất bại. | G5; **C06 triage**, có thể giao **G05** thay đổi hiển thị hữu hạn sau khi chốt focus/menu behavior. |
| F-G04-03 | **Xác nhận lỗi trong 3 capture**, gồm ảnh `chart-timeseries-gap-1440-light.png`, logs phase2/2b/3. Chưa tái hiện bằng một lượt NL/provider mới; chưa đủ evidence xác định chính xác draft/validator nào gây lỗi. Không suy rằng mọi truy vấn time-series đều hỏng. | High → **High** cho ba workflow cốt lõi đã bị chặn; root cause còn cần điều tra. | G1/G2 period/intent và G5 error recovery; **C06**. Không sửa semantic trong C04. |
| F-G04-04 | **Xác nhận trình bày** từ capture và `g04-ranking-export.csv`: chuỗi Decimal export dùng dấu chấm, card có badge `currency`; `ScopedKpiCard` dùng unit trực tiếp. Chưa có oracle/narrative acceptance để kết luận số bị sai. | Medium → **Medium**: nhãn đơn vị/locale không thống nhất. | G5 formatting contract; **C06**; chỉ mở G4 nếu điều tra thấy lineage/precision sai. |
| F-G04-05 | **Tái hiện deterministic trên app thật**: `probe-expiry-wire.json` của Windows và Linux đều không có offset. `/sql` gọi `new Date(expires_at).toLocaleTimeString()`. Ảnh G04 hiển thị `1:49:57 PM`, lệch phần giờ local. Server expire probe vẫn trả EXPIRED và **0 dispatch**. | Medium → **Medium**: wire UTC/local gây hiểu nhầm thời hạn, chưa chứng minh bypass TTL server. | G3 API timestamp + G5 rendering; **C06**. |
| F-G04-06 | **Xác nhận artifact** phần thông báo tiếng Anh/định danh kỹ thuật. Từ chối snapshot metric theo kỳ lịch sử có thể đúng về semantics; lỗi đã chứng minh ở thông điệp hướng nghiệp vụ. | Medium → **Medium**. | G5 localization/error contract; **C06**. Không mặc nhiên quy thành lỗi tính metric G1. |
| F-G04-07 | **Xác nhận lệch thông điệp**: capture có cảnh báo giới hạn trong khi CSV ghi `Rows exported,5`, `Total rows,5`, `Truncated,no`, `Limitations,` rỗng. `LIMIT` không tự chứng minh có mất nhóm. Chưa chứng minh nguồn thật đã bị cắt. | Medium → **Medium**: cảnh báo và export không nhất quán. | G5 coverage/limit UI-export binding; **C06**; G4 nếu metadata nguồn sai. |
| F-G04-08 | **Xác nhận biểu hiện** card thiếu nhãn kỳ/delta trong hai capture. Chưa đủ evidence độc lập để chứng minh fact đầu tiên là sai hoặc delta nào phải được chấm đúng. Không chuyển các PARTIAL này thành quality PASS. | Medium → **Medium**: thiếu ngữ cảnh so sánh có thể khiến đọc nhầm KPI. | G5 KPI selection/context; **C06**, truy G4 lineage nếu cần. |
| F-G04-09 | **Xác nhận phép đo artifact**: `contrast-measurements.json`/summary có 3.19 và 4.07 trên panel login tối. Không đo lại trình duyệt; giữ yêu cầu contrast của plan, không tự đổi threshold. | Low → **Low**. | G5 token màu; **G05** sau triage. |
| F-G04-10 | **Xác nhận export** `g04-ranking-export.html` có `lang="en"`, nhãn Summary/Limitations tiếng Anh. Phần gộp next-checks chỉ xác nhận từ capture, chưa có root cause riêng. | Low → **Low**. | HTML export API thuộc **C06/G5**; **G05** chỉ xử lý nhãn/trình bày đã giao rõ, không tự đổi API language contract. |

## Sáu ca BLOCKED

| Ca G04 | Evidence C04 bổ sung | Trạng thái UI còn lại |
| --- | --- | --- |
| STATE-RESTRICTED | Hạ role trong SQLite fixture riêng, dùng JWT Admin cũ; tests kiểm saved/chat/history/SQL-run/trace/replay/export không lộ canary. | **Vẫn BLOCKED trong G04**; C04 là ASGI/fixture, không phải ảnh UI mới. |
| STATE-LEGACY | Projection tests từ chối payload legacy thiếu lineage, không đoán an toàn bằng nội dung. | Vẫn BLOCKED cho UI legacy; API fixture coverage được ghi riêng. |
| STATE-STALE | Các test riêng thay byte/WAL/connector/catalog hoặc bỏ provenance; counter xác nhận không dispatch ở đường invalidation. | Không thay warehouse C05; UI stale vẫn BLOCKED. |
| STATE-EXPIRED | Timestamp fixture riêng được đưa về quá hạn; ba concurrent decisions và replay đều EXPIRED, 0 dispatch. Wire timezone **FAIL** riêng. | Không đổi clock/TTL C05; UI expired vẫn BLOCKED. |
| Save/export server 5xx | Test persistence commit failure có lỗi hiển thị và không reexecute; malformed export/lineage bị từ chối. Đây không phải lỗi mạng 5xx save/export trên browser. | UI recovery cho save/export5xx **chưa đủ evidence**, giữ BLOCKED. |
| CHART-GAP | Ba capture lỗi period được xác nhận; cấu hình `connectNulls` không thay cho kết quả live. | Vẫn BLOCKED bởi F-G04-03. |

Ảnh pending 360px cho thấy nút tiếp tục/hủy truy cập được sau cuộn dọc. Raw measurement có button top=1001 và chỉ assert `inViewportHorizontal`; không dùng nó chứng minh nút luôn nằm trong viewport ban đầu. Mục zoom G04 dùng giả lập viewport720×450/DPR2; đó không tự chứng minh đã thao tác browser zoom200%. Hai giới hạn này cần kiểm UI đúng thao tác sau sửa, không sửa verdict G04 gốc trong lượt C04.

Các artifact được dẫn ở trên nằm trong [index G04 gốc](gate-6-g04-evidence/20261216T131935Z-g04/evidence-index.json); hash đối chiếu độc lập nằm trong input-verification C04. Kiểm mới có [matrix assertions/cases](gate-6-c04-evidence/20261216T141000Z-c04/requirement-matrix.json), raw XML/logs và counters riêng. Chưa thực hiện G05/C06 hoặc C03.
