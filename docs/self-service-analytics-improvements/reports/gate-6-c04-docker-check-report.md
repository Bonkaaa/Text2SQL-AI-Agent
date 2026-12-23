# C04 — Docker/cleanup follow-up, 16/12/2026

Run `20261216T152505Z-c04-docker-recovery`. Kiểm tra vận hành theo yêu cầu; không sửa sản phẩm, không chạy C06, regression hay acceptance. Giữ nguyên hồ sơ C04/C05 cũ.

- **Docker CLI hiện phản hồi bình thường**: version29.5.2, context `desktop-linux`; inventory/inspect và helper read-only hoàn tất. Không restart Docker.
- **Attempt6 không tồn tại** trong exact-name inventory/inspect và inventory cuối. Cleanup là **no-op**; không có đối tượng để xóa. Không khẳng định nó chưa từng được tạo vì không có lịch sử đầy đủ. Tám container C04 cũ đều exited và được giữ nguyên.
- **C05 đang dừng**: backend `fd5bbdad41b2...`, frontend `26482a5b1ba6...` đều exited255 lúc `2026-12-16T15:20:06Z` / **22:20:06 Asia/Bangkok**, trước lượt kiểm bắt đầu15:25Z. API18086/UI13006 hiện connection refused. `OOMKilled=false`, Error rỗng; chưa xác định nguyên nhân dừng. Không tự quy cho sự cố đĩa trước đó.
- C05 container IDs/images/start-times/mounts khớp snapshot C04; State giữ nguyên trong lượt này. Không start/stop/restart/recreate C05. Bốn named volumes vẫn tồn tại; không xóa volume/container C05 hoặc thay cấu hình.
- **Storage C05 còn nguyên**: cả5 file app/checkpoint/pending gồm WAL/SHM khớp path, size, mtime và SHA-256 snapshot C04 gần nhất. Ba SQLite đều integrity_check=ok trên copy riêng. Có2 users,16 conversations,32 messages,5 saved analyses,10 SQL runs; checkpoint192 rows/278 writes; pending0 và17 session ownership. Chỉ thu counts, không nội dung/tokens.
- Warehouse copy C05 giữ SHA `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`.
- Audit dùng một helper riêng, network none, root filesystem read-only, cả4 C05 volume mounts và warehouse đều read-only. SQLite chỉ mở sau khi copy base+WAL+SHM sang tmpfs riêng. Hash trước/sau audit giống nhau. Helper exited0 rồi được rm theo ID đã xác minh, **không dùng -v**; named volumes không bị xóa.
- Dung lượng trống hiện tại khoảng **C:16.08GiB / D:85.74GiB**; đây là số đo, không phải dung lượng do lượt này giải phóng. Không prune image/container/volume và không xóa fixture.

[Summary](gate-6-c04-evidence/20261216T152505Z-c04-docker-recovery/summary.json), [identity/state comparison](gate-6-c04-evidence/20261216T152505Z-c04-docker-recovery/c05-container-comparison.json), [storage comparison](gate-6-c04-evidence/20261216T152505Z-c04-docker-recovery/c05-storage-comparison.json), [SQLite audit](gate-6-c04-evidence/20261216T152505Z-c04-docker-recovery/c05-readonly-storage-audit.json), [commands](gate-6-c04-evidence/20261216T152505Z-c04-docker-recovery/readonly-audit-commands.json), [artifact index](gate-6-c04-evidence/20261216T152505Z-c04-docker-recovery/evidence-index.json).

Blocker container attempt6 đã được đối chiếu ở trạng thái hiện tại: absent, không còn đối tượng cleanup. Fresh storage fingerprint C05 đã kiểm và khớp. **C05 availability chưa đạt vì stack đã dừng**; muốn phục hồi UI cần một task cho phép start lại đúng hai container C05 hiện có. Chưa thực hiện việc đó. C04 product findings/binding/timezone và các điều kiện trước C06/C03 giữ nguyên; không đổi verdict C04/Gate6.
