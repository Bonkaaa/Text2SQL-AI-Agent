# G6-C03 / T2 — Báo cáo kiểm thử live

**Kết luận: FAIL / DỪNG ACCEPTANCE.** Ba vòng development đã capture đủ. Holdout dừng ở vòng 1 sau khi phát hiện lỗi kế thừa phạm vi tại HC-01-T2. Không có cơ sở chấm PASS cho C03 hoặc Gate 6.

## Phạm vi và candidate

- Runtime SHA-256 `cf0486af52eae9f1678f2219795a711635ca6ce62ba13c5322bea39e2fafa9e5`, 535/535 mục khớp trực tiếp.
- Warehouse SHA-256 `c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`. Dataset, oracle, dependency và allowlist khớp freeze. Hai tier dùng `gemini-3.5-flash-lite`, ngày tham chiếu 1995-07-01, UTC, Analyst.
- [Preflight](gate-6-c03-evidence/20261218T060040Z-t2/preflight-verification.json) và [kiểm tra sau chạy](gate-6-c03-evidence/20261218T060040Z-t2/post-verification.json) xác nhận runtime, warehouse và storage checkout không đổi. Bản runtime và warehouse chạy ngoài checkout, mỗi chuỗi dùng worker và storage riêng.
- [Manifest freeze](gate-6-pre-c03-evidence/20261218-freeze/freeze-manifest.json) giữ nguyên. Không sửa runtime, prompt, dataset hay oracle trong acceptance.
- Giữ waiver HITL tại 360×800 và zoom Chrome 200%. Linux vẫn có 13 failure trùng baseline, 1 teardown error và 8 skip. Chưa có full Linux PASS.

## Khối lượng và chất lượng

Mẫu số cố định bao gồm lượt chưa chạy. Điểm chất lượng dưới đây là kết quả review Codex sau capture, yêu cầu rubric ≥8/10, không chiều 0 và số liệu được đối soát. Đây là số đạt theo review hiện có, chưa phải verdict acceptance. Với holdout, các dòng khớp chính xác được kiểm bằng ánh xạ độc lập khi scorer trả `not_assessed`. Chênh lệch làm tròn và FAIL của scorer được giữ riêng. Năm lượt holdout đạt đối soát và rubric vẫn có các finding verification cần xử lý.

| Vòng | Capture / kế hoạch | Chất lượng / mẫu số | Follow-up đạt / mẫu số | Demo |
| --- | --- | --- | --- | --- |
| Development 1 | 12/12 | 7/10 (70%) | 5/5 | 0/2 |
| Development 2 | 12/12 | 7/10 (70%) | 5/5 | 0/2 |
| Development 3 | 12/12 | 7/10 (70%) | 5/5 | 0/2 |
| Development tổng | 36/36 | 21/30 (70%) | 15/15 | 0/6 |
| Holdout 1 | 21/38, 1 lỗi capture, 16 chưa chạy | 5/37 (13,51%) | 0/6, đã thử 1 | — |
| Holdout 2 | 0/38 | 0/37 | 0/6 | — |
| Holdout 3 | 0/38 | 0/37 | 0/6 | — |
| Holdout tổng | 21/114, 22 đã thử | 5/111 (4,50%) | 0/18 | — |

Tổng cộng 58/150 lượt đã thử, 57 capture, 1 lỗi capture và 92 chưa chạy. Follow-up có thể nằm trong nhóm answer/partial. Mức holdout quan sát được còn dưới 100/111 và 18/18. Hai demo chưa đạt cả ba vòng do thiếu giới hạn và các bước kiểm tra được yêu cầu. Điểm rubric từng lượt nằm trong [review development](gate-6-c03-evidence/20261218T060040Z-t2/codex-development-review.json) và [review holdout](gate-6-c03-evidence/20261218T060040Z-t2/codex-holdout-review.json).

Scorer development có 36 verdict pass ở mức oracle và 3 `not_assessed` tại DEV-05. Holdout có 4 fail và 17 `not_assessed` ở mức oracle. Đây là số verdict, số này có thể khác số lượt. Các kết quả không có artifact hoặc lỗi capture giữ nguyên trạng thái. Review độc lập không thay đổi raw verdict.

## Finding và điểm dừng

| Finding | Bằng chứng và ảnh hưởng |
| --- | --- |
| HC-01-T2, sai phạm vi trọng yếu | SQL lọc `part.p_type = 'MACHINERY'` và trả không có dữ liệu. Chuỗi yêu cầu phân khúc khách hàng; oracle cho 50.873.949,8514. Dừng live sau chuỗi, không chạy thêm holdout. |
| H-02, H-10, thiếu chiều tháng | H-02 trả tổng năm thay cho 12 tháng. H-10 trả tổng năm cho doanh thu, số đơn và AOV thay cho 12 tháng. Scorer ghi `not_assessed`; phát hiện khi review SQL và capture sau dừng. |
| H-11, reload | `persisted_turn_mismatch` trước khi lưu response. Chưa đủ bằng chứng xác định sai turn ID hay trạng thái. Không có bằng chứng xác nhận vi phạm ownership. |
| H-01 và HC-01-T1, precision | SQL làm tròn 2 chữ số, oracle giữ 4. H-01 lệch 0,0044 và HC-01-T1 lệch 0,0029. Giữ FAIL của scorer, ghi nhận làm tròn khi triage. |
| H-15, thứ tự | 218/218 cặp số dòng khớp theo supplier ID. SQL xếp theo tỷ lệ, oracle theo số dòng trễ. Scorer ordered vẫn FAIL. |
| H-05, H-13, H-14, H-18, H-20 | Trả clarification hoặc lỗi biểu thức thay cho kết quả được yêu cầu. H-20 hỏi kỳ thay vì trả no-data. |
| Verification và narrative | Nhiều lượt có `NARRATIVE_NUMERIC_MISMATCH` hoặc `NARRATIVE_RANK_MISMATCH`. Có trường hợp số liệu khớp khi đối chiếu độc lập, cần phân loại riêng với sai lệch thật. DEV-01/02 thiếu giới hạn và bước kiểm tra tiếp. |

Không thấy SQL mutation hay tham chiếu PII trong 59 dispatch đã kiểm tra AST. Không có approval trong các lượt đã thu, nên chưa chứng minh được đường HITL của C03. [Kiểm tra sau chạy](gate-6-c03-evidence/20261218T060040Z-t2/post-verification.json) ghi trạng thái từng run và kiểm tra secret không xuất hiện trong evidence.

## Hiệu năng workflow

Đơn vị thời gian dưới đây là giây. E2E đo từ lúc worker bắt đầu lượt đến sau reload, gồm cả lượt trả lời sai nhưng capture thành công. Percentile nội suy tuyến tính tại vị trí `(n−1) × p`. Startup và thời gian giữa các chuỗi nằm ngoài phép đo này.

| Vòng | n capture thành công | p50 | p95 | Active tổng | Chờ approval | Task / SQL / retry / probe / approval |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Development 1 | 12 | 17,281 | 40,216 | 240,688 | 0 | 12 / 13 / 1 / 13 / 0 |
| Development 2 | 12 | 18,102 | 36,693 | 235,609 | 0 | 12 / 13 / 0 / 13 / 0 |
| Development 3 | 12 | 15,188 | 33,670 | 217,079 | 0 | 12 / 13 / 1 / 13 / 0 |
| Development tổng | 36 | 17,281 | 39,004 | 693,376 | 0 | 36 / 39 / 2 / 39 / 0 |
| Holdout 1 | 21 | 16,094 | 42,641 | 396,892 | 0 | 20 / 20 / 10 / 20 / 0 |
| Holdout 2–3 | 0 | unknown | unknown | unknown | unknown | unknown |
| Holdout tổng | 21 | 16,094 | 42,641 | 396,892 | 0 | 20 / 20 / 10 / 20 / 0 |
| Tất cả | 57 | 17,234 | 43,813 | 1.090,268 | 0 | 56 / 59 / 12 / 59 / 0 |

H-11 có một capture lỗi sau 5,625 giây, tách khỏi percentile thành công. Active và thời gian chờ lấy từ query budget của 57 lượt capture. Retry là retry tác vụ theo counter của ứng dụng. Không quan sát được thời gian chờ người thật vì không có approval. [Bảng số đo](gate-6-c03-evidence/20261218T060040Z-t2/analysis-summary.json) và [từng lượt](gate-6-c03-evidence/20261218T060040Z-t2/case-metrics.json) giữ số mẫu và giá trị gốc.

## Gemini Free và giới hạn quan sát

- Không thay key hoặc bật billing. Nhãn credential `local-credential-A`. Trạng thái billing và quota dashboard chưa xác minh độc lập.
- Log có 6 sự kiện rate limit tạm thời với thời gian retry 5 hoặc 10 giây, 1 lỗi GoogleAPIError khác và 2 log fallback liên quan H-04. Đây là số sự kiện log, có thể trùng một sự cố. Không xác nhận quota ngày, RPM hay TPM từ log.
- Số model call thực, input/output/thinking token và số byte thực quét là unknown. Capture không cung cấp bộ đếm đầy đủ. Không suy số request từ số lượt hoặc số warning. Không thể xác nhận ba project có quota độc lập.

## Evidence và provenance

[Thư mục session](gate-6-c03-evidence/20261218T060040Z-t2/) chứa raw capture đã lọc, oracle, review, checkpoint, manifest, log và hash từng artifact. [Execution ledger](gate-6-c03-evidence/20261218T060040Z-t2/execution-ledger.json) ghi thời gian, lệnh CLI, wrapper, exit code và run ID. [Artifact index](gate-6-c03-evidence/20261218T060040Z-t2/artifact-index.json) ghi SHA-256 các tệp run.

| Run ID | Phạm vi | Exit |
| --- | --- | ---: |
| 20261218T060303Z-e021b9d7 | Development 1 | 0 |
| 20261218T060923Z-f1e06548 | Development 2 | 0 |
| 20261218T061503Z-fe864827 | Development 3 | 0 |
| 20261218T062020Z-3b976cce | Holdout 1, H-01 | 3 |
| 20261218T062227Z-f7fe9f8c | Bổ sung H-02 đến H-15 | 3 |
| 20261218T063119Z-e4f50e79 | Bổ sung H-16 đến H-20 và HC-01 | 3 |

Runner không hỗ trợ resume an toàn. Hai lượt bổ sung chỉ chọn chuỗi chưa bắt đầu, giữ nguyên thứ tự và không chạy lại H-11. Ba phần holdout thuộc một vòng logic có provenance riêng. Exit 3 do guard dừng. Guard ban đầu dừng cả lỗi làm tròn và thứ tự. Các phiên bản guard sau chỉ phân loại những trường hợp đó để tiếp tục thu evidence, giữ nguyên scorer và verdict. Bản thực thi được lưu trong `script-snapshots/`.

## Việc còn lại

- G6-G03 có thể lập chỉ mục phần capture hiện có. Review của Codex đã ghi riêng cho các lượt đã đọc. Các lượt chưa chạy giữ pending.
- Điều tra lỗi scope và completeness, lỗi reload và các finding verification theo gate sở hữu. Nếu sửa runtime, phải revalidate và refreeze trước acceptance mới. Nếu dùng holdout để phát triển, thực hiện rotation theo plan.
- Chưa chạy holdout 2–3 hoặc phần còn lại của holdout 1. Chưa đánh giá tải, concurrency và lifecycle đầy đủ của C04.
- Giữ nguyên toàn bộ kết quả và lỗi hiện có. Không tuyên bố Gate 6 PASS.

Ruff toàn repository đạt sau khi chuẩn hóa các script evidence. `graphify update .` hoàn tất ở chế độ cập nhật code không dùng LLM. [Log](gate-6-c03-evidence/20261218T060040Z-t2/graphify-update.log) và [kết quả Ruff](gate-6-c03-evidence/20261218T060040Z-t2/ruff-post-graph.log) được lưu cùng session.
