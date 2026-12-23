# G6-C01 — Quyết định xử lý sự cố đọc holdout

**16/12/2026 · Codex · ADJUDICATED: RETAIN_FROZEN_WITH_DISCLOSED_STRUCTURAL_EXPOSURE.** Khép yêu cầu điều tra/quyết định T0 để bàn giao C02. Giữ nguyên file và hash holdout; không đổi oracle, expected output, rubric, model hoặc budget. Chưa chạy C02 hay acceptance live và chưa cấp quality PASS cho holdout.

## Sự cố và evidence trực tiếp

G5 đã báo hai unit test đọc holdout nhưng chưa giữ incident record đủ chi tiết. Lượt này truy lại local Codex session G5 theo đúng workspace, đọc tool events cần thiết; không gọi lại tác nhân hoặc truyền thông tin ra ngoài. Chỉ lưu trích facts/result lines, vị trí dòng và SHA-256 session; không sao chép toàn transcript có thể chứa nội dung riêng/secrets.

Nguồn: `C:\Users\kinng\.codex\sessions\2026\12\14\rollout-2026-12-14T23-38-05-01a2756b-2172-7e01-91a4-fffd7abca481.jsonl` (root G5); đối chiếu session Luna sửa G5 `...\2026\12\15\rollout-2026-12-15T15-36-17-01a278d8-6440-78a2-915c-afe70f8b4329.jsonl`. Hash, events và phạm vi scan nằm trong artifacts; raw session vẫn tại máy người dùng.

| Thời điểm UTC / vị trí session G5 | Quan sát |
| --- | --- |
| 2026-12-14 17:04:11, dòng 808 | Root G5 gọi `.venv\Scripts\python.exe scripts/run_chat_first_backend.py` không truyền group: mặc định all. |
| 2026-12-14 17:05:46, dòng 825 | Output mới từ worker: `Running chat-first evals baseline`, **96 passed in 2.74s**. Không có test fail hoặc case/question/oracle rows trong phần stage output thu được. |
| 2026-12-15 04:39:50 / 04:58:16 / 05:43:41 | Còn các mốc log ghi 96 pass. Không suy tất cả output là các run độc lập: có log polling/tail đọc lại. Sự cố không được mô tả như chỉ một lần load duy nhất đã được xác định. |
| 2026-12-15 05:43:48, dòng 9028 | Root đã đọc source test. So AST hai test trong bản source hiển thị lúc đó với hiện tại: **2/2 giống nhau**; source có một số case IDs/date-role/sample/rank constraints, không có toàn câu hỏi/oracle SQL/numeric đáp án của holdout. |
| 2026-12-15 05:44:13, dòng 9037 | Root công khai phát hiện hai unit test đọc holdout; tuyên bố không chạy LLM holdout và loại hai test khỏi lần tiếp theo. |
| 2026-12-15 05:49:32 trở đi | Log chọn lọc ghi **94 passed** và canary sạch. Đây là partial regression với hai test bị loại, không được gọi là full regression. |

[Facts từ tool output](gate-6-c01-evidence/20261216-closure/holdout-incident-direct-evidence.json), [session index](gate-6-c01-evidence/20261216-closure/incident-session-index.json), [test/mutation audit](gate-6-c01-evidence/20261216-closure/holdout-mutation-and-test-scope-audit.json), [historical AST/header verification](gate-6-c01-evidence/20261216-closure/holdout-source-and-header-verification.json).

## Nội dung được đọc và đường thực thi

Hai test tại `tests/evals/test_self_service_dataset.py:64,76` gọi `load_dataset`, deserialize toàn file và validate cấu trúc/SELECT AST/metadata. Một test kiểm chain/counts, test kia assert một số date-role/missing-source/sample/rank constraints. Vì vậy **toàn questions/oracles có ở bộ nhớ worker**; không gọi đó là chỉ đọc hash hoặc chưa hề tiếp cận holdout.

Hai test không gọi API/LLM/model invoke, không thực thi oracle SQL trên warehouse, không ghi dataset/runtime và không in câu hỏi/SQL/giá trị oracle khi pass. `load_dataset/validate_dataset/validate_select` là Pydantic/AST/metadata validation; SELECT chỉ được parse. Baseline wrapper bỏ provider credentials/tracing kế thừa, chạy worker cwd/storage riêng ngoài checkout.

Những gì root G5 nhận được theo evidence đã thu: kết quả aggregate pass, tên/source của hai test và các constraint có sẵn trong source test. Không tìm thấy holdout failure, full holdout question/oracle payload trong các stage output được kiểm hoặc lệnh live holdout trong các tool calls liên quan đã kiểm. Scan tool blocks nhắc holdout không tìm thấy thao tác ghi holdout/runtime patch dựa trên nội dung đó; scan Python runtime hiện không có import/dispatch theo holdout filename, H-case ID hoặc marker categorical của test. Các scan hỗ trợ đối chiếu, không là chứng minh tuyệt đối mọi hoạt động ngoài transcript.

## Hash/provenance và quyết định

- Holdout hiện giữ SHA-256 **`c36be2d569b6b0062ee3283054f36e7018c7d3c68c0ad06551a77e18298bbeb7`**, đúng G0. Hash không được dùng riêng để kết luận tính độc lập.
- Chỉ stream header, dừng trước cases: split holdout, reference **1995-07-01**, expected source **`c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3`**. Development cùng reference/source; actual runner resolution UTC. Body dataset không được deserialize trong lượt C01 này.
- Reviewer Codex không triển khai/sửa runtime G2/G5 hoặc sinh đáp án holdout trong lượt quyết định này. Review incident dùng log và call graph/test source, không dùng đáp án holdout để điều chỉnh sản phẩm hoặc scorer.

**Giữ nguyên bộ frozen**, vì evidence xác định các lần validation cấu trúc đều pass; chưa phát hiện một holdout failure được dùng để phát triển hoặc payload câu hỏi/oracle được đưa vào runtime/provider. Điều kiện bắt buộc rotate của plan §3 chưa được chứng minh đã xảy ra. Không có cơ sở ép đổi dataset chỉ từ việc worker unit test đọc nó; làm vậy lúc này cũng thay nguồn frozen của G0 khi chưa có evidence cần thay.

Quyết định ghi **structural exposure đã công khai**, không chứng nhận bộ này hoàn toàn chưa ai biết nội dung, không xóa sự cố và không suy chắc chắn không có tuning ngoài phạm vi log được kiểm. Evidence về một failure/case dùng để phát triển xuất hiện sau này sẽ mở lại quyết định, chuyển case đó sang development và bổ sung holdout độc lập trước final theo plan. Kết quả acceptance cũ nếu có bị ảnh hưởng phải vô hiệu và refreeze; hiện chưa có live acceptance G6.

## Hợp đồng chạy offline giao C02

1. **Chạy đủ tests đã đăng ký**, gồm hai test cấu trúc; không dùng log 94 chọn lọc làm full pass. Có thể dùng wrapper hiện tại vì nó đã cô lập worker/env/storage và hai test trên là structural-only. C02 được giao kiểm lại wrapper/isolation như plan; nếu tests/harness thay đổi thì static audit này không tự áp dụng.
2. Stage evals được xác định trước là **kiểm offline có đọc holdout để validation**, có command/run ID, frozen hashes và raw output capture riêng. Không làm prompt/model/runtime calls bằng câu hỏi holdout, không sinh câu trả lời acceptance hoặc score candidate live.
3. Capture raw logs vào evidence riêng và giữ nguyên failure/rerun. Chỉ đưa status/counts/hashes vào báo cáo thông thường. Nếu assertion/schema/oracle fail, giữ raw ở phạm vi reviewer oracle, dừng phần đó để triage; không tự lấy ca/đáp án đi sửa prompt/router/SQL generator/verifier/expected output rồi tiếp tục coi bộ cũ là holdout độc lập.
4. Oracle/provenance/mẫu số độc lập là công việc **C02 chưa chạy**, có thể đọc dữ liệu đánh giá trong phạm vi oracle audit được giao; không dùng runtime verifier/model sinh đáp án làm oracle và không tuning sản phẩm theo holdout. Giữ tách technical/preflight, requirement/fact và quality/turn verdict.
5. Đây là quy trình kiểm có kiểm soát bằng worker, logging và ranh giới công việc, **không phải sandbox mật mã hoặc chặn egress tuyệt đối**. Không cần sửa wrapper hoặc loại test ở C01 để mở C02; C02 xác minh cơ chế chạy và refreeze nếu phát hiện cần sửa harness.

Hai test không chạy lại trong C01. Chưa chạy oracle/preflight/full regression, chưa gọi LLM holdout. **F02 của C01 được khép ở mức incident disposition và đầu vào C02**, với exposure limitation được giữ; qualification/PASS của holdout tiếp tục chờ C02 và các package acceptance đúng kế hoạch.
