# G4 — Planner, đối soát và hoàn thành đủ yêu cầu

**Trạng thái:** IMPLEMENTED; Gate 4 development scope được approve trên candidate `b6e8c3f55ace265966dbaaf502d0f6d85c8ab2943ccd56bf557d0878c73b4135`. Kết quả và giới hạn xác minh ở [implementation report §11](../reports/gate-4-report.md#11-final-remediation-and-gate-4-acceptance-on-current-candidate). **Ngày cập nhật:** 10/12/2026.  
**Nguồn chuẩn:** [plan tổng, G4 và mục 4.3–4.4/8](../../plans/self-service-analytics-generalization.md).  
**Đầu vào:** [G3](gate-3-implementation-plan.md) đạt nghiệm thu; G1 semantic/precision, G2 context, G0 oracle.  
**Report thực tế:** `docs/self-service-analytics-improvements/reports/gate-4-report.md`.

**Bàn giao sau G0 (bối cảnh khi lập plan):** G0 đã đóng với lỗi đã biết; plan remediation G1–G4 cũ vẫn SUPERSEDED. G4 phụ thuộc G3. Acceptance K01–K06 trong [handoff](../reports/gate-0-known-issues.md) gồm evidence binding task/dòng/cột, metric/date scope/sort/threshold, premise/completeness và provenance; không xác minh được thì giữ trạng thái unverified/partial. Kiểm biến thể hoán vị dữ liệu, context lấy mẫu, missing/duplicate selector, ratio/percent, ties, mixed date OR và stale artifact/resume. Binding phải dựa result gốc; chỉ sửa KPI không đủ chứng minh narrative đúng. Projection UI/persist/export thuộc G5.

## 1. Kết quả cần đạt

Một vòng phân tích chung cho câu đơn giản, xếp hạng, so sánh và điều tra mở. SQL chạy an toàn chưa đủ: số liệu phải đúng scope, thứ hạng đúng metric, câu trả lời phải đủ các mục tiêu. Câu đơn giản dùng một task nếu đủ; câu mở tự chọn một phân rã có dữ liệu, kiểm tiền đề và baseline, không đòi người dùng chọn dimension trước.

Giữ budget G3 và mọi guardrail. Không tạo phase request/SQL template riêng cho BA hoặc tăng giới hạn để đạt hai demo. G4 không triển khai lưu báo cáo/UI G5 và không thay G6 nghiệm thu toàn hệ thống.

## 2. Planner và requirements

Router dựa requirements/độ phức tạp, từ khóa chỉ là tín hiệu. Planner sinh `PlanDraft` nhỏ (goal, hypotheses, task description, expected output/requirement refs); backend tạo AnalysisPlan/task IDs và gắn budget/context. Không đưa runtime artifact/budget/role/source hash vào provider schema.

Chuỗi điều tra: kiểm premise/period totals → baseline → phân rã contribution → đề xuất kiểm tra tiếp trong budget. Một SQL có thể đáp ứng nhiều requirement, không bắt mọi câu có ba SQL. Baseline không sẵn thì ghi chưa đủ căn cứ; April không giảm thì sửa tiền đề và phân tích biến động thực thay vì tiếp tục kể câu chuyện doanh thu tụt.

Provider/schema error phải có trace và eval evidence. Fallback một task không được đồng nghĩa satisfied toàn bộ yêu cầu; vẫn đi completion gate. Evidence Analyzer đề xuất bước bổ sung, không tự chứng nhận fact. Replan chỉ khi có missing requirement và budget còn đủ, không vòng lặp vô hạn.

## 3. Verification trước thực thi

Tạo `src/agents/analytics/verification.py`, sử dụng sqlglot và metadata G1. Trả findings có code/severity/requirement refs/khả năng chứng minh, không chỉ bool.

| Điều cần kiểm | Ví dụ mâu thuẫn cần phát hiện |
| --- | --- |
| Metric/grain/JOIN | List-price thay net; count lines thay orders; partsupp thiếu khóa supplier |
| Date/scope/filter | Sai order/receipt cohort; bỏ MACHINERY; baseline không cùng tập nền |
| Ratio/sample | Mẫu số sai, HAVING không đủ 100 lines; mẫu 0 thành 0% |
| Ranking | ORDER BY total_shipments thay late_rate; sai asc/desc/top N |
| Group/geography | Supplier nation bị dùng làm customer nation |

Chấp nhận SQL tương đương: SUM(CASE), aggregate FILTER, CTE/alias, NULLIF và rounding lớp trình bày. Không so chuỗi SQL với template. Mâu thuẫn chứng minh được → feedback cho sửa SQL trong cùng retry/SQL/time budget; không chứng minh được → `unverifiable`, không hard-block chỉ vì ngoài mẫu và không cấp verified. AST/RBAC security vẫn có quyền chặn riêng.

## 4. Sau thực thi và fact

`VerifiedFact` giữ value/type/scale/unit, metric/definition version, scope, task/artifact/attempt ID, SQL hash và source/snapshot. Backend cấp trạng thái xác minh; LLM chỉ được chọn fact refs. Không biến float legacy thành exact Decimal hoặc verified.

1. Kiểm artifact lineage/context/source/attempt khớp execution thực; blocked/error artifact không thành bằng chứng thành công.
2. Kiểm đầy đủ dữ liệu: row count, limit/truncation, numerator/denominator và thứ tự ranking. Dùng toàn bộ artifact đã trả về, không chỉ preview gửi model.
3. Đối soát period totals, delta, % và tổng contribution = delta theo precision khai báo. Tiền Decimal HALF_UP khi hiển thị; count/membership/rank chính xác; DOUBLE tolerance riêng theo mục 4.4 plan tổng.
4. Rate từ số nguyên tử/mẫu; sample threshold áp trên đúng tập nền; tie không tạo hạng giả. Không kết luận toàn phân phối/top N từ dữ liệu bị cắt chưa đủ proof.
5. Query bổ sung/probe nếu cần dùng cùng budget G3, không có kênh warehouse ngoài pipeline. Hết budget giữ phần có căn cứ và ghi phần thiếu.

Không có dữ liệu sau filter đúng khác với thiếu nguồn. Target/promotion/return timestamp hoặc inventory history không tồn tại → requirement tương ứng unverifiable/insufficient, không xóa phần revenue đã trả lời được. Không gọi late rate “bất thường” khi thiếu SLA/baseline; contribution là phân rã số học, không chứng minh nhân quả.

## 5. Completion và tổng hợp

Mọi DIRECT/MULTI_STEP/CLI/approval resume đi qua verification + completion. Không để resume chỉ dựng TableArtifact rồi kết thúc ngoài graph. Requirements có verdict satisfied/missing/unverifiable/contradicted và evidence refs.

| Trạng thái | Kết quả |
| --- | --- |
| Đủ yêu cầu, fact đối soát | COMPLETED / answer |
| Có phần hợp lệ nhưng thiếu thiết yếu | PARTIAL / partial, nêu phần thiếu |
| Toàn yêu cầu thiếu nguồn | PARTIAL / insufficient_data; mô tả nguồn cần có |
| Thiếu scope | CLARIFICATION_REQUIRED, không SQL |
| Safety/technical failure | Giữ SECURITY_BLOCKED/ERROR, không đổi thành thành công |

Backend render số liệu và thứ hạng từ facts; model chọn refs và giải thích định tính. Con số không có căn cứ phải bỏ hoặc đánh dấu chưa kiểm chứng, citation đơn thuần không là proof. Kiểm narrative định lượng trước lưu/return, gồm các khẳng định “cao nhất”, “thứ hai” và % đóng góp.

Requirement next checks có phần trả lời riêng, gắn bằng chứng/giới hạn phù hợp: không tạo ROI hoặc tác động ngân sách khi không có dữ liệu. Không gọi tương quan là nguyên nhân quy trình. Persist verification/facts/requirements/context cùng turn, qua canonical precision G1 và projection quyền.

## 6. Trình tự và file

| Bước | Thay đổi | Bằng chứng |
| --- | --- | --- |
| T0 | Baseline G3, yêu cầu hai demo và oracle | Không sửa question/expected để né failure |
| T1 | Draft planner/router và backend runtime plan | Provider schema smoke, một task có thể đủ nhiều yêu cầu |
| T2 | Pre-execution verification | SQL tương đương pass, ORDER BY/grain/date sai có feedback |
| T3 | Post-execution fact/Decimal/lineage/coverage | Truncation không tạo proof giả, contribution khớp |
| T4 | Completion dùng chung mọi đường | DIRECT/CLI/resume không bỏ yêu cầu |
| T5 | Numeric rendering/narrative checks/persistence | Rank/summary thống nhất artifact, legacy chưa verified |
| T6 | Live demos/open cases/regression/report | Đạt điều kiện G4, không tăng budget |

File: analytics `verification.py` mới, `graph.py`, `nodes.py`, `planner.py`, `task_executor.py`, `evidence_analyzer.py`, `response_synthesizer.py`, `artifact_context.py`; prompt planner/evidence/presentation/SQL; `src/agents/supervisor.py`, `src/utils/response_assembler.py`, `src/api/resource_approval.py`, models analysis/artifacts/state. Source lookup qua graphify trước sửa caller.

## 7. Ma trận test và live

Thêm `tests/agents/test_analysis_verification.py`, mở rộng `tests/agents/test_analysis_completeness.py`, `tests/test_semantic_validator.py`, `tests/test_response_assembler.py`, approval/CLI integration. Test cần chạy cả graph/full API, không chỉ verifier unit.

| Ca | Điều kiện pass |
| --- | --- |
| CASE/FILTER/CTE/alias/NULLIF tương đương | Không bắt viết đúng template |
| Wrong ranking/date/filter/grain/sample | Bắt mâu thuẫn, feedback hữu ích; sửa trong budget |
| Phức tạp không chứng minh được | Unverifiable, không confidence giả hoặc reject do ngoài BA |
| Truncated preview/result | Không suy toàn cục; aggregate bổ sung có budget hoặc partial |
| Contribution/zero baseline/ties | Đối soát đúng; % undefined không bịa; thứ hạng không sai |
| Bỏ next checks, narrative đổi supplier thứ hai | Completion/numeric check bắt lỗi |
| Missing source/no-data/partial | Response type đúng, giữ phần hợp lệ |
| DIRECT/MULTI_STEP/CLI/pending resume | Cùng verifier/completion, canonical lineage giữ nguyên |
| Fallback/provider failure/budget exhaustion | Không silent complete; report đủ lỗi |

Hai demo giữ nguyên văn trong development. Chạy live cùng source/model/settings, kèm query đơn January và open April investigation, biến thể supplier↔ship mode/date/filter/sort. Demo phải đúng số lẫn đủ ý; điều tra tự chọn ít nhất một phân rã có contribution đối soát. G6 mới đánh giá final holdout; không tuning trên holdout trong G4.

## 8. Lệnh, DoD và report

```powershell
.venv\Scripts\python.exe scripts/run_chat_first_backend.py
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m evals.self_service_runner --dataset evals/datasets/self_service_development_vi.json --db-path data/tpch.duckdb --route full --live --repeat 3 --run-label gate-4-quality
graphify update .
```

Đăng ký test mới vào wrapper cô lập; CLI runner theo G0, không chạy pytest với production storage.

- [ ] Mọi bullet G4 có implementation/test, kể cả DIRECT và resume.
- [ ] Hai demo đạt số liệu/scope/đủ mục tiêu, open investigation đối soát được; simple query không bị ép nhiều task.
- [ ] Numeric/rank narrative từ fact, không verified ngoài khả năng proof; requirement thiếu không bị giấu.
- [ ] SQL equivalent/ad-hoc có đường xử lý; không BA registry/template equality.
- [ ] Probe/repair/replan dùng G3, không vượt retry/time/task/SQL cap.
- [ ] Regression/Ruff/integrity pass; report có run IDs, fact/requirement lineage, lỗi provider và gaps còn lại.

Rollback giữ payload version và dữ liệu, không backfill verified legacy hoặc xóa artifact. G5 nhận canonical response_type/verification/facts để hiển thị/lưu. Dùng ponytail/graphify/requesting-code-review; không thêm LLM judge làm nguồn sự thật hay dependency mới.

## 9. Remediation đủ mục tiêu và điều tra mở sau G0

### 9.1. DEV-01 — một task có thể đủ nhiều mục tiêu

`quarter_totals=not_assessed` trong baseline là thiếu phép mapping/đối soát, không tự chứng minh SQL sai. Bảng năm segment có Q1/Q2; response vẫn thiếu tổng/delta/% và next checks. Requirements phải tách các mục tiêu độc lập nhưng cho phép nhiều requirement cùng dùng một artifact.

Backend chỉ derive tổng từ phân rã khi chứng minh grain, partition không chồng lắp và coverage đầy đủ, kể cả nhóm null; dùng số canonical chưa làm tròn. Không cộng preview/top-N hoặc các số đã làm tròn rồi gắn exact total. Nếu không đủ proof, query aggregate bổ sung trong budget hoặc trả partial rõ phần chưa đối soát. Evaluator chỉ áp các projection/derivation có metadata và proof, không đoán shape theo DEV ID.

Đối soát totals/delta/% và contribution theo precision; mẫu baseline 0 thì % undefined. Next checks phải trả lời mục tiêu định tính có căn cứ và giới hạn. Narrative được review bằng rubric; LLM không tự cấp nhãn verified cho lời giải thích hoặc quan hệ nhân quả. Chạy cả một SQL đủ bằng chứng và nhiều SQL, reorder/paraphrase mục tiêu, đổi kỳ/metric/dimension.

### 9.2. DEV-02 — toàn bảng và các mức truncation

Sau G1/G2 chuẩn hóa unit/date role, kiểm full membership, count, denominator, sample floor và exact rank trên cùng cohort; matching top supplier không đủ PASS. So rate theo precision/unit đã khai báo; tỷ lệ trình bày đã round không quyết định thứ tự gốc. G4 cần lineage phân biệt full result, model preview và UI view; narrative không được báo mất hàng ở full result chỉ vì preview ngắn.

### 9.3. DEV-05 — kiểm premise trước diễn giải

Planner nhận comparison scope/policy đã chuẩn hóa ở G2, chọn dimension từ semantic metadata G1 theo câu hỏi và khả năng lấy dữ liệu trong budget G3. Query kiểm premise trước; nếu không giảm hoặc chưa đủ coverage/baseline thì sửa cách diễn đạt hoặc trả limitation/clarification thích hợp. Chỉ phân rã sau khi có cơ sở so sánh; contribution không là bằng chứng nhân quả. Không tăng số task hoặc đổi cohort để tạo mức giảm.

### 9.4. Review và báo cáo xuyên gate

Các bước triển khai, file và acceptance nằm trong T0–T6 của gate này và [implementation plan sửa lỗi, mục 8–10](remediation-implementation-plan.md). [Báo cáo Word](../reports/agent-remediation-report.docx) chỉ ghi quá trình và kết quả thực tế sau mỗi bước. Dùng cùng scorer/source/model/config khi so baseline và candidate; append development variants, giữ holdout frozen cho G6 và giữ raw artifacts.

Subagent `gpt-6.1-sol` / `xhigh` review read-only tất cả diff thực tế, gồm evaluator, backend và frontend request/context plumbing nếu có. Lặp fix/check/review đến `APPROVE` đúng fingerprint cuối, không còn Critical/Important. Verdict plan, verdict code và narrative review phải ghi riêng; chưa có implementation thì không ghi code approved. Report ghi cả failure/provider error, chưa kiểm chứng và lý do, không chỉ các ca pass.
