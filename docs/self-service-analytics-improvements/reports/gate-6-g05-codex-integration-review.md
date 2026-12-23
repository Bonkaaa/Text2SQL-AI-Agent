# G6-G05 / T5 — Codex review và tích hợp

**APPROVE sau sửa một finding P2.** G05 gốc cần sửa accessible name của nút tài khoản. Codex đã sửa trong cùng phạm vi, chạy kiểm thử và nhận APPROVE từ Sol 6.1 High. Bản tích hợp có manifest mới, chưa đủ điều kiện freeze cuối và chưa Gate 6 PASS.

Run 20261217T040111Z-g05-integration. [Manifest](gate-6-g05-integrated-candidate-manifest.json) · [Index SHA-256](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/evidence-index.json) · [Inventory](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/runtime-inventory.json)

## Finding và quyết định

| Mục | Kết luận và xử lý |
| --- | --- |
| F-G04-02 | Chấp nhận nút disclosure responsive. Browser kiểm lại 36 tổ hợp 6 trang × 3 viewport × 2 theme. Native button giữ toggle, Enter/Space, Tab, preferences và logout. |
| P2 — Label in Name | G05 đưa tên và role vào trong nút desktop nhưng aria-label chỉ có chức năng. Codex bổ sung tên và chuỗi role vào aria-label, cập nhật assertion tiếng Anh và Việt. Sol review lại APPROVE. |
| F-G04-09 | Chấp nhận ba token màu login. Browser đo lại DuckDB 9,83:1 và TPC-H 7,55:1 trong hai theme. 38 mẫu login và 42 mẫu menu không có lỗi theo ngưỡng chữ nhỏ 4,5:1. |
| Initials rỗng | Giữ trong lượt này. Hành vi có sẵn khi tên rỗng hoặc chỉ có khoảng trắng. Nút còn nhãn chức năng và role. Ghi backlog C06 để chuẩn hóa tên và fallback avatar. |
| h-screen / h-dvh | Giữ sizing có sẵn. Ghi backlog C06 kiểm mobile có thanh trình duyệt thay đổi visual viewport. Chrome viewport cố định chưa chứng minh trường hợp này. |

[Review hai vòng](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/review-rounds.md) · [Sửa nhãn truy cập của Codex](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/codex-accessible-name-fix.patch)

Finding nhãn dựa trên yêu cầu accessible name chứa chữ hiển thị của control trong [WCAG SC 2.5.3](https://www.w3.org/WAI/WCAG22/Understanding/label-in-name.html). Handoff yêu cầu giữ thuộc tính aria-label và disclosure, không khóa giá trị nhãn.

## Phạm vi và bảo toàn

- Đối chiếu 534 mục runtime đầu vào C06 cho thấy đúng bốn file G05 đổi. Baseline và post-edit hashes khớp trước khi Codex sửa. Sau tích hợp vẫn chỉ bốn file runtime này đổi. [Xác minh đầu vào](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/handoff-verification.json) · [Diff thuần so với C06](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/integrated-vs-c06.patch).
- Warehouse, manifest C06, package.json, package-lock.json và requirements.txt giữ hash. Nội dung trước mục G05 trong checklist giữ nguyên byte.
- Index G05 41/41 mục khớp, gồm report và checklist. Không nối thêm checklist trong lượt này vì file đó nằm trong index bàn giao G05. Trạng thái tích hợp ghi riêng tại báo cáo và manifest này.
- G05 không cung cấp snapshot toàn bộ file ngoài runtime từ trước khi làm. Vì vậy, không khẳng định tuyệt đối mọi file ngoài runtime đều không đổi. Các nhóm report/evidence và graph output được kiểm theo bằng chứng bàn giao.
- Không reset, clean, stash hoặc commit. Raw evidence G05 và manifest C06 giữ nguyên.

## Kiểm chứng của Codex

- Type-check, 47 file / 261 test frontend, production build đều exit 0. [Lệnh và logs](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/logs/).
- Browser chạy lại trên source tích hợp, backend/frontend riêng tại 18105/13025, tài khoản tổng hợp, Chrome headless/CDP.
- 36/36 nút account hiện trong viewport cố định và nhãn chứa tên/role. Keyboard, mở/đóng, preferences, sidebar collapsed và logout đạt. Không có console/page error. [Tổng hợp](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/browser-verification-summary.json).
- [Browser raw](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/logs/after-browser.json) · [Contrast raw](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/logs/contrast-after.json) · [Ảnh](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/screenshots/after/).
- Contrast dùng computed CSS và alpha compositing của nền tổ tiên, không raster-sample gradient. Không tuyên bố toàn bộ giao diện đạt WCAG.
- Báo cáo G05 gốc ghi DuckDB dark trước sửa 10,17:1, raw contrast-before.json ghi 10,32:1. Tính lại từ hex làm tròn được khoảng 10,33:1. Kết luận màu sau sửa không đổi. [Tính lại](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/contrast-recalculation.json).
- Browser lần đầu dừng do harness review chưa tạo thư mục screenshot. Đã tạo thư mục và chạy lại thành công. Giữ log lỗi và script lần đầu. Đây là lỗi harness review, không phải lỗi sản phẩm.
- Ruff, diff check và Graphify thành công. Helper riêng đã dừng. [Hậu kiểm](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/environment-postcheck.json).

## Candidate và phần còn lại

Runtime SHA-256 mới c21113f9538f4030f6eb1bbb75a2c23dad7c4c4af42c7b13e09fd7f30a56374e, 534 mục, HEAD 82573df39bda285f69027b8fe76e79da55f70290. G05 đã tích hợp vào working tree sau sửa nhãn. Approval C06 trước là lịch sử đầu vào.

Docker daemon không kết nối được. Full Linux/container của candidate này **BLOCKED**. Container C05 **UNKNOWN**, không start/stop/rebuild C05. Các helper dùng storage và port riêng đã dừng.

Chưa chạy C03, G03, G06, C07, live acceptance hoặc holdout. Trước freeze cuối cần xử lý/đối chiếu lỗi Linux còn mở và kiểm định trên candidate cuối. Sau đó mới điều phối acceptance theo kế hoạch. Gate 6 chưa PASS.
