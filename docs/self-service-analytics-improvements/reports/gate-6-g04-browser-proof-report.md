# Gate 6 G6-G04 Browser Evidence Supplement Report

> **Run ID:** `20261218T033051Z-g04-proof`  
> **Mục tiêu:** Bổ sung bằng chứng trình duyệt cho 6 trạng thái từng `BLOCKED`, đối chiếu các bản sửa `C06` / `G05` trên candidate tích hợp hiện hành (`c21113f9...`) và rà lại bằng chứng zoom 200% cùng hiển thị phê duyệt HITL trên mobile để chuẩn bị cho Codex tích hợp trước `G6-C03`.  
> **Trạng thái tuyên bố:** Chỉ ghi nhận kết quả kiểm tra trình duyệt bổ sung trong sandbox cô lập; **không** tự tuyên bố `READY_FOR_C03` hay `Gate 6 PASS`.

---

## 1. Xác minh Candidate & Môi trường Cô lập (Candidate Fingerprint & Sandbox)

Toàn bộ phiên kiểm bổ sung được thực hiện trên bản sao cô lập từ checkout hiện tại, không đụng vào stack C05 (`g6-c05-20261216-123547-clean`, ports `18086`/`13006`), không sửa mã nguồn sản phẩm, dataset, oracle hay hồ sơ lịch sử (`20261216T131935Z-g04/`, [gate-6-ui-review.md](gate-6-ui-review.md)).

| Thành phần | Giá trị xác minh thực tế | Nguồn / Bằng chứng |
| --- | --- | --- |
| **Runtime SHA-256** | `c21113f9538f4030f6eb1bbb75a2c23dad7c4c4af42c7b13e09fd7f30a56374e` (`534` entries) | [candidate-fingerprint.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/candidate-fingerprint.json) |
| **Git HEAD / Branch** | `82573df39bda285f69027b8fe76e79da55f70290` (`codex/chat-first-baseline`) | Khớp 100% với [gate-6-g05-integrated-candidate-manifest.json](gate-6-g05-integrated-candidate-manifest.json) |
| **Warehouse (`data/tpch.duckdb`) SHA-256** | `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3` | Bản sao tách biệt trong `%TEMP%\querypilot-g04-proof-20261218T033051Z-g04-proof\backend\tpch.duckdb` |
| **Server cô lập** | FastAPI `uvicorn` (`127.0.0.1:18116`, `APP_ENV=testing`, `HITL_ROWS_THRESHOLD=0`, offline dummy `GEMINI_API_KEY`) + Next.js production `next start` (`127.0.0.1:13036`) | [isolated-next-build.log](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/logs/isolated-next-build.log) |
| **Trình duyệt & Điều khiển** | Google Chrome `159.0.8154.107` (headless real browser via CDP `9256` & profile zoom `9257`, timezone `Asia/Bangkok`) | [browser-proof-results.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/browser-proof-results.json) |
| **Tài khoản tổng hợp** | 4 synthetic accounts cục bộ (`proof-analyst`, `proof-admin`, `proof-downgraded`, `proof-exporter`), không lộ secret trong repo | Chỉ lưu thông tin đăng nhập tạm ngoài repo trong `%TEMP%` |
| **Network & Provider Guarantee** | `147` API requests tới `127.0.0.1:18116`, **`0` request ra ngoài (`external_events: 0`)**, **`0` lần gọi `/api/v1/query/ask`** | [network-trace.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/traces/network-trace.json) |

**Nguồn dữ liệu fixture cô lập & giới hạn:** Các hội thoại và bản chụp (`9` hội thoại, `6` bản phân tích đã lưu, `2` pending approvals) được dựng từ truy vấn SQL chỉ đọc thực trên bản sao `tpch.duckdb`, kiểm tra bằng các Pydantic schema sản phẩm (`QueryResponse`, `AnalysisContext`, `AnalysisVerification`, `SavedAnalysisSnapshot`) và hàm `project_stored_payload_for_user` / `_verified_export_entries` trước khi ghi vào SQLite cô lập (`app.db`, `pending_approvals.sqlite`). Do đó, phần **sinh truy vấn / intent draft từ LLM live** (đặc biệt `F-G04-03` & time-series NL live) **không chạy trong phiên này** và vẫn thuộc phạm vi `G6-C03` xác minh.

---

## 2. Tóm tắt Đối chiếu Tổng thể & Chỉ số Cập nhật

Từ baseline G04 gốc trên `g6-c05` (**`29 PASS · 7 FAIL · 6 BLOCKED` = `42` case**):

| Nhóm trạng thái | Số lượng gốc (C05) | Kết quả sau đối chiếu C06 / G05 & Browser Proof `20261218T033051Z-g04-proof` trên `c21113f9...` |
| --- | :---: | --- |
| **29 case `PASS` gốc** | 29 | **`29` case giữ kết quả hợp lệ**: `G04-STATE-ANSWER` (`F-G04-07`), `G04-STATE-INSUFFICIENT` (`F-G04-06`), `G04-CHART-POLARITY` (`F-G04-08`) đã xác minh phần sửa UI mới qua fixture; **`1` lưu ý mới (`F-G04-12`)**: export CSV vẫn giữ nhãn tiêu đề tiếng Anh ngay cả khi `locale=vi` (`_csv_export` chưa nhận `locale`); **`26` case khác** tái áp dụng từ C05/G05 (với phần live LLM thuộc trách nhiệm kiểm định chất lượng của `G6-C03`). |
| **6 case `BLOCKED` gốc** | 6 | **Tất cả `6 / 6` đã có bằng chứng Chrome thực tế**: `3 PASS` (`G04-STATE-RESTRICTED`, `G04-STATE-LEGACY`, `G04-CHART-TIMESERIES-GAP` trên dữ liệu fixture), `1 PASS` trên kịch bản thu hồi quyền server (`G04-STATE-EXPORT-ERR`: HTTP `403` -> alert `Thử xuất lại` -> HTTP `200`), **`2 FAIL`** vì lỗi sản phẩm mới phát hiện ở luồng Analyst không có SQL (`F-G04-11`: `G04-STATE-STALE` HITL resume trên `/workspace` và `G04-STATE-EXPIRED` trên `/workspace`; riêng `/sql EXPIRED` và banner scope `source_trusted=false` đạt `PASS`). |
| **7 case `FAIL` gốc (`F-G04-01..10`)** | 7 | **`5` `PASS` hoàn toàn** (`G04-STATE-PENDING`/`F-G04-05`, `G04-STATE-ERROR-SQL`/`F-G04-01`, `G04-RESP-360-LIGHT` & `G04-RESP-360-DARK`/`F-G04-02`, `G04-CONTRAST-LOGIN`/`F-G04-09`), **`1 PARTIAL / PASS_WITH_FINDING`** (`G04-CHART-PRECISION`/`F-G04-04`: KPI/Table đã sửa chuẩn, nhưng trục Y `ChartView` vẫn render số kiểu Mỹ & `AnalysisScopeBar` giữ `· currency` -> `F-G04-13`), **`1 DEFERRED_TO_C03`** (`G04-STATE-ERROR-CHAT`/`F-G04-03`: sửa ở C06 bằng deterministic unit tests, khả năng LLM live sinh chuỗi thời gian để `G6-C03` xác minh). |

*(Cộng hợp 42 case trong bảng đối chiếu Mục 4 theo trạng thái UI mới nhất trên candidate `c21113f9...` với dữ liệu fixture cô lập cho phần hiếm/LLM-disabled: **`38 PASS`** [trong đó phần export thuộc `G04-WF-SAVE-PIN-RERUN` đạt trên UI/HTML/server nhưng còn lưu ý `F-G04-12` ở tiêu đề CSV `locale=vi`, và các luồng chat live kế thừa C05/G05 thuộc phạm vi kiểm chất lượng LLM của `G6-C03`], **`2 FAIL`** [`G04-STATE-STALE` HITL resume Analyst trên workspace, `G04-STATE-EXPIRED` workspace turn body Analyst dù `/sql` `PASS`], **`1 PARTIAL`** [`G04-CHART-PRECISION` lỗi trục Y Chart `F-G04-13`], **`1 DEFERRED_TO_C03`** [`G04-STATE-ERROR-CHAT` time-series live NL]. Chi tiết từng dòng ở Mục 4.)*

---

## 3. Bằng chứng 6 Trạng thái Bổ sung (`BLOCKED` -> Đã kiểm Trình duyệt)

### 3.1. `G04-STATE-RESTRICTED` — Đọc dữ liệu PII sau khi hạ quyền (`Admin` -> `Analyst`) -> **`PASS`**
- **Cơ chế tái hiện cô lập:** Tài khoản `proof-downgraded` sở hữu hội thoại `sess_g04_restricted` và bản chụp ghim `sa_g04_restricted` truy vấn cột PII (`SELECT c_custkey, c_name, c_phone, c_acctbal FROM customer ...`), sau đó cập nhật `users.role = 'Analyst'` trong `app.db` cô lập trước khi đăng nhập qua `/login`.
- **Quan sát thực tế trên 4 màn hình:**
  1. `/workspace`: Cả tiêu đề hội thoại lẫn nội dung lượt đều bị redaction ngay từ backend (`Kết quả của lượt phân tích này chứa thông tin vượt quyền truy cập hiện tại của bạn...`), `AnalysisScopeBar` hiện `"Thông tin phạm vi được ẩn theo quyền truy cập hiện tại của bạn."`, `VerificationSummary` hiện `"Bị giới hạn theo quyền"` + `UNAUTHORIZED_ACCESS`, `0` dòng PII (`c_phone`, `c_acctbal`, `Customer#`) lọt ra DOM. *(Lưu ý UX nhỏ: 3 nút follow-up `Đổi kỳ`/`Lọc thêm`/`Phân rã theo khu vực` vẫn hiển thị bên dưới thẻ `VerificationSummary`, khi bấm chỉ mở lượt mới theo quyền Analyst hiện tại).*
  2. `/analyses`: Mục danh sách hiển thị tiêu đề bị khóa `"Kết quả bị giới hạn theo quyền hiện tại"` + badge `"Bị giới hạn"`.
  3. `/analyses/sa_g04_restricted`: Khối khóa + lý do `UNAUTHORIZED_ACCESS`, toàn bộ nút xuất (`Tải báo cáo HTML`, `Bảng CSV`) bị vô hiệu hóa (`export_buttons_disabled_or_hidden: true`), gọi trực tiếp endpoint `/export` trả `403`.
  4. `/overview`: Thẻ ghim hiển thị tiêu đề hạn chế + `"Chỉ số trong bản chụp này bị ẩn theo quyền hiện tại của bạn."`, `0` số liệu rò rỉ.
- **Bằng chứng:** [g04-state-restricted-ws-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-restricted-ws-1440-light.png) · [g04-state-restricted-ws-1440-dark.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-restricted-ws-1440-dark.png) · [g04-state-restricted-analyses-list-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-restricted-analyses-list-1440-light.png) · [g04-state-restricted-detail-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-restricted-detail-1440-light.png) · [g04-state-restricted-overview-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-restricted-overview-1440-light.png)

### 3.2. `G04-STATE-LEGACY` — Dữ liệu cũ trước G4 (`analysis_context=null`, `verification=null`) -> **`PASS`**
- **Cơ chế tái hiện:** Dựng `sess_g04_legacy` và `sa_g04_legacy` theo cấu trúc `QueryResponse` phẳng cổ điển (có `sql` đọc chuẩn non-PII + `data` + `columns`, không có `analysis_context`, `verification`, `response_package`).
- **Quan sát thực tế:**
  - `AnalysisScopeBar` hiển thị `"Chưa có siêu dữ liệu phạm vi có cấu trúc cho kết quả này."`.
  - `VerificationSummary` hiển thị nhãn `"Kết quả cũ chưa có bằng chứng"` kèm ghi chú `"Lượt phân tích cũ chưa có bằng chứng kiểm chứng tất định nên không được gắn nhãn đã kiểm chứng."` (không gán nhầm nhãn `"Đã kiểm chứng"`).
  - Bảng số liệu vẫn hiển thị chuẩn với định dạng Việt (`3.144.243.655,7244`).
- **Bằng chứng:** [g04-state-legacy-ws-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-legacy-ws-1440-light.png) · [g04-state-legacy-ws-1440-dark.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-legacy-ws-1440-dark.png) · [sa-legacy-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/sa-legacy-1440-light.png) · [sa-legacy-1440-dark.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/sa-legacy-1440-dark.png)

### 3.3. `G04-STATE-STALE` — Hai luồng Stale Scope & Stale HITL Resume -> **Scope Banner `PASS` · Workspace HITL Resume `FAIL` (`F-G04-11`)**
- **Phần A (`PASS` — Scope / Untrusted Banner trên `/workspace` & `/analyses/[id]`):** Với `source_trusted=false`, `source_untrusted_reason="duckdb_source_snapshot_changed"` và `dropped_reference_notice`, `AnalysisScopeBar` hiển thị khung cảnh báo vàng `"Bản chụp nguồn chưa được xác thực ổn định: duckdb_source_snapshot_changed"` cùng thông báo đặt lại tham chiếu rõ ràng trên cả `/workspace` và `/analyses/sa_g04_stale_scope` (`Light` & `Dark`).
- **Phần B (`FAIL` — Analyst bấm `Tiếp tục` trên HITL có `source_identity.snapshot_fingerprint` cũ):**
  - Backend `_validate_approval_resume_snapshot` **chặn fail-closed chính xác** với log `Approval preflight rejected reason=source_snapshot_mismatch` và lưu `ERROR` + `final_answer="Yêu cầu phê duyệt đã hết hiệu lực do nguồn dữ liệu hoặc phiên bản chỉ số không còn hợp lệ (source_snapshot_mismatch). Vui lòng gửi câu hỏi mới."` vào `app.db` (`0` truy vấn warehouse được gửi).
  - **Lỗi sản phẩm (`F-G04-11`):** Ngay sau khi `approve_query` gọi `project_query_response_for_user` trả về UI cho tài khoản **Analyst**, lượt `ERROR` không có `sql` (`sqls == []`) bị `check_payload_projection_access` (`src/utils/response_projection.py:588`) chặn thành `LEGACY_UNVERIFIED_PROVENANCE`, làm UI **ghi đè thông điệp hướng dẫn `source_snapshot_mismatch` thành `"Không thể hoàn thành truy vấn. Kết quả của lượt phân tích này chứa thông tin vượt quyền truy cập hiện tại của bạn và đã được ẩn theo chính sách phân quyền."`** (và đồng thời ẩn cả câu hỏi người dùng). Kiểm chứng đối chứng trực tiếp trên payload SQLite xác nhận cùng payload đó trả `(False, 'LEGACY_UNVERIFIED_PROVENANCE')` với `Analyst` nhưng `(True, None)` với `Admin`.
- **Bằng chứng:** [g04-state-stale-scope-ws-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-stale-scope-ws-1440-light.png) · [sa-stale-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/sa-stale-1440-light.png) · [g04-state-stale-hitl-pending-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-stale-hitl-pending-1440-light.png) · [g04-state-stale-hitl-invalidated-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-stale-hitl-invalidated-1440-light.png) · [isolated-backend.log](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/logs/isolated-backend.log)

### 3.4. `G04-STATE-EXPIRED` — Approval hết hạn trên `/sql` & `/workspace` -> **`/sql PASS` · `/workspace EXPIRED FAIL` (`F-G04-11`)**
- **Trên `/sql` (`PASS`):** Tạo `SQLRun` thật (`SELECT l_orderkey FROM lineitem LIMIT 1`) đạt `PENDING_APPROVAL`, lùi `sql_runs.expires_at` về quá khứ 10 phút theo định dạng SQLite của SQLAlchemy rồi mở `/sql?active=<id>`. Backend chuyển trạng thái sang `EXPIRED` (`error_code="APPROVAL_EXPIRED"`), ẩn nút `Tiếp tục`, và UI hiển thị `"APPROVAL_EXPIRED — Thời hạn xác nhận đã hết. Hãy chạy lại truy vấn để tạo lượt mới."` (`Light` & `Dark`).
- **Trên `/workspace` (`FAIL` do cùng lỗi `F-G04-11`):** Khi mở hội thoại `sess_g04_expired_ws` có `PendingApproval` quá hạn (`created_at` > `900s`), `active_turn` chuyển trạng thái sang `EXPIRED` đúng (UI hiện banner `"Đã hết hạn"` + `"Hãy gửi câu hỏi mới để hệ thống ước tính lại."` và không còn nút phê duyệt), **nhưng** phần thân tin nhắn và câu hỏi gốc lại bị `project_stored_payload_for_user` (`LEGACY_UNVERIFIED_PROVENANCE`) che bằng thông báo vượt quyền truy cập vì turn `EXPIRED` chưa có `sql`.
- **Bằng chứng:** [g04-state-expired-sql-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-expired-sql-1440-light.png) · [g04-state-expired-sql-1440-dark.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-expired-sql-1440-dark.png) · [g04-state-expired-ws-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-expired-ws-1440-light.png) · [g04-state-expired-ws-1440-dark.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-expired-ws-1440-dark.png)

### 3.5. `G04-STATE-EXPORT-ERR` — Lỗi máy chủ khi Export & Khôi phục bằng `Thử xuất lại` -> **`PASS`**
- **Cơ chế tái hiện thật không mock network:** Tài khoản `proof-exporter` (`Admin`) mở `/analyses/sa_g04_export_err` (các nút `Tải báo cáo HTML` và `Bảng CSV` khả dụng). Ngay trước khi bấm `Tải báo cáo HTML`, cập nhật quyền tài khoản trên `app.db` cô lập thành `Analyst` -> trình duyệt gửi `GET /api/v1/analyses/sa_g04_export_err/export?format=html&locale=vi` thật và nhận HTTP `403`.
- **Quan sát thực tế:** UI hiển thị `[role="alert"]` đỏ (`"Kết quả bị giới hạn theo quyền hiện tại."`) cùng nút `"Thử xuất lại"` trên cả `1440 Light`, `1440 Dark` và `360 Light` (`0` tràn ngang). Sau khi khôi phục quyền `Admin` và bấm `"Thử xuất lại"`, request thứ hai trả HTTP `200`, tải tệp HTML thành công (`1837 B`) và tự động xóa banner lỗi. *(Lưu ý phạm vi: kịch bản kiểm lỗi `403` từ backend thật; lỗi `500` đột xuất phía server không được tiêm vào code sản phẩm).*
- **Bằng chứng:** [g04-state-export-err-before-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-export-err-before-1440-light.png) · [g04-state-export-err-403-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-export-err-403-1440-light.png) · [g04-state-export-err-403-1440-dark.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-export-err-403-360-light.png) · [g04-state-export-err-recovered-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-export-err-recovered-1440-light.png)

### 3.6. `G04-CHART-TIMESERIES-GAP` — Không nối điểm qua khoảng trống thời gian (`Line` & `Area`) + Fallback Table -> **`PASS` *(dữ liệu fixture)***
- **Cơ chế tái hiện:** Dựng fixture dữ liệu TPC-H thật cho 5 tháng rời rạc năm 1995 (`1995-01`, `1995-02`, `1995-05`, `1995-06`, `1995-08`; thiếu `03`, `04`, `07`), `period.grain="month"`, `dimensions=[]`.
- **Quan sát thực tế sau khi Recharts hoàn tất animation (`2.0s`):**
  - **Line Chart (`/workspace` & `/analyses/sa_g04_timeseries`):** `data-chart-gap-count="3"`, SVG `path.recharts-line-curve` có **3 phân đoạn `M` tách rời** (`segment_counts: [3]`, `dot_count: 5`): nối `01 -> 02`, **ngắt trắng qua `03`–`04`**, nối `05 -> 06`, **ngắt qua `07`**, điểm đơn `08`. Kiểm tra tốt trên `1440 Light`, `1440 Dark` và `360 Light`.
  - **Area Chart (`/workspace`):** Chuyển chế độ sang `Biểu đồ diện tích`, giữ nguyên `data-chart-gap-count="3"`, `segment_counts: [3]`, phần tô màu chỉ phủ 2 đoạn `01`–`02` và `05`–`06`, không kéo dải qua khoảng trống `03`–`04` hay `07`.
  - **Fallback Table (`G04-CHART-FALLBACK`):** Mở `<details> Bảng dữ liệu của biểu đồ` trên `/analyses/sa_g04_timeseries` xác nhận đúng 5 dòng dữ liệu gốc (`row_count: 5`), **không** chèn dòng giả giá trị `0` cho các tháng thiếu.
  - **Giới hạn ghi rõ:** Việc kiểm tra ở đây xác nhận tầng hiển thị `ChartView`/`insertTimeSeriesGaps` trên fixture; **khả năng LLM live ở backend sinh SQL chuỗi thời gian đa kỳ và `AnalysisContext` tương ứng sau sửa `F-G04-03` được chuyển sang `G6-C03`**.
  - *(Ghi nhận thêm `F-G04-13`: trục Y biểu đồ và bảng fallback vẫn hiển thị `280,000,000` / `260320364.7229` chưa đồng bộ hoàn toàn dấu phân tách Việt `,`/`.` như bảng chính `DataTableView`).*
- **Bằng chứng:** [g04-chart-timeseries-gap-line-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-chart-timeseries-gap-line-1440-light.png) · [g04-chart-timeseries-gap-line-1440-dark.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-chart-timeseries-gap-line-1440-dark.png) · [g04-chart-timeseries-gap-area-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-chart-timeseries-gap-area-1440-light.png) · [g04-chart-timeseries-gap-360-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-chart-timeseries-gap-360-light.png) · [sa-timeseries-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/sa-timeseries-1440-light.png)

---

## 4. Ma trận Đối chiếu Toàn bộ 42 Case (`C05` -> `C06`/`G05` -> `20261218T033051Z-g04-proof`)

Quy ước nguồn chứng cứ:
- **G04-C05**: Evidence lịch sử trên C05 ([20261216T131935Z-g04](gate-6-ui-review.md)) — hợp lệ cho phần không đổi code UI/logic liên quan hoặc làm mốc đối chiếu; các phần phụ thuộc LLM live để `G6-C03` xác nhận trên `c21113f9...`.
- **G05**: Đã xác minh trực tiếp trên `c21113f9...` bởi Codex ([browser-verification-summary.json](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/browser-verification-summary.json)).
- **Proof-G04 (Mới)**: Bằng chứng trình duyệt mới trên `c21113f9...` trong run `20261218T033051Z-g04-proof`.

| Case ID | Verdict G04 gốc (C05) | Thay đổi C06 / G05 liên quan | Evidence Mới & Nguồn Xác minh (`c21113f9...`) | Verdict Cập nhật |
| --- | :---: | --- | --- | :---: |
| `G04-AUTH-01` | `PASS` | G05 sửa `/login` contrast (`login/page.tsx`) & sidebar (`AppSidebar.tsx`) | **Proof-G04 + G05**: Login qua UI sạch ở 4 accounts, `/login` contrast `0` lỗi; tái áp dụng kiểm tra điều hướng Analyst của G04-C05 & G05 | `PASS` |
| `G04-AUTH-02` | `PASS` | Không đổi cơ chế cách ly vai trò | **G04-C05 + Proof-G04**: 4 accounts cô lập dữ liệu trong `app.db`, `Admin` truy cập đúng tài nguyên riêng | `PASS` |
| `G04-AUTH-03` | `PASS` | Không đổi `SavedAnalysis` ownership check | **G04-C05**: Tái áp dụng chứng cứ `404` chéo chủ sở hữu ([auth-admin-cross-owner-404-1440-light.png](gate-6-g04-evidence/20261216T131935Z-g04/screenshots/auth-admin-cross-owner-404-1440-light.png)) | `PASS` |
| `G04-AUTH-04` | `PASS` | Không đổi | **G04-C05 + Proof-G04**: Đổi qua lại giữa `analyst`, `downgraded`, `exporter` sạch `localStorage`/`chats` | `PASS` |
| `G04-STATE-LOADING` | `PASS` | Không đổi `aria-live` stream trace | **G04-C05**: Tái áp dụng (không chạy `/query/ask` live ở phiên proof này) | `PASS` |
| `G04-STATE-ANSWER` | `PASS` *(nhưng có F-G04-04, F-G04-07)* | **C06** tách `LIMIT SQL` vs `Đã cắt` & đồng bộ định dạng bảng preview | **Proof-G04**: [f04-f07-f08-workspace-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/f04-f07-f08-workspace-1440-light.png) & [sa-f04_f10-table-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/sa-f04_f10-table-1440-light.png) hiển thị `650.271.694,38` và `Giới hạn SQL LIMIT 1000` (hết cảnh báo cắt giả) | `PASS` *(F-G04-07 RESOLVED)* |
| `G04-STATE-PARTIAL` | `PASS` | C06 chuẩn hóa nhãn & localization | **G04-C05 + Proof-G04**: Kiểm chứng biến thể `PARTIAL` / `insufficient_data` trên [f06-insufficient-ws-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/f06-insufficient-ws-1440-light.png) | `PASS` |
| `G04-STATE-CLARIFY` | `PASS` | Không đổi UI clarification chips | **G04-C05**: Tái áp dụng (luồng live LLM để `G6-C03`) | `PASS` |
| `G04-STATE-NODATA` | `PASS` | Không đổi | **G04-C05**: Tái áp dụng (luồng live LLM để `G6-C03`) | `PASS` |
| `G04-STATE-INSUFFICIENT` | `PASS` *(nhưng có F-G04-06)* | **C06** bản địa hóa thông báo lỗi `intent.py` | **Proof-G04**: [f06-insufficient-ws-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/f06-insufficient-ws-1440-light.png) hiển thị nhãn Việt `Thiếu dữ liệu`, `Giới hạn kết quả`, `Gợi ý kiểm tra tiếp theo` | `PASS` *(F-G04-06 UI verified; NL live ở C03)* |
| `G04-STATE-PENDING` | **`FAIL`** *(F-G04-05)* | **C06** thêm `+00:00` UTC vào `expires_at` (`sql_runs.py`) | **Proof-G04**: `has_tz_offset=true`, `expected_local_time="11:15:09 AM"` khớp hoàn toàn `Asia/Bangkok` ([f05-sql-pending-expiry-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/f05-sql-pending-expiry-1440-light.png)) | **`PASS`** *(FIXED)* |
| `G04-STATE-REJECTED` | `PASS` | Không đổi | **G04-C05 + C06**: C06 `ui-2` & G04-C05 đều xác nhận `USER_CANCELLED` | `PASS` |
| `G04-STATE-ERROR-SQL` | **`FAIL`** *(F-G04-01)* | **C06** thêm `sqlErrorKey` ánh xạ 403/404/409/422/5xx (`sql/page.tsx`) | **Proof-G04**: Chạy `SELECT c_phone FROM customer LIMIT 1` nhận HTTP `403`, hiện `[role="alert"]`: `"Bạn không có quyền thực hiện yêu cầu này..."` ([f01-sql-real-403-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/f01-sql-real-403-1440-light.png)) | **`PASS`** *(FIXED)* |
| `G04-STATE-ERROR-CHAT` | **`FAIL`** *(F-G04-03)* | **C06** sửa `period_baseline.py` hỗ trợ multi-bucket & bản địa hóa lỗi trong `intent.py` | **C06 deterministic tests**: Đã qua unit test C06; **không chạy LLM live ở phiên G04 này** theo guardrail | **`DEFERRED_TO_C03`** *(xác nhận live LLM trong C03)* |
| `G04-STATE-SAVE-ERR` | `PASS` | Không đổi validation trống tiêu đề | **G04-C05**: Tái áp dụng | `PASS` |
| `G04-WF-SAVE-PIN-RERUN` | `PASS` | C06 giữ nguyên persistence, bổ sung `locale` export | **G04-C05 + Proof-G04**: UI `/analyses/sa_g04_f04_f10` tải lại, ghim và export thực xác nhận hoạt động | `PASS` |
| `G04-WF-DELETED-SRC` | `PASS` | Không đổi bất biến snapshot sau xóa source chat | **G04-C05**: Tái áp dụng | `PASS` |
| `G04-STATE-RESTRICTED` | **`BLOCKED`** | C06 & G05 bổ sung/giữ read projection fail-closed | **Proof-G04**: Kiểm đủ 4 màn hình (`/workspace`, `/analyses`, `/analyses/[id]`, `/overview`) + `/export` `403`, `0` rò rỉ PII | **`PASS`** *(NEW PROOF)* |
| `G04-STATE-LEGACY` | **`BLOCKED`** | C06 giữ nhánh `isLegacy` trên `AnalysisScopeBar` & `VerificationSummary` | **Proof-G04**: Kiểm trên `/workspace` & `/analyses/sa_g04_legacy` (`Light` & `Dark`) | **`PASS`** *(NEW PROOF)* |
| `G04-STATE-STALE` | **`BLOCKED`** | C06 kiểm tra `source_snapshot_mismatch` trên approval resume | **Proof-G04**: Scope `source_trusted=false` `PASS` ([g04-state-stale-scope-ws-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-stale-scope-ws-1440-light.png)); **Analyst bấm `Tiếp tục` HITL stale** bị redaction sai thành vượt quyền truy cập (`F-G04-11`) | **`FAIL`** *(Scope PASS · Analyst HITL F-G04-11)* |
| `G04-STATE-EXPIRED` | **`BLOCKED`** | C06 sửa `/sql` recovery & UTC `expires_at` | **Proof-G04**: `/sql` `EXPIRED` **`PASS`** (`APPROVAL_EXPIRED`); `/workspace` `EXPIRED` hiện đúng badge `"Đã hết hạn"` nhưng thân turn của Analyst bị che bởi `LEGACY_UNVERIFIED_PROVENANCE` (`F-G04-11`) | **`FAIL`** *(/sql PASS · /workspace Analyst F-G04-11)* |
| `G04-STATE-EXPORT-ERR` | **`BLOCKED`** | C06 giữ `retryExport`; bổ sung `locale` HTML export (`F-G04-10`) | **Proof-G04**: Thu hồi quyền -> click `Tải báo cáo HTML` -> HTTP `403` -> alert + `Thử xuất lại` -> cấp lại quyền -> click `Thử xuất lại` -> HTTP `200` | **`PASS`** *(NEW PROOF)* |
| `G04-CHART-RANK` | `PASS` | Không đổi phân loại biểu đồ cột ranking | **G04-C05 + Proof-G04**: Xác nhận dữ liệu phân khúc 1995 & BarChart cấu hình trong `sa_g04_f04_f10` | `PASS` |
| `G04-CHART-CONTRIB-NOPIE` | `PASS` | Không đổi khóa Pie khi có số âm | **G04-C05**: Tái áp dụng | `PASS` |
| `G04-CHART-POLARITY` | `PASS` *(ghi nhận F-G04-08)* | **C06** gắn kết `total_delta` provenance (`analysis-contract.ts`) | **Proof-G04**: Thẻ `late_delivery_rate` (`63,07 percent`) + `total_delta` (`0,15 percent`, `1995 so với 1994`) giữ màu trung tính, không tô xanh tốt | `PASS` *(F-G04-08 đã nối provenance; ghi nhận cách hoạt động multi-task tại Mục 5)* |
| `G04-CHART-TIMESERIES-GAP` | **`BLOCKED`** | **C06** giữ `insertTimeSeriesGaps` (`connectNulls={false}`) | **Proof-G04**: Line & Area `data-chart-gap-count="3"`, 3 đoạn tách rời `M`, 0 nội suy qua tháng `03, 04, 07` (trên fixture; khả năng live LLM để C03) | **`PASS`** *(fixture UI verified)* |
| `G04-CHART-PRECISION` | **`FAIL`** *(F-G04-04)* | **C06** bỏ badge `currency` trong `ScopedKpiCard`, format số theo locale tại `TurnResult`/`DataTableView`/`ScopedKpiCard` | **Proof-G04**: `ScopedKpiCard` bỏ `currency`, hiện `3.144.243.655,72` + `Giá trị gốc`; **tồn đọng `F-G04-13`**: trục Y `ChartView` dùng `formatNumber(v)` thiếu `locale` (`280,000,000`) & `AnalysisScopeBar` giữ `· currency` | **`PARTIAL`** *(KPI/Table PASS · Chart Y-axis residual)* |
| `G04-CHART-FALLBACK` | `PASS` | Không đổi `<details> Bảng dữ liệu của biểu đồ` | **Proof-G04**: Kiểm trực tiếp `<details> Bảng dữ liệu của biểu đồ` trên `sa_g04_timeseries` (`5/5` dòng gốc, không chèn `0`) | `PASS` |
| `G04-RESP-360-LIGHT` | **`FAIL`** *(F-G04-02)* | **G05** thêm nút profile responsive trên mobile ở `AppSidebar.tsx` | **G05 + Proof-G04**: G05 verified `36/36` cells (`after-browser.json`); Proof-G04 xác nhận avatar `PA`/`PE` mở được ở `360px` trên `/sql` & `/analyses/[id]`, `0` tràn ngang (`scrollWidth=360`) | **`PASS`** *(FIXED in G05)* |
| `G04-RESP-360-DARK` | **`FAIL`** *(F-G04-02)* | **G05** sửa `AppSidebar.tsx` | **G05 + Proof-G04**: Xác nhận qua G05 `36/36` cells & Proof-G04 `0` lỗi tràn/contrast | **`PASS`** *(FIXED in G05)* |
| `G04-RESP-768-LIGHT` | `PASS` | Không phá vỡ layout 768px | **G05**: Đã kiểm lại trên `c21113f9...` (`after-browser.json`, `0` tràn) | `PASS` |
| `G04-RESP-768-DARK` | `PASS` | Không phá vỡ layout 768px Dark | **G05**: Đã kiểm lại trên `c21113f9...` (`after-browser.json`, `0` tràn) | `PASS` |
| `G04-RESP-1440-LIGHT` | `PASS` | C06 & G05 | **G05 + Proof-G04**: Xác nhận suốt 1440 Light (`0` tràn, `0` lỗi console/page) | `PASS` |
| `G04-RESP-1440-DARK` | `PASS` | C06 & G05 | **G05 + Proof-G04**: Xác nhận suốt 1440 Dark (`0` tràn, `0` lỗi console/page) | `PASS` |
| `G04-A11Y-KB-FOCUS` | `PASS` | G05 kiểm lại Tab/Enter đăng xuất trên mobile/desktop | **G04-C05 + G05**: `browser-verification-summary.json` pass keyboard preferences/logout | `PASS` |
| `G04-A11Y-DIALOGS` | `PASS` | Không đổi `ModalDialog` | **G04-C05**: Tái áp dụng | `PASS` |
| `G04-A11Y-NAMES-LIVE` | `PASS` | G05 bổ sung `aria-label` `<name> — Role: <role>` trên `AppSidebar.tsx` | **G04-C05 + G05**: Đã kiểm AXTree trên G05 | `PASS` |
| `G04-A11Y-ZOOM-200` | `PASS` *(giới hạn sim ở C04)* | Không đổi responsive grid | **Proof-G04**: Kiểm cả 3 phương thức zoom 200% (`setDeviceMetricsOverride 720x450`, `setPageScaleFactor 2.0`, `per_host_zoom_levels`) — `0` tràn ngang (`scrollWidth == innerWidth`), ghi rõ giới hạn tại Mục 6 | `PASS` *(kèm giới hạn kỹ thuật ở Mục 6)* |
| `G04-A11Y-REDUCED-MOTION` | `PASS` | Không đổi `motion-reduce` | **G04-C05**: Tái áp dụng | `PASS` |
| `G04-A11Y-LONG-VI` | `PASS` | Không đổi wrapping | **G04-C05 + Proof-G04**: Tiêu đề & lỗi tiếng Việt có dấu xuống dòng sạch trên `360px` | `PASS` |
| `G04-CONTRAST-APP` | `PASS` | Không đổi palette nội bộ | **Proof-G04**: Đo mới **648 mẫu** nội bộ (`/workspace` Light/Dark, `f04_f08`, `stale`, `expired`, `sa_f04_f10`): **`0` lỗi `< 4.5:1`** (`min = 4.68` Light / `5.05` Dark) | `PASS` |
| `G04-CONTRAST-LOGIN` | **`FAIL`** *(F-G04-09)* | **G05** đổi token màu `text-emerald-400` / `text-slate-400` trong `login/page.tsx` | **G05 + Proof-G04**: Đo mới `38` mẫu trên `/login` (`19 Light` + `19 Dark`): **`0 / 38` lỗi** (`min = 5.00:1` Light, `6.83:1` Dark) | **`PASS`** *(FIXED in G05)* |

---

## 5. Đối chiếu Findings Gốc (`F-G04-01`..`F-G04-10`) & Phát hiện Mới (`F-G04-11`..`F-G04-14`)

### 5.1. Trạng thái 10 Findings từ G04 Gốc
| ID | Trạng thái trên `c21113f9...` | Chi tiết đối chiếu & Bằng chứng |
| --- | :---: | --- |
| **`F-G04-01`** | **RESOLVED** | Đã kiểm browser trên `/sql`: `SELECT c_phone FROM customer LIMIT 1` nhận `403` -> `[role="alert"]` hiện `"Bạn không có quyền thực hiện yêu cầu này. Hãy kiểm tra quyền truy cập dữ liệu."` ([f01-sql-real-403-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/f01-sql-real-403-1440-light.png)). |
| **`F-G04-02`** | **RESOLVED** | Tái sử dụng bằng chứng G05 `36/36` cells ([browser-verification-summary.json](gate-6-g05-integration-evidence/20261217T040111Z-g05-integration/browser-verification-summary.json)) + spot-check avatar profile trên `360px` tại phiên này. |
| **`F-G04-03`** | **DEFERRED_TO_C03** | C06 sửa backend (`period_baseline.py` & tests); UI biểu đồ time-series gap chạy tốt trên fixture (`G04-CHART-TIMESERIES-GAP`). Phần model live sinh SQL/intent chuỗi thời gian chưa chạy do guardrail và để `G6-C03` chứng nhận. |
| **`F-G04-04`** | **PARTIAL** | `ScopedKpiCard` đã ẩn đơn vị `currency`, định dạng số Việt (`3.144.243.655,72`) và có `<details> Giá trị gốc`; `TurnResult` & `DataTableView` đã format `650.271.694,38`. Phần sót: trục Y của `ChartView` & thẻ `Chỉ số` trong `AnalysisScopeBar` (xem `F-G04-13`). |
| **`F-G04-05`** | **RESOLVED** | `/sql` trả `expires_at` có `+00:00`, UI khớp giờ địa phương Chrome (`11:15:09 AM` theo `Asia/Bangkok`). |
| **`F-G04-06`** | **RESOLVED (UI fixture)** | Giao diện `insufficient_data` bản địa hóa hoàn toàn sang tiếng Việt ([f06-insufficient-ws-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/f06-insufficient-ws-1440-light.png)). Phần câu từ live từ `intent.py` đã test unit ở C06, live LLM kiểm thêm tại C03. |
| **`F-G04-07`** | **RESOLVED** | Bảng 5 dòng chạy với `LIMIT 1000` hiển thị `"Giới hạn SQL LIMIT 1000"` trên UI ([sa-f04_f10-table-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/sa-f04_f10-table-1440-light.png)) và `"Giới hạn SQL: 1000"` / `"Truncated: no"` trên HTML/CSV, hết cảnh báo cắt giả. |
| **`F-G04-08`** | **RESOLVED *(với ghi nhận hành vi)*** | Kỳ đối chiếu `1995 so với 1994` & `total_delta` hiển thị rõ trên [sa-f04_f10-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/sa-f04_f10-1440-light.png) với màu trung tính cho `late_delivery_rate` tăng. Ghi chú kiến trúc: `extractScopedKpis` chỉ gộp delta vào bên trong thẻ KPI chính khi toàn response có đúng 1 `artifact_lineage` (`lineage.length === 1`); với snapshot đa bảng (`3` lineage entries), `total_delta` hiện thành thẻ riêng bên cạnh thẻ chính. |
| **`F-G04-09`** | **RESOLVED** | Đã đo lại `/login` Light (`min=5.00:1`) và Dark (`min=6.83:1`), `0 / 38` phần tử dưới `4.5:1` ([browser-proof-results.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/browser-proof-results.json)). |
| **`F-G04-10`** | **PARTIAL** | HTML export (`locale=vi`) đã xuất đúng `<html lang="vi">`, `Tóm tắt`, `Giới hạn`, `Phạm vi`, `Giới hạn SQL: 1000` ([sa_g04_f04_f10_vi.html](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/exports/sa_g04_f04_f10_vi.html)). **Nhưng CSV export vẫn giữ tiếng Anh** (`F-G04-12`). |

### 5.2. Findings Mới & Tồn đọng Cần Codex Xử lý Trước Freeze
| ID | Mức độ | Mô tả & Bằng chứng | Tác động | Đề xuất nơi sửa |
| --- | :---: | --- | --- | --- |
| **`F-G04-11`** | **High** | Khi tài khoản **Analyst** bấm `Tiếp tục` trên HITL bị hết hạn nguồn (`source_snapshot_mismatch`) hoặc mở lại HITL đã hết hạn TTL (`EXPIRED`) trên `/workspace`, turn kết thúc (`ERROR` / `EXPIRED`) chưa có SQL thực thi (`sqls == []`). `project_stored_payload_for_user` (`src/utils/response_projection.py:445-483, 587-588`) chưa cho phép turn `ERROR`/`EXPIRED` không có dữ liệu warehouse đi qua trong `_is_explicit_non_sql_turn`, nên trả `LEGACY_UNVERIFIED_PROVENANCE` và **ẩn thông điệp giải thích `source_snapshot_mismatch` lẫn câu hỏi của Analyst** bằng thông báo vượt quyền truy cập ([g04-state-stale-hitl-invalidated-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-stale-hitl-invalidated-1440-light.png) · [g04-state-expired-ws-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-state-expired-ws-1440-light.png)). Cùng payload cho kết quả `(False, 'LEGACY_UNVERIFIED_PROVENANCE')` ở Analyst và `(True, None)` ở Admin. | Người dùng Analyst không nhận được lý do `source_snapshot_mismatch` hay câu hỏi cũ để chạy lại, dễ hiểu nhầm thành lỗi phân quyền RBAC. | `src/utils/response_projection.py` *(chỉ cho phép `ERROR`/`EXPIRED` terminal không chứa SQL/data/artifacts hợp lệ hoặc giữ nguyên redaction nếu có artifact/data chưa bound)* |
| **`F-G04-12`** | **Medium** | `export_saved_analysis` (`src/api/routes/analyses.py:660`) truyền `locale` vào `_html_export` nhưng **không truyền `locale` vào `_csv_export`**, nên tệp CSV tải từ giao diện tiếng Việt (`?format=csv&locale=vi`) vẫn in `Saved analysis`, `Source timestamp`, `Scope: Metrics: ... to ... (end exclusive)`, `Rows exported`, `Truncated: no`, `SQL limit` ([sa_g04_f04_f10_vi.csv](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/exports/sa_g04_f04_f10_vi.csv)). | Còn sót 1 nửa lỗi bản địa hóa export từ `F-G04-10`. | `src/api/routes/analyses.py` (`_csv_export` & `_scope_summary`) |
| **`F-G04-13`** | **Low** | (1) `ChartView.tsx:664,795` gọi `formatNumber(v)` không truyền `locale`, khiến trục Y hiển thị dấu phẩy Mỹ (`280,000,000`) ngay dưới bảng xem trước dấu chấm Việt (`268.586.107,1630`) ([g04-chart-timeseries-gap-line-1440-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/g04-chart-timeseries-gap-line-1440-light.png)); (2) `AnalysisScopeBar` giữ chip `· currency` trong khi `ScopedKpiCard` đã ẩn; (3) Bảng fallback biểu đồ & HTML export in chuỗi canonical thô (`260320364.7229`, `650271694.38`). | Nhẹ; giảm tính nhất quán đọc số theo locale trên biểu đồ và HTML export. | `ChartView.tsx`, `AnalysisSnapshotView.tsx` |
| **`F-G04-14`** | **Low** | Rà lại HITL trên mobile `360×800`: (a) trên `/sql`, `#sql-editor` cao `min-h-72` (`288px`) đẩy nút `Tiếp tục` / `Hủy truy vấn` xuống `top=1021, bottom=1055` (ngoài khung 800px ban đầu, phải cuộn dọc); (b) trên `/workspace`, `Tiếp tục` (`top=608, bottom=648`) bị thanh composer dính đáy (`composer_top_initial=638`) che 10px cạnh dưới ở `scrollTop=0` cho tới khi cuộn khung chat. Không tràn ngang (`scrollWidth=360`) và bấm bình thường sau khi cuộn ([mobile-sql-pending-360-initial-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/mobile-sql-pending-360-initial-light.png) · [mobile-ws-hitl-360-initial-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/mobile-ws-hitl-360-initial-light.png)). *(Ghi nhận thêm: view `restricted` `/workspace` vẫn hiện 3 nút follow-up bên dưới khung khóa).* | Người dùng mobile phải cuộn một nấc nhỏ để thấy rõ hoàn toàn cặp nút HITL. | `src/frontend/app/(app)/sql/page.tsx`, `Workspace` message padding-bottom |

---

## 6. Rà soát Zoom 200% & Mobile Approval Visibility (Đáp ứng Nhận xét C04)

### 6.1. Đối chiếu 3 Phương thức Kiểm tra Zoom 200% trên Chrome `159.0.8154.107`
| Phương thức | Thông số đo thực tế (`browser-proof-results.json`) | Đánh giá & Giới hạn |
| --- | --- | --- |
| **1. `Emulation.setDeviceMetricsOverride(720, 450, dpr=2)`** *(phương thức G04 gốc)* | `innerWidth=720`, `innerHeight=450`, `devicePixelRatio=2`, `visualScale=1`, `scrollWidth=720` (`overflow=false`) | Đúng mô phỏng reflow CSS breakpoint `<768px` (khớp cửa sổ 1440×900 ở 200% zoom CSS), nhưng đây là **mô phỏng viewport+DPR**, không kích hoạt browser zoom engine thực (`visualViewport.scale` giữ `1`, không có zoom toolbar UI). |
| **2. `Emulation.setPageScaleFactor(2.0)` trên `1440×900`** | `innerWidth=1440`, `innerHeight=900`, `devicePixelRatio=1`, `visualScale=2`, `visualWidth=720`, `scrollWidth=1440` (`overflow=false`) | Đây là **pinch-zoom** (phóng to quang học không reflow CSS `media` query), khác với `Ctrl +` desktop zoom 200% làm reflow layout xuống 720px. |
| **3. Chrome `Default/Preferences` (`partition.per_host_zoom_levels: {"127.0.0.1": 3.801784}`)** | `innerWidth=1422`, `innerHeight=748`, `outerWidth=1440`, `devicePixelRatio=1`, `scrollWidth=1422` (`overflow=false`) | **Giới hạn thực nghiệm của Chrome `--headless=new` v159:** engine headless bỏ qua `per_host_zoom_levels` cấu hình trước trong `Preferences` nên không tự áp dụng host zoom 200%. |

- **Kết luận trung thực về Zoom 200%:** Layout đáp ứng breakpoint `720px` (tương đương zoom 200% của màn 1440px có CSS reflow) đã được kiểm trực tiếp ([zoom-200-dpr-sim-720x450-ws.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/zoom-200-dpr-sim-720x450-ws.png)), **không tràn ngang** và tự động thu gọn thanh hội thoại vào drawer `≡ Hội thoại`. Tuy nhiên, browser-level `Ctrl++` zoom có UI chrome của Chrome desktop thực tế **không kích hoạt được trong `--headless=new` qua CDP hay Preferences**, nên phần tái hiện zoom 200% vẫn mang giới hạn của mô phỏng `720×450 @ dpr=2`.

### 6.2. Đo đạc Trực tiếp Khả năng Nhìn thấy Nút Phê duyệt trên Mobile (`360×800`)
| Màn hình | Vị trí lúc tải đầu (`scrollY=0`) | Sau khi cuộn (`scrollIntoView`) | Ảnh đối chiếu |
| --- | --- | --- | --- |
| **`/sql` (`PENDING_APPROVAL`)** | `#sql-editor` chiếm `288px` bên trên; phần đầu card `Kết quả` ló ra ở đáy khung nhìn (`y≈650..790`), nhưng nút `Tiếp tục` & `Hủy truy vấn` nằm ở **`top=1021, bottom=1055`** -> **`above_fold=false`** (`horizontal_overflow=false`). | Nút `Tiếp tục` & `Hủy truy vấn` hiển thị trọn vẹn trong `360×800` ([mobile-sql-pending-360-scrolled-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/mobile-sql-pending-360-scrolled-light.png)). | [mobile-sql-pending-360-initial-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/mobile-sql-pending-360-initial-light.png) |
| **`/workspace` (`HITLApprovalBanner`)** | Nút `Tiếp tục` & `Hủy` nằm ở **`top=608, bottom=648`**, chạm mép trên hộp composer dính đáy **`composer_top=638`** (che **10px** cạnh dưới ở trạng thái chưa cuộn, `horizontal_overflow=false`). | Cuộn khung chat lên giải phóng hoàn toàn cả 2 nút khỏi composer ([mobile-ws-hitl-360-scrolled-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/mobile-ws-hitl-360-scrolled-light.png)). | [mobile-ws-hitl-360-initial-light.png](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/screenshots/mobile-ws-hitl-360-initial-light.png) |

---

## 7. Đo Tương phản WCAG 2.1 Bổ sung (`686` Mẫu Mới — `0` Lỗi)

Đo bằng DOM JS `alpha-composite` qua nền gốc `#f5f7fb` (Light) / `#10141c` (Dark) trực tiếp trong phiên `20261218T033051Z-g04-proof`:

| Bề mặt / Trạng thái | Theme | Số mẫu | Tỷ lệ thấp nhất | Số lỗi `< 4.5:1` |
| --- | --- | :---: | :---: | :---: |
| `/workspace` cơ bản | Light / Dark | 57 / 57 | `4.68` / `5.05` | `0 / 0` |
| `/workspace` `f04_f08` | Light | 121 | `4.68` | `0` |
| `/workspace` `stale_scope` *(gồm alert vàng `text-amber`)* | Light | 95 | `4.68` | `0` |
| `/workspace` `expired` | Light | 59 | `4.68` | `0` |
| `/analyses/sa_g04_f04_f10` | Light | 259 | `4.68` | `0` |
| `/login` *(kiểm sửa `F-G04-09`)* | Light / Dark | 19 / 19 | **`5.00`** / **`6.83`** | **`0 / 0`** |
| **Tổng cộng bổ sung** | **Light & Dark** | **`686`** | **`4.68`** | **`0`** |

---

## 8. Lệnh Thực thi, Exit Code & Chỉ mục Evidence

| Lệnh / Script *(thư mục scratch)* | Mục đích | Exit Code | Artifact / Log |
| --- | --- | :---: | --- |
| `prepare_g04_proof_env.py` | Xác minh `runtime_sha256` (`c21113f9...`, `534` entries), `warehouse_sha256` (`c759f7ca...`), stage & build Next.js cô lập trong `%TEMP%` | `0` | [candidate-fingerprint.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/candidate-fingerprint.json) · [isolated-next-build.log](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/logs/isolated-next-build.log) |
| `seed_g04_proof_fixtures.py` | Dựng `9` hội thoại, `6` saved analyses, `2` pending approvals từ dữ liệu DuckDB thật, validate Pydantic & projection | `0` | `fixtures_manifest.json` trong sandbox cô lập |
| `run_g04_browser_proofs.py` | Chạy `uvicorn:18116` + `next start:13036` + Chrome CDP `9256`/`9257`, thu `46` PNG, `3` exports, `686` mẫu contrast, trace & zoom/mobile | `0` | [browser-proof-results.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/browser-proof-results.json) · [network-trace.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/traces/network-trace.json) |
| `finalize_g04_proof_artifacts.py` | Rà soát không lộ secret/token trên toàn bộ evidence + báo cáo và xuất `evidence-index.json` kèm SHA-256 | `0` | [evidence-index.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/evidence-index.json) · [secret-scan.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/logs/secret-scan.json) |

- **Chỉ mục SHA-256 toàn bộ artifacts (`46` PNG + `3` exports HTML/CSV + JSON/logs/trace):** xem [evidence-index.json](gate-6-g04-browser-proof-evidence/20261218T033051Z-g04-proof/evidence-index.json).
