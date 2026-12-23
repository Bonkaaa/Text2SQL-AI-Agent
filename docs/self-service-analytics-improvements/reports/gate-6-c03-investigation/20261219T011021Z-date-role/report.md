**R2-03 sai do chọn nhầm loại ngày lọc.** Câu hỏi yêu cầu doanh thu theo quốc gia khách hàng cho hàng xuất kho trong nửa đầu 1996. Oracle lọc `lineitem.l_shipdate`, còn context và SQL đã chạy lọc `orders.o_orderdate` trong cùng khoảng 1996-01-01 đến trước 1996-07-01. Hai cột chọn hai tập giao dịch khác nhau.

Đã xác nhận chuỗi xử lý bằng mock và SQL chạy lại offline trên warehouse đã khóa.

1. `_EXPLICIT_DATE_ROLE_PATTERN` không nhận diện cách diễn đạt “tính hàng xuất kho”. Nhánh hậu xử lý đặt `draft.date_role = None` khi không khớp pattern, kể cả với bản nháp đầu vào đã có `ship_date`. Xem [bộ nhận diện](D:/Text2SQL-AI-Agent/src/agents/preflight_gatekeeper.py:125) và [nhánh xóa trường](D:/Text2SQL-AI-Agent/src/agents/preflight_gatekeeper.py:269).
2. Resolver thấy loại ngày bị thiếu và áp dụng mặc định `order_date` của `net_revenue`. Context capture ghi rõ provenance `catalog_default`. Xem [nhánh áp dụng mặc định](D:/Text2SQL-AI-Agent/src/agents/analytics/intent.py:714).
3. Context này được đưa vào prompt SQL dưới dạng phạm vi có thẩm quyền. SQL theo đúng context đó và trả số liệu theo ngày đặt hàng.
4. Bộ kiểm SQL kiểm tra sự nhất quán với context. Cùng SQL được chấp nhận khi context là `order_date`, bị từ chối với `WRONG_DATE_ROLE` khi context là `ship_date`. Bộ kiểm chưa bắt được thông tin người dùng đã bị mất trước bước tạo context. Xem [kiểm loại ngày](D:/Text2SQL-AI-Agent/src/agents/analytics/verification_core/pre_execution.py:298).

Mock preflight cho kết quả `ship_date` → `None` → `order_date`, quyết định vẫn là `ALLOWED`. Cách nói “Doanh thu hàng xuất kho trong quý 2 năm 1997” và “Revenue for items shipped during January 1997” cũng mất trường này. Cách nói “theo ngày xuất hàng” giữ được `ship_date`. Đây là lỗi xử lý ngôn ngữ và provenance có thể tái hiện tất định.

| Kiểm tra offline | Kết quả |
| --- | --- |
| Chạy lại SQL capture | Khớp toàn bộ số liệu đã trả |
| Chạy lại oracle đã khóa | Khớp toàn bộ số liệu oracle lưu trước live |
| Chỉ đổi cột ngày sang `l_shipdate`, giữ `ROUND(..., 2)` | Sai lệch còn tối đa 0,0050 |
| Đổi cột ngày và giữ precision 4 chữ số như oracle | Khớp chính xác 25/25 dòng |

Ví dụ ROMANIA trả 61.588.292,45 trong khi oracle là 69.017.115,1354, lệch 7.428.822,6854, khoảng 10,76%. Cùng tập 25 quốc gia xuất hiện trong cả hai kết quả nên thứ tự dòng không gây sai lệch này. SQL còn làm tròn tổng về hai chữ số thập phân, tạo thêm sai lệch precision nhỏ so với hợp đồng oracle bốn chữ số.

Capture có requirement mô tả “dựa trên ngày xuất kho”, nhưng context có `date_role=order_date` và verification đánh requirement là `satisfied`. Capture cũng có finding `NARRATIVE_NUMERIC_MISMATCH` trong khi `overall_verdict=verified`. Finding narrative được ghi nhận riêng, chưa điều tra nguyên nhân trong lần này.

Giới hạn bằng chứng là raw draft ban đầu của LLM không được lưu trong capture. Vì vậy chưa thể kết luận LLM ban đầu trả `ship_date` hay để trống. Mock chứng minh backend vẫn xóa một bản nháp đúng với câu hỏi này, đủ xác nhận lỗi tất định cần xử lý.

Hướng sửa tổng quát là bảo toàn loại ngày có bằng chứng trong ý định người dùng, kiểm tra sự mâu thuẫn trước khi dùng mặc định catalog và hỏi lại khi chưa đủ căn cứ. Kết quả số dùng precision chuẩn, việc làm tròn hiển thị thực hiện riêng. Cần có test qua cả preflight, resolver và SQL verifier với nhiều cách diễn đạt. Trước acceptance mới, ca holdout dùng cho phát triển phải được chuyển sang development và thay thế theo quy trình rotation.

Lần điều tra này dùng 0 model API call và không đổi runtime, dataset, oracle hoặc verdict cũ. Hash 540 tệp candidate, warehouse và toàn bộ artifact trong index lượt live khớp trước và sau tái hiện. Script và kết quả chi tiết ở [diagnose.py.txt](diagnose.py.txt), [diagnosis.json](diagnosis.json), [row-comparison.json](row-comparison.json), [sql-replays.json](sql-replays.json) và [source-hashes.json](source-hashes.json).
