# Business analytics manual review

Status: pending_review

Review the answer prose, scope, caveats, verified facts, and evidence for each case.

## BA23

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Dùng chênh ngày nhận trừ ngày cam kết lớn hơn bảy ngày. Trả số dòng nhận, số dòng trễ nặng và tỷ lệ. Xếp theo số dòng trễ nặng, dùng mã nhà cung cấp khi đồng hạng. Tín hiệu dùng để ưu tiên kiểm tra quy trình.

### Reviewer notes

(none)

### Actual answer

Artifact SQL does not match the validated Phase 7 request.

### Analysis scope

<pre>
null
</pre>

### Result tables

<pre>
[]
</pre>

### Verified facts

<pre>
[]
</pre>

### Executed evidence

<pre>
[]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## BA24

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Lấy chênh giữa ngày đặt và ngày nhận muộn nhất của từng đơn. Tính p90 nội suy trên các đơn có mọi dòng được ghi nhận trước 01/04/1996, báo riêng số đơn nhận xong và số chưa xong theo khu vực khách hàng. p90 chỉ đại diện cho các đơn đã nhận xong.

### Reviewer notes

(none)

### Actual answer

Không có artifact thực thi thành công để xác minh yêu cầu phân tích.

### Analysis scope

<pre>
null
</pre>

### Result tables

<pre>
[]
</pre>

### Verified facts

<pre>
[]
</pre>

### Executed evidence

<pre>
[]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## BA26

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Tính lượng đặt × ps_supplycost theo cặp SKU–nhà cung cấp. Trả giá vốn từng nguồn và tỷ trọng trên toàn bộ giá vốn quý. Trả cộng dồn cả năm nguồn theo mẫu số toàn nguồn. KPI là ước tính trên dòng đặt hàng, TPC-H không có hóa đơn mua hàng.

### Reviewer notes

(none)

### Actual answer

SQL đã duyệt không khớp phạm vi KPI đã lưu.

### Analysis scope

<pre>
null
</pre>

### Result tables

<pre>
[]
</pre>

### Verified facts

<pre>
[]
</pre>

### Executed evidence

<pre>
[]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## BA27

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Lọc khối lượng đặt quý theo SKU và lọc ps_availqty ở cấp cặp SKU–nhà cung cấp trước khi so sánh. Trả lượng đặt, các mã nguồn rẻ/đắt nhất, giá và chênh giá trên một đơn vị. Mức cung ứng và giá lấy từ snapshot danh mục.

### Reviewer notes

(none)

### Actual answer

SQL đã duyệt không khớp phạm vi KPI đã lưu.

### Analysis scope

<pre>
null
</pre>

### Result tables

<pre>
[]
</pre>

### Verified facts

<pre>
[]
</pre>

### Executed evidence

<pre>
[]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## BA28

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Đếm nhà cung cấp thực có trên lineitem trong kỳ. Kiểm tra có ít nhất một mã khác trong partsupp với ps_availqty &gt; 0. Trả lượng đặt và số nguồn khác. Danh mục chỉ gợi ý nguồn để xác minh khả năng thay thế.

### Reviewer notes

(none)

### Actual answer

SQL đã duyệt không khớp phạm vi KPI đã lưu.

### Analysis scope

<pre>
null
</pre>

### Result tables

<pre>
[]
</pre>

### Verified facts

<pre>
[]
</pre>

### Executed evidence

<pre>
[]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## BA29

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Tính ps_availqty × ps_supplycost cho từng cặp SKU–nhà cung cấp rồi nhóm theo khu vực của nhà cung cấp. Mẫu số là tổng giá trị cùng snapshot. Nêu đúng bản chất là lượng sẵn cung ứng, không suy diễn tồn kho nội bộ hay cuối kỳ.

### Reviewer notes

(none)

### Actual answer

Đã xảy ra lỗi trong quá trình xử lý: &#x27;NoneType&#x27; object has no attribute &#x27;label&#x27;

### Analysis scope

<pre>
null
</pre>

### Result tables

<pre>
[]
</pre>

### Verified facts

<pre>
[]
</pre>

### Executed evidence

<pre>
[]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## BA30

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Nêu thiếu tồn kho theo SKU, kho và thời gian, cùng dữ liệu nhu cầu không được đáp ứng như đơn hủy, đơn chờ hoặc lượt thử đặt hàng. ps_availqty là số liệu theo cặp SKU–nhà cung cấp trong snapshot. Không dùng doanh số bằng 0 để suy ra đã hết hàng, cũng không đưa ra số mất doanh thu.

### Reviewer notes

(none)

### Actual answer

Không thể xác minh kết quả phân tích.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;stockout_lost_sales&quot;,
  &quot;metric_id&quot;: &quot;stockout_lost_sales&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-03-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;1996-03&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: null,
  &quot;group_by&quot;: [],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: &quot;Phép phân tích dùng snapshot nguồn, không có cột ngày nghiệp vụ.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: null,
  &quot;min_sample_size&quot;: null,
  &quot;discount_threshold_rate&quot;: null,
  &quot;discount_cap_rate&quot;: null,
  &quot;severe_lateness_days&quot;: null,
  &quot;completion_cutoff_date&quot;: null,
  &quot;quantile&quot;: null,
  &quot;min_ordered_quantity&quot;: null,
  &quot;min_available_quantity&quot;: null,
  &quot;min_eligible_suppliers&quot;: null,
  &quot;simulation_assumption&quot;: null
}
</pre>

### Result tables

<pre>
[]
</pre>

### Verified facts

<pre>
[]
</pre>

### Executed evidence

<pre>
[]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>
