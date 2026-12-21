# Thiết kế Cơ sở Dữ liệu và Từ điển Ngữ nghĩa (Database Schema & Semantic Catalog)

> **Trạng thái**: Chuẩn hiện hành (khớp `src/utils/schema_context.py`, `src/utils/categorical_search.py`, `src/database/models.py`)

---

## 1. Kiến trúc lưu trữ dữ liệu kép

Hệ thống tách biệt hoàn toàn hai miền dữ liệu để bảo đảm an toàn chỉ đọc cho kho phân tích và tính toàn vẹn giao dịch cho ứng dụng:

1. **Kho dữ liệu phân tích (OLAP — `data/tpch.duckdb`)**: Lưu trữ hướng cột trên **DuckDB** (`read_only=True`, `enable_external_access=false`), cài đặt bộ chuẩn **TPC-H 8 bảng** mô phỏng hoạt động thương mại B2B/B2C và chuỗi cung ứng toàn cầu.
2. **Cơ sở dữ liệu nghiệp vụ & quản trị (OLTP — `data/app.db` / PostgreSQL + `data/checkpoints.sqlite`)**: Lưu trữ 8 bảng ứng dụng qua **SQLAlchemy 2.0 ORM** và tách riêng kho trạng thái đồ thị LangGraph (`SqliteSaver` chế độ WAL).

---

## 2. Kho dữ liệu phân tích TPC-H (8 bảng)

| STT | Tên bảng | Khóa chính (PK) | Khóa ngoại (FK) | Vai trò nghiệp vụ & Cột trọng tâm | Cột PII bị chặn với `Analyst` |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | `region` | `r_regionkey` | — | Danh mục 5 khu vực địa lý toàn cầu (`r_name`, `r_comment`). | Không |
| 2 | `nation` | `n_nationkey` | `n_regionkey` $\rightarrow$ `region` | Danh mục 25 quốc gia (`n_name`) trực thuộc khu vực. | Không |
| 3 | `supplier` | `s_suppkey` | `s_nationkey` $\rightarrow$ `nation` | Hồ sơ nhà cung cấp vật tư trong chuỗi cung ứng (`s_name`). | `s_address`, `s_phone`, `s_acctbal` |
| 4 | `customer` | `c_custkey` | `c_nationkey` $\rightarrow$ `nation` | Hồ sơ khách hàng doanh nghiệp và phân khúc thị trường (`c_name`, `c_mktsegment`). | `c_address`, `c_phone`, `c_acctbal` |
| 5 | `part` | `p_partkey` | — | Danh mục sản phẩm/linh kiện (`p_brand`, `p_type`, `p_size`, `p_container`, `p_retailprice`). | Không |
| 6 | `partsupp` | `(` `ps_partkey`, `ps_suppkey` `)` | `ps_partkey` $\rightarrow$ `part`, `ps_suppkey` $\rightarrow$ `supplier` | Tồn kho khả dụng và giá vốn cung ứng theo cặp sản phẩm – nhà cung cấp (`ps_availqty`, `ps_supplycost`). | Không |
| 7 | `orders` | `o_orderkey` | `o_custkey` $\rightarrow$ `customer` | Đơn đặt hàng (`o_orderstatus`, `o_totalprice`, `o_orderdate`, `o_orderpriority`, `o_shippriority`). | Không |
| 8 | `lineitem` | `(` `l_orderkey`, `l_linenumber` `)` | `l_orderkey` $\rightarrow$ `orders`, `(` `l_partkey`, `l_suppkey` `)` $\rightarrow$ `partsupp` | Bảng sự kiện chi tiết dòng hàng lớn nhất: số lượng, giá mở rộng, chiết khấu, thuế, trạng thái trả hàng, phương thức giao và 3 mốc ngày (`l_shipdate`, `l_commitdate`, `l_receiptdate`). | Không |

### 2.1. Từ điển ngữ nghĩa chuẩn hóa (`TPCH_CATALOG_VERSION = "1.0.0"`)
Để chống ảo giác công thức và sai lệch vai trò ngày tháng, `src/utils/schema_context.py` định nghĩa tường minh tầng ngữ nghĩa gồm:
- **11 chỉ số nghiệp vụ chuẩn (`SemanticMetric`)** kèm công thức SQL, mức độ hạt (*grain*), tính cộng gộp (*additive / non-additive*) và vai trò ngày mặc định, tiêu biểu:
  - Doanh thu thuần (`net_revenue`): `SUM(l_extendedprice * (1 - l_discount))`
  - Doanh thu sau thuế (`gross_revenue_with_tax`): `SUM(l_extendedprice * (1 - l_discount) * (1 + l_tax))`
  - Tổng tiền chiết khấu (`discount_amount`): `SUM(l_extendedprice * l_discount)`
  - Giá trị hàng tồn kho cung ứng (`inventory_supply_value`): `SUM(ps_availqty * ps_supplycost)`
  - Giá trị đơn hàng gộp (`order_total_amount`), Số lượng đơn hàng (`order_count`), Giá trị đơn hàng trung bình (`average_order_value` — non-additive), Sản lượng bán (`line_quantity`), Số khách hàng hoạt động (`customer_count`), Tỷ lệ dòng hàng bị trả lại (`return_line_rate`).
- **4 vai trò ngày tự nhiên (`DateRole`)**: `order_date` (`orders.o_orderdate`), `ship_date` (`lineitem.l_shipdate`), `commit_date` (`lineitem.l_commitdate`), `receipt_date` (`lineitem.l_receiptdate`). Tuyệt đối không dùng bảng chiều thời gian giả định `date_dim`.
- **Chỉ mục đối khớp mờ giá trị danh mục (`src/utils/categorical_search.py`)**: Sử dụng `rapidfuzz` đối chiếu từ khóa tiếng Việt/tiếng Anh của người dùng với giá trị thực tế lưu trong CSDL (như `o_orderstatus` `'F'`/`'O'`/`'P'`, `c_mktsegment` `'AUTOMOBILE'`/`'BUILDING'`, `l_shipmode` `'AIR'`/`'RAIL'`/`'SHIP'`, tên quốc gia/khu vực).

---

## 3. CSDL nghiệp vụ người dùng và quản trị hệ thống (8 bảng — `src/database/models.py`)

| STT | Tên bảng | Khóa chính (PK) | Khóa ngoại (FK) | Chức năng lưu trữ chính |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `users` | `id` (UUID) | — | Định danh tài khoản (`email` unique), mật khẩu băm, phiên bản mật khẩu (`password_version`), vai trò RBAC (`Analyst`/`Admin`), tùy chọn `theme` và trạng thái kích hoạt. |
| 2 | `conversations` | `id` (`sess_*`) | `user_id` $\rightarrow$ `users.id` | Quản lý phiên hội thoại theo người dùng, tiêu đề tự động hoặc chỉnh tay (`title_is_manual`) và dấu thời gian. |
| 3 | `messages` | `id` (`msg_*`) | `conversation_id` $\rightarrow$ `conversations.id` | Lưu nội dung tin nhắn `user`/`assistant`, định danh lượt `turn_id`, trạng thái xử lý và toàn bộ gói phản hồi định kiểu trong `metadata_json` (SQL, KPI, cấu hình biểu đồ Recharts, bảng). |
| 4 | `saved_queries` | `id` (`sq_*`) | `user_id` $\rightarrow$ `users.id` | Thư viện truy vấn/phân tích người dùng đánh dấu lưu lại kèm câu hỏi gốc, câu lệnh SQL và nhãn phân loại (`tag`). |
| 5 | `audit_logs` | `id` (UUID) | — *(lưu độc lập `user_id`, `session_id`)* | Nhật ký kiểm toán bất biến ghi lại mọi truy vấn, trạng thái (`SUCCESS`, `BLOCKED_AST`, `BLOCKED_RBAC`, `BLOCKED_COST`, `DB_ERROR`), byte quét, thời gian chạy và chi tiết lỗi. |
| 6 | `account_activity` | `id` (Int) | `user_id` $\rightarrow$ `users.id` | Dòng sự kiện hoạt động và thông báo hộp thư của người dùng (`kind`, `conversation_id`, trạng thái đã đọc `read`). |
| 7 | `pending_approvals` | `approval_id` (UUID) | — *(gắn `session_id`, `plan_id`, `task_id`)* | Hồ sơ tạm dừng HITL: câu lệnh SQL, lý do rủi ro, byte ước tính, trạng thái (`PENDING`/`PROCESSING`/`APPROVED`/`REJECTED`/`FAILED`), cờ tiêu thụ một lần (`consumed`) và khóa chủ sở hữu xử lý (`processing_owner`). |
| 8 | `sql_runs` | `id` | `user_id` $\rightarrow$ `users.id` | Lưu vòng đời và kết quả xem trước có giới hạn của các lượt chạy SQL thủ công từ SQL Workbench (kèm `source_identity_json`, `budget_json`, `column_types_json` và thời hạn phê duyệt `expires_at`). |

### Chiến lược chỉ mục tối ưu (8 Composite Indexes & Unique Constraints)
- `idx_conversation_user_time`: `(user_id, created_at DESC)` — tải nhanh danh sách hội thoại gần nhất trên thanh bên.
- `idx_message_conv_time`: `(conversation_id, created_at ASC)` — dựng tuần tự lịch sử tin nhắn trong một phiên.
- `uq_messages_conversation_turn_sender`: `UNIQUE (conversation_id, turn_id, sender)` — bảo đảm tính lũy đẳng (idempotency), chống ghi trùng tin nhắn khi mạng thử lại.
- `idx_audit_status_time`: `(status, created_at DESC)` — tăng tốc lọc sự kiện vi phạm bảo mật trên bảng điều khiển Admin.
- `idx_account_activity_user_id`: `(user_id, id DESC)` — truy xuất nhanh hộp thư thông báo người dùng.
- `uq_sql_runs_user_request`: `UNIQUE (user_id, request_id)` — chống gửi trùng lượt chạy SQL thủ công.
- `idx_sql_runs_user_time`: `(user_id, created_at DESC)` — tra cứu lịch sử SQL Workbench.
- `idx_pending_approval_status`: `(session_id, status)` — tra cứu và thu hồi nguyên tử các hồ sơ chờ duyệt HITL.
