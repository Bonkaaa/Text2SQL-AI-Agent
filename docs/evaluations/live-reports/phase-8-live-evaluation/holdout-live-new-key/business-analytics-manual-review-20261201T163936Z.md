# Business analytics manual review

Status: pending_review

Review the answer prose, scope, caveats, verified facts, and evidence for each case.

## H-BA03

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Trả đủ tháng 1, 2, 3 theo thứ tự. Mỗi tháng có doanh thu thuần, số đơn và AOV = doanh thu thuần / số đơn. Nêu tháng đảo chiều nếu diễn biến không tăng đều.

### Reviewer notes

(none)

### Actual answer

Doanh thu thuần giảm rồi tăng, đổi chiều tại 02/1996 trong chuỗi tháng đủ độ phủ 01/1996–03/1996. 01/1996: 258,549,593.2963; 02/1996: 239,744,055.5279; 03/1996: 270,586,210.6273. AOV được tính từ tổng doanh thu chia số đơn của từng tháng.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;monthly_trend&quot;,
  &quot;metric_id&quot;: &quot;net_revenue&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ tháng được xác nhận trong manifest của snapshot TPC-H golden.&quot;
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Doanh thu, số đơn và AOV · Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;month&quot;,
      &quot;net_revenue&quot;,
      &quot;order_count&quot;,
      &quot;average_order_value&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;month&quot;: &quot;1996-01-01&quot;,
        &quot;net_revenue&quot;: &quot;258549593.2963&quot;,
        &quot;order_count&quot;: 1914,
        &quot;average_order_value&quot;: &quot;135083.3821&quot;
      },
      {
        &quot;month&quot;: &quot;1996-02-01&quot;,
        &quot;net_revenue&quot;: &quot;239744055.5279&quot;,
        &quot;order_count&quot;: 1759,
        &quot;average_order_value&quot;: &quot;136295.6541&quot;
      },
      {
        &quot;month&quot;: &quot;1996-03-01&quot;,
        &quot;net_revenue&quot;: &quot;270586210.6273&quot;,
        &quot;order_count&quot;: 1966,
        &quot;average_order_value&quot;: &quot;137632.8640&quot;
      }
    ],
    &quot;total_row_count&quot;: 3
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;465b7e59-8226-4faa-890f-8cca50e23758&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-02-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-01&quot;,
    &quot;value&quot;: &quot;258549593.2963&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-01-01&quot;,
      &quot;net_revenue&quot;: &quot;258549593.2963&quot;,
      &quot;order_count&quot;: 1914,
      &quot;average_order_value&quot;: &quot;135083.3821&quot;,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;cb656eae-9a41-4bbf-ae88-b2762347f282&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-02-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-01&quot;,
    &quot;value&quot;: 1914,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-01-01&quot;,
      &quot;net_revenue&quot;: &quot;258549593.2963&quot;,
      &quot;order_count&quot;: 1914,
      &quot;average_order_value&quot;: &quot;135083.3821&quot;,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;f09a2565-9cce-433f-bb6d-66e1a1ba5dc9&quot;,
    &quot;metric_id&quot;: &quot;average_order_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-02-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-01&quot;,
    &quot;value&quot;: &quot;135083.3821&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount)) / COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-01-01&quot;,
      &quot;net_revenue&quot;: &quot;258549593.2963&quot;,
      &quot;order_count&quot;: 1914,
      &quot;average_order_value&quot;: &quot;135083.3821&quot;,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;d308f9e9-7f5b-4e60-97ec-5aa9ef594b6d&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-03-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-02&quot;,
    &quot;value&quot;: &quot;239744055.5279&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-02-01&quot;,
      &quot;net_revenue&quot;: &quot;239744055.5279&quot;,
      &quot;order_count&quot;: 1759,
      &quot;average_order_value&quot;: &quot;136295.6541&quot;,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;cde5b159-23d1-459f-8162-7ce3cd25cd0c&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-03-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-02&quot;,
    &quot;value&quot;: 1759,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-02-01&quot;,
      &quot;net_revenue&quot;: &quot;239744055.5279&quot;,
      &quot;order_count&quot;: 1759,
      &quot;average_order_value&quot;: &quot;136295.6541&quot;,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;8de6ebe2-f3fe-42dd-82c7-602857c41bba&quot;,
    &quot;metric_id&quot;: &quot;average_order_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-03-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-02&quot;,
    &quot;value&quot;: &quot;136295.6541&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount)) / COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-02-01&quot;,
      &quot;net_revenue&quot;: &quot;239744055.5279&quot;,
      &quot;order_count&quot;: 1759,
      &quot;average_order_value&quot;: &quot;136295.6541&quot;,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;5ca124e6-e816-4d54-96c0-cd44db73694b&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-03&quot;,
    &quot;value&quot;: &quot;270586210.6273&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-03-01&quot;,
      &quot;net_revenue&quot;: &quot;270586210.6273&quot;,
      &quot;order_count&quot;: 1966,
      &quot;average_order_value&quot;: &quot;137632.8640&quot;,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;64f11df8-f019-493f-b1fb-be135df65287&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-03&quot;,
    &quot;value&quot;: 1966,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-03-01&quot;,
      &quot;net_revenue&quot;: &quot;270586210.6273&quot;,
      &quot;order_count&quot;: 1966,
      &quot;average_order_value&quot;: &quot;137632.8640&quot;,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;7bb147f0-4e09-4d61-be08-35ad1597c493&quot;,
    &quot;metric_id&quot;: &quot;average_order_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-03&quot;,
    &quot;value&quot;: &quot;137632.8640&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount)) / COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-03-01&quot;,
      &quot;net_revenue&quot;: &quot;270586210.6273&quot;,
      &quot;order_count&quot;: 1966,
      &quot;average_order_value&quot;: &quot;137632.8640&quot;,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;1da8ab80-f5ec-41c0-a118-960e7e75a0be&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH months(month_start) AS (SELECT * FROM (VALUES (CAST(&#x27;1996-01-01&#x27; AS DATE)), (CAST(&#x27;1996-02-01&#x27; AS DATE)), (CAST(&#x27;1996-03-01&#x27; AS DATE))) AS _values), monthly AS (SELECT months.month_start AS month, SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) AS net_revenue, COUNT(DISTINCT orders.o_orderkey) AS order_count FROM months LEFT JOIN orders ON orders.o_orderdate &gt;= months.month_start AND orders.o_orderdate &lt; months.month_start + INTERVAL &#x27;1&#x27; MONTH LEFT JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey GROUP BY months.month_start) SELECT CAST(month AS TEXT) AS month, CAST(net_revenue AS TEXT) AS net_revenue, order_count FROM monthly ORDER BY month LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA05

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Trả doanh thu thuần thực tế của mỗi khu vực trong quý. Yêu cầu bảng chỉ tiêu có kỳ, khu vực, định nghĩa KPI và giá trị mục tiêu. Để trống % đạt và kết luận hụt kế hoạch khi thiếu chỉ tiêu.

### Reviewer notes

(none)

### Actual answer

Doanh thu thuần thực tế trong 1996-01-01..1996-04-01: AMERICA: 159,485,136.2071; AFRICA: 156,051,733.2648; EUROPE: 153,527,565.0785; ASIA: 150,253,012.2499; MIDDLE EAST: 149,562,412.6512. Chưa thể tính tỷ lệ đạt hay xác định khu vực hụt kế hoạch vì TPC-H không có bảng chỉ tiêu.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;actual_vs_target&quot;,
  &quot;metric_id&quot;: &quot;net_revenue&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;1996-01-01..1996-04-01&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;customer_region&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: null,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: null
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Doanh thu thực tế theo khu vực · 1996-01-01..1996-04-01&quot;,
    &quot;columns&quot;: [
      &quot;region&quot;,
      &quot;actual_net_revenue&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;region&quot;: &quot;AMERICA&quot;,
        &quot;actual_net_revenue&quot;: &quot;159485136.2071&quot;
      },
      {
        &quot;region&quot;: &quot;AFRICA&quot;,
        &quot;actual_net_revenue&quot;: &quot;156051733.2648&quot;
      },
      {
        &quot;region&quot;: &quot;EUROPE&quot;,
        &quot;actual_net_revenue&quot;: &quot;153527565.0785&quot;
      },
      {
        &quot;region&quot;: &quot;ASIA&quot;,
        &quot;actual_net_revenue&quot;: &quot;150253012.2499&quot;
      },
      {
        &quot;region&quot;: &quot;MIDDLE EAST&quot;,
        &quot;actual_net_revenue&quot;: &quot;149562412.6512&quot;
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;0eff5ff1-c8c9-45d2-b674-1ce823a3ce67&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;159485136.2071&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;890626a2-9561-4beb-a6f8-907a67df7be8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;1&quot;,
      &quot;dimension_value&quot;: &quot;AMERICA&quot;,
      &quot;actual&quot;: &quot;159485136.2071&quot;,
      &quot;order_count&quot;: 1152,
      &quot;target&quot;: null,
      &quot;variance&quot;: null,
      &quot;achievement_pct&quot;: null
    }
  },
  {
    &quot;fact_id&quot;: &quot;e41e1333-5bc6-4082-a7a2-26787aeca95b&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;156051733.2648&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;890626a2-9561-4beb-a6f8-907a67df7be8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;0&quot;,
      &quot;dimension_value&quot;: &quot;AFRICA&quot;,
      &quot;actual&quot;: &quot;156051733.2648&quot;,
      &quot;order_count&quot;: 1151,
      &quot;target&quot;: null,
      &quot;variance&quot;: null,
      &quot;achievement_pct&quot;: null
    }
  },
  {
    &quot;fact_id&quot;: &quot;186fb028-4db4-429c-b21f-c40e40d0de71&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;153527565.0785&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;890626a2-9561-4beb-a6f8-907a67df7be8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;3&quot;,
      &quot;dimension_value&quot;: &quot;EUROPE&quot;,
      &quot;actual&quot;: &quot;153527565.0785&quot;,
      &quot;order_count&quot;: 1103,
      &quot;target&quot;: null,
      &quot;variance&quot;: null,
      &quot;achievement_pct&quot;: null
    }
  },
  {
    &quot;fact_id&quot;: &quot;49bf8bcf-1805-407d-9709-470c0ac927cf&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;150253012.2499&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;890626a2-9561-4beb-a6f8-907a67df7be8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;2&quot;,
      &quot;dimension_value&quot;: &quot;ASIA&quot;,
      &quot;actual&quot;: &quot;150253012.2499&quot;,
      &quot;order_count&quot;: 1136,
      &quot;target&quot;: null,
      &quot;variance&quot;: null,
      &quot;achievement_pct&quot;: null
    }
  },
  {
    &quot;fact_id&quot;: &quot;3b7a94e5-0035-42ea-a63c-85f285f5bbf8&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;149562412.6512&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;890626a2-9561-4beb-a6f8-907a67df7be8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;4&quot;,
      &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
      &quot;actual&quot;: &quot;149562412.6512&quot;,
      &quot;order_count&quot;: 1097,
      &quot;target&quot;: null,
      &quot;variance&quot;: null,
      &quot;achievement_pct&quot;: null
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;890626a2-9561-4beb-a6f8-907a67df7be8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH control AS (SELECT CAST(COALESCE(SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)), 0) AS TEXT) AS control_actual, COUNT(DISTINCT orders.o_orderkey) AS control_order_count FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey WHERE orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)), region_actual AS (SELECT region.r_regionkey AS region_key, SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) AS actual, COUNT(DISTINCT orders.o_orderkey) AS order_count FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey JOIN customer ON orders.o_custkey = customer.c_custkey JOIN nation ON customer.c_nationkey = nation.n_nationkey JOIN region ON nation.n_regionkey = region.r_regionkey WHERE orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY region.r_regionkey) SELECT CAST(region.r_regionkey AS TEXT) AS dimension_key, region.r_name AS dimension_value, CAST(COALESCE(region_actual.actual, 0) AS TEXT) AS actual, COALESCE(region_actual.order_count, 0) AS order_count, control.control_actual, control.control_order_count FROM region LEFT JOIN region_actual ON region_actual.region_key = region.r_regionkey CROSS JOIN control ORDER BY region_actual.actual DESC, dimension_key LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [
    {
      &quot;code&quot;: &quot;SALES_TARGET_SOURCE_MISSING&quot;,
      &quot;message&quot;: &quot;TPC-H không chứa bảng chỉ tiêu doanh thu theo kỳ và khu vực khách hàng.&quot;,
      &quot;required_data&quot;: [
        &quot;kỳ kế hoạch&quot;,
        &quot;khóa khu vực khách hàng&quot;,
        &quot;định nghĩa và phiên bản KPI&quot;,
        &quot;đơn vị tiền&quot;,
        &quot;giá trị mục tiêu&quot;,
        &quot;phiên bản kế hoạch&quot;
      ]
    }
  ],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA06

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Lấy lần đặt đầu trong toàn bộ lịch sử có trong nguồn rồi lọc quý I/1993. Đếm theo khách, giữ cả phân khúc có 0 khách mới, xác định phân khúc đứng đầu và ghi rõ giới hạn lịch sử quan sát.

### Reviewer notes

(none)

### Actual answer

Phân khúc HOUSEHOLD có nhiều khách mua lần đầu nhất với 87 khách. Đây là lần đầu trong lịch sử quan sát từ 1992-01-01.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;customer_acquisition&quot;,
  &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1993-01-01&quot;,
    &quot;end_date&quot;: &quot;1993-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1993&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;market_segment&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1992-01-01&quot;,
      &quot;1992-02-01&quot;,
      &quot;1992-03-01&quot;,
      &quot;1992-04-01&quot;,
      &quot;1992-05-01&quot;,
      &quot;1992-06-01&quot;,
      &quot;1992-07-01&quot;,
      &quot;1992-08-01&quot;,
      &quot;1992-09-01&quot;,
      &quot;1992-10-01&quot;,
      &quot;1992-11-01&quot;,
      &quot;1992-12-01&quot;,
      &quot;1993-01-01&quot;,
      &quot;1993-02-01&quot;,
      &quot;1993-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: &quot;1992-01-01&quot;,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1993&quot;,
    &quot;columns&quot;: [
      &quot;segment&quot;,
      &quot;new_customers&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
        &quot;new_customers&quot;: 87
      },
      {
        &quot;segment&quot;: &quot;FURNITURE&quot;,
        &quot;new_customers&quot;: 81
      },
      {
        &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
        &quot;new_customers&quot;: 80
      },
      {
        &quot;segment&quot;: &quot;MACHINERY&quot;,
        &quot;new_customers&quot;: 79
      },
      {
        &quot;segment&quot;: &quot;BUILDING&quot;,
        &quot;new_customers&quot;: 75
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;1170308a-c7c8-4b12-9d23-34d5f7029d61&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;HOUSEHOLD&quot;,
    &quot;value&quot;: 87,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 87,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1439350e-42f7-4a02-89bb-f7b136c23a9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
      &quot;new_customers&quot;: 87
    }
  },
  {
    &quot;fact_id&quot;: &quot;bf1af847-d5cf-486f-b461-95b63f8f6ff4&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;FURNITURE&quot;,
    &quot;value&quot;: 81,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 81,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1439350e-42f7-4a02-89bb-f7b136c23a9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;FURNITURE&quot;,
      &quot;new_customers&quot;: 81
    }
  },
  {
    &quot;fact_id&quot;: &quot;a29e960e-e385-4dbd-bbbb-24161787d1fe&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;AUTOMOBILE&quot;,
    &quot;value&quot;: 80,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 80,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1439350e-42f7-4a02-89bb-f7b136c23a9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
      &quot;new_customers&quot;: 80
    }
  },
  {
    &quot;fact_id&quot;: &quot;7826b5f2-3774-4dbe-b8d2-263cde16aa39&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;MACHINERY&quot;,
    &quot;value&quot;: 79,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 79,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1439350e-42f7-4a02-89bb-f7b136c23a9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;MACHINERY&quot;,
      &quot;new_customers&quot;: 79
    }
  },
  {
    &quot;fact_id&quot;: &quot;ede82c60-1ed2-48b1-8626-54e97344dfd5&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;BUILDING&quot;,
    &quot;value&quot;: 75,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 75,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1439350e-42f7-4a02-89bb-f7b136c23a9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;BUILDING&quot;,
      &quot;new_customers&quot;: 75
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;1439350e-42f7-4a02-89bb-f7b136c23a9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH first_order AS (SELECT o_custkey, MIN(o_orderdate) AS first_date FROM orders WHERE o_orderdate &gt;= CAST(&#x27;1992-01-01&#x27; AS DATE) GROUP BY o_custkey), segments AS (SELECT DISTINCT c_mktsegment AS segment FROM customer) SELECT segments.segment, COUNT(DISTINCT c.c_custkey) FILTER(WHERE first_order.first_date &gt;= CAST(&#x27;1993-01-01&#x27; AS DATE) AND first_order.first_date &lt; CAST(&#x27;1993-04-01&#x27; AS DATE)) AS new_customers FROM segments LEFT JOIN customer AS c ON c.c_mktsegment = segments.segment LEFT JOIN first_order ON first_order.o_custkey = c.c_custkey GROUP BY segments.segment ORDER BY new_customers DESC, segments.segment), phase5_evidence AS (SELECT result.\&quot;segment\&quot;, result.\&quot;new_customers\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;segment\&quot;, NULL AS \&quot;new_customers\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;segment\&quot;, \&quot;new_customers\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, new_customers DESC, segment ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA07

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Tử số là số khách mua ở cả hai quý. Mẫu số là toàn bộ khách đã mua quý IV/1995 trong cùng phân khúc. Trả cả hai số đếm và tỷ lệ, xác định phân khúc có tỷ lệ thấp nhất.

### Reviewer notes

(none)

### Actual answer

Phân khúc FURNITURE có tỷ lệ quay lại thấp nhất: 341/819 khách (41.6361%).

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;cohort_retention&quot;,
  &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1995-10-01&quot;,
    &quot;end_date&quot;: &quot;1996-01-01&quot;,
    &quot;label&quot;: &quot;Q4/1995&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;market_segment&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1995-10-01&quot;,
      &quot;1995-11-01&quot;,
      &quot;1995-12-01&quot;,
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;segment&quot;,
      &quot;cohort_customers&quot;,
      &quot;returned_customers&quot;,
      &quot;repeat_purchase_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;segment&quot;: &quot;FURNITURE&quot;,
        &quot;cohort_customers&quot;: 819,
        &quot;returned_customers&quot;: 341,
        &quot;repeat_purchase_pct&quot;: 41.6361
      },
      {
        &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
        &quot;cohort_customers&quot;: 840,
        &quot;returned_customers&quot;: 350,
        &quot;repeat_purchase_pct&quot;: 41.6667
      },
      {
        &quot;segment&quot;: &quot;BUILDING&quot;,
        &quot;cohort_customers&quot;: 916,
        &quot;returned_customers&quot;: 415,
        &quot;repeat_purchase_pct&quot;: 45.3057
      },
      {
        &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
        &quot;cohort_customers&quot;: 857,
        &quot;returned_customers&quot;: 397,
        &quot;repeat_purchase_pct&quot;: 46.3244
      },
      {
        &quot;segment&quot;: &quot;MACHINERY&quot;,
        &quot;cohort_customers&quot;: 882,
        &quot;returned_customers&quot;: 420,
        &quot;repeat_purchase_pct&quot;: 47.619
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;da034022-200b-40db-a8ac-30fbb908d587&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;FURNITURE&quot;,
    &quot;value&quot;: &quot;41.6361&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 341,
    &quot;denominator&quot;: 819,
    &quot;artifact_id&quot;: &quot;47e7a91a-9ff1-4419-b27c-775e2e430f32&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * returned_customers / cohort_customers&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;FURNITURE&quot;,
      &quot;cohort_customers&quot;: 819,
      &quot;returned_customers&quot;: 341,
      &quot;repeat_purchase_pct&quot;: 41.6361
    }
  },
  {
    &quot;fact_id&quot;: &quot;e7bf4d48-7517-4193-afde-12c433f8bb21&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;HOUSEHOLD&quot;,
    &quot;value&quot;: &quot;41.6667&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 350,
    &quot;denominator&quot;: 840,
    &quot;artifact_id&quot;: &quot;47e7a91a-9ff1-4419-b27c-775e2e430f32&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * returned_customers / cohort_customers&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
      &quot;cohort_customers&quot;: 840,
      &quot;returned_customers&quot;: 350,
      &quot;repeat_purchase_pct&quot;: 41.6667
    }
  },
  {
    &quot;fact_id&quot;: &quot;213012e5-1f2e-403d-aea2-d4d097fa8838&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;BUILDING&quot;,
    &quot;value&quot;: &quot;45.3057&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 415,
    &quot;denominator&quot;: 916,
    &quot;artifact_id&quot;: &quot;47e7a91a-9ff1-4419-b27c-775e2e430f32&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * returned_customers / cohort_customers&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;BUILDING&quot;,
      &quot;cohort_customers&quot;: 916,
      &quot;returned_customers&quot;: 415,
      &quot;repeat_purchase_pct&quot;: 45.3057
    }
  },
  {
    &quot;fact_id&quot;: &quot;9e168336-264c-4e11-b2b8-9a908d00e07a&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;AUTOMOBILE&quot;,
    &quot;value&quot;: &quot;46.3244&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 397,
    &quot;denominator&quot;: 857,
    &quot;artifact_id&quot;: &quot;47e7a91a-9ff1-4419-b27c-775e2e430f32&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * returned_customers / cohort_customers&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
      &quot;cohort_customers&quot;: 857,
      &quot;returned_customers&quot;: 397,
      &quot;repeat_purchase_pct&quot;: 46.3244
    }
  },
  {
    &quot;fact_id&quot;: &quot;9bf04452-b98e-4e22-b508-3e179e5904b2&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;MACHINERY&quot;,
    &quot;value&quot;: &quot;47.619&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 420,
    &quot;denominator&quot;: 882,
    &quot;artifact_id&quot;: &quot;47e7a91a-9ff1-4419-b27c-775e2e430f32&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * returned_customers / cohort_customers&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;MACHINERY&quot;,
      &quot;cohort_customers&quot;: 882,
      &quot;returned_customers&quot;: 420,
      &quot;repeat_purchase_pct&quot;: 47.619
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;47e7a91a-9ff1-4419-b27c-775e2e430f32&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH cohort AS (SELECT DISTINCT o_custkey FROM orders WHERE o_orderdate &gt;= CAST(&#x27;1995-10-01&#x27; AS DATE) AND o_orderdate &lt; CAST(&#x27;1996-01-01&#x27; AS DATE)), returned AS (SELECT DISTINCT o_custkey FROM orders WHERE o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)) SELECT c.c_mktsegment AS segment, COUNT(DISTINCT cohort.o_custkey) AS cohort_customers, COUNT(DISTINCT returned.o_custkey) FILTER(WHERE NOT cohort.o_custkey IS NULL) AS returned_customers, ROUND(100.0 * COUNT(DISTINCT returned.o_custkey) FILTER(WHERE NOT cohort.o_custkey IS NULL) / NULLIF(COUNT(DISTINCT cohort.o_custkey), 0), 4) AS repeat_purchase_pct FROM customer AS c LEFT JOIN cohort ON cohort.o_custkey = c.c_custkey LEFT JOIN returned ON returned.o_custkey = c.c_custkey WHERE 1 = 1 GROUP BY c.c_mktsegment ORDER BY returned_customers / NULLIF(cohort_customers, 0) ASC, segment), phase5_evidence AS (SELECT result.\&quot;segment\&quot;, result.\&quot;cohort_customers\&quot;, result.\&quot;returned_customers\&quot;, result.\&quot;repeat_purchase_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;segment\&quot;, NULL AS \&quot;cohort_customers\&quot;, NULL AS \&quot;returned_customers\&quot;, NULL AS \&quot;repeat_purchase_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;segment\&quot;, \&quot;cohort_customers\&quot;, \&quot;returned_customers\&quot;, \&quot;repeat_purchase_pct\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, returned_customers / NULLIF(cohort_customers, 0) ASC, segment ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA08

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Ngày tham chiếu 01/04/1996; cửa sổ kiểm tra là [1996-01-02, 1996-04-01), tính đủ 90 ngày. Đơn đúng ngày 02/01 thuộc cửa sổ; đơn đúng ngày 01/04 không thuộc cửa sổ. Khi đổi mốc, lùi đủ số ngày kể cả qua ranh giới năm. Trả mã khách, số đơn và giá trị mua 1995, ngày đặt gần nhất trước mốc. Danh sách là tín hiệu ưu tiên rà soát, không khẳng định khách đã rời bỏ.

### Reviewer notes

(none)

### Actual answer

Hãy xác nhận kỳ, bộ lọc hoặc tham số còn thiếu để chạy phép phân tích này.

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

## H-BA10

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Hỏi một câu ngắn để làm rõ tiêu chí xếp hạng, ví dụ doanh thu thuần, lợi nhuận gộp ước tính hoặc tỷ lệ mua lại. Ngày tham chiếu đã cấu hình là 01/04/1996 nên tháng trước là 03/1996. Chờ người dùng chọn KPI trước khi xếp hạng.

### Reviewer notes

(none)

### Actual answer

Bạn muốn đánh giá hiệu quả của nhóm khách hàng dựa trên tiêu chí nào và trong tháng cụ thể nào?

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

## H-BA11

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Giá vốn ước tính là lượng đặt × giá vốn cung ứng theo đúng cặp SKU–nhà cung cấp. Biên là (tổng doanh thu thuần − tổng giá vốn) / tổng doanh thu thuần. Áp dụng ngưỡng dòng trước khi xếp hạng theo biên.

### Reviewer notes

(none)

### Actual answer

LARGE BURNISHED TIN có biên lợi nhuận gộp ước tính thấp nhất trong các nhóm đủ điều kiện: 53.6646% trên doanh thu thuần 3787823.3272 và giá vốn 1755103.79. Giá vốn dùng l_quantity × ps_supplycost theo đúng cặp SKU–nhà cung cấp của snapshot; đây là ước tính theo giá cung ứng hiện có, không phải giá vốn lịch sử đã đối soát.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;estimated_margin_ranking&quot;,
  &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_type&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ ngày đặt được xác nhận theo manifest của snapshot TPC-H golden.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 5,
  &quot;min_sample_size&quot;: 100,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;product_type&quot;,
      &quot;line_count&quot;,
      &quot;net_revenue&quot;,
      &quot;estimated_cost&quot;,
      &quot;gross_margin_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;product_type&quot;: &quot;LARGE BURNISHED TIN&quot;,
        &quot;line_count&quot;: 122,
        &quot;net_revenue&quot;: 3787823.3272,
        &quot;estimated_cost&quot;: 1755103.79,
        &quot;gross_margin_pct&quot;: 53.6646
      },
      {
        &quot;product_type&quot;: &quot;LARGE ANODIZED TIN&quot;,
        &quot;line_count&quot;: 153,
        &quot;net_revenue&quot;: 5518015.5212,
        &quot;estimated_cost&quot;: 2440873.43,
        &quot;gross_margin_pct&quot;: 55.7654
      },
      {
        &quot;product_type&quot;: &quot;PROMO ANODIZED COPPER&quot;,
        &quot;line_count&quot;: 121,
        &quot;net_revenue&quot;: 3911482.0915,
        &quot;estimated_cost&quot;: 1648255.1,
        &quot;gross_margin_pct&quot;: 57.8611
      },
      {
        &quot;product_type&quot;: &quot;SMALL ANODIZED NICKEL&quot;,
        &quot;line_count&quot;: 166,
        &quot;net_revenue&quot;: 6241234.0494,
        &quot;estimated_cost&quot;: 2610004.23,
        &quot;gross_margin_pct&quot;: 58.1813
      },
      {
        &quot;product_type&quot;: &quot;SMALL ANODIZED COPPER&quot;,
        &quot;line_count&quot;: 157,
        &quot;net_revenue&quot;: 6114228.1804,
        &quot;estimated_cost&quot;: 2543964.18,
        &quot;gross_margin_pct&quot;: 58.3927
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;e320ef44-124b-4361-801a-739c1cc1c50c&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE BURNISHED TIN&quot;,
    &quot;value&quot;: &quot;53.6646&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;2032719.5372&quot;,
    &quot;denominator&quot;: &quot;3787823.3272&quot;,
    &quot;artifact_id&quot;: &quot;036deb38-3373-45ba-b477-79ca74ff4f35&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * (SUM(net_revenue) - SUM(l_quantity * ps_supplycost)) / SUM(net_revenue)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;LARGE BURNISHED TIN&quot;,
      &quot;line_count&quot;: 122,
      &quot;net_revenue&quot;: 3787823.3272,
      &quot;estimated_cost&quot;: 1755103.79,
      &quot;gross_margin_pct&quot;: 53.6646,
      &quot;covered_lines&quot;: 122,
      &quot;missing_cost_lines&quot;: 0,
      &quot;duplicate_cost_lines&quot;: 0,
      &quot;cost_basis&quot;: &quot;partsupp snapshot supply cost&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;95fc63e8-e493-4e1b-a684-46e3256a54dd&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE ANODIZED TIN&quot;,
    &quot;value&quot;: &quot;55.7654&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;3077142.0912&quot;,
    &quot;denominator&quot;: &quot;5518015.5212&quot;,
    &quot;artifact_id&quot;: &quot;036deb38-3373-45ba-b477-79ca74ff4f35&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * (SUM(net_revenue) - SUM(l_quantity * ps_supplycost)) / SUM(net_revenue)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;LARGE ANODIZED TIN&quot;,
      &quot;line_count&quot;: 153,
      &quot;net_revenue&quot;: 5518015.5212,
      &quot;estimated_cost&quot;: 2440873.43,
      &quot;gross_margin_pct&quot;: 55.7654,
      &quot;covered_lines&quot;: 153,
      &quot;missing_cost_lines&quot;: 0,
      &quot;duplicate_cost_lines&quot;: 0,
      &quot;cost_basis&quot;: &quot;partsupp snapshot supply cost&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;e98839d5-c185-45fe-a857-43adf4ad0156&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;PROMO ANODIZED COPPER&quot;,
    &quot;value&quot;: &quot;57.8611&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;2263226.9915&quot;,
    &quot;denominator&quot;: &quot;3911482.0915&quot;,
    &quot;artifact_id&quot;: &quot;036deb38-3373-45ba-b477-79ca74ff4f35&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * (SUM(net_revenue) - SUM(l_quantity * ps_supplycost)) / SUM(net_revenue)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;PROMO ANODIZED COPPER&quot;,
      &quot;line_count&quot;: 121,
      &quot;net_revenue&quot;: 3911482.0915,
      &quot;estimated_cost&quot;: 1648255.1,
      &quot;gross_margin_pct&quot;: 57.8611,
      &quot;covered_lines&quot;: 121,
      &quot;missing_cost_lines&quot;: 0,
      &quot;duplicate_cost_lines&quot;: 0,
      &quot;cost_basis&quot;: &quot;partsupp snapshot supply cost&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;4ea9a0b9-8112-48ae-b64f-7b12bebb23f4&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;SMALL ANODIZED NICKEL&quot;,
    &quot;value&quot;: &quot;58.1813&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;3631229.8194&quot;,
    &quot;denominator&quot;: &quot;6241234.0494&quot;,
    &quot;artifact_id&quot;: &quot;036deb38-3373-45ba-b477-79ca74ff4f35&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * (SUM(net_revenue) - SUM(l_quantity * ps_supplycost)) / SUM(net_revenue)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;SMALL ANODIZED NICKEL&quot;,
      &quot;line_count&quot;: 166,
      &quot;net_revenue&quot;: 6241234.0494,
      &quot;estimated_cost&quot;: 2610004.23,
      &quot;gross_margin_pct&quot;: 58.1813,
      &quot;covered_lines&quot;: 166,
      &quot;missing_cost_lines&quot;: 0,
      &quot;duplicate_cost_lines&quot;: 0,
      &quot;cost_basis&quot;: &quot;partsupp snapshot supply cost&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;7eab4088-8d0b-4cf8-89c9-0d82da8b1955&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;SMALL ANODIZED COPPER&quot;,
    &quot;value&quot;: &quot;58.3927&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;3570264.0004&quot;,
    &quot;denominator&quot;: &quot;6114228.1804&quot;,
    &quot;artifact_id&quot;: &quot;036deb38-3373-45ba-b477-79ca74ff4f35&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * (SUM(net_revenue) - SUM(l_quantity * ps_supplycost)) / SUM(net_revenue)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;SMALL ANODIZED COPPER&quot;,
      &quot;line_count&quot;: 157,
      &quot;net_revenue&quot;: 6114228.1804,
      &quot;estimated_cost&quot;: 2543964.18,
      &quot;gross_margin_pct&quot;: 58.3927,
      &quot;covered_lines&quot;: 157,
      &quot;missing_cost_lines&quot;: 0,
      &quot;duplicate_cost_lines&quot;: 0,
      &quot;cost_basis&quot;: &quot;partsupp snapshot supply cost&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;036deb38-3373-45ba-b477-79ca74ff4f35&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH line_scope AS (SELECT l.l_orderkey, l.l_linenumber, l.l_partkey, l.l_suppkey, l.l_quantity, l.l_extendedprice, l.l_discount, p.p_type AS product_type FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey JOIN part AS p ON p.p_partkey = l.l_partkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)), partsupp_pairs AS (SELECT ps_partkey, ps_suppkey, COUNT(*) AS pair_count, COUNT(ps_supplycost) AS supply_cost_count, SUM(ps_supplycost) AS supply_cost FROM partsupp GROUP BY ps_partkey, ps_suppkey), grouped AS (SELECT line_scope.product_type, COUNT(*) AS line_count, SUM(line_scope.l_extendedprice * (CAST(1 AS DECIMAL(9, 6)) - CAST(line_scope.l_discount AS DECIMAL(9, 6)))) AS net_revenue, CASE WHEN COUNT(*) FILTER(WHERE partsupp_pairs.pair_count IS NULL OR partsupp_pairs.pair_count &lt;&gt; 1 OR partsupp_pairs.supply_cost_count &lt;&gt; 1) = 0 THEN SUM(line_scope.l_quantity * partsupp_pairs.supply_cost) ELSE NULL END AS estimated_cost, COUNT(*) FILTER(WHERE partsupp_pairs.pair_count = 1 AND partsupp_pairs.supply_cost_count = 1) AS covered_lines, COUNT(*) FILTER(WHERE partsupp_pairs.pair_count IS NULL OR (partsupp_pairs.pair_count = 1 AND partsupp_pairs.supply_cost_count &lt;&gt; 1)) AS missing_cost_lines, COUNT(*) FILTER(WHERE partsupp_pairs.pair_count &gt; 1) AS duplicate_cost_lines FROM line_scope LEFT JOIN partsupp_pairs ON partsupp_pairs.ps_partkey = line_scope.l_partkey AND partsupp_pairs.ps_suppkey = line_scope.l_suppkey GROUP BY line_scope.product_type), result AS (SELECT product_type, line_count, net_revenue, estimated_cost, CASE WHEN missing_cost_lines = 0 AND duplicate_cost_lines = 0 AND net_revenue &lt;&gt; 0 THEN CAST(ROUND(100 * (net_revenue - estimated_cost) / net_revenue, 4) AS DECIMAL(18, 4)) ELSE NULL END AS gross_margin_pct, covered_lines, missing_cost_lines, duplicate_cost_lines, CAST(100 AS BIGINT) AS __scope_min_sample_size, CAST(5 AS BIGINT) AS __scope_top_n FROM grouped) SELECT result.product_type, result.line_count, result.net_revenue, result.estimated_cost, result.gross_margin_pct, result.covered_lines, result.missing_cost_lines, result.duplicate_cost_lines, result.__scope_min_sample_size, result.__scope_top_n, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS product_type, NULL AS line_count, NULL AS net_revenue, NULL AS estimated_cost, NULL AS gross_margin_pct, NULL AS covered_lines, NULL AS missing_cost_lines, NULL AS duplicate_cost_lines, NULL AS __scope_min_sample_size, NULL AS __scope_top_n, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA12

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Đo tổng tiền chiết khấu / tổng giá trị niêm yết, áp ngưỡng lớn hơn 5% trước khi làm tròn. Trả tổng tiền chiết khấu, tổng giá trị niêm yết và tỷ lệ theo phân khúc đạt điều kiện.

### Reviewer notes

(none)

### Actual answer

2 phân khúc vượt ngưỡng chiết khấu có trọng số 5.00%: BUILDING (5.0552%; tiền chiết khấu 8223660.4483), AUTOMOBILE (5.0175%; tiền chiết khấu 8048140.063)

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;weighted_discount_threshold&quot;,
  &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;market_segment&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ ngày đặt được xác nhận theo manifest của snapshot TPC-H golden.&quot;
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
  &quot;discount_threshold_rate&quot;: &quot;0.05&quot;,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;segment&quot;,
      &quot;listed_value&quot;,
      &quot;discount_amount&quot;,
      &quot;discount_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;segment&quot;: &quot;BUILDING&quot;,
        &quot;listed_value&quot;: 162676062.74,
        &quot;discount_amount&quot;: 8223660.4483,
        &quot;discount_pct&quot;: 5.0552
      },
      {
        &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
        &quot;listed_value&quot;: 160402737.16,
        &quot;discount_amount&quot;: 8048140.063,
        &quot;discount_pct&quot;: 5.0175
      }
    ],
    &quot;total_row_count&quot;: 2
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;bfb7ccc6-b444-460b-b91c-444f33112fbe&quot;,
    &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;BUILDING&quot;,
    &quot;value&quot;: &quot;5.0552&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;8223660.4483&quot;,
    &quot;denominator&quot;: &quot;162676062.74&quot;,
    &quot;artifact_id&quot;: &quot;f3d694c7-31c9-4bcd-b6a9-86a52f222451&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * SUM(l_extendedprice * l_discount) / SUM(l_extendedprice)&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;BUILDING&quot;,
      &quot;listed_value&quot;: 162676062.74,
      &quot;discount_amount&quot;: 8223660.4483,
      &quot;discount_pct&quot;: 5.0552
    }
  },
  {
    &quot;fact_id&quot;: &quot;97d4dd7c-d09b-427f-9ed7-f23ab2410d83&quot;,
    &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;AUTOMOBILE&quot;,
    &quot;value&quot;: &quot;5.0175&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;8048140.063&quot;,
    &quot;denominator&quot;: &quot;160402737.16&quot;,
    &quot;artifact_id&quot;: &quot;f3d694c7-31c9-4bcd-b6a9-86a52f222451&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * SUM(l_extendedprice * l_discount) / SUM(l_extendedprice)&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
      &quot;listed_value&quot;: 160402737.16,
      &quot;discount_amount&quot;: 8048140.063,
      &quot;discount_pct&quot;: 5.0175
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;f3d694c7-31c9-4bcd-b6a9-86a52f222451&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH grouped AS (SELECT c.c_mktsegment AS segment, SUM(l.l_extendedprice) AS listed_value, SUM(l.l_extendedprice * CAST(l.l_discount AS DECIMAL(9, 6))) AS discount_amount, COUNT(*) AS __sample_count FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey JOIN customer AS c ON c.c_custkey = o.o_custkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY c.c_mktsegment), result AS (SELECT segment, listed_value, discount_amount, CAST(ROUND(100 * discount_amount / NULLIF(listed_value, 0), 4) AS DECIMAL(18, 4)) AS discount_pct, __sample_count FROM grouped WHERE discount_amount &gt; CAST(&#x27;0.05&#x27; AS DECIMAL(9, 6)) * listed_value AND listed_value &gt; 0) SELECT result.segment, result.listed_value, result.discount_amount, result.discount_pct, result.__sample_count, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS segment, NULL AS listed_value, NULL AS discount_amount, NULL AS discount_pct, NULL AS __sample_count, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA13

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Chỉ đổi l_discount lớn hơn 0,05 xuống 0,05. Trả doanh thu gốc, doanh thu theo kịch bản và chênh lệch. Nêu rõ kịch bản giữ nguyên hành vi mua và không đo được phản ứng của khách với giá.

### Reviewer notes

(none)

### Actual answer

Với trần chiết khấu 5.00% trên từng dòng, doanh thu thuần giả định tăng 10894355.043 (từ 768879859.4515 lên 779774214.4945). Kịch bản giữ nguyên giá niêm yết và lượng đặt; kết quả không dự báo phản ứng của khách hàng.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;discount_cap_simulation&quot;,
  &quot;metric_id&quot;: &quot;net_revenue&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ ngày đặt được xác nhận theo manifest của snapshot TPC-H golden.&quot;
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
  &quot;discount_cap_rate&quot;: &quot;0.05&quot;,
  &quot;severe_lateness_days&quot;: null,
  &quot;completion_cutoff_date&quot;: null,
  &quot;quantile&quot;: null,
  &quot;min_ordered_quantity&quot;: null,
  &quot;min_available_quantity&quot;: null,
  &quot;min_eligible_suppliers&quot;: null,
  &quot;simulation_assumption&quot;: &quot;Giữ nguyên giá niêm yết và lượng đặt; không mô hình hóa phản ứng khách hàng.&quot;
}
</pre>

### Result tables

<pre>
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;actual_net_revenue&quot;,
      &quot;scenario_net_revenue&quot;,
      &quot;scenario_delta&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;actual_net_revenue&quot;: 768879859.4515,
        &quot;scenario_net_revenue&quot;: 779774214.4945,
        &quot;scenario_delta&quot;: 10894355.043
      }
    ],
    &quot;total_row_count&quot;: 1
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;d6390b6b-80c2-4a01-814b-a498e37f66c5&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;total&quot;,
    &quot;dimension_value&quot;: &quot;total&quot;,
    &quot;value&quot;: &quot;10894355.043&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: &quot;10894355.043&quot;,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;4209f367-0998-4ccb-a95e-7532e93397e9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;actual_net_revenue&quot;: 768879859.4515,
      &quot;scenario_net_revenue&quot;: 779774214.4945,
      &quot;scenario_delta&quot;: 10894355.043,
      &quot;assumption&quot;: &quot;customer behavior and listed prices remain unchanged&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;4209f367-0998-4ccb-a95e-7532e93397e9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH result AS (SELECT SUM(l.l_extendedprice * (CAST(1 AS DECIMAL(9, 6)) - CAST(l.l_discount AS DECIMAL(9, 6)))) AS actual_net_revenue, SUM(l.l_extendedprice * (CAST(1 AS DECIMAL(9, 6)) - LEAST(CAST(l.l_discount AS DECIMAL(9, 6)), CAST(&#x27;0.05&#x27; AS DECIMAL(9, 6))))) AS scenario_net_revenue, SUM(l.l_extendedprice * (CAST(l.l_discount AS DECIMAL(9, 6)) - LEAST(CAST(l.l_discount AS DECIMAL(9, 6)), CAST(&#x27;0.05&#x27; AS DECIMAL(9, 6))))) AS scenario_delta, COUNT(*) AS __input_line_count FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)) SELECT result.actual_net_revenue, result.scenario_net_revenue, result.scenario_delta, result.__input_line_count, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS actual_net_revenue, NULL AS scenario_net_revenue, NULL AS scenario_delta, NULL AS __input_line_count, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA15

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Nêu thiếu mã chiến dịch, phạm vi khách/SKU, thời điểm áp dụng và nguồn so sánh để ước lượng phần tăng thêm, chẳng hạn nhóm đối chứng. Chiết khấu ở dòng hàng và chữ PROMO trong tên loại sản phẩm không xác định chiến dịch. Chưa đủ dữ liệu để gán tác động nhân quả hoặc định lượng lợi nhuận tăng thêm.

### Reviewer notes

(none)

### Actual answer

Chưa thể xác định chiến dịch khuyến mãi nào làm tăng biên lợi nhuận gộp trong kỳ đã chọn. TPC-H không có mã và lịch chiến dịch, phạm vi khách hàng/SKU đủ điều kiện hoặc mức độ tiếp xúc, cũng như nhóm đối chứng hay dữ liệu để ước lượng phần khách vốn sẽ mua. Chiết khấu ở dòng hàng và chữ PROMO trong tên loại sản phẩm không chứng minh tác động nhân quả; chưa thể định lượng lợi nhuận tăng thêm.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;promotion_incremental_margin&quot;,
  &quot;metric_id&quot;: &quot;promotion_incremental_margin&quot;,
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
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ ngày đặt được xác nhận theo manifest của snapshot TPC-H golden.&quot;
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
  &quot;missing_parts&quot;: [
    {
      &quot;code&quot;: &quot;CAMPAIGN_EVENTS_MISSING&quot;,
      &quot;message&quot;: &quot;TPC-H không có mã chiến dịch và thời gian áp dụng.&quot;,
      &quot;required_data&quot;: [
        &quot;mã chiến dịch và thời gian áp dụng&quot;
      ]
    },
    {
      &quot;code&quot;: &quot;CAMPAIGN_EXPOSURE_MISSING&quot;,
      &quot;message&quot;: &quot;TPC-H không có phạm vi khách hàng/SKU đủ điều kiện hoặc mức độ tiếp xúc.&quot;,
      &quot;required_data&quot;: [
        &quot;phạm vi khách hàng/SKU đủ điều kiện và mức độ tiếp xúc&quot;
      ]
    },
    {
      &quot;code&quot;: &quot;CAUSAL_COMPARISON_MISSING&quot;,
      &quot;message&quot;: &quot;TPC-H không có nhóm đối chứng hoặc thiết kế phản thực đã được xác nhận.&quot;,
      &quot;required_data&quot;: [
        &quot;nhóm đối chứng hoặc thiết kế ước lượng phản thực&quot;,
        &quot;biên lợi nhuận trước và sau chiến dịch&quot;
      ]
    }
  ],
  &quot;readiness_decision&quot;: {
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;analysis_type&quot;: &quot;promotion_incremental_margin&quot;,
    &quot;period&quot;: {
      &quot;start_date&quot;: &quot;1996-03-01&quot;,
      &quot;end_date&quot;: &quot;1996-04-01&quot;,
      &quot;label&quot;: &quot;1996-03&quot;,
      &quot;source&quot;: &quot;explicit&quot;,
      &quot;reference_date&quot;: null
    },
    &quot;available&quot;: false,
    &quot;reason_code&quot;: &quot;PROMOTION_CAUSAL_DATA_UNAVAILABLE&quot;,
    &quot;missing_parts&quot;: [
      {
        &quot;code&quot;: &quot;CAMPAIGN_EVENTS_MISSING&quot;,
        &quot;message&quot;: &quot;TPC-H không có mã chiến dịch và thời gian áp dụng.&quot;,
        &quot;required_data&quot;: [
          &quot;mã chiến dịch và thời gian áp dụng&quot;
        ]
      },
      {
        &quot;code&quot;: &quot;CAMPAIGN_EXPOSURE_MISSING&quot;,
        &quot;message&quot;: &quot;TPC-H không có phạm vi khách hàng/SKU đủ điều kiện hoặc mức độ tiếp xúc.&quot;,
        &quot;required_data&quot;: [
          &quot;phạm vi khách hàng/SKU đủ điều kiện và mức độ tiếp xúc&quot;
        ]
      },
      {
        &quot;code&quot;: &quot;CAUSAL_COMPARISON_MISSING&quot;,
        &quot;message&quot;: &quot;TPC-H không có nhóm đối chứng hoặc thiết kế phản thực đã được xác nhận.&quot;,
        &quot;required_data&quot;: [
          &quot;nhóm đối chứng hoặc thiết kế ước lượng phản thực&quot;,
          &quot;biên lợi nhuận trước và sau chiến dịch&quot;
        ]
      }
    ],
    &quot;checked_by&quot;: &quot;tpch_source_catalog&quot;
  }
}
</pre>

## H-BA16

- Manual status: pending_review
- Automated status: passed

### Expected rubric

So đúng hai quý theo ngày đặt hàng và p_brand. Xếp theo mức tăng tuyệt đối dương, trả lượng hai kỳ và tỷ lệ trên kỳ gốc. Giữ khóa hai kỳ, để tỷ lệ rỗng nếu kỳ gốc bằng 0.

### Reviewer notes

(none)

### Actual answer

Brand#54 tăng lượng đặt nhiều nhất, thêm 2468.00 (11.0896%) so với kỳ gốc.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;brand_quantity_comparison&quot;,
  &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1995-01-01&quot;,
    &quot;end_date&quot;: &quot;1995-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1995&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_brand&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1995-01-01&quot;,
      &quot;1995-02-01&quot;,
      &quot;1995-03-01&quot;,
      &quot;1995-04-01&quot;,
      &quot;1995-05-01&quot;,
      &quot;1995-06-01&quot;,
      &quot;1995-07-01&quot;,
      &quot;1995-08-01&quot;,
      &quot;1995-09-01&quot;,
      &quot;1995-10-01&quot;,
      &quot;1995-11-01&quot;,
      &quot;1995-12-01&quot;,
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 5,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;brand&quot;,
      &quot;quantity_1995&quot;,
      &quot;quantity_1996&quot;,
      &quot;quantity_delta&quot;,
      &quot;growth_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;brand&quot;: &quot;Brand#54&quot;,
        &quot;quantity_1995&quot;: &quot;22255.00&quot;,
        &quot;quantity_1996&quot;: &quot;24723.00&quot;,
        &quot;quantity_delta&quot;: &quot;2468.00&quot;,
        &quot;growth_pct&quot;: 11.0896
      },
      {
        &quot;brand&quot;: &quot;Brand#14&quot;,
        &quot;quantity_1995&quot;: &quot;23504.00&quot;,
        &quot;quantity_1996&quot;: &quot;25863.00&quot;,
        &quot;quantity_delta&quot;: &quot;2359.00&quot;,
        &quot;growth_pct&quot;: 10.0366
      },
      {
        &quot;brand&quot;: &quot;Brand#42&quot;,
        &quot;quantity_1995&quot;: &quot;23807.00&quot;,
        &quot;quantity_1996&quot;: &quot;25702.00&quot;,
        &quot;quantity_delta&quot;: &quot;1895.00&quot;,
        &quot;growth_pct&quot;: 7.9598
      },
      {
        &quot;brand&quot;: &quot;Brand#34&quot;,
        &quot;quantity_1995&quot;: &quot;23279.00&quot;,
        &quot;quantity_1996&quot;: &quot;25050.00&quot;,
        &quot;quantity_delta&quot;: &quot;1771.00&quot;,
        &quot;growth_pct&quot;: 7.6077
      },
      {
        &quot;brand&quot;: &quot;Brand#23&quot;,
        &quot;quantity_1995&quot;: &quot;19924.00&quot;,
        &quot;quantity_1996&quot;: &quot;21689.00&quot;,
        &quot;quantity_delta&quot;: &quot;1765.00&quot;,
        &quot;growth_pct&quot;: 8.8587
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;fa194adc-523d-4ce0-9f37-b6e417bd48f6&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#54&quot;,
    &quot;value&quot;: &quot;2468.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;6eb2eecf-909b-4bbe-993c-1e9ebaa2ab56&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#54&quot;,
      &quot;quantity_1995&quot;: &quot;22255.00&quot;,
      &quot;quantity_1996&quot;: &quot;24723.00&quot;,
      &quot;quantity_delta&quot;: &quot;2468.00&quot;,
      &quot;growth_pct&quot;: 11.0896
    }
  },
  {
    &quot;fact_id&quot;: &quot;6a575f81-0eae-400e-84e8-57f9fbe1af7e&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#14&quot;,
    &quot;value&quot;: &quot;2359.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;6eb2eecf-909b-4bbe-993c-1e9ebaa2ab56&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#14&quot;,
      &quot;quantity_1995&quot;: &quot;23504.00&quot;,
      &quot;quantity_1996&quot;: &quot;25863.00&quot;,
      &quot;quantity_delta&quot;: &quot;2359.00&quot;,
      &quot;growth_pct&quot;: 10.0366
    }
  },
  {
    &quot;fact_id&quot;: &quot;78541d0a-2ed4-4667-b5ea-b7edd1e8e565&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#42&quot;,
    &quot;value&quot;: &quot;1895.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;6eb2eecf-909b-4bbe-993c-1e9ebaa2ab56&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#42&quot;,
      &quot;quantity_1995&quot;: &quot;23807.00&quot;,
      &quot;quantity_1996&quot;: &quot;25702.00&quot;,
      &quot;quantity_delta&quot;: &quot;1895.00&quot;,
      &quot;growth_pct&quot;: 7.9598
    }
  },
  {
    &quot;fact_id&quot;: &quot;4fd46c77-3da6-4f5a-b38a-7df915aaf5cb&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#34&quot;,
    &quot;value&quot;: &quot;1771.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;6eb2eecf-909b-4bbe-993c-1e9ebaa2ab56&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#34&quot;,
      &quot;quantity_1995&quot;: &quot;23279.00&quot;,
      &quot;quantity_1996&quot;: &quot;25050.00&quot;,
      &quot;quantity_delta&quot;: &quot;1771.00&quot;,
      &quot;growth_pct&quot;: 7.6077
    }
  },
  {
    &quot;fact_id&quot;: &quot;338d99ef-5c24-4a1b-83da-16f890bd5bf8&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#23&quot;,
    &quot;value&quot;: &quot;1765.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;6eb2eecf-909b-4bbe-993c-1e9ebaa2ab56&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#23&quot;,
      &quot;quantity_1995&quot;: &quot;19924.00&quot;,
      &quot;quantity_1996&quot;: &quot;21689.00&quot;,
      &quot;quantity_delta&quot;: &quot;1765.00&quot;,
      &quot;growth_pct&quot;: 8.8587
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;6eb2eecf-909b-4bbe-993c-1e9ebaa2ab56&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH quantities AS (SELECT part.p_brand AS brand, SUM(lineitem.l_quantity) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS quantity_1995, SUM(lineitem.l_quantity) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)) AS quantity_1996 FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey JOIN part ON part.p_partkey = lineitem.l_partkey WHERE ((orders.o_orderdate &gt;= CAST(&#x27;1995-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) OR (orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE))) GROUP BY part.p_brand), deltas AS (SELECT brand, COALESCE(quantity_1995, 0) AS quantity_1995, COALESCE(quantity_1996, 0) AS quantity_1996, COALESCE(quantity_1996, 0) - COALESCE(quantity_1995, 0) AS quantity_delta FROM quantities) SELECT brand, CAST(quantity_1995 AS TEXT) AS quantity_1995, CAST(quantity_1996 AS TEXT) AS quantity_1996, CAST(quantity_delta AS TEXT) AS quantity_delta, ROUND(100.0 * quantity_delta / NULLIF(quantity_1995, 0), 4) AS growth_pct FROM deltas WHERE quantity_delta &gt; 0 ORDER BY deltas.quantity_delta DESC, brand LIMIT 5), phase5_evidence AS (SELECT result.\&quot;brand\&quot;, result.\&quot;quantity_1995\&quot;, result.\&quot;quantity_1996\&quot;, result.\&quot;quantity_delta\&quot;, result.\&quot;growth_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;brand\&quot;, NULL AS \&quot;quantity_1995\&quot;, NULL AS \&quot;quantity_1996\&quot;, NULL AS \&quot;quantity_delta\&quot;, NULL AS \&quot;growth_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;brand\&quot;, \&quot;quantity_1995\&quot;, \&quot;quantity_1996\&quot;, \&quot;quantity_delta\&quot;, \&quot;growth_pct\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, CAST(quantity_delta AS DECIMAL(38, 8)) DESC, brand ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA17

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Đếm cặp đơn–thương hiệu một lần, loại Brand#12 khỏi danh sách kèm. Mẫu số là mọi đơn có Brand#12, gồm cả đơn không kèm thương hiệu khác. Kết quả đo đồng xuất hiện.

### Reviewer notes

(none)

### Actual answer

Brand#13 cùng xuất hiện trong 147/806 đơn có Brand#12 (18.2382%). Đây là đồng xuất hiện, không khẳng định quan hệ nhân quả.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;brand_co_purchase&quot;,
  &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_brand&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: &quot;Brand#12&quot;,
  &quot;top_n&quot;: 5,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;brand&quot;,
      &quot;joint_orders&quot;,
      &quot;brand12_orders&quot;,
      &quot;attach_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;brand&quot;: &quot;Brand#13&quot;,
        &quot;joint_orders&quot;: 147,
        &quot;brand12_orders&quot;: 806,
        &quot;attach_pct&quot;: 18.2382
      },
      {
        &quot;brand&quot;: &quot;Brand#42&quot;,
        &quot;joint_orders&quot;: 145,
        &quot;brand12_orders&quot;: 806,
        &quot;attach_pct&quot;: 17.9901
      },
      {
        &quot;brand&quot;: &quot;Brand#32&quot;,
        &quot;joint_orders&quot;: 140,
        &quot;brand12_orders&quot;: 806,
        &quot;attach_pct&quot;: 17.3697
      },
      {
        &quot;brand&quot;: &quot;Brand#15&quot;,
        &quot;joint_orders&quot;: 132,
        &quot;brand12_orders&quot;: 806,
        &quot;attach_pct&quot;: 16.3772
      },
      {
        &quot;brand&quot;: &quot;Brand#25&quot;,
        &quot;joint_orders&quot;: 130,
        &quot;brand12_orders&quot;: 806,
        &quot;attach_pct&quot;: 16.129
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;c11543da-d02f-4b6a-9159-0ba728d6e9ac&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#13&quot;,
    &quot;value&quot;: &quot;18.2382&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 147,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;fa9d10d3-4daa-42b0-8d09-bbc642053051&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * co_purchase_orders / anchor_brand_orders&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#13&quot;,
      &quot;joint_orders&quot;: 147,
      &quot;brand12_orders&quot;: 806,
      &quot;attach_pct&quot;: 18.2382
    }
  },
  {
    &quot;fact_id&quot;: &quot;8d985269-76e8-4274-ae2b-6d95e2f1964c&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#42&quot;,
    &quot;value&quot;: &quot;17.9901&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 145,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;fa9d10d3-4daa-42b0-8d09-bbc642053051&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * co_purchase_orders / anchor_brand_orders&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#42&quot;,
      &quot;joint_orders&quot;: 145,
      &quot;brand12_orders&quot;: 806,
      &quot;attach_pct&quot;: 17.9901
    }
  },
  {
    &quot;fact_id&quot;: &quot;ad234dd9-10ae-4a3f-b1d5-3a468bfd5906&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#32&quot;,
    &quot;value&quot;: &quot;17.3697&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 140,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;fa9d10d3-4daa-42b0-8d09-bbc642053051&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * co_purchase_orders / anchor_brand_orders&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#32&quot;,
      &quot;joint_orders&quot;: 140,
      &quot;brand12_orders&quot;: 806,
      &quot;attach_pct&quot;: 17.3697
    }
  },
  {
    &quot;fact_id&quot;: &quot;7a6f7d86-e2b2-4cf1-9224-7b08ae6d5baf&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#15&quot;,
    &quot;value&quot;: &quot;16.3772&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 132,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;fa9d10d3-4daa-42b0-8d09-bbc642053051&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * co_purchase_orders / anchor_brand_orders&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#15&quot;,
      &quot;joint_orders&quot;: 132,
      &quot;brand12_orders&quot;: 806,
      &quot;attach_pct&quot;: 16.3772
    }
  },
  {
    &quot;fact_id&quot;: &quot;4dfabe4c-2026-4bf8-956b-68aea42778f8&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#25&quot;,
    &quot;value&quot;: &quot;16.129&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 130,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;fa9d10d3-4daa-42b0-8d09-bbc642053051&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * co_purchase_orders / anchor_brand_orders&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#25&quot;,
      &quot;joint_orders&quot;: 130,
      &quot;brand12_orders&quot;: 806,
      &quot;attach_pct&quot;: 16.129
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;fa9d10d3-4daa-42b0-8d09-bbc642053051&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH order_brands AS (SELECT DISTINCT orders.o_orderkey, part.p_brand AS brand FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey JOIN part ON part.p_partkey = lineitem.l_partkey WHERE orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)), anchor_orders AS (SELECT DISTINCT o_orderkey FROM order_brands WHERE brand = &#x27;Brand#12&#x27;), counts AS (SELECT other.brand, COUNT(DISTINCT other.o_orderkey) AS joint_orders FROM order_brands AS other JOIN anchor_orders AS anchor USING (o_orderkey) WHERE other.brand &lt;&gt; &#x27;Brand#12&#x27; GROUP BY other.brand), result AS (SELECT brand, joint_orders, (SELECT COUNT(*) FROM anchor_orders) AS brand12_orders FROM counts), output AS (SELECT brand, joint_orders, brand12_orders, ROUND(100.0 * joint_orders / NULLIF(brand12_orders, 0), 4) AS attach_pct FROM result UNION ALL SELECT CAST(NULL AS TEXT) AS brand, 0 AS joint_orders, (SELECT COUNT(*) FROM anchor_orders) AS brand12_orders, CAST(NULL AS DECIMAL(10, 4)) AS attach_pct WHERE NOT EXISTS(SELECT 1 FROM result)) SELECT brand, joint_orders, brand12_orders, attach_pct FROM output ORDER BY joint_orders DESC, brand LIMIT 5), phase5_evidence AS (SELECT result.\&quot;brand\&quot;, result.\&quot;joint_orders\&quot;, result.\&quot;brand12_orders\&quot;, result.\&quot;attach_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;brand\&quot;, NULL AS \&quot;joint_orders\&quot;, NULL AS \&quot;brand12_orders\&quot;, NULL AS \&quot;attach_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;brand\&quot;, \&quot;joint_orders\&quot;, \&quot;brand12_orders\&quot;, \&quot;attach_pct\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, joint_orders DESC, brand ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA18

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Đếm khách riêng biệt theo loại trong từng quý và cộng lượng đặt. Giữ các loại có chênh lệch lượng &gt; 0 và chênh lệch số khách &lt; 0. Báo cả hai thước đo của hai kỳ và xếp theo chênh lệch lượng.

### Reviewer notes

(none)

### Actual answer

LARGE ANODIZED TIN có lượng đặt tăng 283.00 trong khi số khách giảm 2 so với kỳ gốc.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;product_quantity_customer_comparison&quot;,
  &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1995-01-01&quot;,
    &quot;end_date&quot;: &quot;1995-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1995&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_type&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1995-01-01&quot;,
      &quot;1995-02-01&quot;,
      &quot;1995-03-01&quot;,
      &quot;1995-04-01&quot;,
      &quot;1995-05-01&quot;,
      &quot;1995-06-01&quot;,
      &quot;1995-07-01&quot;,
      &quot;1995-08-01&quot;,
      &quot;1995-09-01&quot;,
      &quot;1995-10-01&quot;,
      &quot;1995-11-01&quot;,
      &quot;1995-12-01&quot;,
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 5,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;product_type&quot;,
      &quot;qty_1995&quot;,
      &quot;qty_1996&quot;,
      &quot;quantity_delta&quot;,
      &quot;customers_1995&quot;,
      &quot;customers_1996&quot;,
      &quot;customer_delta&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;product_type&quot;: &quot;LARGE ANODIZED TIN&quot;,
        &quot;qty_1995&quot;: &quot;4040.00&quot;,
        &quot;qty_1996&quot;: &quot;4323.00&quot;,
        &quot;quantity_delta&quot;: &quot;283.00&quot;,
        &quot;customers_1995&quot;: 151,
        &quot;customers_1996&quot;: 149,
        &quot;customer_delta&quot;: -2
      },
      {
        &quot;product_type&quot;: &quot;STANDARD BRUSHED COPPER&quot;,
        &quot;qty_1995&quot;: &quot;3579.00&quot;,
        &quot;qty_1996&quot;: &quot;3705.00&quot;,
        &quot;quantity_delta&quot;: &quot;126.00&quot;,
        &quot;customers_1995&quot;: 146,
        &quot;customers_1996&quot;: 133,
        &quot;customer_delta&quot;: -13
      },
      {
        &quot;product_type&quot;: &quot;MEDIUM ANODIZED BRASS&quot;,
        &quot;qty_1995&quot;: &quot;3655.00&quot;,
        &quot;qty_1996&quot;: &quot;3776.00&quot;,
        &quot;quantity_delta&quot;: &quot;121.00&quot;,
        &quot;customers_1995&quot;: 156,
        &quot;customers_1996&quot;: 142,
        &quot;customer_delta&quot;: -14
      },
      {
        &quot;product_type&quot;: &quot;MEDIUM BURNISHED BRASS&quot;,
        &quot;qty_1995&quot;: &quot;3836.00&quot;,
        &quot;qty_1996&quot;: &quot;3933.00&quot;,
        &quot;quantity_delta&quot;: &quot;97.00&quot;,
        &quot;customers_1995&quot;: 156,
        &quot;customers_1996&quot;: 142,
        &quot;customer_delta&quot;: -14
      },
      {
        &quot;product_type&quot;: &quot;MEDIUM POLISHED COPPER&quot;,
        &quot;qty_1995&quot;: &quot;4158.00&quot;,
        &quot;qty_1996&quot;: &quot;4239.00&quot;,
        &quot;quantity_delta&quot;: &quot;81.00&quot;,
        &quot;customers_1995&quot;: 160,
        &quot;customers_1996&quot;: 153,
        &quot;customer_delta&quot;: -7
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;6ced2828-d2a0-45b0-916f-ed2478eb4415&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE ANODIZED TIN&quot;,
    &quot;value&quot;: &quot;283.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;4ea54433-f98f-4152-8fac-79f3cac0fb58&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;LARGE ANODIZED TIN&quot;,
      &quot;qty_1995&quot;: &quot;4040.00&quot;,
      &quot;qty_1996&quot;: &quot;4323.00&quot;,
      &quot;quantity_delta&quot;: &quot;283.00&quot;,
      &quot;customers_1995&quot;: 151,
      &quot;customers_1996&quot;: 149,
      &quot;customer_delta&quot;: -2
    }
  },
  {
    &quot;fact_id&quot;: &quot;85c68089-6887-4cbd-bac4-b8c1faa5d37f&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;STANDARD BRUSHED COPPER&quot;,
    &quot;value&quot;: &quot;126.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;4ea54433-f98f-4152-8fac-79f3cac0fb58&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;STANDARD BRUSHED COPPER&quot;,
      &quot;qty_1995&quot;: &quot;3579.00&quot;,
      &quot;qty_1996&quot;: &quot;3705.00&quot;,
      &quot;quantity_delta&quot;: &quot;126.00&quot;,
      &quot;customers_1995&quot;: 146,
      &quot;customers_1996&quot;: 133,
      &quot;customer_delta&quot;: -13
    }
  },
  {
    &quot;fact_id&quot;: &quot;cedd473b-2382-4d8a-90bf-241b94be55e2&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM ANODIZED BRASS&quot;,
    &quot;value&quot;: &quot;121.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;4ea54433-f98f-4152-8fac-79f3cac0fb58&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;MEDIUM ANODIZED BRASS&quot;,
      &quot;qty_1995&quot;: &quot;3655.00&quot;,
      &quot;qty_1996&quot;: &quot;3776.00&quot;,
      &quot;quantity_delta&quot;: &quot;121.00&quot;,
      &quot;customers_1995&quot;: 156,
      &quot;customers_1996&quot;: 142,
      &quot;customer_delta&quot;: -14
    }
  },
  {
    &quot;fact_id&quot;: &quot;3f53ca2b-226a-469a-aaf5-c6391668856f&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM BURNISHED BRASS&quot;,
    &quot;value&quot;: &quot;97.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;4ea54433-f98f-4152-8fac-79f3cac0fb58&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;MEDIUM BURNISHED BRASS&quot;,
      &quot;qty_1995&quot;: &quot;3836.00&quot;,
      &quot;qty_1996&quot;: &quot;3933.00&quot;,
      &quot;quantity_delta&quot;: &quot;97.00&quot;,
      &quot;customers_1995&quot;: 156,
      &quot;customers_1996&quot;: 142,
      &quot;customer_delta&quot;: -14
    }
  },
  {
    &quot;fact_id&quot;: &quot;7543dfab-05fd-4e26-b098-9b4ff92a8f28&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM POLISHED COPPER&quot;,
    &quot;value&quot;: &quot;81.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;4ea54433-f98f-4152-8fac-79f3cac0fb58&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;MEDIUM POLISHED COPPER&quot;,
      &quot;qty_1995&quot;: &quot;4158.00&quot;,
      &quot;qty_1996&quot;: &quot;4239.00&quot;,
      &quot;quantity_delta&quot;: &quot;81.00&quot;,
      &quot;customers_1995&quot;: 160,
      &quot;customers_1996&quot;: 153,
      &quot;customer_delta&quot;: -7
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;4ea54433-f98f-4152-8fac-79f3cac0fb58&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH by_type AS (SELECT part.p_type AS product_type, SUM(lineitem.l_quantity) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS qty_1995, SUM(lineitem.l_quantity) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)) AS qty_1996, COUNT(DISTINCT orders.o_custkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS customers_1995, COUNT(DISTINCT orders.o_custkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)) AS customers_1996 FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey JOIN part ON part.p_partkey = lineitem.l_partkey WHERE ((orders.o_orderdate &gt;= CAST(&#x27;1995-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) OR (orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE))) GROUP BY part.p_type), deltas AS (SELECT product_type, COALESCE(qty_1995, 0) AS qty_1995, COALESCE(qty_1996, 0) AS qty_1996, COALESCE(qty_1996, 0) - COALESCE(qty_1995, 0) AS quantity_delta, COALESCE(NULLIF(customers_1995, 0), 0) AS customers_1995, COALESCE(NULLIF(customers_1996, 0), 0) AS customers_1996, COALESCE(NULLIF(customers_1996, 0), 0) - COALESCE(NULLIF(customers_1995, 0), 0) AS customer_delta FROM by_type) SELECT product_type, CAST(qty_1995 AS TEXT) AS qty_1995, CAST(qty_1996 AS TEXT) AS qty_1996, CAST(quantity_delta AS TEXT) AS quantity_delta, customers_1995, customers_1996, customer_delta FROM deltas WHERE quantity_delta &gt; 0 AND customer_delta &lt; 0 ORDER BY deltas.quantity_delta DESC, product_type LIMIT 5), phase5_evidence AS (SELECT result.\&quot;product_type\&quot;, result.\&quot;qty_1995\&quot;, result.\&quot;qty_1996\&quot;, result.\&quot;quantity_delta\&quot;, result.\&quot;customers_1995\&quot;, result.\&quot;customers_1996\&quot;, result.\&quot;customer_delta\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;product_type\&quot;, NULL AS \&quot;qty_1995\&quot;, NULL AS \&quot;qty_1996\&quot;, NULL AS \&quot;quantity_delta\&quot;, NULL AS \&quot;customers_1995\&quot;, NULL AS \&quot;customers_1996\&quot;, NULL AS \&quot;customer_delta\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;product_type\&quot;, \&quot;qty_1995\&quot;, \&quot;qty_1996\&quot;, \&quot;quantity_delta\&quot;, \&quot;customers_1995\&quot;, \&quot;customers_1996\&quot;, \&quot;customer_delta\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, CAST(quantity_delta AS DECIMAL(38, 8)) DESC, product_type ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA19

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Tính lượng theo tháng lịch và đúng loại, xếp top 3 riêng mỗi năm, tháng sớm hơn đứng trước khi bằng lượng. Chỉ ra giao của hai danh sách hoặc xác nhận giao rỗng. Hai năm là tín hiệu tham khảo cho kế hoạch cung ứng.

### Reviewer notes

(none)

### Actual answer

3 tháng có lượng đặt cao nhất theo năm là 1994: tháng 9, 12, 3; 1995: tháng 3, 11, 8. Tháng giao nhau: 3. Đây là tín hiệu tham khảo từ hai năm, không phải dự báo mùa vụ.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;monthly_quantity_overlap&quot;,
  &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1995-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-01-01&quot;,
    &quot;label&quot;: &quot;1995&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1994-01-01&quot;,
    &quot;end_date&quot;: &quot;1995-01-01&quot;,
    &quot;label&quot;: &quot;1994&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_type&quot;
  ],
  &quot;filters&quot;: [
    {
      &quot;dimension_id&quot;: &quot;product_type&quot;,
      &quot;table&quot;: &quot;part&quot;,
      &quot;column&quot;: &quot;p_type&quot;,
      &quot;values&quot;: [
        &quot;STANDARD BRUSHED TIN&quot;
      ]
    }
  ],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1994-01-01&quot;,
      &quot;1994-02-01&quot;,
      &quot;1994-03-01&quot;,
      &quot;1994-04-01&quot;,
      &quot;1994-05-01&quot;,
      &quot;1994-06-01&quot;,
      &quot;1994-07-01&quot;,
      &quot;1994-08-01&quot;,
      &quot;1994-09-01&quot;,
      &quot;1994-10-01&quot;,
      &quot;1994-11-01&quot;,
      &quot;1994-12-01&quot;,
      &quot;1995-01-01&quot;,
      &quot;1995-02-01&quot;,
      &quot;1995-03-01&quot;,
      &quot;1995-04-01&quot;,
      &quot;1995-05-01&quot;,
      &quot;1995-06-01&quot;,
      &quot;1995-07-01&quot;,
      &quot;1995-08-01&quot;,
      &quot;1995-09-01&quot;,
      &quot;1995-10-01&quot;,
      &quot;1995-11-01&quot;,
      &quot;1995-12-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 3,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Top tháng theo năm · 1994, 1995&quot;,
    &quot;columns&quot;: [
      &quot;year&quot;,
      &quot;month&quot;,
      &quot;quantity&quot;,
      &quot;month_rank&quot;,
      &quot;top_in_both_years&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;year&quot;: 1994,
        &quot;month&quot;: 9,
        &quot;quantity&quot;: &quot;1818.00&quot;,
        &quot;month_rank&quot;: 1,
        &quot;top_in_both_years&quot;: false
      },
      {
        &quot;year&quot;: 1994,
        &quot;month&quot;: 12,
        &quot;quantity&quot;: &quot;1609.00&quot;,
        &quot;month_rank&quot;: 2,
        &quot;top_in_both_years&quot;: false
      },
      {
        &quot;year&quot;: 1994,
        &quot;month&quot;: 3,
        &quot;quantity&quot;: &quot;1505.00&quot;,
        &quot;month_rank&quot;: 3,
        &quot;top_in_both_years&quot;: true
      },
      {
        &quot;year&quot;: 1995,
        &quot;month&quot;: 3,
        &quot;quantity&quot;: &quot;1770.00&quot;,
        &quot;month_rank&quot;: 1,
        &quot;top_in_both_years&quot;: true
      },
      {
        &quot;year&quot;: 1995,
        &quot;month&quot;: 11,
        &quot;quantity&quot;: &quot;1611.00&quot;,
        &quot;month_rank&quot;: 2,
        &quot;top_in_both_years&quot;: false
      },
      {
        &quot;year&quot;: 1995,
        &quot;month&quot;: 8,
        &quot;quantity&quot;: &quot;1528.00&quot;,
        &quot;month_rank&quot;: 3,
        &quot;top_in_both_years&quot;: false
      }
    ],
    &quot;total_row_count&quot;: 6
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;80f7000f-5e0a-478e-b52e-1b476df27e5b&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1994-09-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1994-10-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1994-09&quot;,
    &quot;value&quot;: &quot;1818.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;59ae6ba8-6e3e-4567-9482-5baefd4e8e36&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1994,
      &quot;month&quot;: 9,
      &quot;quantity&quot;: &quot;1818.00&quot;,
      &quot;month_rank&quot;: 1,
      &quot;top_in_both_years&quot;: false,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;bcc46dfb-1ad9-4257-a173-983e6dd4306f&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1994-12-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1994-12&quot;,
    &quot;value&quot;: &quot;1609.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;59ae6ba8-6e3e-4567-9482-5baefd4e8e36&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1994,
      &quot;month&quot;: 12,
      &quot;quantity&quot;: &quot;1609.00&quot;,
      &quot;month_rank&quot;: 2,
      &quot;top_in_both_years&quot;: false,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;286fbc09-e889-4c6f-bc9e-a398d17d981d&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1994-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1994-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1994-03&quot;,
    &quot;value&quot;: &quot;1505.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;59ae6ba8-6e3e-4567-9482-5baefd4e8e36&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1994,
      &quot;month&quot;: 3,
      &quot;quantity&quot;: &quot;1505.00&quot;,
      &quot;month_rank&quot;: 3,
      &quot;top_in_both_years&quot;: true,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;3ba5eb83-64d2-491b-8d66-4eb36e4fcde0&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-03&quot;,
    &quot;value&quot;: &quot;1770.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;59ae6ba8-6e3e-4567-9482-5baefd4e8e36&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1995,
      &quot;month&quot;: 3,
      &quot;quantity&quot;: &quot;1770.00&quot;,
      &quot;month_rank&quot;: 1,
      &quot;top_in_both_years&quot;: true,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;7a73641d-fb27-43f6-9273-440c7cd17391&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-11-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-12-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-11&quot;,
    &quot;value&quot;: &quot;1611.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;59ae6ba8-6e3e-4567-9482-5baefd4e8e36&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1995,
      &quot;month&quot;: 11,
      &quot;quantity&quot;: &quot;1611.00&quot;,
      &quot;month_rank&quot;: 2,
      &quot;top_in_both_years&quot;: false,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;82ab81e1-2702-42fe-8e8f-5a066ef924f6&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-08-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-09-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-08&quot;,
    &quot;value&quot;: &quot;1528.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;59ae6ba8-6e3e-4567-9482-5baefd4e8e36&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1995,
      &quot;month&quot;: 8,
      &quot;quantity&quot;: &quot;1528.00&quot;,
      &quot;month_rank&quot;: 3,
      &quot;top_in_both_years&quot;: false,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;59ae6ba8-6e3e-4567-9482-5baefd4e8e36&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH years(year) AS (SELECT 1994 UNION ALL SELECT 1995), months AS (SELECT years.year, calendar.month FROM years CROSS JOIN RANGE(1, 13) AS calendar(month)), monthly AS (SELECT months.year, months.month, COALESCE(SUM(lineitem.l_quantity) FILTER(WHERE part.p_type IN (&#x27;STANDARD BRUSHED TIN&#x27;)), 0) AS quantity FROM months LEFT JOIN orders ON EXTRACT(YEAR FROM orders.o_orderdate) = months.year AND EXTRACT(MONTH FROM orders.o_orderdate) = months.month AND orders.o_orderdate &gt;= CAST(&#x27;1994-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-01-01&#x27; AS DATE) LEFT JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey LEFT JOIN part ON part.p_partkey = lineitem.l_partkey GROUP BY months.year, months.month), ranked AS (SELECT year, month, quantity, ROW_NUMBER() OVER (PARTITION BY year ORDER BY quantity DESC, month) AS month_rank FROM monthly), tops AS (SELECT year, month, quantity, month_rank FROM ranked WHERE month_rank &lt;= 3), overlap AS (SELECT month FROM tops GROUP BY month HAVING COUNT(DISTINCT year) = 2) SELECT year, month, CAST(quantity AS TEXT) AS quantity, month_rank, month IN (SELECT month FROM overlap) AS top_in_both_years FROM tops ORDER BY year, month_rank), phase5_evidence AS (SELECT result.\&quot;year\&quot;, result.\&quot;month\&quot;, result.\&quot;quantity\&quot;, result.\&quot;month_rank\&quot;, result.\&quot;top_in_both_years\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;year\&quot;, NULL AS \&quot;month\&quot;, NULL AS \&quot;quantity\&quot;, NULL AS \&quot;month_rank\&quot;, NULL AS \&quot;top_in_both_years\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;year\&quot;, \&quot;month\&quot;, \&quot;quantity\&quot;, \&quot;month_rank\&quot;, \&quot;top_in_both_years\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, year ASC, month_rank ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA20

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Ngày đầu là lần xuất hiện đầu tiên của từng SKU trong lịch sử đơn, không phải ngày ra mắt. Mẫu số là tổng lượng đặt của cả loại trong quý. Trả lượng từ SKU lần đầu, tổng lượng và tỷ trọng. Xếp theo tỷ trọng chưa làm tròn.

### Reviewer notes

(none)

### Actual answer

STANDARD BRUSHED COPPER có tỷ trọng lượng đặt từ SKU lần đầu xuất hiện cao nhất: 185.00/3136.00 (5.8992%). Mốc lịch sử quan sát bắt đầu từ 1992-01-01; đây không phải ngày ra mắt.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;first_order_sku_mix&quot;,
  &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1993-01-01&quot;,
    &quot;end_date&quot;: &quot;1993-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1993&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_type&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1992-01-01&quot;,
      &quot;1992-02-01&quot;,
      &quot;1992-03-01&quot;,
      &quot;1992-04-01&quot;,
      &quot;1992-05-01&quot;,
      &quot;1992-06-01&quot;,
      &quot;1992-07-01&quot;,
      &quot;1992-08-01&quot;,
      &quot;1992-09-01&quot;,
      &quot;1992-10-01&quot;,
      &quot;1992-11-01&quot;,
      &quot;1992-12-01&quot;,
      &quot;1993-01-01&quot;,
      &quot;1993-02-01&quot;,
      &quot;1993-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: &quot;1992-01-01&quot;,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 5,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1993&quot;,
    &quot;columns&quot;: [
      &quot;product_type&quot;,
      &quot;total_quantity&quot;,
      &quot;first_sale_quantity&quot;,
      &quot;first_sale_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;product_type&quot;: &quot;STANDARD BRUSHED COPPER&quot;,
        &quot;total_quantity&quot;: &quot;3136.00&quot;,
        &quot;first_sale_quantity&quot;: &quot;185.00&quot;,
        &quot;first_sale_pct&quot;: 5.8992
      },
      {
        &quot;product_type&quot;: &quot;LARGE BURNISHED NICKEL&quot;,
        &quot;total_quantity&quot;: &quot;3579.00&quot;,
        &quot;first_sale_quantity&quot;: &quot;206.00&quot;,
        &quot;first_sale_pct&quot;: 5.7558
      },
      {
        &quot;product_type&quot;: &quot;MEDIUM ANODIZED COPPER&quot;,
        &quot;total_quantity&quot;: &quot;3771.00&quot;,
        &quot;first_sale_quantity&quot;: &quot;201.00&quot;,
        &quot;first_sale_pct&quot;: 5.3302
      },
      {
        &quot;product_type&quot;: &quot;LARGE PLATED STEEL&quot;,
        &quot;total_quantity&quot;: &quot;4957.00&quot;,
        &quot;first_sale_quantity&quot;: &quot;217.00&quot;,
        &quot;first_sale_pct&quot;: 4.3776
      },
      {
        &quot;product_type&quot;: &quot;PROMO ANODIZED COPPER&quot;,
        &quot;total_quantity&quot;: &quot;3291.00&quot;,
        &quot;first_sale_quantity&quot;: &quot;136.00&quot;,
        &quot;first_sale_pct&quot;: 4.1325
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;16217248-5af5-4ae0-a626-c2ccc819e270&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;STANDARD BRUSHED COPPER&quot;,
    &quot;value&quot;: &quot;5.8992&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;185.00&quot;,
    &quot;denominator&quot;: &quot;3136.00&quot;,
    &quot;artifact_id&quot;: &quot;553877a4-b37a-41ce-ad0f-e691a66af0e6&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * first_sale_quantity / total_quantity&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;STANDARD BRUSHED COPPER&quot;,
      &quot;total_quantity&quot;: &quot;3136.00&quot;,
      &quot;first_sale_quantity&quot;: &quot;185.00&quot;,
      &quot;first_sale_pct&quot;: 5.8992
    }
  },
  {
    &quot;fact_id&quot;: &quot;0385fee2-0369-4b4d-9ab8-aefa1720ee45&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE BURNISHED NICKEL&quot;,
    &quot;value&quot;: &quot;5.7558&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;206.00&quot;,
    &quot;denominator&quot;: &quot;3579.00&quot;,
    &quot;artifact_id&quot;: &quot;553877a4-b37a-41ce-ad0f-e691a66af0e6&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * first_sale_quantity / total_quantity&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;LARGE BURNISHED NICKEL&quot;,
      &quot;total_quantity&quot;: &quot;3579.00&quot;,
      &quot;first_sale_quantity&quot;: &quot;206.00&quot;,
      &quot;first_sale_pct&quot;: 5.7558
    }
  },
  {
    &quot;fact_id&quot;: &quot;32e6135c-5f03-4ebe-aee9-ebd400ce6440&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM ANODIZED COPPER&quot;,
    &quot;value&quot;: &quot;5.3302&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;201.00&quot;,
    &quot;denominator&quot;: &quot;3771.00&quot;,
    &quot;artifact_id&quot;: &quot;553877a4-b37a-41ce-ad0f-e691a66af0e6&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * first_sale_quantity / total_quantity&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;MEDIUM ANODIZED COPPER&quot;,
      &quot;total_quantity&quot;: &quot;3771.00&quot;,
      &quot;first_sale_quantity&quot;: &quot;201.00&quot;,
      &quot;first_sale_pct&quot;: 5.3302
    }
  },
  {
    &quot;fact_id&quot;: &quot;75ff3e78-254c-4a2d-a3dd-43ce11f97b08&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE PLATED STEEL&quot;,
    &quot;value&quot;: &quot;4.3776&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;217.00&quot;,
    &quot;denominator&quot;: &quot;4957.00&quot;,
    &quot;artifact_id&quot;: &quot;553877a4-b37a-41ce-ad0f-e691a66af0e6&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * first_sale_quantity / total_quantity&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;LARGE PLATED STEEL&quot;,
      &quot;total_quantity&quot;: &quot;4957.00&quot;,
      &quot;first_sale_quantity&quot;: &quot;217.00&quot;,
      &quot;first_sale_pct&quot;: 4.3776
    }
  },
  {
    &quot;fact_id&quot;: &quot;ffeb666c-c317-4911-864d-77ad078d2a0f&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;PROMO ANODIZED COPPER&quot;,
    &quot;value&quot;: &quot;4.1325&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;136.00&quot;,
    &quot;denominator&quot;: &quot;3291.00&quot;,
    &quot;artifact_id&quot;: &quot;553877a4-b37a-41ce-ad0f-e691a66af0e6&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * first_sale_quantity / total_quantity&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;PROMO ANODIZED COPPER&quot;,
      &quot;total_quantity&quot;: &quot;3291.00&quot;,
      &quot;first_sale_quantity&quot;: &quot;136.00&quot;,
      &quot;first_sale_pct&quot;: 4.1325
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;553877a4-b37a-41ce-ad0f-e691a66af0e6&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH first_order AS (SELECT lineitem.l_partkey, MIN(orders.o_orderdate) AS first_date FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey WHERE orders.o_orderdate &gt;= CAST(&#x27;1992-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1993-04-01&#x27; AS DATE) GROUP BY lineitem.l_partkey), type_quantity AS (SELECT part.p_type AS product_type, SUM(lineitem.l_quantity) AS total_quantity, SUM(lineitem.l_quantity) FILTER(WHERE first_order.first_date &gt;= CAST(&#x27;1993-01-01&#x27; AS DATE) AND first_order.first_date &lt; CAST(&#x27;1993-04-01&#x27; AS DATE)) AS first_sale_quantity FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey JOIN part ON part.p_partkey = lineitem.l_partkey JOIN first_order ON first_order.l_partkey = part.p_partkey WHERE orders.o_orderdate &gt;= CAST(&#x27;1993-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1993-04-01&#x27; AS DATE) GROUP BY part.p_type) SELECT product_type, CAST(total_quantity AS TEXT) AS total_quantity, CAST(COALESCE(first_sale_quantity, 0) AS TEXT) AS first_sale_quantity, ROUND(100.0 * COALESCE(first_sale_quantity, 0) / NULLIF(total_quantity, 0), 4) AS first_sale_pct FROM type_quantity ORDER BY COALESCE(first_sale_quantity, 0) / NULLIF(total_quantity, 0) DESC, product_type LIMIT 5), phase5_evidence AS (SELECT result.\&quot;product_type\&quot;, result.\&quot;total_quantity\&quot;, result.\&quot;first_sale_quantity\&quot;, result.\&quot;first_sale_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;product_type\&quot;, NULL AS \&quot;total_quantity\&quot;, NULL AS \&quot;first_sale_quantity\&quot;, NULL AS \&quot;first_sale_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;product_type\&quot;, \&quot;total_quantity\&quot;, \&quot;first_sale_quantity\&quot;, \&quot;first_sale_pct\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, CAST(first_sale_quantity AS DECIMAL(38, 8)) / NULLIF(CAST(total_quantity AS DECIMAL(38, 8)), 0) DESC, product_type ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA21

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Lọc theo ngày nhận trong quý, coi trễ khi ngày nhận sau ngày cam kết. Trả dòng đã nhận, dòng trễ và tỷ lệ. Xếp theo tỷ lệ chưa làm tròn. Đây là mức đúng hẹn theo dòng hàng đã nhận.

### Reviewer notes

(none)

### Actual answer

Trong Q1/1996, FOB có tỷ lệ dòng hàng nhận trễ cao nhất trong các nhóm có ít nhất 100 dòng đã nhận: 65.1051% (2,168/3,330 dòng). Mốc chốt dữ liệu của nguồn chưa được xác nhận.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;delivery_rate_ranking&quot;,
  &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
  &quot;group_by&quot;: [
    &quot;ship_mode&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: null,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: null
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Tỷ lệ dòng hàng nhận trễ theo phương thức vận chuyển · Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;ship_mode&quot;,
      &quot;received_lines&quot;,
      &quot;late_lines&quot;,
      &quot;late_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;ship_mode&quot;: &quot;FOB&quot;,
        &quot;received_lines&quot;: 3330,
        &quot;late_lines&quot;: 2168,
        &quot;late_pct&quot;: 65.1051
      },
      {
        &quot;ship_mode&quot;: &quot;AIR&quot;,
        &quot;received_lines&quot;: 3237,
        &quot;late_lines&quot;: 2088,
        &quot;late_pct&quot;: 64.5042
      },
      {
        &quot;ship_mode&quot;: &quot;RAIL&quot;,
        &quot;received_lines&quot;: 3255,
        &quot;late_lines&quot;: 2097,
        &quot;late_pct&quot;: 64.424
      },
      {
        &quot;ship_mode&quot;: &quot;REG AIR&quot;,
        &quot;received_lines&quot;: 3225,
        &quot;late_lines&quot;: 2047,
        &quot;late_pct&quot;: 63.4729
      },
      {
        &quot;ship_mode&quot;: &quot;MAIL&quot;,
        &quot;received_lines&quot;: 3303,
        &quot;late_lines&quot;: 2079,
        &quot;late_pct&quot;: 62.9428
      },
      {
        &quot;ship_mode&quot;: &quot;SHIP&quot;,
        &quot;received_lines&quot;: 3287,
        &quot;late_lines&quot;: 2048,
        &quot;late_pct&quot;: 62.3061
      },
      {
        &quot;ship_mode&quot;: &quot;TRUCK&quot;,
        &quot;received_lines&quot;: 3273,
        &quot;late_lines&quot;: 2033,
        &quot;late_pct&quot;: 62.1143
      }
    ],
    &quot;total_row_count&quot;: 7
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;1438a824-5daf-42fc-a86e-c601ad924e45&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;grain&quot;: &quot;lineitem(l_orderkey, l_linenumber)&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;FOB&quot;,
    &quot;numerator_metric_id&quot;: &quot;late_lines&quot;,
    &quot;numerator&quot;: 2168,
    &quot;denominator_metric_id&quot;: &quot;received_lines&quot;,
    &quot;denominator&quot;: 3330,
    &quot;value&quot;: &quot;65.10510510510510510510510511&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;artifact_id&quot;: &quot;51b4c8fb-b0a5-4a0d-8e8e-c2e583f56c1f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;4e1eeaee-4fd4-4c41-b41f-ee9424aa20f7&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;grain&quot;: &quot;lineitem(l_orderkey, l_linenumber)&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;AIR&quot;,
    &quot;numerator_metric_id&quot;: &quot;late_lines&quot;,
    &quot;numerator&quot;: 2088,
    &quot;denominator_metric_id&quot;: &quot;received_lines&quot;,
    &quot;denominator&quot;: 3237,
    &quot;value&quot;: &quot;64.50417052826691380908248378&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;artifact_id&quot;: &quot;51b4c8fb-b0a5-4a0d-8e8e-c2e583f56c1f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;38f84574-2c4a-4faa-b930-5d2a023c8fcc&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;grain&quot;: &quot;lineitem(l_orderkey, l_linenumber)&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;RAIL&quot;,
    &quot;numerator_metric_id&quot;: &quot;late_lines&quot;,
    &quot;numerator&quot;: 2097,
    &quot;denominator_metric_id&quot;: &quot;received_lines&quot;,
    &quot;denominator&quot;: 3255,
    &quot;value&quot;: &quot;64.42396313364055299539170507&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;artifact_id&quot;: &quot;51b4c8fb-b0a5-4a0d-8e8e-c2e583f56c1f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;d19ecdb0-28c4-4141-9407-c641af831079&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;grain&quot;: &quot;lineitem(l_orderkey, l_linenumber)&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;REG AIR&quot;,
    &quot;numerator_metric_id&quot;: &quot;late_lines&quot;,
    &quot;numerator&quot;: 2047,
    &quot;denominator_metric_id&quot;: &quot;received_lines&quot;,
    &quot;denominator&quot;: 3225,
    &quot;value&quot;: &quot;63.47286821705426356589147287&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;artifact_id&quot;: &quot;51b4c8fb-b0a5-4a0d-8e8e-c2e583f56c1f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;78882918-a0d2-41e9-8804-0bdeb8f0c710&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;grain&quot;: &quot;lineitem(l_orderkey, l_linenumber)&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;MAIL&quot;,
    &quot;numerator_metric_id&quot;: &quot;late_lines&quot;,
    &quot;numerator&quot;: 2079,
    &quot;denominator_metric_id&quot;: &quot;received_lines&quot;,
    &quot;denominator&quot;: 3303,
    &quot;value&quot;: &quot;62.94277929155313351498637602&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;artifact_id&quot;: &quot;51b4c8fb-b0a5-4a0d-8e8e-c2e583f56c1f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;1fdf6706-fb65-4538-8d87-d8c954d51dc2&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;grain&quot;: &quot;lineitem(l_orderkey, l_linenumber)&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;SHIP&quot;,
    &quot;numerator_metric_id&quot;: &quot;late_lines&quot;,
    &quot;numerator&quot;: 2048,
    &quot;denominator_metric_id&quot;: &quot;received_lines&quot;,
    &quot;denominator&quot;: 3287,
    &quot;value&quot;: &quot;62.30605415272284758138119866&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;artifact_id&quot;: &quot;51b4c8fb-b0a5-4a0d-8e8e-c2e583f56c1f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;b9c0cbcc-2463-4092-8538-2b6298a0ecd1&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;grain&quot;: &quot;lineitem(l_orderkey, l_linenumber)&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;TRUCK&quot;,
    &quot;numerator_metric_id&quot;: &quot;late_lines&quot;,
    &quot;numerator&quot;: 2033,
    &quot;denominator_metric_id&quot;: &quot;received_lines&quot;,
    &quot;denominator&quot;: 3273,
    &quot;value&quot;: &quot;62.11426825542315918117934617&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;artifact_id&quot;: &quot;51b4c8fb-b0a5-4a0d-8e8e-c2e583f56c1f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;51b4c8fb-b0a5-4a0d-8e8e-c2e583f56c1f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH grouped AS (SELECT l_shipmode AS ship_mode, COUNT(*) AS received_lines, COUNT(*) FILTER(WHERE NOT l_receiptdate IS NULL AND l_receiptdate &gt; l_commitdate) AS late_lines FROM lineitem WHERE lineitem.l_receiptdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND lineitem.l_receiptdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) AND NOT l_receiptdate IS NULL GROUP BY l_shipmode HAVING COUNT(*) FILTER(WHERE NOT l_receiptdate IS NULL) &gt;= 100), ranked AS (SELECT ship_mode, received_lines, late_lines, CAST(late_lines AS DECIMAL(38, 18)) / received_lines AS late_rate, ((2000000 * late_lines + received_lines) // (2 * received_lines)) / 10000.0 AS late_pct, COUNT(*) OVER () AS eligible_group_count FROM grouped) SELECT ship_mode, received_lines, late_lines, late_pct, eligible_group_count FROM ranked ORDER BY late_rate DESC, ship_mode ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA22

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Kế thừa ngày nhận và công thức trễ từ BA21. Trả tỷ lệ trễ toàn nguồn hai tháng và số dòng trễ thay đổi theo từng phương thức, chọn nhóm cùng chiều có độ lớn cao nhất. Không so trực tiếp mức đóng góp số dòng với thay đổi tỷ lệ.

### Reviewer notes

(none)

### Actual answer

Tỷ lệ dòng hàng nhận trễ tháng 3 là 64.0267%, so với 63.5174% trong tháng 2, tăng 0.5093 điểm phần trăm. Số dòng trễ thay đổi +368. RAIL đóng góp mức thay đổi cùng chiều lớn nhất (+98 dòng).

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;delivery_rate_comparison&quot;,
  &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-02-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Tháng 2–3 năm 1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
  &quot;group_by&quot;: [
    &quot;ship_mode&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: null,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: null
  },
  &quot;reference_turn_id&quot;: &quot;57fa8140-6e44-40a9-bb3a-e4ac5e0dd6e2&quot;,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Dòng hàng nhận trễ · Tháng 2–3 năm 1996&quot;,
    &quot;columns&quot;: [
      &quot;scope&quot;,
      &quot;received_feb&quot;,
      &quot;received_march&quot;,
      &quot;late_feb&quot;,
      &quot;late_march&quot;,
      &quot;late_delta&quot;,
      &quot;late_feb_pct&quot;,
      &quot;late_march_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;scope&quot;: &quot;TOTAL&quot;,
        &quot;received_feb&quot;: 7261,
        &quot;received_march&quot;: 7778,
        &quot;late_feb&quot;: 4612,
        &quot;late_march&quot;: 4980,
        &quot;late_delta&quot;: 368,
        &quot;late_feb_pct&quot;: &quot;63.5174&quot;,
        &quot;late_march_pct&quot;: &quot;64.0267&quot;
      },
      {
        &quot;scope&quot;: &quot;RAIL&quot;,
        &quot;received_feb&quot;: 958,
        &quot;received_march&quot;: 1110,
        &quot;late_feb&quot;: 617,
        &quot;late_march&quot;: 715,
        &quot;late_delta&quot;: 98,
        &quot;late_feb_pct&quot;: &quot;64.4050&quot;,
        &quot;late_march_pct&quot;: &quot;64.4144&quot;
      },
      {
        &quot;scope&quot;: &quot;REG AIR&quot;,
        &quot;received_feb&quot;: 1025,
        &quot;received_march&quot;: 1093,
        &quot;late_feb&quot;: 645,
        &quot;late_march&quot;: 712,
        &quot;late_delta&quot;: 67,
        &quot;late_feb_pct&quot;: &quot;62.9268&quot;,
        &quot;late_march_pct&quot;: &quot;65.1418&quot;
      },
      {
        &quot;scope&quot;: &quot;MAIL&quot;,
        &quot;received_feb&quot;: 1041,
        &quot;received_march&quot;: 1133,
        &quot;late_feb&quot;: 661,
        &quot;late_march&quot;: 718,
        &quot;late_delta&quot;: 57,
        &quot;late_feb_pct&quot;: &quot;63.4966&quot;,
        &quot;late_march_pct&quot;: &quot;63.3716&quot;
      },
      {
        &quot;scope&quot;: &quot;SHIP&quot;,
        &quot;received_feb&quot;: 1067,
        &quot;received_march&quot;: 1091,
        &quot;late_feb&quot;: 647,
        &quot;late_march&quot;: 697,
        &quot;late_delta&quot;: 50,
        &quot;late_feb_pct&quot;: &quot;60.6373&quot;,
        &quot;late_march_pct&quot;: &quot;63.8863&quot;
      },
      {
        &quot;scope&quot;: &quot;AIR&quot;,
        &quot;received_feb&quot;: 1016,
        &quot;received_march&quot;: 1100,
        &quot;late_feb&quot;: 663,
        &quot;late_march&quot;: 705,
        &quot;late_delta&quot;: 42,
        &quot;late_feb_pct&quot;: &quot;65.2559&quot;,
        &quot;late_march_pct&quot;: &quot;64.0909&quot;
      },
      {
        &quot;scope&quot;: &quot;FOB&quot;,
        &quot;received_feb&quot;: 1106,
        &quot;received_march&quot;: 1136,
        &quot;late_feb&quot;: 718,
        &quot;late_march&quot;: 751,
        &quot;late_delta&quot;: 33,
        &quot;late_feb_pct&quot;: &quot;64.9186&quot;,
        &quot;late_march_pct&quot;: &quot;66.1092&quot;
      },
      {
        &quot;scope&quot;: &quot;TRUCK&quot;,
        &quot;received_feb&quot;: 1048,
        &quot;received_march&quot;: 1115,
        &quot;late_feb&quot;: 661,
        &quot;late_march&quot;: 682,
        &quot;late_delta&quot;: 21,
        &quot;late_feb_pct&quot;: &quot;63.0725&quot;,
        &quot;late_march_pct&quot;: &quot;61.1659&quot;
      }
    ],
    &quot;total_row_count&quot;: 8
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;0a9e8e33-058d-477a-b8d8-05b50bead07a&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;RAIL&quot;,
    &quot;value&quot;: 98,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;late_lines_march - late_lines_feb&quot;,
    &quot;components&quot;: {
      &quot;received_feb&quot;: 958,
      &quot;received_march&quot;: 1110,
      &quot;late_feb&quot;: 617,
      &quot;late_march&quot;: 715,
      &quot;late_delta&quot;: 98,
      &quot;late_feb_pct&quot;: &quot;64.4050&quot;,
      &quot;late_march_pct&quot;: &quot;64.4144&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;b1fb684a-7c84-4c62-a216-3359e025e1d7&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;REG AIR&quot;,
    &quot;value&quot;: 67,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;late_lines_march - late_lines_feb&quot;,
    &quot;components&quot;: {
      &quot;received_feb&quot;: 1025,
      &quot;received_march&quot;: 1093,
      &quot;late_feb&quot;: 645,
      &quot;late_march&quot;: 712,
      &quot;late_delta&quot;: 67,
      &quot;late_feb_pct&quot;: &quot;62.9268&quot;,
      &quot;late_march_pct&quot;: &quot;65.1418&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;1be77642-7b90-4988-9852-c004241bb9b9&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;MAIL&quot;,
    &quot;value&quot;: 57,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;late_lines_march - late_lines_feb&quot;,
    &quot;components&quot;: {
      &quot;received_feb&quot;: 1041,
      &quot;received_march&quot;: 1133,
      &quot;late_feb&quot;: 661,
      &quot;late_march&quot;: 718,
      &quot;late_delta&quot;: 57,
      &quot;late_feb_pct&quot;: &quot;63.4966&quot;,
      &quot;late_march_pct&quot;: &quot;63.3716&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;78f7dd67-24fc-4a1c-9966-1196a795dab2&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;SHIP&quot;,
    &quot;value&quot;: 50,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;late_lines_march - late_lines_feb&quot;,
    &quot;components&quot;: {
      &quot;received_feb&quot;: 1067,
      &quot;received_march&quot;: 1091,
      &quot;late_feb&quot;: 647,
      &quot;late_march&quot;: 697,
      &quot;late_delta&quot;: 50,
      &quot;late_feb_pct&quot;: &quot;60.6373&quot;,
      &quot;late_march_pct&quot;: &quot;63.8863&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;e95bdc6b-3fa7-49be-aeec-83a105b9369f&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;AIR&quot;,
    &quot;value&quot;: 42,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;late_lines_march - late_lines_feb&quot;,
    &quot;components&quot;: {
      &quot;received_feb&quot;: 1016,
      &quot;received_march&quot;: 1100,
      &quot;late_feb&quot;: 663,
      &quot;late_march&quot;: 705,
      &quot;late_delta&quot;: 42,
      &quot;late_feb_pct&quot;: &quot;65.2559&quot;,
      &quot;late_march_pct&quot;: &quot;64.0909&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;6c199949-78ad-4488-b494-afd7cf5a3b52&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;FOB&quot;,
    &quot;value&quot;: 33,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;late_lines_march - late_lines_feb&quot;,
    &quot;components&quot;: {
      &quot;received_feb&quot;: 1106,
      &quot;received_march&quot;: 1136,
      &quot;late_feb&quot;: 718,
      &quot;late_march&quot;: 751,
      &quot;late_delta&quot;: 33,
      &quot;late_feb_pct&quot;: &quot;64.9186&quot;,
      &quot;late_march_pct&quot;: &quot;66.1092&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;03409ea5-9b7f-4a85-9cb8-abb133761f16&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;TRUCK&quot;,
    &quot;value&quot;: 21,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;late_lines_march - late_lines_feb&quot;,
    &quot;components&quot;: {
      &quot;received_feb&quot;: 1048,
      &quot;received_march&quot;: 1115,
      &quot;late_feb&quot;: 661,
      &quot;late_march&quot;: 682,
      &quot;late_delta&quot;: 21,
      &quot;late_feb_pct&quot;: &quot;63.0725&quot;,
      &quot;late_march_pct&quot;: &quot;61.1659&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;fbb36a59-4923-48db-be14-ce7581fc2727&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-03-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;scope&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;63.5174&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 4612,
    &quot;denominator&quot;: 7261,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * late_lines / received_lines&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;32e90c02-bd93-4f4a-9506-400e80673524&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;scope&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;64.0267&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 4980,
    &quot;denominator&quot;: 7778,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * late_lines / received_lines&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;d7b86342-18c9-415c-bdc0-3f96382b512b&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate_change&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;scope&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;0.5093&quot;,
    &quot;unit&quot;: &quot;percentage_points&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;rate_march - rate_feb&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;f649d883-00ae-4340-a966-92cbca3fea84&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta_contribution&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;RAIL&quot;,
    &quot;value&quot;: 98,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;late_lines_march - late_lines_feb&quot;,
    &quot;components&quot;: {
      &quot;ship_mode&quot;: &quot;RAIL&quot;,
      &quot;received_feb&quot;: 958,
      &quot;received_march&quot;: 1110,
      &quot;late_feb&quot;: 617,
      &quot;late_march&quot;: 715,
      &quot;late_delta&quot;: 98,
      &quot;late_feb_pct&quot;: &quot;64.4050&quot;,
      &quot;late_march_pct&quot;: &quot;64.4144&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;7dfad3a9-699d-4852-a2c4-668af4e7ef0f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH monthly AS (SELECT l_shipmode AS ship_mode, EXTRACT(MONTH FROM l_receiptdate) AS month, COUNT(*) AS received, COUNT(*) FILTER(WHERE l_receiptdate &gt; l_commitdate) AS late FROM lineitem WHERE l_receiptdate &gt;= CAST(&#x27;1996-02-01&#x27; AS DATE) AND l_receiptdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY ship_mode, month), comparison AS (SELECT ship_mode, GROUPING(ship_mode) AS is_total, COALESCE(SUM(received) FILTER(WHERE month = 2), 0) AS received_feb, COALESCE(SUM(received) FILTER(WHERE month = 3), 0) AS received_march, COALESCE(SUM(late) FILTER(WHERE month = 2), 0) AS late_feb, COALESCE(SUM(late) FILTER(WHERE month = 3), 0) AS late_march FROM monthly GROUP BY GROUPING SETS ((), (ship_mode))) SELECT COALESCE(ship_mode, &#x27;TOTAL&#x27;) AS scope, received_feb, received_march, late_feb, late_march, late_march - late_feb AS late_delta, CAST(ROUND(CAST(100 AS DECIMAL(38, 10)) * late_feb / NULLIF(received_feb, 0), 4) AS TEXT) AS late_feb_pct, CAST(ROUND(CAST(100 AS DECIMAL(38, 10)) * late_march / NULLIF(received_march, 0), 4) AS TEXT) AS late_march_pct, COUNT(*) OVER () - 1 AS eligible_mode_count FROM comparison ORDER BY is_total DESC, ABS(late_delta) DESC, scope LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA23

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Dùng chênh ngày nhận trừ ngày cam kết lớn hơn bảy ngày. Trả số dòng nhận, số dòng trễ nặng và tỷ lệ. Xếp theo số dòng trễ nặng, dùng mã nhà cung cấp khi đồng hạng. Tín hiệu dùng để ưu tiên kiểm tra quy trình.

### Reviewer notes

(none)

### Actual answer

Trong Q1/1996, nhà cung cấp 71 có nhiều dòng trễ nặng nhất trong các nhóm đủ mẫu: 27 trên 39 dòng (69.2308%), với ngưỡng trễ hơn 7 ngày. Đây là tín hiệu ưu tiên rà soát, không chứng minh nguyên nhân thuộc nhà cung cấp.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;severe_late_supplier_ranking&quot;,
  &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
  &quot;group_by&quot;: [
    &quot;supplier&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: &quot;Chưa có manifest độ phủ được đăng ký cho cột ngày và kỳ này.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 5,
  &quot;min_sample_size&quot;: 20,
  &quot;discount_threshold_rate&quot;: null,
  &quot;discount_cap_rate&quot;: null,
  &quot;severe_lateness_days&quot;: 7,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;supplier_id&quot;,
      &quot;received_lines&quot;,
      &quot;severely_late_lines&quot;,
      &quot;severely_late_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;supplier_id&quot;: 71,
        &quot;received_lines&quot;: 39,
        &quot;severely_late_lines&quot;: 27,
        &quot;severely_late_pct&quot;: 69.2308
      },
      {
        &quot;supplier_id&quot;: 641,
        &quot;received_lines&quot;: 38,
        &quot;severely_late_lines&quot;: 26,
        &quot;severely_late_pct&quot;: 68.4211
      },
      {
        &quot;supplier_id&quot;: 696,
        &quot;received_lines&quot;: 33,
        &quot;severely_late_lines&quot;: 26,
        &quot;severely_late_pct&quot;: 78.7879
      },
      {
        &quot;supplier_id&quot;: 379,
        &quot;received_lines&quot;: 39,
        &quot;severely_late_lines&quot;: 25,
        &quot;severely_late_pct&quot;: 64.1026
      },
      {
        &quot;supplier_id&quot;: 533,
        &quot;received_lines&quot;: 34,
        &quot;severely_late_lines&quot;: 24,
        &quot;severely_late_pct&quot;: 70.5882
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;24702cba-d128-4ff3-a3e8-99fa8e39ac3b&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;71&quot;,
    &quot;value&quot;: &quot;27&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 27,
    &quot;denominator&quot;: 39,
    &quot;artifact_id&quot;: &quot;a8a5e2ad-38ff-4cd1-9fec-b6b45b359710&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 71,
      &quot;received_lines&quot;: 39,
      &quot;severely_late_lines&quot;: 27,
      &quot;severely_late_pct&quot;: 69.2308
    }
  },
  {
    &quot;fact_id&quot;: &quot;4014e1f8-603d-4fcf-805a-4e62bca8a90f&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;641&quot;,
    &quot;value&quot;: &quot;26&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 26,
    &quot;denominator&quot;: 38,
    &quot;artifact_id&quot;: &quot;a8a5e2ad-38ff-4cd1-9fec-b6b45b359710&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 641,
      &quot;received_lines&quot;: 38,
      &quot;severely_late_lines&quot;: 26,
      &quot;severely_late_pct&quot;: 68.4211
    }
  },
  {
    &quot;fact_id&quot;: &quot;da31eef3-2734-48d5-b2f6-88885a4b2a0c&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;696&quot;,
    &quot;value&quot;: &quot;26&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 26,
    &quot;denominator&quot;: 33,
    &quot;artifact_id&quot;: &quot;a8a5e2ad-38ff-4cd1-9fec-b6b45b359710&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 696,
      &quot;received_lines&quot;: 33,
      &quot;severely_late_lines&quot;: 26,
      &quot;severely_late_pct&quot;: 78.7879
    }
  },
  {
    &quot;fact_id&quot;: &quot;55c20f34-e085-4afa-a606-fa5e9ebf0661&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;379&quot;,
    &quot;value&quot;: &quot;25&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 25,
    &quot;denominator&quot;: 39,
    &quot;artifact_id&quot;: &quot;a8a5e2ad-38ff-4cd1-9fec-b6b45b359710&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 379,
      &quot;received_lines&quot;: 39,
      &quot;severely_late_lines&quot;: 25,
      &quot;severely_late_pct&quot;: 64.1026
    }
  },
  {
    &quot;fact_id&quot;: &quot;8a08e1c2-32da-4881-ad9c-05dde5785958&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;533&quot;,
    &quot;value&quot;: &quot;24&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 24,
    &quot;denominator&quot;: 34,
    &quot;artifact_id&quot;: &quot;a8a5e2ad-38ff-4cd1-9fec-b6b45b359710&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 533,
      &quot;received_lines&quot;: 34,
      &quot;severely_late_lines&quot;: 24,
      &quot;severely_late_pct&quot;: 70.5882
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;a8a5e2ad-38ff-4cd1-9fec-b6b45b359710&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH line_scope AS (SELECT l_suppkey, l_receiptdate, l_commitdate FROM lineitem AS l WHERE l.l_receiptdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND l.l_receiptdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)), result AS (SELECT l_suppkey AS supplier_id, COUNT(*) AS received_lines, COUNT(*) FILTER(WHERE l_receiptdate - l_commitdate &gt; 7) AS severely_late_lines, CAST(ROUND(100.0 * COUNT(*) FILTER(WHERE l_receiptdate - l_commitdate &gt; 7) / NULLIF(COUNT(*), 0), 4) AS DECIMAL(18, 4)) AS severely_late_pct, COUNT(*) FILTER(WHERE l_commitdate IS NULL) AS __missing_commit_lines FROM line_scope GROUP BY l_suppkey HAVING COUNT(*) &gt;= 20 ORDER BY severely_late_lines DESC, supplier_id ASC LIMIT 5) SELECT result.supplier_id, result.received_lines, result.severely_late_lines, result.severely_late_pct, result.__missing_commit_lines, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS supplier_id, NULL AS received_lines, NULL AS severely_late_lines, NULL AS severely_late_pct, (SELECT COUNT(*) FROM line_scope WHERE l_commitdate IS NULL) AS __missing_commit_lines, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, severely_late_lines DESC, supplier_id ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA24

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Lấy chênh giữa ngày đặt và ngày nhận muộn nhất của từng đơn. Tính p90 nội suy trên các đơn có mọi dòng được ghi nhận trước 01/04/1996, báo riêng số đơn nhận xong và số chưa xong theo khu vực khách hàng. p90 chỉ đại diện cho các đơn đã nhận xong.

### Reviewer notes

(none)

### Actual answer

Đến trước 1996-04-01, có 418 đơn hoàn tất và 5221 đơn chưa hoàn tất trong Q1/1996. P90 thời gian từ ngày đặt đến lần nhận cuối theo vùng: AFRICA: 73.0 ngày, AMERICA: 74.0 ngày, ASIA: 81.5 ngày, EUROPE: 76.4 ngày, MIDDLE EAST: 70.0 ngày. P90 chỉ tính trên các đơn đã hoàn tất trước ngày chốt; đơn chưa hoàn tất không nằm trong phân vị.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;order_completion_p90&quot;,
  &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;customer_region&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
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
  &quot;completion_cutoff_date&quot;: &quot;1996-04-01&quot;,
  &quot;quantile&quot;: &quot;0.9&quot;,
  &quot;min_ordered_quantity&quot;: null,
  &quot;min_available_quantity&quot;: null,
  &quot;min_eligible_suppliers&quot;: null,
  &quot;simulation_assumption&quot;: null
}
</pre>

### Result tables

<pre>
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;region&quot;,
      &quot;completed_orders&quot;,
      &quot;incomplete_orders&quot;,
      &quot;p90_days&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;region&quot;: &quot;AFRICA&quot;,
        &quot;completed_orders&quot;: 86,
        &quot;incomplete_orders&quot;: 1065,
        &quot;p90_days&quot;: 73.0
      },
      {
        &quot;region&quot;: &quot;AMERICA&quot;,
        &quot;completed_orders&quot;: 81,
        &quot;incomplete_orders&quot;: 1071,
        &quot;p90_days&quot;: 74.0
      },
      {
        &quot;region&quot;: &quot;ASIA&quot;,
        &quot;completed_orders&quot;: 86,
        &quot;incomplete_orders&quot;: 1050,
        &quot;p90_days&quot;: 81.5
      },
      {
        &quot;region&quot;: &quot;EUROPE&quot;,
        &quot;completed_orders&quot;: 87,
        &quot;incomplete_orders&quot;: 1016,
        &quot;p90_days&quot;: 76.4
      },
      {
        &quot;region&quot;: &quot;MIDDLE EAST&quot;,
        &quot;completed_orders&quot;: 78,
        &quot;incomplete_orders&quot;: 1019,
        &quot;p90_days&quot;: 70.0
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;950c13ae-d52a-4674-ace9-9174f6f612ae&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;73.0&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;32539849-f47a-49f5-a804-a571036d0586&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;AFRICA&quot;,
      &quot;completed_orders&quot;: 86,
      &quot;incomplete_orders&quot;: 1065,
      &quot;p90_days&quot;: 73.0
    }
  },
  {
    &quot;fact_id&quot;: &quot;5d344f4e-dfeb-4893-80a5-3fb38cf2e10a&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;74.0&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;32539849-f47a-49f5-a804-a571036d0586&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;AMERICA&quot;,
      &quot;completed_orders&quot;: 81,
      &quot;incomplete_orders&quot;: 1071,
      &quot;p90_days&quot;: 74.0
    }
  },
  {
    &quot;fact_id&quot;: &quot;5622c459-b482-4e84-b8a9-9cd89549b2c0&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;81.5&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;32539849-f47a-49f5-a804-a571036d0586&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;ASIA&quot;,
      &quot;completed_orders&quot;: 86,
      &quot;incomplete_orders&quot;: 1050,
      &quot;p90_days&quot;: 81.5
    }
  },
  {
    &quot;fact_id&quot;: &quot;f9dada56-2a25-4da0-b2fe-d23ed435fffc&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;76.4&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;32539849-f47a-49f5-a804-a571036d0586&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;EUROPE&quot;,
      &quot;completed_orders&quot;: 87,
      &quot;incomplete_orders&quot;: 1016,
      &quot;p90_days&quot;: 76.4
    }
  },
  {
    &quot;fact_id&quot;: &quot;4d63cc51-95c6-4cf8-9554-cb04dca3309b&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;70.0&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;32539849-f47a-49f5-a804-a571036d0586&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;MIDDLE EAST&quot;,
      &quot;completed_orders&quot;: 78,
      &quot;incomplete_orders&quot;: 1019,
      &quot;p90_days&quot;: 70.0
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;32539849-f47a-49f5-a804-a571036d0586&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH geography_coverage AS (SELECT COUNT(DISTINCT o.o_orderkey) FILTER(WHERE r.r_name IS NULL) AS unmapped_orders FROM orders AS o LEFT JOIN customer AS c ON c.c_custkey = o.o_custkey LEFT JOIN nation AS n ON n.n_nationkey = c.c_nationkey LEFT JOIN region AS r ON r.r_regionkey = n.n_regionkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)), order_delivery AS (SELECT o.o_orderkey, r.r_name AS region, o.o_orderdate, COUNT(l.l_orderkey) AS line_count, COUNT(l.l_receiptdate) AS dated_line_count, MAX(l.l_receiptdate) AS last_receipt FROM orders AS o LEFT JOIN customer AS c ON c.c_custkey = o.o_custkey LEFT JOIN nation AS n ON n.n_nationkey = c.c_nationkey LEFT JOIN region AS r ON r.r_regionkey = n.n_regionkey LEFT JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY o.o_orderkey, r.r_name, o.o_orderdate), classified AS (SELECT o_orderkey, region, o_orderdate, line_count, dated_line_count, last_receipt, line_count &gt; 0 AND dated_line_count = line_count AND last_receipt &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) AS is_complete, line_count &gt; dated_line_count AS has_missing_receipt FROM order_delivery), regional AS (SELECT region, COUNT(*) FILTER(WHERE is_complete) AS completed_orders, COUNT(*) FILTER(WHERE NOT is_complete) AS incomplete_orders, COUNT(*) AS __total_orders, COUNT(*) FILTER(WHERE has_missing_receipt) AS __missing_receipt_orders, COUNT(*) FILTER(WHERE is_complete AND last_receipt &lt; o_orderdate) AS __negative_lead_time_orders, QUANTILE_CONT(last_receipt - o_orderdate, 0.9) FILTER(WHERE is_complete) AS quantile_days FROM classified GROUP BY region), result AS (SELECT region, completed_orders, incomplete_orders, ROUND(quantile_days, 4) AS p90_days, __total_orders, 0 AS __unmapped_geography_orders, __missing_receipt_orders, __negative_lead_time_orders FROM regional ORDER BY region) SELECT result.region, result.completed_orders, result.incomplete_orders, result.p90_days, result.__total_orders, result.__unmapped_geography_orders, result.__missing_receipt_orders, result.__negative_lead_time_orders, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS region, NULL AS completed_orders, NULL AS incomplete_orders, NULL AS p90_days, COALESCE((SELECT SUM(__total_orders) FROM regional), 0) AS __total_orders, COALESCE((SELECT unmapped_orders FROM geography_coverage), 0) AS __unmapped_geography_orders, COALESCE((SELECT SUM(__missing_receipt_orders) FROM regional), 0) AS __missing_receipt_orders, COALESCE((SELECT SUM(__negative_lead_time_orders) FROM regional), 0) AS __negative_lead_time_orders, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, region ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA26

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Tính lượng đặt × ps_supplycost theo cặp SKU–nhà cung cấp. Trả giá vốn từng nguồn và tỷ trọng trên toàn bộ giá vốn quý. Trả cộng dồn cả năm nguồn theo mẫu số toàn nguồn. KPI là ước tính trên dòng đặt hàng, TPC-H không có hóa đơn mua hàng.

### Reviewer notes

(none)

### Actual answer

Nhà cung cấp 971 đứng đầu Top 5 theo giá vốn mua ước tính 583814.58, chiếm 0.2037% tổng giá vốn toàn phạm vi Q1/1996. Top 5 cộng lại chiếm 0.9779% tổng giá vốn toàn phạm vi. Giá vốn dùng giá cung ứng ps_supplycost của snapshot hiện tại.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;supplier_cost_concentration&quot;,
  &quot;metric_id&quot;: &quot;estimated_procurement_cost&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;supplier&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 5,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;supplier_id&quot;,
      &quot;estimated_cost&quot;,
      &quot;total_cost&quot;,
      &quot;supplier_share_pct&quot;,
      &quot;cumulative_top_share_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;supplier_id&quot;: 971,
        &quot;estimated_cost&quot;: 583814.58,
        &quot;total_cost&quot;: 286581397.26,
        &quot;supplier_share_pct&quot;: 0.2037,
        &quot;cumulative_top_share_pct&quot;: 0.2037
      },
      {
        &quot;supplier_id&quot;: 474,
        &quot;estimated_cost&quot;: 581594.94,
        &quot;total_cost&quot;: 286581397.26,
        &quot;supplier_share_pct&quot;: 0.2029,
        &quot;cumulative_top_share_pct&quot;: 0.4067
      },
      {
        &quot;supplier_id&quot;: 984,
        &quot;estimated_cost&quot;: 565487.56,
        &quot;total_cost&quot;: 286581397.26,
        &quot;supplier_share_pct&quot;: 0.1973,
        &quot;cumulative_top_share_pct&quot;: 0.604
      },
      {
        &quot;supplier_id&quot;: 263,
        &quot;estimated_cost&quot;: 537400.36,
        &quot;total_cost&quot;: 286581397.26,
        &quot;supplier_share_pct&quot;: 0.1875,
        &quot;cumulative_top_share_pct&quot;: 0.7915
      },
      {
        &quot;supplier_id&quot;: 298,
        &quot;estimated_cost&quot;: 534048.43,
        &quot;total_cost&quot;: 286581397.26,
        &quot;supplier_share_pct&quot;: 0.1864,
        &quot;cumulative_top_share_pct&quot;: 0.9779
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;c5c3be73-ee67-49fc-bc1f-a0a807cd9370&quot;,
    &quot;metric_id&quot;: &quot;estimated_procurement_cost&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;971&quot;,
    &quot;value&quot;: &quot;583814.58&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e02c605-35e5-416f-80c9-4fc150ac5d11&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 971,
      &quot;estimated_cost&quot;: 583814.58,
      &quot;total_cost&quot;: 286581397.26,
      &quot;supplier_share_pct&quot;: 0.2037,
      &quot;cumulative_top_share_pct&quot;: 0.2037
    }
  },
  {
    &quot;fact_id&quot;: &quot;abfde61b-0db8-41ae-ac3e-905602537541&quot;,
    &quot;metric_id&quot;: &quot;estimated_procurement_cost&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;474&quot;,
    &quot;value&quot;: &quot;581594.94&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e02c605-35e5-416f-80c9-4fc150ac5d11&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 474,
      &quot;estimated_cost&quot;: 581594.94,
      &quot;total_cost&quot;: 286581397.26,
      &quot;supplier_share_pct&quot;: 0.2029,
      &quot;cumulative_top_share_pct&quot;: 0.4067
    }
  },
  {
    &quot;fact_id&quot;: &quot;72dc9afe-d085-4b03-83a8-e4a4c6ea1346&quot;,
    &quot;metric_id&quot;: &quot;estimated_procurement_cost&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;984&quot;,
    &quot;value&quot;: &quot;565487.56&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e02c605-35e5-416f-80c9-4fc150ac5d11&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 984,
      &quot;estimated_cost&quot;: 565487.56,
      &quot;total_cost&quot;: 286581397.26,
      &quot;supplier_share_pct&quot;: 0.1973,
      &quot;cumulative_top_share_pct&quot;: 0.604
    }
  },
  {
    &quot;fact_id&quot;: &quot;73481978-cb8a-4e16-bda1-ee3f7df67c3a&quot;,
    &quot;metric_id&quot;: &quot;estimated_procurement_cost&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;263&quot;,
    &quot;value&quot;: &quot;537400.36&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e02c605-35e5-416f-80c9-4fc150ac5d11&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 263,
      &quot;estimated_cost&quot;: 537400.36,
      &quot;total_cost&quot;: 286581397.26,
      &quot;supplier_share_pct&quot;: 0.1875,
      &quot;cumulative_top_share_pct&quot;: 0.7915
    }
  },
  {
    &quot;fact_id&quot;: &quot;505a03bd-2e40-48bb-87ff-886d9b856f43&quot;,
    &quot;metric_id&quot;: &quot;estimated_procurement_cost&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;298&quot;,
    &quot;value&quot;: &quot;534048.43&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e02c605-35e5-416f-80c9-4fc150ac5d11&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 298,
      &quot;estimated_cost&quot;: 534048.43,
      &quot;total_cost&quot;: 286581397.26,
      &quot;supplier_share_pct&quot;: 0.1864,
      &quot;cumulative_top_share_pct&quot;: 0.9779
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;9e02c605-35e5-416f-80c9-4fc150ac5d11&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH line_scope AS (SELECT l.l_partkey, l.l_suppkey, l.l_quantity FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)), supply_pairs AS (SELECT ps_partkey, ps_suppkey, COUNT(*) AS pair_count, COUNT(ps_supplycost) AS cost_count, MAX(ps_supplycost) AS supply_cost FROM partsupp GROUP BY ps_partkey, ps_suppkey), coverage AS (SELECT COUNT(*) FILTER(WHERE p.ps_partkey IS NULL OR p.cost_count &lt;&gt; 1) AS missing_cost_lines, COUNT(*) FILTER(WHERE p.pair_count &gt; 1) AS duplicate_cost_lines FROM line_scope AS l LEFT JOIN supply_pairs AS p ON p.ps_partkey = l.l_partkey AND p.ps_suppkey = l.l_suppkey), costs AS (SELECT l.l_suppkey AS supplier_id, CASE WHEN COUNT(*) FILTER(WHERE p.ps_partkey IS NULL OR p.cost_count &lt;&gt; 1 OR p.pair_count &lt;&gt; 1) = 0 THEN SUM(l.l_quantity * p.supply_cost) ELSE NULL END AS estimated_cost, COUNT(*) FILTER(WHERE p.ps_partkey IS NULL OR p.cost_count &lt;&gt; 1) AS __missing_cost_lines, COUNT(*) FILTER(WHERE p.pair_count &gt; 1) AS __duplicate_cost_lines FROM line_scope AS l LEFT JOIN supply_pairs AS p ON p.ps_partkey = l.l_partkey AND p.ps_suppkey = l.l_suppkey GROUP BY l.l_suppkey), totals AS (SELECT CASE WHEN coverage.missing_cost_lines = 0 AND coverage.duplicate_cost_lines = 0 THEN SUM(costs.estimated_cost) ELSE NULL END AS total_cost, coverage.missing_cost_lines, coverage.duplicate_cost_lines, CASE WHEN coverage.missing_cost_lines = 0 AND coverage.duplicate_cost_lines = 0 AND COALESCE(SUM(costs.estimated_cost), 0) = 0 THEN 1 ELSE 0 END AS zero_total_cost FROM costs CROSS JOIN coverage GROUP BY coverage.missing_cost_lines, coverage.duplicate_cost_lines), ranked AS (SELECT costs.supplier_id, costs.estimated_cost, totals.total_cost, costs.__missing_cost_lines, costs.__duplicate_cost_lines, totals.missing_cost_lines AS __scope_missing_cost_lines, totals.duplicate_cost_lines AS __scope_duplicate_cost_lines, totals.zero_total_cost AS __zero_total_cost FROM costs CROSS JOIN totals WHERE totals.missing_cost_lines = 0 AND totals.duplicate_cost_lines = 0 ORDER BY costs.estimated_cost DESC, costs.supplier_id ASC LIMIT 5), result AS (SELECT supplier_id, estimated_cost, total_cost, CAST(ROUND(100 * estimated_cost / NULLIF(total_cost, 0), 4) AS DECIMAL(18, 4)) AS supplier_share_pct, CAST(ROUND(100 * SUM(estimated_cost) OVER (ORDER BY estimated_cost DESC, supplier_id ASC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / NULLIF(total_cost, 0), 4) AS DECIMAL(18, 4)) AS cumulative_top_share_pct, __missing_cost_lines, __duplicate_cost_lines, __scope_missing_cost_lines, __scope_duplicate_cost_lines, __zero_total_cost FROM ranked ORDER BY estimated_cost DESC, supplier_id ASC) SELECT result.supplier_id, result.estimated_cost, result.total_cost, result.supplier_share_pct, result.cumulative_top_share_pct, result.__missing_cost_lines, result.__duplicate_cost_lines, result.__scope_missing_cost_lines, result.__scope_duplicate_cost_lines, result.__zero_total_cost, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS supplier_id, NULL AS estimated_cost, NULL AS total_cost, NULL AS supplier_share_pct, NULL AS cumulative_top_share_pct, COALESCE((SELECT missing_cost_lines FROM coverage), 0) AS __missing_cost_lines, COALESCE((SELECT duplicate_cost_lines FROM coverage), 0) AS __duplicate_cost_lines, COALESCE((SELECT missing_cost_lines FROM coverage), 0) AS __scope_missing_cost_lines, COALESCE((SELECT duplicate_cost_lines FROM coverage), 0) AS __scope_duplicate_cost_lines, COALESCE((SELECT zero_total_cost FROM totals), 0) AS __zero_total_cost, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, estimated_cost DESC, supplier_id ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA27

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Lọc khối lượng đặt quý theo SKU và lọc ps_availqty ở cấp cặp SKU–nhà cung cấp trước khi so sánh. Trả lượng đặt, các mã nguồn rẻ/đắt nhất, giá và chênh giá trên một đơn vị. Mức cung ứng và giá lấy từ snapshot danh mục.

### Reviewer notes

(none)

### Actual answer

SKU 46 có chênh lệch giá cung ứng lớn nhất trong các SKU đủ điều kiện của Q1/1996: 971.1 mỗi đơn vị giữa 14.78 và 985.88 từ 4 nhà cung cấp. Giá và mức khả dụng dựa trên snapshot nguồn cung; chênh lệch không phải khoản tiết kiệm thực tế hay bảo đảm nguồn cung.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;sourcing_cost_gap&quot;,
  &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;part&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 10,
  &quot;min_sample_size&quot;: null,
  &quot;discount_threshold_rate&quot;: null,
  &quot;discount_cap_rate&quot;: null,
  &quot;severe_lateness_days&quot;: null,
  &quot;completion_cutoff_date&quot;: null,
  &quot;quantile&quot;: null,
  &quot;min_ordered_quantity&quot;: &quot;120&quot;,
  &quot;min_available_quantity&quot;: 1000,
  &quot;min_eligible_suppliers&quot;: 2,
  &quot;simulation_assumption&quot;: null
}
</pre>

### Result tables

<pre>
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;part_id&quot;,
      &quot;quarter_quantity&quot;,
      &quot;eligible_suppliers&quot;,
      &quot;cheapest_supplier&quot;,
      &quot;costliest_supplier&quot;,
      &quot;min_unit_cost&quot;,
      &quot;max_unit_cost&quot;,
      &quot;unit_cost_gap&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;part_id&quot;: 46,
        &quot;quarter_quantity&quot;: 125.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 547,
        &quot;costliest_supplier&quot;: 797,
        &quot;min_unit_cost&quot;: 14.78,
        &quot;max_unit_cost&quot;: 985.88,
        &quot;unit_cost_gap&quot;: 971.1
      },
      {
        &quot;part_id&quot;: 19536,
        &quot;quarter_quantity&quot;: 121.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 344,
        &quot;costliest_supplier&quot;: 806,
        &quot;min_unit_cost&quot;: 20.43,
        &quot;max_unit_cost&quot;: 989.47,
        &quot;unit_cost_gap&quot;: 969.04
      },
      {
        &quot;part_id&quot;: 1362,
        &quot;quarter_quantity&quot;: 200.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 363,
        &quot;costliest_supplier&quot;: 116,
        &quot;min_unit_cost&quot;: 42.47,
        &quot;max_unit_cost&quot;: 997.76,
        &quot;unit_cost_gap&quot;: 955.29
      },
      {
        &quot;part_id&quot;: 17861,
        &quot;quarter_quantity&quot;: 121.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 862,
        &quot;costliest_supplier&quot;: 663,
        &quot;min_unit_cost&quot;: 39.31,
        &quot;max_unit_cost&quot;: 981.32,
        &quot;unit_cost_gap&quot;: 942.01
      },
      {
        &quot;part_id&quot;: 4543,
        &quot;quarter_quantity&quot;: 122.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 306,
        &quot;costliest_supplier&quot;: 544,
        &quot;min_unit_cost&quot;: 19.38,
        &quot;max_unit_cost&quot;: 957.73,
        &quot;unit_cost_gap&quot;: 938.35
      },
      {
        &quot;part_id&quot;: 8153,
        &quot;quarter_quantity&quot;: 136.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 928,
        &quot;costliest_supplier&quot;: 412,
        &quot;min_unit_cost&quot;: 13.04,
        &quot;max_unit_cost&quot;: 931.51,
        &quot;unit_cost_gap&quot;: 918.47
      },
      {
        &quot;part_id&quot;: 6501,
        &quot;quarter_quantity&quot;: 140.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 502,
        &quot;costliest_supplier&quot;: 270,
        &quot;min_unit_cost&quot;: 52.97,
        &quot;max_unit_cost&quot;: 969.35,
        &quot;unit_cost_gap&quot;: 916.38
      },
      {
        &quot;part_id&quot;: 6838,
        &quot;quarter_quantity&quot;: 142.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 839,
        &quot;costliest_supplier&quot;: 95,
        &quot;min_unit_cost&quot;: 78.39,
        &quot;max_unit_cost&quot;: 991.02,
        &quot;unit_cost_gap&quot;: 912.63
      },
      {
        &quot;part_id&quot;: 1997,
        &quot;quarter_quantity&quot;: 137.0,
        &quot;eligible_suppliers&quot;: 3,
        &quot;cheapest_supplier&quot;: 249,
        &quot;costliest_supplier&quot;: 998,
        &quot;min_unit_cost&quot;: 37.03,
        &quot;max_unit_cost&quot;: 943.84,
        &quot;unit_cost_gap&quot;: 906.81
      },
      {
        &quot;part_id&quot;: 7552,
        &quot;quarter_quantity&quot;: 122.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 553,
        &quot;costliest_supplier&quot;: 67,
        &quot;min_unit_cost&quot;: 53.52,
        &quot;max_unit_cost&quot;: 958.84,
        &quot;unit_cost_gap&quot;: 905.32
      }
    ],
    &quot;total_row_count&quot;: 10
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;46737a83-fa86-45c3-8ef1-fbeebf5db283&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;46&quot;,
    &quot;value&quot;: &quot;971.1&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 46,
      &quot;quarter_quantity&quot;: 125.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 547,
      &quot;costliest_supplier&quot;: 797,
      &quot;min_unit_cost&quot;: 14.78,
      &quot;max_unit_cost&quot;: 985.88,
      &quot;unit_cost_gap&quot;: 971.1
    }
  },
  {
    &quot;fact_id&quot;: &quot;79a08d42-99a4-4b0e-8b44-2b9663ed2143&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;19536&quot;,
    &quot;value&quot;: &quot;969.04&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 19536,
      &quot;quarter_quantity&quot;: 121.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 344,
      &quot;costliest_supplier&quot;: 806,
      &quot;min_unit_cost&quot;: 20.43,
      &quot;max_unit_cost&quot;: 989.47,
      &quot;unit_cost_gap&quot;: 969.04
    }
  },
  {
    &quot;fact_id&quot;: &quot;b45deb03-9088-4ff4-9201-1c6f65219dde&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;1362&quot;,
    &quot;value&quot;: &quot;955.29&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 1362,
      &quot;quarter_quantity&quot;: 200.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 363,
      &quot;costliest_supplier&quot;: 116,
      &quot;min_unit_cost&quot;: 42.47,
      &quot;max_unit_cost&quot;: 997.76,
      &quot;unit_cost_gap&quot;: 955.29
    }
  },
  {
    &quot;fact_id&quot;: &quot;2b396a0e-f680-4a07-8686-65ea925b1642&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;17861&quot;,
    &quot;value&quot;: &quot;942.01&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 17861,
      &quot;quarter_quantity&quot;: 121.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 862,
      &quot;costliest_supplier&quot;: 663,
      &quot;min_unit_cost&quot;: 39.31,
      &quot;max_unit_cost&quot;: 981.32,
      &quot;unit_cost_gap&quot;: 942.01
    }
  },
  {
    &quot;fact_id&quot;: &quot;c246ba51-70d7-4e36-b231-8e883a6eabf7&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;4543&quot;,
    &quot;value&quot;: &quot;938.35&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 4543,
      &quot;quarter_quantity&quot;: 122.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 306,
      &quot;costliest_supplier&quot;: 544,
      &quot;min_unit_cost&quot;: 19.38,
      &quot;max_unit_cost&quot;: 957.73,
      &quot;unit_cost_gap&quot;: 938.35
    }
  },
  {
    &quot;fact_id&quot;: &quot;3cda124f-88f6-480f-9582-bf301aa5acd4&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;8153&quot;,
    &quot;value&quot;: &quot;918.47&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 8153,
      &quot;quarter_quantity&quot;: 136.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 928,
      &quot;costliest_supplier&quot;: 412,
      &quot;min_unit_cost&quot;: 13.04,
      &quot;max_unit_cost&quot;: 931.51,
      &quot;unit_cost_gap&quot;: 918.47
    }
  },
  {
    &quot;fact_id&quot;: &quot;22657ef5-0150-4519-b7d7-9fa4b183a576&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;6501&quot;,
    &quot;value&quot;: &quot;916.38&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 6501,
      &quot;quarter_quantity&quot;: 140.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 502,
      &quot;costliest_supplier&quot;: 270,
      &quot;min_unit_cost&quot;: 52.97,
      &quot;max_unit_cost&quot;: 969.35,
      &quot;unit_cost_gap&quot;: 916.38
    }
  },
  {
    &quot;fact_id&quot;: &quot;e7ac6a49-5cbf-4237-8225-e09e01b071fa&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;6838&quot;,
    &quot;value&quot;: &quot;912.63&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 6838,
      &quot;quarter_quantity&quot;: 142.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 839,
      &quot;costliest_supplier&quot;: 95,
      &quot;min_unit_cost&quot;: 78.39,
      &quot;max_unit_cost&quot;: 991.02,
      &quot;unit_cost_gap&quot;: 912.63
    }
  },
  {
    &quot;fact_id&quot;: &quot;0e2a9d99-17c1-4ec0-9378-3d48ae12f951&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;1997&quot;,
    &quot;value&quot;: &quot;906.81&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 1997,
      &quot;quarter_quantity&quot;: 137.0,
      &quot;eligible_suppliers&quot;: 3,
      &quot;cheapest_supplier&quot;: 249,
      &quot;costliest_supplier&quot;: 998,
      &quot;min_unit_cost&quot;: 37.03,
      &quot;max_unit_cost&quot;: 943.84,
      &quot;unit_cost_gap&quot;: 906.81
    }
  },
  {
    &quot;fact_id&quot;: &quot;0954db67-68f7-4cfb-b33f-a5c36acf6239&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;7552&quot;,
    &quot;value&quot;: &quot;905.32&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 7552,
      &quot;quarter_quantity&quot;: 122.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 553,
      &quot;costliest_supplier&quot;: 67,
      &quot;min_unit_cost&quot;: 53.52,
      &quot;max_unit_cost&quot;: 958.84,
      &quot;unit_cost_gap&quot;: 905.32
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;07b7caeb-54dd-4773-abcf-48fe64ea5511&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH demand AS (SELECT l.l_partkey AS part_id, SUM(l.l_quantity) AS quarter_quantity FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY l.l_partkey HAVING SUM(l.l_quantity) &gt;= 120), supply_pairs AS (SELECT ps_partkey, ps_suppkey, COUNT(*) AS pair_count, COUNT(ps_availqty) AS avail_qty_count, COUNT(ps_supplycost) AS cost_count, MAX(ps_availqty) AS avail_qty, MAX(ps_supplycost) AS unit_cost FROM partsupp GROUP BY ps_partkey, ps_suppkey), supply_coverage AS (SELECT COUNT(*) FILTER(WHERE p.ps_partkey IS NULL OR p.pair_count &lt;&gt; 1 OR p.avail_qty_count &lt;&gt; 1 OR p.cost_count &lt;&gt; 1) AS invalid_pairs FROM demand AS d LEFT JOIN supply_pairs AS p ON p.ps_partkey = d.part_id), eligible AS (SELECT d.part_id, d.quarter_quantity, p.ps_suppkey, p.unit_cost FROM demand AS d JOIN supply_pairs AS p ON p.ps_partkey = d.part_id WHERE p.pair_count = 1 AND p.avail_qty_count = 1 AND p.cost_count = 1 AND p.avail_qty &gt;= 1000), grouped AS (SELECT part_id, quarter_quantity, COUNT(*) AS eligible_suppliers, FIRST(ps_suppkey ORDER BY unit_cost ASC, ps_suppkey ASC) AS cheapest_supplier, FIRST(ps_suppkey ORDER BY unit_cost DESC, ps_suppkey ASC) AS costliest_supplier, MIN(unit_cost) AS min_unit_cost, MAX(unit_cost) AS max_unit_cost, MAX(unit_cost) - MIN(unit_cost) AS unit_cost_gap FROM eligible GROUP BY part_id, quarter_quantity HAVING COUNT(*) &gt;= 2), result AS (SELECT part_id, quarter_quantity, eligible_suppliers, cheapest_supplier, costliest_supplier, min_unit_cost, max_unit_cost, unit_cost_gap, (SELECT COUNT(*) FROM supply_pairs WHERE pair_count &gt; 1) AS __duplicate_pairs, (SELECT invalid_pairs FROM supply_coverage) AS __invalid_pairs, CAST(1000 AS BIGINT) AS __scope_min_available_quantity, CAST(2 AS BIGINT) AS __scope_min_eligible_suppliers FROM grouped ORDER BY unit_cost_gap DESC, part_id ASC LIMIT 10) SELECT result.part_id, result.quarter_quantity, result.eligible_suppliers, result.cheapest_supplier, result.costliest_supplier, result.min_unit_cost, result.max_unit_cost, result.unit_cost_gap, result.__duplicate_pairs, result.__invalid_pairs, result.__scope_min_available_quantity, result.__scope_min_eligible_suppliers, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS part_id, NULL AS quarter_quantity, NULL AS eligible_suppliers, NULL AS cheapest_supplier, NULL AS costliest_supplier, NULL AS min_unit_cost, NULL AS max_unit_cost, NULL AS unit_cost_gap, (SELECT COUNT(*) FROM supply_pairs WHERE pair_count &gt; 1) AS __duplicate_pairs, (SELECT invalid_pairs FROM supply_coverage) AS __invalid_pairs, CAST(NULL AS DECIMAL(18, 3)) AS __scope_min_available_quantity, CAST(NULL AS BIGINT) AS __scope_min_eligible_suppliers, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, unit_cost_gap DESC, part_id ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA28

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Đếm nhà cung cấp thực có trên lineitem trong kỳ. Kiểm tra có ít nhất một mã khác trong partsupp với ps_availqty &gt; 0. Trả lượng đặt và số nguồn khác. Danh mục chỉ gợi ý nguồn để xác minh khả năng thay thế.

### Reviewer notes

(none)

### Actual answer

SKU 17091 có lượng đặt lớn nhất trong nhóm chỉ dùng một nhà cung cấp ở Q1/1996: 160.0 đơn vị; có 3 nguồn thay thế với lượng khả dụng dương. Khả dụng lấy từ snapshot; nguồn thay thế cần xác nhận điều kiện nhà cung cấp, công suất và hợp đồng.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;single_source_exposure&quot;,
  &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;part&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 10,
  &quot;min_sample_size&quot;: null,
  &quot;discount_threshold_rate&quot;: null,
  &quot;discount_cap_rate&quot;: null,
  &quot;severe_lateness_days&quot;: null,
  &quot;completion_cutoff_date&quot;: null,
  &quot;quantile&quot;: null,
  &quot;min_ordered_quantity&quot;: &quot;80.0&quot;,
  &quot;min_available_quantity&quot;: null,
  &quot;min_eligible_suppliers&quot;: null,
  &quot;simulation_assumption&quot;: null
}
</pre>

### Result tables

<pre>
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;part_id&quot;,
      &quot;used_supplier&quot;,
      &quot;quarter_quantity&quot;,
      &quot;other_available_sources&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;part_id&quot;: 17091,
        &quot;used_supplier&quot;: 626,
        &quot;quarter_quantity&quot;: 160.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 6129,
        &quot;used_supplier&quot;: 642,
        &quot;quarter_quantity&quot;: 147.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 2973,
        &quot;used_supplier&quot;: 730,
        &quot;quarter_quantity&quot;: 139.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 9759,
        &quot;used_supplier&quot;: 537,
        &quot;quarter_quantity&quot;: 133.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 7983,
        &quot;used_supplier&quot;: 984,
        &quot;quarter_quantity&quot;: 128.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 12984,
        &quot;used_supplier&quot;: 509,
        &quot;quarter_quantity&quot;: 127.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 10465,
        &quot;used_supplier&quot;: 726,
        &quot;quarter_quantity&quot;: 125.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 16046,
        &quot;used_supplier&quot;: 47,
        &quot;quarter_quantity&quot;: 125.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 18212,
        &quot;used_supplier&quot;: 481,
        &quot;quarter_quantity&quot;: 124.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 10500,
        &quot;used_supplier&quot;: 281,
        &quot;quarter_quantity&quot;: 123.0,
        &quot;other_available_sources&quot;: 3
      }
    ],
    &quot;total_row_count&quot;: 10
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;e8ca9df0-0e2a-4416-b837-683e7ac15b39&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;17091&quot;,
    &quot;value&quot;: &quot;160.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 17091,
      &quot;used_supplier&quot;: 626,
      &quot;quarter_quantity&quot;: 160.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;2a8fcd72-ab7d-415b-a846-b08eca267f68&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;6129&quot;,
    &quot;value&quot;: &quot;147.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 6129,
      &quot;used_supplier&quot;: 642,
      &quot;quarter_quantity&quot;: 147.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;e6fa3c0d-0074-4464-8c08-cb047d6df212&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;2973&quot;,
    &quot;value&quot;: &quot;139.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 2973,
      &quot;used_supplier&quot;: 730,
      &quot;quarter_quantity&quot;: 139.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;f9c0943c-a3a5-4153-9a7b-38c833d782dd&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;9759&quot;,
    &quot;value&quot;: &quot;133.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 9759,
      &quot;used_supplier&quot;: 537,
      &quot;quarter_quantity&quot;: 133.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;63b5753d-cf2e-4c92-9ac8-4d35f9ad46e5&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;7983&quot;,
    &quot;value&quot;: &quot;128.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 7983,
      &quot;used_supplier&quot;: 984,
      &quot;quarter_quantity&quot;: 128.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;1d2a318e-2ddb-4ebc-8975-57efcd995917&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;12984&quot;,
    &quot;value&quot;: &quot;127.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 12984,
      &quot;used_supplier&quot;: 509,
      &quot;quarter_quantity&quot;: 127.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;bfa15378-c141-4857-9098-db3f316f2043&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;10465&quot;,
    &quot;value&quot;: &quot;125.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 10465,
      &quot;used_supplier&quot;: 726,
      &quot;quarter_quantity&quot;: 125.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;f17a1407-37e0-4f89-a804-20ac1899420b&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;16046&quot;,
    &quot;value&quot;: &quot;125.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 16046,
      &quot;used_supplier&quot;: 47,
      &quot;quarter_quantity&quot;: 125.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;7d5cf25a-fd5d-439c-a279-c91b7f7f30df&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;18212&quot;,
    &quot;value&quot;: &quot;124.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 18212,
      &quot;used_supplier&quot;: 481,
      &quot;quarter_quantity&quot;: 124.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;8c27d703-f4c6-4aba-966e-8b9cc50abdf4&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;10500&quot;,
    &quot;value&quot;: &quot;123.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 10500,
      &quot;used_supplier&quot;: 281,
      &quot;quarter_quantity&quot;: 123.0,
      &quot;other_available_sources&quot;: 3
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;2e98dad5-efcd-414e-8d8f-435519da24f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH used_sources AS (SELECT l.l_partkey AS part_id, MIN(l.l_suppkey) AS used_supplier, SUM(l.l_quantity) AS quarter_quantity FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY l.l_partkey HAVING COUNT(DISTINCT l.l_suppkey) = 1 AND SUM(l.l_quantity) &gt;= 80.0), alternatives AS (SELECT u.part_id, u.used_supplier, u.quarter_quantity, COUNT(DISTINCT p.ps_suppkey) AS other_available_sources FROM used_sources AS u LEFT JOIN partsupp AS p ON p.ps_partkey = u.part_id AND p.ps_suppkey &lt;&gt; u.used_supplier AND p.ps_availqty &gt; 0 GROUP BY u.part_id, u.used_supplier, u.quarter_quantity), result AS (SELECT part_id, used_supplier, quarter_quantity, other_available_sources, CAST(80.0 AS DECIMAL(18, 2)) AS __scope_min_ordered_quantity FROM alternatives WHERE other_available_sources &gt; 0 ORDER BY quarter_quantity DESC, part_id ASC LIMIT 10) SELECT result.part_id, result.used_supplier, result.quarter_quantity, result.other_available_sources, result.__scope_min_ordered_quantity, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS part_id, NULL AS used_supplier, NULL AS quarter_quantity, NULL AS other_available_sources, CAST(NULL AS DECIMAL(18, 3)) AS __scope_min_ordered_quantity, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, quarter_quantity DESC, part_id ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA29

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Tính ps_availqty × ps_supplycost cho từng cặp SKU–nhà cung cấp rồi nhóm theo khu vực của nhà cung cấp. Mẫu số là tổng giá trị cùng snapshot. Nêu đúng bản chất là lượng sẵn cung ứng, không suy diễn tồn kho nội bộ hay cuối kỳ.

### Reviewer notes

(none)

### Actual answer

Vùng ASIA có giá trị nguồn cung sẵn có lớn nhất trong snapshot hiện hành: 44907312379.8, tương ứng 22.4497% tổng giá trị nguồn cung. Đây là định giá lượng khả dụng partsupp theo giá cung ứng hiện tại, không phải tồn kho theo thời gian.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;available_supply_valuation&quot;,
  &quot;metric_id&quot;: &quot;available_supply_value&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;snapshot&quot;,
  &quot;period&quot;: null,
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: null,
  &quot;group_by&quot;: [
    &quot;supplier_region&quot;
  ],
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Snapshot nguồn cung hiện hành&quot;,
    &quot;columns&quot;: [
      &quot;supplier_region&quot;,
      &quot;available_supply_value&quot;,
      &quot;total_supply_value&quot;,
      &quot;value_share_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;supplier_region&quot;: &quot;ASIA&quot;,
        &quot;available_supply_value&quot;: 44907312379.8,
        &quot;total_supply_value&quot;: 200035674815.47,
        &quot;value_share_pct&quot;: 22.4497
      },
      {
        &quot;supplier_region&quot;: &quot;EUROPE&quot;,
        &quot;available_supply_value&quot;: 40633712112.75,
        &quot;total_supply_value&quot;: 200035674815.47,
        &quot;value_share_pct&quot;: 20.3132
      },
      {
        &quot;supplier_region&quot;: &quot;MIDDLE EAST&quot;,
        &quot;available_supply_value&quot;: 39686827145.73,
        &quot;total_supply_value&quot;: 200035674815.47,
        &quot;value_share_pct&quot;: 19.8399
      },
      {
        &quot;supplier_region&quot;: &quot;AMERICA&quot;,
        &quot;available_supply_value&quot;: 38507980732.88,
        &quot;total_supply_value&quot;: 200035674815.47,
        &quot;value_share_pct&quot;: 19.2506
      },
      {
        &quot;supplier_region&quot;: &quot;AFRICA&quot;,
        &quot;available_supply_value&quot;: 36299842444.31,
        &quot;total_supply_value&quot;: 200035674815.47,
        &quot;value_share_pct&quot;: 18.1467
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;07e580ce-423e-431a-8550-0541891ce941&quot;,
    &quot;metric_id&quot;: &quot;available_supply_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;snapshot&quot;,
    &quot;period_start&quot;: null,
    &quot;period_end_exclusive&quot;: null,
    &quot;date_column&quot;: null,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;44907312379.8&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;f78cdeb4-7095-45e0-8dae-fc20ae77640f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(ps_availqty * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_region&quot;: &quot;ASIA&quot;,
      &quot;available_supply_value&quot;: 44907312379.8,
      &quot;total_supply_value&quot;: 200035674815.47,
      &quot;value_share_pct&quot;: 22.4497
    }
  },
  {
    &quot;fact_id&quot;: &quot;14c9e0cf-e355-45a5-9d44-800109abb71b&quot;,
    &quot;metric_id&quot;: &quot;available_supply_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;snapshot&quot;,
    &quot;period_start&quot;: null,
    &quot;period_end_exclusive&quot;: null,
    &quot;date_column&quot;: null,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;40633712112.75&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;f78cdeb4-7095-45e0-8dae-fc20ae77640f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(ps_availqty * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_region&quot;: &quot;EUROPE&quot;,
      &quot;available_supply_value&quot;: 40633712112.75,
      &quot;total_supply_value&quot;: 200035674815.47,
      &quot;value_share_pct&quot;: 20.3132
    }
  },
  {
    &quot;fact_id&quot;: &quot;6e5da87c-8f7c-4dc9-a7be-0967a1aba356&quot;,
    &quot;metric_id&quot;: &quot;available_supply_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;snapshot&quot;,
    &quot;period_start&quot;: null,
    &quot;period_end_exclusive&quot;: null,
    &quot;date_column&quot;: null,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;39686827145.73&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;f78cdeb4-7095-45e0-8dae-fc20ae77640f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(ps_availqty * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_region&quot;: &quot;MIDDLE EAST&quot;,
      &quot;available_supply_value&quot;: 39686827145.73,
      &quot;total_supply_value&quot;: 200035674815.47,
      &quot;value_share_pct&quot;: 19.8399
    }
  },
  {
    &quot;fact_id&quot;: &quot;c464d7f0-c269-4981-b937-f1718ebc531e&quot;,
    &quot;metric_id&quot;: &quot;available_supply_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;snapshot&quot;,
    &quot;period_start&quot;: null,
    &quot;period_end_exclusive&quot;: null,
    &quot;date_column&quot;: null,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;38507980732.88&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;f78cdeb4-7095-45e0-8dae-fc20ae77640f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(ps_availqty * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_region&quot;: &quot;AMERICA&quot;,
      &quot;available_supply_value&quot;: 38507980732.88,
      &quot;total_supply_value&quot;: 200035674815.47,
      &quot;value_share_pct&quot;: 19.2506
    }
  },
  {
    &quot;fact_id&quot;: &quot;03a97ff3-f84f-49e1-9caa-88dbc659e4a4&quot;,
    &quot;metric_id&quot;: &quot;available_supply_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;snapshot&quot;,
    &quot;period_start&quot;: null,
    &quot;period_end_exclusive&quot;: null,
    &quot;date_column&quot;: null,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;36299842444.31&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;f78cdeb4-7095-45e0-8dae-fc20ae77640f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(ps_availqty * ps_supplycost)&quot;,
    &quot;components&quot;: {
      &quot;supplier_region&quot;: &quot;AFRICA&quot;,
      &quot;available_supply_value&quot;: 36299842444.31,
      &quot;total_supply_value&quot;: 200035674815.47,
      &quot;value_share_pct&quot;: 18.1467
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;f78cdeb4-7095-45e0-8dae-fc20ae77640f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH supply_pairs AS (SELECT ps_partkey, ps_suppkey, COUNT(*) AS pair_count, COUNT(ps_availqty) AS qty_count, COUNT(ps_supplycost) AS cost_count, MAX(ps_availqty) AS avail_qty, MAX(ps_supplycost) AS unit_cost FROM partsupp GROUP BY ps_partkey, ps_suppkey), supply_detail AS (SELECT r.r_name, r.r_name AS supplier_region, p.ps_partkey, p.ps_suppkey, CASE WHEN p.pair_count = 1 AND p.qty_count = 1 AND p.cost_count = 1 THEN p.avail_qty * p.unit_cost ELSE NULL END AS supply_value, p.pair_count, p.qty_count, p.cost_count FROM supply_pairs AS p LEFT JOIN supplier AS s ON s.s_suppkey = p.ps_suppkey LEFT JOIN nation AS n ON n.n_nationkey = s.s_nationkey LEFT JOIN region AS r ON r.r_regionkey = n.n_regionkey), scope_detail AS (SELECT r_name, supplier_region, ps_partkey, ps_suppkey, supply_value, pair_count, qty_count, cost_count FROM supply_detail AS r), coverage AS (SELECT COUNT(*) FILTER(WHERE supplier_region IS NULL OR pair_count &lt;&gt; 1 OR qty_count &lt;&gt; 1 OR cost_count &lt;&gt; 1) AS invalid_pairs FROM supply_detail), regional AS (SELECT supplier_region, SUM(supply_value) AS available_supply_value FROM scope_detail GROUP BY supplier_region), totals AS (SELECT CASE WHEN coverage.invalid_pairs = 0 THEN SUM(available_supply_value) ELSE NULL END AS total_supply_value, CASE WHEN coverage.invalid_pairs = 0 AND COALESCE(SUM(available_supply_value), 0) = 0 THEN 1 ELSE 0 END AS zero_total_supply_value, coverage.invalid_pairs FROM regional CROSS JOIN coverage GROUP BY coverage.invalid_pairs), result AS (SELECT regional.supplier_region, regional.available_supply_value, totals.total_supply_value, CAST(ROUND(100 * regional.available_supply_value / NULLIF(totals.total_supply_value, 0), 4) AS DECIMAL(18, 4)) AS value_share_pct, totals.invalid_pairs AS __invalid_pairs, totals.zero_total_supply_value AS __zero_total_supply_value FROM regional CROSS JOIN totals ORDER BY regional.available_supply_value DESC, regional.supplier_region ASC) SELECT result.supplier_region, result.available_supply_value, result.total_supply_value, result.value_share_pct, result.__invalid_pairs, result.__zero_total_supply_value, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS supplier_region, NULL AS available_supply_value, NULL AS total_supply_value, NULL AS value_share_pct, COALESCE((SELECT invalid_pairs FROM coverage), 0) AS __invalid_pairs, COALESCE((SELECT zero_total_supply_value FROM totals), 0) AS __zero_total_supply_value, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, available_supply_value DESC, supplier_region ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA30

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Nêu thiếu tồn kho theo SKU, kho và thời gian, cùng dữ liệu nhu cầu không được đáp ứng như đơn hủy, đơn chờ hoặc lượt thử đặt hàng. ps_availqty là số liệu theo cặp SKU–nhà cung cấp trong snapshot. Không dùng doanh số bằng 0 để suy ra đã hết hàng, cũng không đưa ra số mất doanh thu.

### Reviewer notes

(none)

### Actual answer

Chưa thể định lượng doanh số mất do hết hàng trong kỳ đã chọn. TPC-H không có lịch sử lượng tồn khả dụng theo SKU và thời gian, cũng không có đơn hủy, chờ hoặc nhu cầu chưa được đáp ứng. Snapshot partsupp chỉ mô tả nguồn cung khả dụng, không chứng minh có thiếu hàng hay doanh số bị mất.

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
  &quot;missing_parts&quot;: [
    {
      &quot;code&quot;: &quot;STOCK_HISTORY_UNAVAILABLE&quot;,
      &quot;message&quot;: &quot;TPC-H không có lịch sử tồn khả dụng theo SKU, kho/kênh và thời gian.&quot;,
      &quot;required_data&quot;: [
        &quot;lịch sử tồn khả dụng theo thời gian và địa điểm&quot;
      ]
    },
    {
      &quot;code&quot;: &quot;UNMET_DEMAND_UNAVAILABLE&quot;,
      &quot;message&quot;: &quot;TPC-H không có đơn hủy, đơn chờ hoặc nhu cầu chưa được đáp ứng để xác định doanh số mất.&quot;,
      &quot;required_data&quot;: [
        &quot;nhu cầu chưa được đáp ứng hoặc đơn hủy do thiếu hàng&quot;
      ]
    }
  ],
  &quot;readiness_decision&quot;: {
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;analysis_type&quot;: &quot;stockout_lost_sales&quot;,
    &quot;period&quot;: {
      &quot;start_date&quot;: &quot;1996-03-01&quot;,
      &quot;end_date&quot;: &quot;1996-04-01&quot;,
      &quot;label&quot;: &quot;1996-03&quot;,
      &quot;source&quot;: &quot;explicit&quot;,
      &quot;reference_date&quot;: null
    },
    &quot;available&quot;: false,
    &quot;reason_code&quot;: &quot;STOCKOUT_DEMAND_DATA_UNAVAILABLE&quot;,
    &quot;missing_parts&quot;: [
      {
        &quot;code&quot;: &quot;STOCK_HISTORY_UNAVAILABLE&quot;,
        &quot;message&quot;: &quot;TPC-H không có lịch sử tồn khả dụng theo SKU, kho/kênh và thời gian.&quot;,
        &quot;required_data&quot;: [
          &quot;lịch sử tồn khả dụng theo thời gian và địa điểm&quot;
        ]
      },
      {
        &quot;code&quot;: &quot;UNMET_DEMAND_UNAVAILABLE&quot;,
        &quot;message&quot;: &quot;TPC-H không có đơn hủy, đơn chờ hoặc nhu cầu chưa được đáp ứng để xác định doanh số mất.&quot;,
        &quot;required_data&quot;: [
          &quot;nhu cầu chưa được đáp ứng hoặc đơn hủy do thiếu hàng&quot;
        ]
      }
    ],
    &quot;checked_by&quot;: &quot;tpch_source_catalog&quot;
  }
}
</pre>

## P-BA11

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Giá vốn ước tính là lượng đặt × giá vốn cung ứng theo đúng cặp SKU–nhà cung cấp. Biên là (tổng doanh thu thuần − tổng giá vốn) / tổng doanh thu thuần. Áp dụng ngưỡng dòng trước khi xếp hạng theo biên. Đổi cỡ mẫu tối thiểu từ 100 xuống 80 dòng.

### Reviewer notes

(none)

### Actual answer

LARGE BURNISHED TIN có biên lợi nhuận gộp ước tính thấp nhất trong các nhóm đủ điều kiện: 53.6646% trên doanh thu thuần 3787823.3272 và giá vốn 1755103.79. Giá vốn dùng l_quantity × ps_supplycost theo đúng cặp SKU–nhà cung cấp của snapshot; đây là ước tính theo giá cung ứng hiện có, không phải giá vốn lịch sử đã đối soát.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;estimated_margin_ranking&quot;,
  &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_type&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ ngày đặt được xác nhận theo manifest của snapshot TPC-H golden.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 3,
  &quot;min_sample_size&quot;: 80,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;product_type&quot;,
      &quot;line_count&quot;,
      &quot;net_revenue&quot;,
      &quot;estimated_cost&quot;,
      &quot;gross_margin_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;product_type&quot;: &quot;LARGE BURNISHED TIN&quot;,
        &quot;line_count&quot;: 122,
        &quot;net_revenue&quot;: 3787823.3272,
        &quot;estimated_cost&quot;: 1755103.79,
        &quot;gross_margin_pct&quot;: 53.6646
      },
      {
        &quot;product_type&quot;: &quot;LARGE ANODIZED TIN&quot;,
        &quot;line_count&quot;: 153,
        &quot;net_revenue&quot;: 5518015.5212,
        &quot;estimated_cost&quot;: 2440873.43,
        &quot;gross_margin_pct&quot;: 55.7654
      },
      {
        &quot;product_type&quot;: &quot;PROMO ANODIZED COPPER&quot;,
        &quot;line_count&quot;: 121,
        &quot;net_revenue&quot;: 3911482.0915,
        &quot;estimated_cost&quot;: 1648255.1,
        &quot;gross_margin_pct&quot;: 57.8611
      }
    ],
    &quot;total_row_count&quot;: 3
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;dd93ac7a-7d6d-4f90-8d42-b86c2c00560b&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE BURNISHED TIN&quot;,
    &quot;value&quot;: &quot;53.6646&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;2032719.5372&quot;,
    &quot;denominator&quot;: &quot;3787823.3272&quot;,
    &quot;artifact_id&quot;: &quot;0685b170-3730-41e2-a84d-afd99f1edb52&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * (SUM(net_revenue) - SUM(l_quantity * ps_supplycost)) / SUM(net_revenue)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;LARGE BURNISHED TIN&quot;,
      &quot;line_count&quot;: 122,
      &quot;net_revenue&quot;: 3787823.3272,
      &quot;estimated_cost&quot;: 1755103.79,
      &quot;gross_margin_pct&quot;: 53.6646,
      &quot;covered_lines&quot;: 122,
      &quot;missing_cost_lines&quot;: 0,
      &quot;duplicate_cost_lines&quot;: 0,
      &quot;cost_basis&quot;: &quot;partsupp snapshot supply cost&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;8e3cfce2-046b-4fee-ace9-038ffccfe23f&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE ANODIZED TIN&quot;,
    &quot;value&quot;: &quot;55.7654&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;3077142.0912&quot;,
    &quot;denominator&quot;: &quot;5518015.5212&quot;,
    &quot;artifact_id&quot;: &quot;0685b170-3730-41e2-a84d-afd99f1edb52&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * (SUM(net_revenue) - SUM(l_quantity * ps_supplycost)) / SUM(net_revenue)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;LARGE ANODIZED TIN&quot;,
      &quot;line_count&quot;: 153,
      &quot;net_revenue&quot;: 5518015.5212,
      &quot;estimated_cost&quot;: 2440873.43,
      &quot;gross_margin_pct&quot;: 55.7654,
      &quot;covered_lines&quot;: 153,
      &quot;missing_cost_lines&quot;: 0,
      &quot;duplicate_cost_lines&quot;: 0,
      &quot;cost_basis&quot;: &quot;partsupp snapshot supply cost&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;c94c98bc-f915-432a-a874-8ec017cb3729&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;PROMO ANODIZED COPPER&quot;,
    &quot;value&quot;: &quot;57.8611&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;2263226.9915&quot;,
    &quot;denominator&quot;: &quot;3911482.0915&quot;,
    &quot;artifact_id&quot;: &quot;0685b170-3730-41e2-a84d-afd99f1edb52&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * (SUM(net_revenue) - SUM(l_quantity * ps_supplycost)) / SUM(net_revenue)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;PROMO ANODIZED COPPER&quot;,
      &quot;line_count&quot;: 121,
      &quot;net_revenue&quot;: 3911482.0915,
      &quot;estimated_cost&quot;: 1648255.1,
      &quot;gross_margin_pct&quot;: 57.8611,
      &quot;covered_lines&quot;: 121,
      &quot;missing_cost_lines&quot;: 0,
      &quot;duplicate_cost_lines&quot;: 0,
      &quot;cost_basis&quot;: &quot;partsupp snapshot supply cost&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;0685b170-3730-41e2-a84d-afd99f1edb52&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH line_scope AS (SELECT l.l_orderkey, l.l_linenumber, l.l_partkey, l.l_suppkey, l.l_quantity, l.l_extendedprice, l.l_discount, p.p_type AS product_type FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey JOIN part AS p ON p.p_partkey = l.l_partkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)), partsupp_pairs AS (SELECT ps_partkey, ps_suppkey, COUNT(*) AS pair_count, COUNT(ps_supplycost) AS supply_cost_count, SUM(ps_supplycost) AS supply_cost FROM partsupp GROUP BY ps_partkey, ps_suppkey), grouped AS (SELECT line_scope.product_type, COUNT(*) AS line_count, SUM(line_scope.l_extendedprice * (CAST(1 AS DECIMAL(9, 6)) - CAST(line_scope.l_discount AS DECIMAL(9, 6)))) AS net_revenue, CASE WHEN COUNT(*) FILTER(WHERE partsupp_pairs.pair_count IS NULL OR partsupp_pairs.pair_count &lt;&gt; 1 OR partsupp_pairs.supply_cost_count &lt;&gt; 1) = 0 THEN SUM(line_scope.l_quantity * partsupp_pairs.supply_cost) ELSE NULL END AS estimated_cost, COUNT(*) FILTER(WHERE partsupp_pairs.pair_count = 1 AND partsupp_pairs.supply_cost_count = 1) AS covered_lines, COUNT(*) FILTER(WHERE partsupp_pairs.pair_count IS NULL OR (partsupp_pairs.pair_count = 1 AND partsupp_pairs.supply_cost_count &lt;&gt; 1)) AS missing_cost_lines, COUNT(*) FILTER(WHERE partsupp_pairs.pair_count &gt; 1) AS duplicate_cost_lines FROM line_scope LEFT JOIN partsupp_pairs ON partsupp_pairs.ps_partkey = line_scope.l_partkey AND partsupp_pairs.ps_suppkey = line_scope.l_suppkey GROUP BY line_scope.product_type), result AS (SELECT product_type, line_count, net_revenue, estimated_cost, CASE WHEN missing_cost_lines = 0 AND duplicate_cost_lines = 0 AND net_revenue &lt;&gt; 0 THEN CAST(ROUND(100 * (net_revenue - estimated_cost) / net_revenue, 4) AS DECIMAL(18, 4)) ELSE NULL END AS gross_margin_pct, covered_lines, missing_cost_lines, duplicate_cost_lines, CAST(80 AS BIGINT) AS __scope_min_sample_size, CAST(3 AS BIGINT) AS __scope_top_n FROM grouped) SELECT result.product_type, result.line_count, result.net_revenue, result.estimated_cost, result.gross_margin_pct, result.covered_lines, result.missing_cost_lines, result.duplicate_cost_lines, result.__scope_min_sample_size, result.__scope_top_n, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS product_type, NULL AS line_count, NULL AS net_revenue, NULL AS estimated_cost, NULL AS gross_margin_pct, NULL AS covered_lines, NULL AS missing_cost_lines, NULL AS duplicate_cost_lines, NULL AS __scope_min_sample_size, NULL AS __scope_top_n, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA12

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Đo tổng tiền chiết khấu / tổng giá trị niêm yết, áp ngưỡng lớn hơn 4% trước khi làm tròn. Trả tổng tiền chiết khấu, tổng giá trị niêm yết và tỷ lệ theo phân khúc đạt điều kiện.

### Reviewer notes

(none)

### Actual answer

5 phân khúc vượt ngưỡng chiết khấu có trọng số 4.00%: BUILDING (5.0552%; tiền chiết khấu 8223660.4483), AUTOMOBILE (5.0175%; tiền chiết khấu 8048140.063), MACHINERY (4.9447%; tiền chiết khấu 8316673.7719), FURNITURE (4.8999%; tiền chiết khấu 7876832.6781), HOUSEHOLD (4.8957%; tiền chiết khấu 7686411.4572)

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;weighted_discount_threshold&quot;,
  &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;market_segment&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ ngày đặt được xác nhận theo manifest của snapshot TPC-H golden.&quot;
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
  &quot;discount_threshold_rate&quot;: &quot;0.04&quot;,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;segment&quot;,
      &quot;listed_value&quot;,
      &quot;discount_amount&quot;,
      &quot;discount_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;segment&quot;: &quot;BUILDING&quot;,
        &quot;listed_value&quot;: 162676062.74,
        &quot;discount_amount&quot;: 8223660.4483,
        &quot;discount_pct&quot;: 5.0552
      },
      {
        &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
        &quot;listed_value&quot;: 160402737.16,
        &quot;discount_amount&quot;: 8048140.063,
        &quot;discount_pct&quot;: 5.0175
      },
      {
        &quot;segment&quot;: &quot;MACHINERY&quot;,
        &quot;listed_value&quot;: 168195351.59,
        &quot;discount_amount&quot;: 8316673.7719,
        &quot;discount_pct&quot;: 4.9447
      },
      {
        &quot;segment&quot;: &quot;FURNITURE&quot;,
        &quot;listed_value&quot;: 160753772.61,
        &quot;discount_amount&quot;: 7876832.6781,
        &quot;discount_pct&quot;: 4.8999
      },
      {
        &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
        &quot;listed_value&quot;: 157003653.77,
        &quot;discount_amount&quot;: 7686411.4572,
        &quot;discount_pct&quot;: 4.8957
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;7afbbdc6-51c6-4430-ba3f-d2f79989ade3&quot;,
    &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;BUILDING&quot;,
    &quot;value&quot;: &quot;5.0552&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;8223660.4483&quot;,
    &quot;denominator&quot;: &quot;162676062.74&quot;,
    &quot;artifact_id&quot;: &quot;6498087e-0afd-4cc0-8037-ccf181ee3922&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * SUM(l_extendedprice * l_discount) / SUM(l_extendedprice)&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;BUILDING&quot;,
      &quot;listed_value&quot;: 162676062.74,
      &quot;discount_amount&quot;: 8223660.4483,
      &quot;discount_pct&quot;: 5.0552
    }
  },
  {
    &quot;fact_id&quot;: &quot;eb84d0f7-902a-4c74-b96d-b0ec969e5d45&quot;,
    &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;AUTOMOBILE&quot;,
    &quot;value&quot;: &quot;5.0175&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;8048140.063&quot;,
    &quot;denominator&quot;: &quot;160402737.16&quot;,
    &quot;artifact_id&quot;: &quot;6498087e-0afd-4cc0-8037-ccf181ee3922&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * SUM(l_extendedprice * l_discount) / SUM(l_extendedprice)&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
      &quot;listed_value&quot;: 160402737.16,
      &quot;discount_amount&quot;: 8048140.063,
      &quot;discount_pct&quot;: 5.0175
    }
  },
  {
    &quot;fact_id&quot;: &quot;6ce6d0aa-ea0f-4835-893d-f8fbc8357a0b&quot;,
    &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;MACHINERY&quot;,
    &quot;value&quot;: &quot;4.9447&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;8316673.7719&quot;,
    &quot;denominator&quot;: &quot;168195351.59&quot;,
    &quot;artifact_id&quot;: &quot;6498087e-0afd-4cc0-8037-ccf181ee3922&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * SUM(l_extendedprice * l_discount) / SUM(l_extendedprice)&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;MACHINERY&quot;,
      &quot;listed_value&quot;: 168195351.59,
      &quot;discount_amount&quot;: 8316673.7719,
      &quot;discount_pct&quot;: 4.9447
    }
  },
  {
    &quot;fact_id&quot;: &quot;b576112e-8b4b-4c8d-b10b-0292e86c45c1&quot;,
    &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;FURNITURE&quot;,
    &quot;value&quot;: &quot;4.8999&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;7876832.6781&quot;,
    &quot;denominator&quot;: &quot;160753772.61&quot;,
    &quot;artifact_id&quot;: &quot;6498087e-0afd-4cc0-8037-ccf181ee3922&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * SUM(l_extendedprice * l_discount) / SUM(l_extendedprice)&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;FURNITURE&quot;,
      &quot;listed_value&quot;: 160753772.61,
      &quot;discount_amount&quot;: 7876832.6781,
      &quot;discount_pct&quot;: 4.8999
    }
  },
  {
    &quot;fact_id&quot;: &quot;819fe88d-f575-4a50-a19a-9723a8f40ad5&quot;,
    &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;HOUSEHOLD&quot;,
    &quot;value&quot;: &quot;4.8957&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;7686411.4572&quot;,
    &quot;denominator&quot;: &quot;157003653.77&quot;,
    &quot;artifact_id&quot;: &quot;6498087e-0afd-4cc0-8037-ccf181ee3922&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * SUM(l_extendedprice * l_discount) / SUM(l_extendedprice)&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
      &quot;listed_value&quot;: 157003653.77,
      &quot;discount_amount&quot;: 7686411.4572,
      &quot;discount_pct&quot;: 4.8957
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;6498087e-0afd-4cc0-8037-ccf181ee3922&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH grouped AS (SELECT c.c_mktsegment AS segment, SUM(l.l_extendedprice) AS listed_value, SUM(l.l_extendedprice * CAST(l.l_discount AS DECIMAL(9, 6))) AS discount_amount, COUNT(*) AS __sample_count FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey JOIN customer AS c ON c.c_custkey = o.o_custkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY c.c_mktsegment), result AS (SELECT segment, listed_value, discount_amount, CAST(ROUND(100 * discount_amount / NULLIF(listed_value, 0), 4) AS DECIMAL(18, 4)) AS discount_pct, __sample_count FROM grouped WHERE discount_amount &gt; CAST(&#x27;0.04&#x27; AS DECIMAL(9, 6)) * listed_value AND listed_value &gt; 0) SELECT result.segment, result.listed_value, result.discount_amount, result.discount_pct, result.__sample_count, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS segment, NULL AS listed_value, NULL AS discount_amount, NULL AS discount_pct, NULL AS __sample_count, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA13

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Chỉ đổi chiết khấu mỗi dòng vượt quá 3% xuống 3%. Trả doanh thu gốc, doanh thu theo kịch bản và chênh lệch. Nêu rõ kịch bản giữ nguyên hành vi mua và không đo được phản ứng của khách với giá.

### Reviewer notes

(none)

### Actual answer

Với trần chiết khấu 3.00% trên từng dòng, doanh thu thuần giả định tăng 20332375.1973 (từ 768879859.4515 lên 789212234.6488). Kịch bản giữ nguyên giá niêm yết và lượng đặt; kết quả không dự báo phản ứng của khách hàng.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;discount_cap_simulation&quot;,
  &quot;metric_id&quot;: &quot;net_revenue&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ ngày đặt được xác nhận theo manifest của snapshot TPC-H golden.&quot;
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
  &quot;discount_cap_rate&quot;: &quot;0.03&quot;,
  &quot;severe_lateness_days&quot;: null,
  &quot;completion_cutoff_date&quot;: null,
  &quot;quantile&quot;: null,
  &quot;min_ordered_quantity&quot;: null,
  &quot;min_available_quantity&quot;: null,
  &quot;min_eligible_suppliers&quot;: null,
  &quot;simulation_assumption&quot;: &quot;Giữ nguyên giá niêm yết và lượng đặt; không mô hình hóa phản ứng khách hàng.&quot;
}
</pre>

### Result tables

<pre>
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;actual_net_revenue&quot;,
      &quot;scenario_net_revenue&quot;,
      &quot;scenario_delta&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;actual_net_revenue&quot;: 768879859.4515,
        &quot;scenario_net_revenue&quot;: 789212234.6488,
        &quot;scenario_delta&quot;: 20332375.1973
      }
    ],
    &quot;total_row_count&quot;: 1
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;da5aac72-80a9-4e57-b28d-de60e81e4132&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;total&quot;,
    &quot;dimension_value&quot;: &quot;total&quot;,
    &quot;value&quot;: &quot;20332375.1973&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: &quot;20332375.1973&quot;,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;95266a62-ebf3-493c-8cdf-fcfed74ee336&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;actual_net_revenue&quot;: 768879859.4515,
      &quot;scenario_net_revenue&quot;: 789212234.6488,
      &quot;scenario_delta&quot;: 20332375.1973,
      &quot;assumption&quot;: &quot;customer behavior and listed prices remain unchanged&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;95266a62-ebf3-493c-8cdf-fcfed74ee336&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH result AS (SELECT SUM(l.l_extendedprice * (CAST(1 AS DECIMAL(9, 6)) - CAST(l.l_discount AS DECIMAL(9, 6)))) AS actual_net_revenue, SUM(l.l_extendedprice * (CAST(1 AS DECIMAL(9, 6)) - LEAST(CAST(l.l_discount AS DECIMAL(9, 6)), CAST(&#x27;0.03&#x27; AS DECIMAL(9, 6))))) AS scenario_net_revenue, SUM(l.l_extendedprice * (CAST(l.l_discount AS DECIMAL(9, 6)) - LEAST(CAST(l.l_discount AS DECIMAL(9, 6)), CAST(&#x27;0.03&#x27; AS DECIMAL(9, 6))))) AS scenario_delta, COUNT(*) AS __input_line_count FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)) SELECT result.actual_net_revenue, result.scenario_net_revenue, result.scenario_delta, result.__input_line_count, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS actual_net_revenue, NULL AS scenario_net_revenue, NULL AS scenario_delta, NULL AS __input_line_count, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA16

- Manual status: pending_review
- Automated status: passed

### Expected rubric

So đúng hai quý theo ngày đặt hàng và p_brand. Xếp theo mức tăng tuyệt đối dương, trả lượng hai kỳ và tỷ lệ trên kỳ gốc. Giữ khóa hai kỳ, để tỷ lệ rỗng nếu kỳ gốc bằng 0. Đổi số hạng mục trả về từ năm xuống ba.

### Reviewer notes

(none)

### Actual answer

Brand#54 tăng lượng đặt nhiều nhất, thêm 2468.00 (11.0896%) so với kỳ gốc.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;brand_quantity_comparison&quot;,
  &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1995-01-01&quot;,
    &quot;end_date&quot;: &quot;1995-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1995&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_brand&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1995-01-01&quot;,
      &quot;1995-02-01&quot;,
      &quot;1995-03-01&quot;,
      &quot;1995-04-01&quot;,
      &quot;1995-05-01&quot;,
      &quot;1995-06-01&quot;,
      &quot;1995-07-01&quot;,
      &quot;1995-08-01&quot;,
      &quot;1995-09-01&quot;,
      &quot;1995-10-01&quot;,
      &quot;1995-11-01&quot;,
      &quot;1995-12-01&quot;,
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 3,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;brand&quot;,
      &quot;quantity_1995&quot;,
      &quot;quantity_1996&quot;,
      &quot;quantity_delta&quot;,
      &quot;growth_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;brand&quot;: &quot;Brand#54&quot;,
        &quot;quantity_1995&quot;: &quot;22255.00&quot;,
        &quot;quantity_1996&quot;: &quot;24723.00&quot;,
        &quot;quantity_delta&quot;: &quot;2468.00&quot;,
        &quot;growth_pct&quot;: 11.0896
      },
      {
        &quot;brand&quot;: &quot;Brand#14&quot;,
        &quot;quantity_1995&quot;: &quot;23504.00&quot;,
        &quot;quantity_1996&quot;: &quot;25863.00&quot;,
        &quot;quantity_delta&quot;: &quot;2359.00&quot;,
        &quot;growth_pct&quot;: 10.0366
      },
      {
        &quot;brand&quot;: &quot;Brand#42&quot;,
        &quot;quantity_1995&quot;: &quot;23807.00&quot;,
        &quot;quantity_1996&quot;: &quot;25702.00&quot;,
        &quot;quantity_delta&quot;: &quot;1895.00&quot;,
        &quot;growth_pct&quot;: 7.9598
      }
    ],
    &quot;total_row_count&quot;: 3
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;844e09fb-a9c6-4963-b6c5-c2c275fd75e1&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#54&quot;,
    &quot;value&quot;: &quot;2468.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;5e9e3d85-101a-4ebc-87ea-fa374ef48649&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#54&quot;,
      &quot;quantity_1995&quot;: &quot;22255.00&quot;,
      &quot;quantity_1996&quot;: &quot;24723.00&quot;,
      &quot;quantity_delta&quot;: &quot;2468.00&quot;,
      &quot;growth_pct&quot;: 11.0896
    }
  },
  {
    &quot;fact_id&quot;: &quot;b80e9d7e-a8dc-4508-b80b-401a78bce7c0&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#14&quot;,
    &quot;value&quot;: &quot;2359.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;5e9e3d85-101a-4ebc-87ea-fa374ef48649&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#14&quot;,
      &quot;quantity_1995&quot;: &quot;23504.00&quot;,
      &quot;quantity_1996&quot;: &quot;25863.00&quot;,
      &quot;quantity_delta&quot;: &quot;2359.00&quot;,
      &quot;growth_pct&quot;: 10.0366
    }
  },
  {
    &quot;fact_id&quot;: &quot;3d61bdf1-46ae-496a-b345-3de4b8049e13&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#42&quot;,
    &quot;value&quot;: &quot;1895.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;5e9e3d85-101a-4ebc-87ea-fa374ef48649&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity in period) - SUM(l_quantity in baseline_period)&quot;,
    &quot;components&quot;: {
      &quot;brand&quot;: &quot;Brand#42&quot;,
      &quot;quantity_1995&quot;: &quot;23807.00&quot;,
      &quot;quantity_1996&quot;: &quot;25702.00&quot;,
      &quot;quantity_delta&quot;: &quot;1895.00&quot;,
      &quot;growth_pct&quot;: 7.9598
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;5e9e3d85-101a-4ebc-87ea-fa374ef48649&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH quantities AS (SELECT part.p_brand AS brand, SUM(lineitem.l_quantity) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS quantity_1995, SUM(lineitem.l_quantity) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)) AS quantity_1996 FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey JOIN part ON part.p_partkey = lineitem.l_partkey WHERE ((orders.o_orderdate &gt;= CAST(&#x27;1995-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) OR (orders.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE))) GROUP BY part.p_brand), deltas AS (SELECT brand, COALESCE(quantity_1995, 0) AS quantity_1995, COALESCE(quantity_1996, 0) AS quantity_1996, COALESCE(quantity_1996, 0) - COALESCE(quantity_1995, 0) AS quantity_delta FROM quantities) SELECT brand, CAST(quantity_1995 AS TEXT) AS quantity_1995, CAST(quantity_1996 AS TEXT) AS quantity_1996, CAST(quantity_delta AS TEXT) AS quantity_delta, ROUND(100.0 * quantity_delta / NULLIF(quantity_1995, 0), 4) AS growth_pct FROM deltas WHERE quantity_delta &gt; 0 ORDER BY deltas.quantity_delta DESC, brand LIMIT 3), phase5_evidence AS (SELECT result.\&quot;brand\&quot;, result.\&quot;quantity_1995\&quot;, result.\&quot;quantity_1996\&quot;, result.\&quot;quantity_delta\&quot;, result.\&quot;growth_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;brand\&quot;, NULL AS \&quot;quantity_1995\&quot;, NULL AS \&quot;quantity_1996\&quot;, NULL AS \&quot;quantity_delta\&quot;, NULL AS \&quot;growth_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;brand\&quot;, \&quot;quantity_1995\&quot;, \&quot;quantity_1996\&quot;, \&quot;quantity_delta\&quot;, \&quot;growth_pct\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, CAST(quantity_delta AS DECIMAL(38, 8)) DESC, brand ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA23

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Dùng chênh ngày nhận trừ ngày cam kết lớn hơn 10 ngày. Trả số dòng nhận, số dòng trễ nặng và tỷ lệ. Xếp theo số dòng trễ nặng, dùng mã nhà cung cấp khi đồng hạng. Tín hiệu dùng để ưu tiên kiểm tra quy trình và chỉ xét nhà cung cấp có ít nhất 25 dòng.

### Reviewer notes

(none)

### Actual answer

Trong Q1/1996, nhà cung cấp 71 có nhiều dòng trễ nặng nhất trong các nhóm đủ mẫu: 26 trên 39 dòng (66.6667%), với ngưỡng trễ hơn 10 ngày. Đây là tín hiệu ưu tiên rà soát, không chứng minh nguyên nhân thuộc nhà cung cấp.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;severe_late_supplier_ranking&quot;,
  &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
  &quot;group_by&quot;: [
    &quot;supplier&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: &quot;Chưa có manifest độ phủ được đăng ký cho cột ngày và kỳ này.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 5,
  &quot;min_sample_size&quot;: 25,
  &quot;discount_threshold_rate&quot;: null,
  &quot;discount_cap_rate&quot;: null,
  &quot;severe_lateness_days&quot;: 10,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;supplier_id&quot;,
      &quot;received_lines&quot;,
      &quot;severely_late_lines&quot;,
      &quot;severely_late_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;supplier_id&quot;: 71,
        &quot;received_lines&quot;: 39,
        &quot;severely_late_lines&quot;: 26,
        &quot;severely_late_pct&quot;: 66.6667
      },
      {
        &quot;supplier_id&quot;: 379,
        &quot;received_lines&quot;: 39,
        &quot;severely_late_lines&quot;: 25,
        &quot;severely_late_pct&quot;: 64.1026
      },
      {
        &quot;supplier_id&quot;: 641,
        &quot;received_lines&quot;: 38,
        &quot;severely_late_lines&quot;: 24,
        &quot;severely_late_pct&quot;: 63.1579
      },
      {
        &quot;supplier_id&quot;: 696,
        &quot;received_lines&quot;: 33,
        &quot;severely_late_lines&quot;: 24,
        &quot;severely_late_pct&quot;: 72.7273
      },
      {
        &quot;supplier_id&quot;: 850,
        &quot;received_lines&quot;: 38,
        &quot;severely_late_lines&quot;: 24,
        &quot;severely_late_pct&quot;: 63.1579
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;4ada4b6b-c4df-45ad-90f9-01cac8ed1976&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;71&quot;,
    &quot;value&quot;: &quot;26&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 26,
    &quot;denominator&quot;: 39,
    &quot;artifact_id&quot;: &quot;b6e43de7-b057-47b9-966b-084d92efb38d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 71,
      &quot;received_lines&quot;: 39,
      &quot;severely_late_lines&quot;: 26,
      &quot;severely_late_pct&quot;: 66.6667
    }
  },
  {
    &quot;fact_id&quot;: &quot;0b8c4f48-d186-4e0e-8e49-a7eac6967e08&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;379&quot;,
    &quot;value&quot;: &quot;25&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 25,
    &quot;denominator&quot;: 39,
    &quot;artifact_id&quot;: &quot;b6e43de7-b057-47b9-966b-084d92efb38d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 379,
      &quot;received_lines&quot;: 39,
      &quot;severely_late_lines&quot;: 25,
      &quot;severely_late_pct&quot;: 64.1026
    }
  },
  {
    &quot;fact_id&quot;: &quot;8c893cec-7a71-4cd8-bcf1-97b89241e100&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;641&quot;,
    &quot;value&quot;: &quot;24&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 24,
    &quot;denominator&quot;: 38,
    &quot;artifact_id&quot;: &quot;b6e43de7-b057-47b9-966b-084d92efb38d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 641,
      &quot;received_lines&quot;: 38,
      &quot;severely_late_lines&quot;: 24,
      &quot;severely_late_pct&quot;: 63.1579
    }
  },
  {
    &quot;fact_id&quot;: &quot;4b54e2b0-afff-464f-8f1b-d1f047e04f2f&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;696&quot;,
    &quot;value&quot;: &quot;24&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 24,
    &quot;denominator&quot;: 33,
    &quot;artifact_id&quot;: &quot;b6e43de7-b057-47b9-966b-084d92efb38d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 696,
      &quot;received_lines&quot;: 33,
      &quot;severely_late_lines&quot;: 24,
      &quot;severely_late_pct&quot;: 72.7273
    }
  },
  {
    &quot;fact_id&quot;: &quot;77044585-5e91-4b17-b165-33492310f5fd&quot;,
    &quot;metric_id&quot;: &quot;severely_late_lines&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;supplier_id&quot;,
    &quot;dimension_value&quot;: &quot;850&quot;,
    &quot;value&quot;: &quot;24&quot;,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: 24,
    &quot;denominator&quot;: 38,
    &quot;artifact_id&quot;: &quot;b6e43de7-b057-47b9-966b-084d92efb38d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(*) FILTER (WHERE l_receiptdate - l_commitdate &gt; threshold_days)&quot;,
    &quot;components&quot;: {
      &quot;supplier_id&quot;: 850,
      &quot;received_lines&quot;: 38,
      &quot;severely_late_lines&quot;: 24,
      &quot;severely_late_pct&quot;: 63.1579
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;b6e43de7-b057-47b9-966b-084d92efb38d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH line_scope AS (SELECT l_suppkey, l_receiptdate, l_commitdate FROM lineitem AS l WHERE l.l_receiptdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND l.l_receiptdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)), result AS (SELECT l_suppkey AS supplier_id, COUNT(*) AS received_lines, COUNT(*) FILTER(WHERE l_receiptdate - l_commitdate &gt; 10) AS severely_late_lines, CAST(ROUND(100.0 * COUNT(*) FILTER(WHERE l_receiptdate - l_commitdate &gt; 10) / NULLIF(COUNT(*), 0), 4) AS DECIMAL(18, 4)) AS severely_late_pct, COUNT(*) FILTER(WHERE l_commitdate IS NULL) AS __missing_commit_lines FROM line_scope GROUP BY l_suppkey HAVING COUNT(*) &gt;= 25 ORDER BY severely_late_lines DESC, supplier_id ASC LIMIT 5) SELECT result.supplier_id, result.received_lines, result.severely_late_lines, result.severely_late_pct, result.__missing_commit_lines, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS supplier_id, NULL AS received_lines, NULL AS severely_late_lines, NULL AS severely_late_pct, (SELECT COUNT(*) FROM line_scope WHERE l_commitdate IS NULL) AS __missing_commit_lines, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, severely_late_lines DESC, supplier_id ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA27

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Lọc khối lượng đặt quý theo SKU và lọc ps_availqty ở cấp cặp SKU–nhà cung cấp trước khi so sánh. Trả lượng đặt, các mã nguồn rẻ/đắt nhất, giá và chênh giá trên một đơn vị. Mức cung ứng và giá lấy từ snapshot danh mục. Đổi ngưỡng lượng đặt mỗi SKU thành 150 và mức khả dụng thành 1.200.

### Reviewer notes

(none)

### Actual answer

SKU 1362 có chênh lệch giá cung ứng lớn nhất trong các SKU đủ điều kiện của Q1/1996: 955.29 mỗi đơn vị giữa 42.47 và 997.76 từ 4 nhà cung cấp. Giá và mức khả dụng dựa trên snapshot nguồn cung; chênh lệch không phải khoản tiết kiệm thực tế hay bảo đảm nguồn cung.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;sourcing_cost_gap&quot;,
  &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;part&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 10,
  &quot;min_sample_size&quot;: null,
  &quot;discount_threshold_rate&quot;: null,
  &quot;discount_cap_rate&quot;: null,
  &quot;severe_lateness_days&quot;: null,
  &quot;completion_cutoff_date&quot;: null,
  &quot;quantile&quot;: null,
  &quot;min_ordered_quantity&quot;: &quot;150&quot;,
  &quot;min_available_quantity&quot;: 1200,
  &quot;min_eligible_suppliers&quot;: 2,
  &quot;simulation_assumption&quot;: null
}
</pre>

### Result tables

<pre>
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;part_id&quot;,
      &quot;quarter_quantity&quot;,
      &quot;eligible_suppliers&quot;,
      &quot;cheapest_supplier&quot;,
      &quot;costliest_supplier&quot;,
      &quot;min_unit_cost&quot;,
      &quot;max_unit_cost&quot;,
      &quot;unit_cost_gap&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;part_id&quot;: 1362,
        &quot;quarter_quantity&quot;: 200.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 363,
        &quot;costliest_supplier&quot;: 116,
        &quot;min_unit_cost&quot;: 42.47,
        &quot;max_unit_cost&quot;: 997.76,
        &quot;unit_cost_gap&quot;: 955.29
      },
      {
        &quot;part_id&quot;: 6153,
        &quot;quarter_quantity&quot;: 152.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 922,
        &quot;costliest_supplier&quot;: 410,
        &quot;min_unit_cost&quot;: 12.09,
        &quot;max_unit_cost&quot;: 917.3,
        &quot;unit_cost_gap&quot;: 905.21
      },
      {
        &quot;part_id&quot;: 6943,
        &quot;quarter_quantity&quot;: 157.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 200,
        &quot;costliest_supplier&quot;: 456,
        &quot;min_unit_cost&quot;: 115.95,
        &quot;max_unit_cost&quot;: 979.01,
        &quot;unit_cost_gap&quot;: 863.06
      },
      {
        &quot;part_id&quot;: 8662,
        &quot;quarter_quantity&quot;: 231.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 663,
        &quot;costliest_supplier&quot;: 437,
        &quot;min_unit_cost&quot;: 45.08,
        &quot;max_unit_cost&quot;: 905.19,
        &quot;unit_cost_gap&quot;: 860.11
      },
      {
        &quot;part_id&quot;: 8712,
        &quot;quarter_quantity&quot;: 172.0,
        &quot;eligible_suppliers&quot;: 3,
        &quot;cheapest_supplier&quot;: 971,
        &quot;costliest_supplier&quot;: 713,
        &quot;min_unit_cost&quot;: 106.64,
        &quot;max_unit_cost&quot;: 961.79,
        &quot;unit_cost_gap&quot;: 855.15
      },
      {
        &quot;part_id&quot;: 13123,
        &quot;quarter_quantity&quot;: 174.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 650,
        &quot;costliest_supplier&quot;: 124,
        &quot;min_unit_cost&quot;: 132.21,
        &quot;max_unit_cost&quot;: 985.46,
        &quot;unit_cost_gap&quot;: 853.25
      },
      {
        &quot;part_id&quot;: 5998,
        &quot;quarter_quantity&quot;: 161.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 764,
        &quot;costliest_supplier&quot;: 254,
        &quot;min_unit_cost&quot;: 113.41,
        &quot;max_unit_cost&quot;: 958.0,
        &quot;unit_cost_gap&quot;: 844.59
      },
      {
        &quot;part_id&quot;: 6845,
        &quot;quarter_quantity&quot;: 172.0,
        &quot;eligible_suppliers&quot;: 4,
        &quot;cheapest_supplier&quot;: 846,
        &quot;costliest_supplier&quot;: 358,
        &quot;min_unit_cost&quot;: 72.18,
        &quot;max_unit_cost&quot;: 915.65,
        &quot;unit_cost_gap&quot;: 843.47
      },
      {
        &quot;part_id&quot;: 7862,
        &quot;quarter_quantity&quot;: 153.0,
        &quot;eligible_suppliers&quot;: 3,
        &quot;cheapest_supplier&quot;: 120,
        &quot;costliest_supplier&quot;: 377,
        &quot;min_unit_cost&quot;: 100.91,
        &quot;max_unit_cost&quot;: 943.89,
        &quot;unit_cost_gap&quot;: 842.98
      },
      {
        &quot;part_id&quot;: 10981,
        &quot;quarter_quantity&quot;: 164.0,
        &quot;eligible_suppliers&quot;: 3,
        &quot;cheapest_supplier&quot;: 502,
        &quot;costliest_supplier&quot;: 982,
        &quot;min_unit_cost&quot;: 141.65,
        &quot;max_unit_cost&quot;: 977.64,
        &quot;unit_cost_gap&quot;: 835.99
      }
    ],
    &quot;total_row_count&quot;: 10
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;bcd7b279-47a1-470e-83ff-adb23584d55a&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;1362&quot;,
    &quot;value&quot;: &quot;955.29&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 1362,
      &quot;quarter_quantity&quot;: 200.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 363,
      &quot;costliest_supplier&quot;: 116,
      &quot;min_unit_cost&quot;: 42.47,
      &quot;max_unit_cost&quot;: 997.76,
      &quot;unit_cost_gap&quot;: 955.29
    }
  },
  {
    &quot;fact_id&quot;: &quot;2c0bac3c-b2a5-4494-935f-d80e3c64655b&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;6153&quot;,
    &quot;value&quot;: &quot;905.21&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 6153,
      &quot;quarter_quantity&quot;: 152.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 922,
      &quot;costliest_supplier&quot;: 410,
      &quot;min_unit_cost&quot;: 12.09,
      &quot;max_unit_cost&quot;: 917.3,
      &quot;unit_cost_gap&quot;: 905.21
    }
  },
  {
    &quot;fact_id&quot;: &quot;7201b485-327a-4834-a5d7-15114cede3f1&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;6943&quot;,
    &quot;value&quot;: &quot;863.06&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 6943,
      &quot;quarter_quantity&quot;: 157.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 200,
      &quot;costliest_supplier&quot;: 456,
      &quot;min_unit_cost&quot;: 115.95,
      &quot;max_unit_cost&quot;: 979.01,
      &quot;unit_cost_gap&quot;: 863.06
    }
  },
  {
    &quot;fact_id&quot;: &quot;06d98975-0f1e-4b87-a2e6-3c53028a20e0&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;8662&quot;,
    &quot;value&quot;: &quot;860.11&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 8662,
      &quot;quarter_quantity&quot;: 231.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 663,
      &quot;costliest_supplier&quot;: 437,
      &quot;min_unit_cost&quot;: 45.08,
      &quot;max_unit_cost&quot;: 905.19,
      &quot;unit_cost_gap&quot;: 860.11
    }
  },
  {
    &quot;fact_id&quot;: &quot;28f3d95c-8d7b-4077-859a-91d75ac3d799&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;8712&quot;,
    &quot;value&quot;: &quot;855.15&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 8712,
      &quot;quarter_quantity&quot;: 172.0,
      &quot;eligible_suppliers&quot;: 3,
      &quot;cheapest_supplier&quot;: 971,
      &quot;costliest_supplier&quot;: 713,
      &quot;min_unit_cost&quot;: 106.64,
      &quot;max_unit_cost&quot;: 961.79,
      &quot;unit_cost_gap&quot;: 855.15
    }
  },
  {
    &quot;fact_id&quot;: &quot;059c9351-852f-445b-9b9b-5cba17b5e17f&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;13123&quot;,
    &quot;value&quot;: &quot;853.25&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 13123,
      &quot;quarter_quantity&quot;: 174.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 650,
      &quot;costliest_supplier&quot;: 124,
      &quot;min_unit_cost&quot;: 132.21,
      &quot;max_unit_cost&quot;: 985.46,
      &quot;unit_cost_gap&quot;: 853.25
    }
  },
  {
    &quot;fact_id&quot;: &quot;42a58a1b-3105-4b63-a5f3-8744bc64ea55&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;5998&quot;,
    &quot;value&quot;: &quot;844.59&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 5998,
      &quot;quarter_quantity&quot;: 161.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 764,
      &quot;costliest_supplier&quot;: 254,
      &quot;min_unit_cost&quot;: 113.41,
      &quot;max_unit_cost&quot;: 958.0,
      &quot;unit_cost_gap&quot;: 844.59
    }
  },
  {
    &quot;fact_id&quot;: &quot;86e36fd7-e94a-4058-aaa6-523d7bc29043&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;6845&quot;,
    &quot;value&quot;: &quot;843.47&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 6845,
      &quot;quarter_quantity&quot;: 172.0,
      &quot;eligible_suppliers&quot;: 4,
      &quot;cheapest_supplier&quot;: 846,
      &quot;costliest_supplier&quot;: 358,
      &quot;min_unit_cost&quot;: 72.18,
      &quot;max_unit_cost&quot;: 915.65,
      &quot;unit_cost_gap&quot;: 843.47
    }
  },
  {
    &quot;fact_id&quot;: &quot;42359897-adf8-4c9a-add5-0e5e5064d777&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;7862&quot;,
    &quot;value&quot;: &quot;842.98&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 7862,
      &quot;quarter_quantity&quot;: 153.0,
      &quot;eligible_suppliers&quot;: 3,
      &quot;cheapest_supplier&quot;: 120,
      &quot;costliest_supplier&quot;: 377,
      &quot;min_unit_cost&quot;: 100.91,
      &quot;max_unit_cost&quot;: 943.89,
      &quot;unit_cost_gap&quot;: 842.98
    }
  },
  {
    &quot;fact_id&quot;: &quot;c4076402-ebc9-493c-8486-4c642474b420&quot;,
    &quot;metric_id&quot;: &quot;sourcing_unit_cost_gap&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;10981&quot;,
    &quot;value&quot;: &quot;835.99&quot;,
    &quot;unit&quot;: &quot;currency_per_unit&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;MAX(ps_supplycost) - MIN(ps_supplycost) for eligible partsupp pairs&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 10981,
      &quot;quarter_quantity&quot;: 164.0,
      &quot;eligible_suppliers&quot;: 3,
      &quot;cheapest_supplier&quot;: 502,
      &quot;costliest_supplier&quot;: 982,
      &quot;min_unit_cost&quot;: 141.65,
      &quot;max_unit_cost&quot;: 977.64,
      &quot;unit_cost_gap&quot;: 835.99
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;61d62806-c3f4-4323-b4f7-bae58bf726af&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH demand AS (SELECT l.l_partkey AS part_id, SUM(l.l_quantity) AS quarter_quantity FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY l.l_partkey HAVING SUM(l.l_quantity) &gt;= 150), supply_pairs AS (SELECT ps_partkey, ps_suppkey, COUNT(*) AS pair_count, COUNT(ps_availqty) AS avail_qty_count, COUNT(ps_supplycost) AS cost_count, MAX(ps_availqty) AS avail_qty, MAX(ps_supplycost) AS unit_cost FROM partsupp GROUP BY ps_partkey, ps_suppkey), supply_coverage AS (SELECT COUNT(*) FILTER(WHERE p.ps_partkey IS NULL OR p.pair_count &lt;&gt; 1 OR p.avail_qty_count &lt;&gt; 1 OR p.cost_count &lt;&gt; 1) AS invalid_pairs FROM demand AS d LEFT JOIN supply_pairs AS p ON p.ps_partkey = d.part_id), eligible AS (SELECT d.part_id, d.quarter_quantity, p.ps_suppkey, p.unit_cost FROM demand AS d JOIN supply_pairs AS p ON p.ps_partkey = d.part_id WHERE p.pair_count = 1 AND p.avail_qty_count = 1 AND p.cost_count = 1 AND p.avail_qty &gt;= 1200), grouped AS (SELECT part_id, quarter_quantity, COUNT(*) AS eligible_suppliers, FIRST(ps_suppkey ORDER BY unit_cost ASC, ps_suppkey ASC) AS cheapest_supplier, FIRST(ps_suppkey ORDER BY unit_cost DESC, ps_suppkey ASC) AS costliest_supplier, MIN(unit_cost) AS min_unit_cost, MAX(unit_cost) AS max_unit_cost, MAX(unit_cost) - MIN(unit_cost) AS unit_cost_gap FROM eligible GROUP BY part_id, quarter_quantity HAVING COUNT(*) &gt;= 2), result AS (SELECT part_id, quarter_quantity, eligible_suppliers, cheapest_supplier, costliest_supplier, min_unit_cost, max_unit_cost, unit_cost_gap, (SELECT COUNT(*) FROM supply_pairs WHERE pair_count &gt; 1) AS __duplicate_pairs, (SELECT invalid_pairs FROM supply_coverage) AS __invalid_pairs, CAST(1200 AS BIGINT) AS __scope_min_available_quantity, CAST(2 AS BIGINT) AS __scope_min_eligible_suppliers FROM grouped ORDER BY unit_cost_gap DESC, part_id ASC LIMIT 10) SELECT result.part_id, result.quarter_quantity, result.eligible_suppliers, result.cheapest_supplier, result.costliest_supplier, result.min_unit_cost, result.max_unit_cost, result.unit_cost_gap, result.__duplicate_pairs, result.__invalid_pairs, result.__scope_min_available_quantity, result.__scope_min_eligible_suppliers, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS part_id, NULL AS quarter_quantity, NULL AS eligible_suppliers, NULL AS cheapest_supplier, NULL AS costliest_supplier, NULL AS min_unit_cost, NULL AS max_unit_cost, NULL AS unit_cost_gap, (SELECT COUNT(*) FROM supply_pairs WHERE pair_count &gt; 1) AS __duplicate_pairs, (SELECT invalid_pairs FROM supply_coverage) AS __invalid_pairs, CAST(NULL AS DECIMAL(18, 3)) AS __scope_min_available_quantity, CAST(NULL AS BIGINT) AS __scope_min_eligible_suppliers, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, unit_cost_gap DESC, part_id ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA01-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Tính theo ngày đặt hàng và khu vực của khách hàng. Nêu tổng hai kỳ, chênh lệch tuyệt đối và %, khu vực có mức giảm tuyệt đối lớn nhất, và chiều biến động của doanh thu bình quân theo 31 và 30 ngày. Phân rã theo khu vực phải khớp chênh lệch tổng.

### Reviewer notes

(none)

### Actual answer

Doanh thu thuần giảm 8,437,775.1236 (−8,437,775.1236), từ 263,822,125.5251 đến 255,384,350.4015, tương ứng 3.1983%, từ 1995-03-01..1995-04-01 đến 1995-04-01..1995-05-01. Bình quân ngày tăng, từ 8,510,391.1460 lên 8,512,811.6800. AFRICA có mức đóng góp cùng chiều lớn nhất (−4,230,453.1710).

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;period_comparison&quot;,
  &quot;metric_id&quot;: &quot;net_revenue&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1995-04-01&quot;,
    &quot;end_date&quot;: &quot;1995-05-01&quot;,
    &quot;label&quot;: &quot;1995-04-01..1995-05-01&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1995-03-01&quot;,
    &quot;end_date&quot;: &quot;1995-04-01&quot;,
    &quot;label&quot;: &quot;1995-03-01..1995-04-01&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;customer_region&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: null,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: null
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;net_revenue theo kỳ&quot;,
    &quot;columns&quot;: [
      &quot;scope&quot;,
      &quot;march_revenue&quot;,
      &quot;april_revenue&quot;,
      &quot;revenue_delta&quot;,
      &quot;change_pct&quot;,
      &quot;march_per_day&quot;,
      &quot;april_per_day&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;scope&quot;: &quot;TOTAL&quot;,
        &quot;march_revenue&quot;: &quot;263822125.5251&quot;,
        &quot;april_revenue&quot;: &quot;255384350.4015&quot;,
        &quot;revenue_delta&quot;: &quot;-8437775.1236&quot;,
        &quot;change_pct&quot;: &quot;-3.1983&quot;,
        &quot;march_per_day&quot;: &quot;8510391.1460&quot;,
        &quot;april_per_day&quot;: &quot;8512811.6800&quot;
      },
      {
        &quot;scope&quot;: &quot;AFRICA&quot;,
        &quot;march_revenue&quot;: &quot;54761440.3124&quot;,
        &quot;april_revenue&quot;: &quot;50530987.1414&quot;,
        &quot;revenue_delta&quot;: &quot;-4230453.1710&quot;,
        &quot;change_pct&quot;: &quot;-7.7252&quot;,
        &quot;march_per_day&quot;: &quot;1766498.0746&quot;,
        &quot;april_per_day&quot;: &quot;1684366.2380&quot;
      },
      {
        &quot;scope&quot;: &quot;MIDDLE EAST&quot;,
        &quot;march_revenue&quot;: &quot;56521759.4463&quot;,
        &quot;april_revenue&quot;: &quot;54605808.5526&quot;,
        &quot;revenue_delta&quot;: &quot;-1915950.8937&quot;,
        &quot;change_pct&quot;: &quot;-3.3898&quot;,
        &quot;march_per_day&quot;: &quot;1823282.5628&quot;,
        &quot;april_per_day&quot;: &quot;1820193.6184&quot;
      },
      {
        &quot;scope&quot;: &quot;ASIA&quot;,
        &quot;march_revenue&quot;: &quot;53337094.3517&quot;,
        &quot;april_revenue&quot;: &quot;51464208.2448&quot;,
        &quot;revenue_delta&quot;: &quot;-1872886.1069&quot;,
        &quot;change_pct&quot;: &quot;-3.5114&quot;,
        &quot;march_per_day&quot;: &quot;1720551.4307&quot;,
        &quot;april_per_day&quot;: &quot;1715473.6082&quot;
      },
      {
        &quot;scope&quot;: &quot;AMERICA&quot;,
        &quot;march_revenue&quot;: &quot;50000934.3838&quot;,
        &quot;april_revenue&quot;: &quot;48236102.1896&quot;,
        &quot;revenue_delta&quot;: &quot;-1764832.1942&quot;,
        &quot;change_pct&quot;: &quot;-3.5296&quot;,
        &quot;march_per_day&quot;: &quot;1612933.3672&quot;,
        &quot;april_per_day&quot;: &quot;1607870.0730&quot;
      },
      {
        &quot;scope&quot;: &quot;EUROPE&quot;,
        &quot;march_revenue&quot;: &quot;49200897.0309&quot;,
        &quot;april_revenue&quot;: &quot;50547244.2731&quot;,
        &quot;revenue_delta&quot;: &quot;1346347.2422&quot;,
        &quot;change_pct&quot;: &quot;2.7364&quot;,
        &quot;march_per_day&quot;: &quot;1587125.7107&quot;,
        &quot;april_per_day&quot;: &quot;1684908.1424&quot;
      }
    ],
    &quot;total_row_count&quot;: 6
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;6ba688a0-6bce-4762-bf7c-5bb73e5403c4&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;50530987.1414&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;0&quot;,
      &quot;dimension_value&quot;: &quot;AFRICA&quot;,
      &quot;baseline_value&quot;: &quot;54761440.3124&quot;,
      &quot;period_value&quot;: &quot;50530987.1414&quot;,
      &quot;baseline_order_count&quot;: 384,
      &quot;period_order_count&quot;: 386,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-4230453.1710&quot;,
      &quot;change_pct&quot;: &quot;-7.7252&quot;,
      &quot;baseline_per_day&quot;: &quot;1766498.0746&quot;,
      &quot;period_per_day&quot;: &quot;1684366.2380&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;786df269-f834-44e5-acaa-f82bbc63febb&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;54761440.3124&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;0&quot;,
      &quot;dimension_value&quot;: &quot;AFRICA&quot;,
      &quot;baseline_value&quot;: &quot;54761440.3124&quot;,
      &quot;period_value&quot;: &quot;50530987.1414&quot;,
      &quot;baseline_order_count&quot;: 384,
      &quot;period_order_count&quot;: 386,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-4230453.1710&quot;,
      &quot;change_pct&quot;: &quot;-7.7252&quot;,
      &quot;baseline_per_day&quot;: &quot;1766498.0746&quot;,
      &quot;period_per_day&quot;: &quot;1684366.2380&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;7f332734-85af-4989-b162-8790ce0bcdea&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;-4230453.1710&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;period value - baseline value&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;0&quot;,
      &quot;dimension_value&quot;: &quot;AFRICA&quot;,
      &quot;baseline_value&quot;: &quot;54761440.3124&quot;,
      &quot;period_value&quot;: &quot;50530987.1414&quot;,
      &quot;baseline_order_count&quot;: 384,
      &quot;period_order_count&quot;: 386,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-4230453.1710&quot;,
      &quot;change_pct&quot;: &quot;-7.7252&quot;,
      &quot;baseline_per_day&quot;: &quot;1766498.0746&quot;,
      &quot;period_per_day&quot;: &quot;1684366.2380&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;36ea3be9-38e0-4029-a84c-06414edbdbc5&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;48236102.1896&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;1&quot;,
      &quot;dimension_value&quot;: &quot;AMERICA&quot;,
      &quot;baseline_value&quot;: &quot;50000934.3838&quot;,
      &quot;period_value&quot;: &quot;48236102.1896&quot;,
      &quot;baseline_order_count&quot;: 375,
      &quot;period_order_count&quot;: 361,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-1764832.1942&quot;,
      &quot;change_pct&quot;: &quot;-3.5296&quot;,
      &quot;baseline_per_day&quot;: &quot;1612933.3672&quot;,
      &quot;period_per_day&quot;: &quot;1607870.0730&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;2dd3b759-9002-4610-a5e7-ae8f48eafc60&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;50000934.3838&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;1&quot;,
      &quot;dimension_value&quot;: &quot;AMERICA&quot;,
      &quot;baseline_value&quot;: &quot;50000934.3838&quot;,
      &quot;period_value&quot;: &quot;48236102.1896&quot;,
      &quot;baseline_order_count&quot;: 375,
      &quot;period_order_count&quot;: 361,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-1764832.1942&quot;,
      &quot;change_pct&quot;: &quot;-3.5296&quot;,
      &quot;baseline_per_day&quot;: &quot;1612933.3672&quot;,
      &quot;period_per_day&quot;: &quot;1607870.0730&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;45257017-5b82-4124-a977-afc9988efc78&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;-1764832.1942&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;period value - baseline value&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;1&quot;,
      &quot;dimension_value&quot;: &quot;AMERICA&quot;,
      &quot;baseline_value&quot;: &quot;50000934.3838&quot;,
      &quot;period_value&quot;: &quot;48236102.1896&quot;,
      &quot;baseline_order_count&quot;: 375,
      &quot;period_order_count&quot;: 361,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-1764832.1942&quot;,
      &quot;change_pct&quot;: &quot;-3.5296&quot;,
      &quot;baseline_per_day&quot;: &quot;1612933.3672&quot;,
      &quot;period_per_day&quot;: &quot;1607870.0730&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;093d7a1f-a65b-40e1-a2bc-017d21666ba5&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;51464208.2448&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;2&quot;,
      &quot;dimension_value&quot;: &quot;ASIA&quot;,
      &quot;baseline_value&quot;: &quot;53337094.3517&quot;,
      &quot;period_value&quot;: &quot;51464208.2448&quot;,
      &quot;baseline_order_count&quot;: 405,
      &quot;period_order_count&quot;: 373,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-1872886.1069&quot;,
      &quot;change_pct&quot;: &quot;-3.5114&quot;,
      &quot;baseline_per_day&quot;: &quot;1720551.4307&quot;,
      &quot;period_per_day&quot;: &quot;1715473.6082&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;a7b9b6cf-a750-4c2d-85cc-22ad32246e01&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;53337094.3517&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;2&quot;,
      &quot;dimension_value&quot;: &quot;ASIA&quot;,
      &quot;baseline_value&quot;: &quot;53337094.3517&quot;,
      &quot;period_value&quot;: &quot;51464208.2448&quot;,
      &quot;baseline_order_count&quot;: 405,
      &quot;period_order_count&quot;: 373,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-1872886.1069&quot;,
      &quot;change_pct&quot;: &quot;-3.5114&quot;,
      &quot;baseline_per_day&quot;: &quot;1720551.4307&quot;,
      &quot;period_per_day&quot;: &quot;1715473.6082&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;36d2110f-99bd-48ba-af3f-612f06059a94&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;-1872886.1069&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;period value - baseline value&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;2&quot;,
      &quot;dimension_value&quot;: &quot;ASIA&quot;,
      &quot;baseline_value&quot;: &quot;53337094.3517&quot;,
      &quot;period_value&quot;: &quot;51464208.2448&quot;,
      &quot;baseline_order_count&quot;: 405,
      &quot;period_order_count&quot;: 373,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-1872886.1069&quot;,
      &quot;change_pct&quot;: &quot;-3.5114&quot;,
      &quot;baseline_per_day&quot;: &quot;1720551.4307&quot;,
      &quot;period_per_day&quot;: &quot;1715473.6082&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;0bda10e7-1de2-48e3-bcdb-d296bbccc714&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;50547244.2731&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;3&quot;,
      &quot;dimension_value&quot;: &quot;EUROPE&quot;,
      &quot;baseline_value&quot;: &quot;49200897.0309&quot;,
      &quot;period_value&quot;: &quot;50547244.2731&quot;,
      &quot;baseline_order_count&quot;: 358,
      &quot;period_order_count&quot;: 367,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;1346347.2422&quot;,
      &quot;change_pct&quot;: &quot;2.7364&quot;,
      &quot;baseline_per_day&quot;: &quot;1587125.7107&quot;,
      &quot;period_per_day&quot;: &quot;1684908.1424&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;918d4a41-432e-4f67-b7b9-862a4fcd0d9a&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;49200897.0309&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;3&quot;,
      &quot;dimension_value&quot;: &quot;EUROPE&quot;,
      &quot;baseline_value&quot;: &quot;49200897.0309&quot;,
      &quot;period_value&quot;: &quot;50547244.2731&quot;,
      &quot;baseline_order_count&quot;: 358,
      &quot;period_order_count&quot;: 367,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;1346347.2422&quot;,
      &quot;change_pct&quot;: &quot;2.7364&quot;,
      &quot;baseline_per_day&quot;: &quot;1587125.7107&quot;,
      &quot;period_per_day&quot;: &quot;1684908.1424&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;4e291d2e-cc91-4003-a9dc-e2888273f8b3&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;1346347.2422&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;period value - baseline value&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;3&quot;,
      &quot;dimension_value&quot;: &quot;EUROPE&quot;,
      &quot;baseline_value&quot;: &quot;49200897.0309&quot;,
      &quot;period_value&quot;: &quot;50547244.2731&quot;,
      &quot;baseline_order_count&quot;: 358,
      &quot;period_order_count&quot;: 367,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;1346347.2422&quot;,
      &quot;change_pct&quot;: &quot;2.7364&quot;,
      &quot;baseline_per_day&quot;: &quot;1587125.7107&quot;,
      &quot;period_per_day&quot;: &quot;1684908.1424&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;b763440a-52b6-4ea6-b273-24accc2514b3&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;54605808.5526&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;4&quot;,
      &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
      &quot;baseline_value&quot;: &quot;56521759.4463&quot;,
      &quot;period_value&quot;: &quot;54605808.5526&quot;,
      &quot;baseline_order_count&quot;: 401,
      &quot;period_order_count&quot;: 393,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-1915950.8937&quot;,
      &quot;change_pct&quot;: &quot;-3.3898&quot;,
      &quot;baseline_per_day&quot;: &quot;1823282.5628&quot;,
      &quot;period_per_day&quot;: &quot;1820193.6184&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;3049a7ae-7047-4a35-a2a1-14ea4c6b763c&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;56521759.4463&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;4&quot;,
      &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
      &quot;baseline_value&quot;: &quot;56521759.4463&quot;,
      &quot;period_value&quot;: &quot;54605808.5526&quot;,
      &quot;baseline_order_count&quot;: 401,
      &quot;period_order_count&quot;: 393,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-1915950.8937&quot;,
      &quot;change_pct&quot;: &quot;-3.3898&quot;,
      &quot;baseline_per_day&quot;: &quot;1823282.5628&quot;,
      &quot;period_per_day&quot;: &quot;1820193.6184&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;36630949-79db-49e5-b0d6-a9bbeebdbd35&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;-1915950.8937&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;period value - baseline value&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;4&quot;,
      &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
      &quot;baseline_value&quot;: &quot;56521759.4463&quot;,
      &quot;period_value&quot;: &quot;54605808.5526&quot;,
      &quot;baseline_order_count&quot;: 401,
      &quot;period_order_count&quot;: 393,
      &quot;is_total&quot;: false,
      &quot;delta&quot;: &quot;-1915950.8937&quot;,
      &quot;change_pct&quot;: &quot;-3.3898&quot;,
      &quot;baseline_per_day&quot;: &quot;1823282.5628&quot;,
      &quot;period_per_day&quot;: &quot;1820193.6184&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;79e1baa8-7575-4739-a8eb-60cbdba53671&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;255384350.4015&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;48b9664a-d3f3-4b6d-b4df-c1f8a82b95e8&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;263822125.5251&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;b775d117-2bcc-42c2-8303-bbcdcd64f4de&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;-8437775.1236&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;period value - baseline value&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;9bf59ed9-4b1d-473d-9c73-9cfb6f95587f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH control AS (SELECT CAST(SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS TEXT) AS control_baseline_value, CAST(SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-04-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) AS TEXT) AS control_period_value, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS control_baseline_order_count, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-04-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) AS control_period_order_count FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) SELECT CASE WHEN GROUPING(region.r_name) = 1 THEN &#x27;TOTAL&#x27; ELSE CAST(region.r_regionkey AS TEXT) END AS dimension_key, CASE WHEN GROUPING(region.r_name) = 1 THEN &#x27;TOTAL&#x27; ELSE CAST(region.r_name AS TEXT) END AS dimension_value, CAST(SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS TEXT) AS baseline_value, CAST(SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-04-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) AS TEXT) AS period_value, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS baseline_order_count, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-04-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) AS period_order_count, GROUPING(region.r_name) AS is_total, (SELECT control_baseline_value FROM control) AS control_baseline_value, (SELECT control_period_value FROM control) AS control_period_value, (SELECT control_baseline_order_count FROM control) AS control_baseline_order_count, (SELECT control_period_order_count FROM control) AS control_period_order_count FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey JOIN customer ON orders.o_custkey = customer.c_custkey JOIN nation ON customer.c_nationkey = nation.n_nationkey JOIN region ON nation.n_regionkey = region.r_regionkey WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE) GROUP BY GROUPING SETS ((), (region.r_name, region.r_regionkey)) ORDER BY is_total DESC, dimension_key LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA02-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Đếm đơn theo khóa đơn hàng, dùng 28 ngày cho tháng 2 và 31 cho tháng 3. Sửa tiền đề nếu số đơn thực tế tăng. Báo hướng của chỉ số theo ngày riêng với tổng tháng.

### Reviewer notes

(none)

### Actual answer

Số đơn tăng 161, từ 1,762 trong 02/1995 đến 1,923 trong 03/1995. Vì vậy tiền đề số đơn tháng sau giảm là không đúng. Bình quân ngày giảm, từ 62.9286 xuống 62.0323.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;monthly_trend&quot;,
  &quot;metric_id&quot;: &quot;order_count&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1995-02-01&quot;,
    &quot;end_date&quot;: &quot;1995-04-01&quot;,
    &quot;label&quot;: &quot;1995-02-01..1995-04-01&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: &quot;Snapshot chưa có manifest độ phủ tháng đã xác nhận.&quot;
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Số đơn theo tháng · 1995-02-01..1995-04-01&quot;,
    &quot;columns&quot;: [
      &quot;month&quot;,
      &quot;orders&quot;,
      &quot;orders_per_day&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;month&quot;: &quot;1995-02-01&quot;,
        &quot;orders&quot;: 1762,
        &quot;orders_per_day&quot;: &quot;62.9286&quot;
      },
      {
        &quot;month&quot;: &quot;1995-03-01&quot;,
        &quot;orders&quot;: 1923,
        &quot;orders_per_day&quot;: &quot;62.0323&quot;
      }
    ],
    &quot;total_row_count&quot;: 2
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;a6d68a5d-60ee-46a1-b14e-4366d6636c2a&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-03-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-02&quot;,
    &quot;value&quot;: 1762,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;ebbfd153-3983-4829-a01e-33dda0db56e1&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1995-02-01&quot;,
      &quot;order_count&quot;: 1762,
      &quot;orders_per_day&quot;: &quot;62.9286&quot;,
      &quot;net_revenue&quot;: null,
      &quot;average_order_value&quot;: null,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;6113180f-997d-4365-808f-c5d0e39ab65d&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-03&quot;,
    &quot;value&quot;: 1923,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;ebbfd153-3983-4829-a01e-33dda0db56e1&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1995-03-01&quot;,
      &quot;order_count&quot;: 1923,
      &quot;orders_per_day&quot;: &quot;62.0323&quot;,
      &quot;net_revenue&quot;: null,
      &quot;average_order_value&quot;: null,
      &quot;coverage_status&quot;: &quot;complete&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;ebbfd153-3983-4829-a01e-33dda0db56e1&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH months(month_start) AS (SELECT * FROM (VALUES (CAST(&#x27;1995-02-01&#x27; AS DATE)), (CAST(&#x27;1995-03-01&#x27; AS DATE))) AS _values), monthly AS (SELECT months.month_start AS month, COUNT(DISTINCT orders.o_orderkey) AS order_count FROM months LEFT JOIN orders ON orders.o_orderdate &gt;= months.month_start AND orders.o_orderdate &lt; months.month_start + INTERVAL &#x27;1&#x27; MONTH GROUP BY months.month_start) SELECT CAST(month AS TEXT) AS month, order_count, CAST(ROUND(order_count / DATE_DIFF(&#x27;DAY&#x27;, month, month + INTERVAL &#x27;1&#x27; MONTH), 4) AS TEXT) AS orders_per_day FROM monthly ORDER BY month LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA04-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Kế thừa toàn bộ khách hàng, KPI và kỳ tháng 4 so với tháng 3/1995 từ BA01. Tính chênh lệch theo số đơn và AOV bằng phân rã đối xứng. Hai thành phần cộng lại bằng chênh lệch doanh thu trong sai số làm tròn.

### Reviewer notes

(none)

### Actual answer

Doanh thu thuần thay đổi −8,437,775.1236 từ 1995-03-01..1995-04-01 đến 1995-04-01..1995-05-01. Số đơn đóng góp −5,870,268.2502, AOV đóng góp −2,567,506.8734. Số đơn đóng góp nhiều hơn vào biến động cùng chiều.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;revenue_decomposition&quot;,
  &quot;metric_id&quot;: &quot;net_revenue&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1995-04-01&quot;,
    &quot;end_date&quot;: &quot;1995-05-01&quot;,
    &quot;label&quot;: &quot;1995-04-01..1995-05-01&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1995-03-01&quot;,
    &quot;end_date&quot;: &quot;1995-04-01&quot;,
    &quot;label&quot;: &quot;1995-03-01..1995-04-01&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: null,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: null
  },
  &quot;reference_turn_id&quot;: &quot;779d230a-f147-43e0-8e9a-9e8aa5346698&quot;,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Phân rã doanh thu · 1995-04-01..1995-05-01&quot;,
    &quot;columns&quot;: [
      &quot;march_orders&quot;,
      &quot;april_orders&quot;,
      &quot;march_aov&quot;,
      &quot;april_aov&quot;,
      &quot;revenue_delta&quot;,
      &quot;order_count_effect&quot;,
      &quot;aov_effect&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;march_orders&quot;: 1923,
        &quot;april_orders&quot;: 1880,
        &quot;march_aov&quot;: &quot;137192.9930&quot;,
        &quot;april_aov&quot;: &quot;135842.7396&quot;,
        &quot;revenue_delta&quot;: &quot;-8437775.1236&quot;,
        &quot;order_count_effect&quot;: &quot;-5870268.2502&quot;,
        &quot;aov_effect&quot;: &quot;-2567506.8734&quot;
      }
    ],
    &quot;total_row_count&quot;: 1
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;a48b4131-37bd-487f-8211-21a8936a9e0b&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;-8437775.1236&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8610794a-b28f-4627-83d5-9adc96f67712&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;period value - baseline value&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;,
      &quot;baseline_aov&quot;: &quot;137192.9930&quot;,
      &quot;period_aov&quot;: &quot;135842.7396&quot;,
      &quot;revenue_delta&quot;: &quot;-8437775.1236&quot;,
      &quot;order_count_effect&quot;: &quot;-5870268.2502&quot;,
      &quot;aov_effect&quot;: &quot;-2567506.8734&quot;,
      &quot;dominant_effect&quot;: &quot;order_count&quot;,
      &quot;decomposition_available&quot;: true
    }
  },
  {
    &quot;fact_id&quot;: &quot;2dd6aeda-e073-42f9-a879-8e7504137fac&quot;,
    &quot;metric_id&quot;: &quot;order_count_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: 1923,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8610794a-b28f-4627-83d5-9adc96f67712&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;,
      &quot;baseline_aov&quot;: &quot;137192.9930&quot;,
      &quot;period_aov&quot;: &quot;135842.7396&quot;,
      &quot;revenue_delta&quot;: &quot;-8437775.1236&quot;,
      &quot;order_count_effect&quot;: &quot;-5870268.2502&quot;,
      &quot;aov_effect&quot;: &quot;-2567506.8734&quot;,
      &quot;dominant_effect&quot;: &quot;order_count&quot;,
      &quot;decomposition_available&quot;: true
    }
  },
  {
    &quot;fact_id&quot;: &quot;7d983a8b-6c24-4597-a590-ea8473e596eb&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: 1880,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8610794a-b28f-4627-83d5-9adc96f67712&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;,
      &quot;baseline_aov&quot;: &quot;137192.9930&quot;,
      &quot;period_aov&quot;: &quot;135842.7396&quot;,
      &quot;revenue_delta&quot;: &quot;-8437775.1236&quot;,
      &quot;order_count_effect&quot;: &quot;-5870268.2502&quot;,
      &quot;aov_effect&quot;: &quot;-2567506.8734&quot;,
      &quot;dominant_effect&quot;: &quot;order_count&quot;,
      &quot;decomposition_available&quot;: true
    }
  },
  {
    &quot;fact_id&quot;: &quot;ac5154cb-d1a5-4121-9976-13e00612ed18&quot;,
    &quot;metric_id&quot;: &quot;average_order_value_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;137192.9930&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8610794a-b28f-4627-83d5-9adc96f67712&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount)) / COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;,
      &quot;baseline_aov&quot;: &quot;137192.9930&quot;,
      &quot;period_aov&quot;: &quot;135842.7396&quot;,
      &quot;revenue_delta&quot;: &quot;-8437775.1236&quot;,
      &quot;order_count_effect&quot;: &quot;-5870268.2502&quot;,
      &quot;aov_effect&quot;: &quot;-2567506.8734&quot;,
      &quot;dominant_effect&quot;: &quot;order_count&quot;,
      &quot;decomposition_available&quot;: true
    }
  },
  {
    &quot;fact_id&quot;: &quot;a578c7d6-16e7-41cf-8e43-22a882fa0635&quot;,
    &quot;metric_id&quot;: &quot;average_order_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;135842.7396&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8610794a-b28f-4627-83d5-9adc96f67712&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount)) / COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;,
      &quot;baseline_aov&quot;: &quot;137192.9930&quot;,
      &quot;period_aov&quot;: &quot;135842.7396&quot;,
      &quot;revenue_delta&quot;: &quot;-8437775.1236&quot;,
      &quot;order_count_effect&quot;: &quot;-5870268.2502&quot;,
      &quot;aov_effect&quot;: &quot;-2567506.8734&quot;,
      &quot;dominant_effect&quot;: &quot;order_count&quot;,
      &quot;decomposition_available&quot;: true
    }
  },
  {
    &quot;fact_id&quot;: &quot;952818e9-9831-4115-9939-d48b6cdedd3f&quot;,
    &quot;metric_id&quot;: &quot;order_count_effect&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;-5870268.2502&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8610794a-b28f-4627-83d5-9adc96f67712&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;symmetric order-count contribution&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;,
      &quot;baseline_aov&quot;: &quot;137192.9930&quot;,
      &quot;period_aov&quot;: &quot;135842.7396&quot;,
      &quot;revenue_delta&quot;: &quot;-8437775.1236&quot;,
      &quot;order_count_effect&quot;: &quot;-5870268.2502&quot;,
      &quot;aov_effect&quot;: &quot;-2567506.8734&quot;,
      &quot;dominant_effect&quot;: &quot;order_count&quot;,
      &quot;decomposition_available&quot;: true
    }
  },
  {
    &quot;fact_id&quot;: &quot;3e10637b-5b79-4d49-b6f6-c28b7931f615&quot;,
    &quot;metric_id&quot;: &quot;aov_effect&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;-2567506.8734&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8610794a-b28f-4627-83d5-9adc96f67712&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;symmetric AOV contribution&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
      &quot;period_value&quot;: &quot;255384350.4015&quot;,
      &quot;baseline_order_count&quot;: 1923,
      &quot;period_order_count&quot;: 1880,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;-8437775.1236&quot;,
      &quot;change_pct&quot;: &quot;-3.1983&quot;,
      &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
      &quot;period_per_day&quot;: &quot;8512811.6800&quot;,
      &quot;baseline_aov&quot;: &quot;137192.9930&quot;,
      &quot;period_aov&quot;: &quot;135842.7396&quot;,
      &quot;revenue_delta&quot;: &quot;-8437775.1236&quot;,
      &quot;order_count_effect&quot;: &quot;-5870268.2502&quot;,
      &quot;aov_effect&quot;: &quot;-2567506.8734&quot;,
      &quot;dominant_effect&quot;: &quot;order_count&quot;,
      &quot;decomposition_available&quot;: true
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;8610794a-b28f-4627-83d5-9adc96f67712&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH control AS (SELECT CAST(SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS TEXT) AS control_baseline_value, CAST(SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-04-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) AS TEXT) AS control_period_value, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS control_baseline_order_count, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-04-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) AS control_period_order_count FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) SELECT CAST(SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS TEXT) AS baseline_value, CAST(SUM(lineitem.l_extendedprice * (1 - lineitem.l_discount)) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-04-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) AS TEXT) AS period_value, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS baseline_order_count, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-04-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE)) AS period_order_count, (SELECT control_baseline_value FROM control) AS control_baseline_value, (SELECT control_period_value FROM control) AS control_period_value, (SELECT control_baseline_order_count FROM control) AS control_baseline_order_count, (SELECT control_period_order_count FROM control) AS control_period_order_count FROM orders JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-05-01&#x27; AS DATE) LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA09-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Lấy khách đã đặt hàng trong quý, xếp hạng theo giá trị mua thuần trong từng phân khúc. Chọn ceil(10% × số khách có giao dịch), đồng hạng theo mã khách. Mẫu số là doanh thu thuần toàn phân khúc.

### Reviewer notes

(none)

### Actual answer

Nhóm 87/863 khách có giao dịch tại AUTOMOBILE chiếm 25.4643% doanh thu phân khúc, cao nhất trong kỳ.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;customer_concentration&quot;,
  &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;market_segment&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: &quot;0.1&quot;,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;segment&quot;,
      &quot;active_customers&quot;,
      &quot;top_customers&quot;,
      &quot;top_net_revenue&quot;,
      &quot;segment_net_revenue&quot;,
      &quot;concentration_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
        &quot;active_customers&quot;: 863,
        &quot;top_customers&quot;: 87,
        &quot;top_net_revenue&quot;: &quot;38796033.8742&quot;,
        &quot;segment_net_revenue&quot;: &quot;152354597.0970&quot;,
        &quot;concentration_pct&quot;: 25.4643
      },
      {
        &quot;segment&quot;: &quot;BUILDING&quot;,
        &quot;active_customers&quot;: 850,
        &quot;top_customers&quot;: 85,
        &quot;top_net_revenue&quot;: &quot;39100449.3941&quot;,
        &quot;segment_net_revenue&quot;: &quot;154452402.2917&quot;,
        &quot;concentration_pct&quot;: 25.3155
      },
      {
        &quot;segment&quot;: &quot;MACHINERY&quot;,
        &quot;active_customers&quot;: 849,
        &quot;top_customers&quot;: 85,
        &quot;top_net_revenue&quot;: &quot;40242160.9296&quot;,
        &quot;segment_net_revenue&quot;: &quot;159878677.8181&quot;,
        &quot;concentration_pct&quot;: 25.1704
      },
      {
        &quot;segment&quot;: &quot;FURNITURE&quot;,
        &quot;active_customers&quot;: 832,
        &quot;top_customers&quot;: 84,
        &quot;top_net_revenue&quot;: &quot;38348269.5719&quot;,
        &quot;segment_net_revenue&quot;: &quot;152876939.9319&quot;,
        &quot;concentration_pct&quot;: 25.0844
      },
      {
        &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
        &quot;active_customers&quot;: 801,
        &quot;top_customers&quot;: 81,
        &quot;top_net_revenue&quot;: &quot;36633417.8801&quot;,
        &quot;segment_net_revenue&quot;: &quot;149317242.3128&quot;,
        &quot;concentration_pct&quot;: 24.534
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;5e07cc5c-fdb4-412b-a320-1a4320b23ff9&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;AUTOMOBILE&quot;,
    &quot;value&quot;: &quot;25.4643&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;38796033.8742&quot;,
    &quot;denominator&quot;: &quot;152354597.0970&quot;,
    &quot;artifact_id&quot;: &quot;b97d5d7c-c09d-4af9-85e1-7fde8cd2f8f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * top_customer_net_revenue / segment_net_revenue&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
      &quot;active_customers&quot;: 863,
      &quot;top_customers&quot;: 87,
      &quot;top_net_revenue&quot;: &quot;38796033.8742&quot;,
      &quot;segment_net_revenue&quot;: &quot;152354597.0970&quot;,
      &quot;concentration_pct&quot;: 25.4643
    }
  },
  {
    &quot;fact_id&quot;: &quot;2425924c-7959-4020-83f2-d469eba51c65&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;BUILDING&quot;,
    &quot;value&quot;: &quot;25.3155&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;39100449.3941&quot;,
    &quot;denominator&quot;: &quot;154452402.2917&quot;,
    &quot;artifact_id&quot;: &quot;b97d5d7c-c09d-4af9-85e1-7fde8cd2f8f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * top_customer_net_revenue / segment_net_revenue&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;BUILDING&quot;,
      &quot;active_customers&quot;: 850,
      &quot;top_customers&quot;: 85,
      &quot;top_net_revenue&quot;: &quot;39100449.3941&quot;,
      &quot;segment_net_revenue&quot;: &quot;154452402.2917&quot;,
      &quot;concentration_pct&quot;: 25.3155
    }
  },
  {
    &quot;fact_id&quot;: &quot;bf0a800f-a09e-4589-ab1c-a7ba76efe665&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;MACHINERY&quot;,
    &quot;value&quot;: &quot;25.1704&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;40242160.9296&quot;,
    &quot;denominator&quot;: &quot;159878677.8181&quot;,
    &quot;artifact_id&quot;: &quot;b97d5d7c-c09d-4af9-85e1-7fde8cd2f8f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * top_customer_net_revenue / segment_net_revenue&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;MACHINERY&quot;,
      &quot;active_customers&quot;: 849,
      &quot;top_customers&quot;: 85,
      &quot;top_net_revenue&quot;: &quot;40242160.9296&quot;,
      &quot;segment_net_revenue&quot;: &quot;159878677.8181&quot;,
      &quot;concentration_pct&quot;: 25.1704
    }
  },
  {
    &quot;fact_id&quot;: &quot;e9029b89-c737-4070-84a3-24c9e0ea2777&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;FURNITURE&quot;,
    &quot;value&quot;: &quot;25.0844&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;38348269.5719&quot;,
    &quot;denominator&quot;: &quot;152876939.9319&quot;,
    &quot;artifact_id&quot;: &quot;b97d5d7c-c09d-4af9-85e1-7fde8cd2f8f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * top_customer_net_revenue / segment_net_revenue&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;FURNITURE&quot;,
      &quot;active_customers&quot;: 832,
      &quot;top_customers&quot;: 84,
      &quot;top_net_revenue&quot;: &quot;38348269.5719&quot;,
      &quot;segment_net_revenue&quot;: &quot;152876939.9319&quot;,
      &quot;concentration_pct&quot;: 25.0844
    }
  },
  {
    &quot;fact_id&quot;: &quot;7067a596-34e1-4847-85d8-6c6336c6eb92&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;HOUSEHOLD&quot;,
    &quot;value&quot;: &quot;24.534&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;36633417.8801&quot;,
    &quot;denominator&quot;: &quot;149317242.3128&quot;,
    &quot;artifact_id&quot;: &quot;b97d5d7c-c09d-4af9-85e1-7fde8cd2f8f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * top_customer_net_revenue / segment_net_revenue&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
      &quot;active_customers&quot;: 801,
      &quot;top_customers&quot;: 81,
      &quot;top_net_revenue&quot;: &quot;36633417.8801&quot;,
      &quot;segment_net_revenue&quot;: &quot;149317242.3128&quot;,
      &quot;concentration_pct&quot;: 24.534
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;b97d5d7c-c09d-4af9-85e1-7fde8cd2f8f7&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH customer_revenue AS (SELECT c.c_mktsegment AS segment, c.c_custkey, SUM(l.l_extendedprice * (1 - l.l_discount)) AS revenue FROM customer AS c JOIN orders AS o ON o.o_custkey = c.c_custkey JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY c.c_mktsegment, c.c_custkey), ranked AS (SELECT segment, c_custkey, revenue, COUNT(*) OVER (PARTITION BY segment) AS active_customers, CAST(CEIL(0.1 * COUNT(*) OVER (PARTITION BY segment)) AS BIGINT) AS top_customers, ROW_NUMBER() OVER (PARTITION BY segment ORDER BY revenue DESC, c_custkey) AS rank FROM customer_revenue), summary AS (SELECT segment, MAX(active_customers) AS active_customers, MAX(top_customers) AS top_customers, SUM(revenue) FILTER(WHERE rank &lt;= top_customers) AS top_net_revenue, SUM(revenue) AS segment_net_revenue FROM ranked GROUP BY segment) SELECT segment, active_customers, top_customers, CAST(top_net_revenue AS TEXT) AS top_net_revenue, CAST(segment_net_revenue AS TEXT) AS segment_net_revenue, ROUND(100.0 * top_net_revenue / NULLIF(segment_net_revenue, 0), 4) AS concentration_pct FROM summary ORDER BY top_net_revenue / NULLIF(segment_net_revenue, 0) DESC, segment), phase5_evidence AS (SELECT result.\&quot;segment\&quot;, result.\&quot;active_customers\&quot;, result.\&quot;top_customers\&quot;, result.\&quot;top_net_revenue\&quot;, result.\&quot;segment_net_revenue\&quot;, result.\&quot;concentration_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;segment\&quot;, NULL AS \&quot;active_customers\&quot;, NULL AS \&quot;top_customers\&quot;, NULL AS \&quot;top_net_revenue\&quot;, NULL AS \&quot;segment_net_revenue\&quot;, NULL AS \&quot;concentration_pct\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;segment\&quot;, \&quot;active_customers\&quot;, \&quot;top_customers\&quot;, \&quot;top_net_revenue\&quot;, \&quot;segment_net_revenue\&quot;, \&quot;concentration_pct\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, CAST(top_net_revenue AS DECIMAL(38, 4)) / NULLIF(CAST(segment_net_revenue AS DECIMAL(38, 4)), 0) DESC, segment ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA14-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Chọn theo ngày nhận, đếm dòng có cờ R chia mọi dòng đã nhận trong kỳ theo snapshot. Trả tử số, mẫu số, tỷ lệ và top 5. Cờ R cho biết trạng thái trong snapshot. TPC-H thiếu ngày phát sinh trả hàng.

### Reviewer notes

(none)

### Actual answer

ECONOMY POLISHED COPPER có tỷ lệ dòng hàng mang cờ trả cao nhất: 35/54 (64.8148%). Đây là cờ l_returnflag trong snapshot theo ngày nhận, không phải ngày phát sinh trả hàng hay số tiền hoàn.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;returned_line_rate_ranking&quot;,
  &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1995-03-01&quot;,
    &quot;end_date&quot;: &quot;1995-04-01&quot;,
    &quot;label&quot;: &quot;1995-03&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_type&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1995-03-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1995-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ ngày nhận tháng 3/1995 được xác nhận riêng cho snapshot TPC-H golden.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 5,
  &quot;min_sample_size&quot;: 30,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả 1995-03&quot;,
    &quot;columns&quot;: [
      &quot;product_type&quot;,
      &quot;received_lines&quot;,
      &quot;returned_lines&quot;,
      &quot;returned_line_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;product_type&quot;: &quot;ECONOMY POLISHED COPPER&quot;,
        &quot;received_lines&quot;: 54,
        &quot;returned_lines&quot;: 35,
        &quot;returned_line_pct&quot;: 64.8148
      },
      {
        &quot;product_type&quot;: &quot;ECONOMY PLATED BRASS&quot;,
        &quot;received_lines&quot;: 50,
        &quot;returned_lines&quot;: 32,
        &quot;returned_line_pct&quot;: 64.0
      },
      {
        &quot;product_type&quot;: &quot;SMALL BRUSHED NICKEL&quot;,
        &quot;received_lines&quot;: 63,
        &quot;returned_lines&quot;: 40,
        &quot;returned_line_pct&quot;: 63.4921
      },
      {
        &quot;product_type&quot;: &quot;MEDIUM BRUSHED NICKEL&quot;,
        &quot;received_lines&quot;: 37,
        &quot;returned_lines&quot;: 23,
        &quot;returned_line_pct&quot;: 62.1622
      },
      {
        &quot;product_type&quot;: &quot;ECONOMY POLISHED STEEL&quot;,
        &quot;received_lines&quot;: 47,
        &quot;returned_lines&quot;: 29,
        &quot;returned_line_pct&quot;: 61.7021
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;dd1f1495-5ef1-426d-951f-62f2aa77460f&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;ECONOMY POLISHED COPPER&quot;,
    &quot;value&quot;: &quot;64.8148&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 35,
    &quot;denominator&quot;: 54,
    &quot;artifact_id&quot;: &quot;eda18755-7a81-4bed-915a-2947c95772f8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;ECONOMY POLISHED COPPER&quot;,
      &quot;received_lines&quot;: 54,
      &quot;returned_lines&quot;: 35,
      &quot;returned_line_pct&quot;: 64.8148,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;b221219b-5334-40f6-b086-96e73ccba4a2&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;ECONOMY PLATED BRASS&quot;,
    &quot;value&quot;: &quot;64.0000&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 32,
    &quot;denominator&quot;: 50,
    &quot;artifact_id&quot;: &quot;eda18755-7a81-4bed-915a-2947c95772f8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;ECONOMY PLATED BRASS&quot;,
      &quot;received_lines&quot;: 50,
      &quot;returned_lines&quot;: 32,
      &quot;returned_line_pct&quot;: 64.0,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;0658543c-b91e-43bd-8c8b-4890d17b6402&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;SMALL BRUSHED NICKEL&quot;,
    &quot;value&quot;: &quot;63.4921&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 40,
    &quot;denominator&quot;: 63,
    &quot;artifact_id&quot;: &quot;eda18755-7a81-4bed-915a-2947c95772f8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;SMALL BRUSHED NICKEL&quot;,
      &quot;received_lines&quot;: 63,
      &quot;returned_lines&quot;: 40,
      &quot;returned_line_pct&quot;: 63.4921,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;6ff94f19-a7b3-4cff-8567-f6468b741e77&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM BRUSHED NICKEL&quot;,
    &quot;value&quot;: &quot;62.1622&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 23,
    &quot;denominator&quot;: 37,
    &quot;artifact_id&quot;: &quot;eda18755-7a81-4bed-915a-2947c95772f8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;MEDIUM BRUSHED NICKEL&quot;,
      &quot;received_lines&quot;: 37,
      &quot;returned_lines&quot;: 23,
      &quot;returned_line_pct&quot;: 62.1622,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;a29b5e16-29fd-406a-85e7-6db5aee0827a&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;ECONOMY POLISHED STEEL&quot;,
    &quot;value&quot;: &quot;61.7021&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 29,
    &quot;denominator&quot;: 47,
    &quot;artifact_id&quot;: &quot;eda18755-7a81-4bed-915a-2947c95772f8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;ECONOMY POLISHED STEEL&quot;,
      &quot;received_lines&quot;: 47,
      &quot;returned_lines&quot;: 29,
      &quot;returned_line_pct&quot;: 61.7021,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;eda18755-7a81-4bed-915a-2947c95772f8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH grouped AS (SELECT p.p_type AS product_type, COUNT(*) AS received_lines, COUNT(*) FILTER(WHERE l.l_returnflag = &#x27;R&#x27;) AS returned_lines FROM lineitem AS l JOIN part AS p ON p.p_partkey = l.l_partkey WHERE l.l_receiptdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND l.l_receiptdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE) GROUP BY p.p_type), result AS (SELECT product_type, received_lines, returned_lines, CAST(ROUND(100 * CAST(returned_lines AS DECIMAL(20, 6)) / NULLIF(received_lines, 0), 4) AS DECIMAL(18, 4)) AS returned_line_pct, CAST(30 AS BIGINT) AS __scope_min_sample_size, CAST(5 AS BIGINT) AS __scope_top_n FROM grouped) SELECT result.product_type, result.received_lines, result.returned_lines, result.returned_line_pct, result.__scope_min_sample_size, result.__scope_top_n, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS product_type, NULL AS received_lines, NULL AS returned_lines, NULL AS returned_line_pct, NULL AS __scope_min_sample_size, NULL AS __scope_top_n, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## H-BA25-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Chỉ ra rằng thiếu số lượng nhận thực tế và lịch sử các lần giao/nhận để kiểm chứng điều kiện giao đủ và tính OTIF. Có thể báo tỷ lệ nhận đúng hẹn theo dòng đã nhận trong từng tháng, ghi rõ đó là chỉ số thời gian trên nhóm đã nhận.

### Reviewer notes

(none)

### Actual answer

Tỷ lệ dòng hàng nhận đúng hẹn trong Quý I/1996: 01/1996: 36.8822% (2,903/7,871); 02/1996: 36.4826% (2,649/7,261); 03/1996: 35.9733% (2,798/7,778). Tỷ lệ OTIF đầy đủ chưa thể tính từ các trường có sẵn trong nguồn.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;on_time_by_month&quot;,
  &quot;metric_id&quot;: &quot;on_time_delivery_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Quý I năm 1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
  &quot;group_by&quot;: [
    &quot;receipt_month&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: null,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: null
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Tỷ lệ nhận đúng hẹn theo tháng · Quý I năm 1996&quot;,
    &quot;columns&quot;: [
      &quot;month&quot;,
      &quot;received_lines&quot;,
      &quot;on_time_lines&quot;,
      &quot;on_time_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;month&quot;: &quot;1996-01-01&quot;,
        &quot;received_lines&quot;: 7871,
        &quot;on_time_lines&quot;: 2903,
        &quot;on_time_pct&quot;: &quot;36.8822&quot;
      },
      {
        &quot;month&quot;: &quot;1996-02-01&quot;,
        &quot;received_lines&quot;: 7261,
        &quot;on_time_lines&quot;: 2649,
        &quot;on_time_pct&quot;: &quot;36.4826&quot;
      },
      {
        &quot;month&quot;: &quot;1996-03-01&quot;,
        &quot;received_lines&quot;: 7778,
        &quot;on_time_lines&quot;: 2798,
        &quot;on_time_pct&quot;: &quot;35.9733&quot;
      }
    ],
    &quot;total_row_count&quot;: 3
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;8a49e6d9-49e7-42f1-abf0-92bfffd71f13&quot;,
    &quot;metric_id&quot;: &quot;on_time_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;receipt_month&quot;,
    &quot;dimension_value&quot;: &quot;1996-01-01&quot;,
    &quot;value&quot;: &quot;36.8822&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 2903,
    &quot;denominator&quot;: 7871,
    &quot;artifact_id&quot;: &quot;7764f5c5-934e-4407-b99d-9ad38908e5b9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * on_time_lines / received_lines&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-01-01&quot;,
      &quot;received_lines&quot;: 7871,
      &quot;on_time_lines&quot;: 2903,
      &quot;on_time_pct&quot;: &quot;36.8822&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;fe0337a8-cb78-45c0-ac74-4359bf3868a5&quot;,
    &quot;metric_id&quot;: &quot;on_time_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;receipt_month&quot;,
    &quot;dimension_value&quot;: &quot;1996-02-01&quot;,
    &quot;value&quot;: &quot;36.4826&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 2649,
    &quot;denominator&quot;: 7261,
    &quot;artifact_id&quot;: &quot;7764f5c5-934e-4407-b99d-9ad38908e5b9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * on_time_lines / received_lines&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-02-01&quot;,
      &quot;received_lines&quot;: 7261,
      &quot;on_time_lines&quot;: 2649,
      &quot;on_time_pct&quot;: &quot;36.4826&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;7b95dbf7-daf5-4cee-8904-3ec4d2c83da9&quot;,
    &quot;metric_id&quot;: &quot;on_time_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;receipt_month&quot;,
    &quot;dimension_value&quot;: &quot;1996-03-01&quot;,
    &quot;value&quot;: &quot;35.9733&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 2798,
    &quot;denominator&quot;: 7778,
    &quot;artifact_id&quot;: &quot;7764f5c5-934e-4407-b99d-9ad38908e5b9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * on_time_lines / received_lines&quot;,
    &quot;components&quot;: {
      &quot;month&quot;: &quot;1996-03-01&quot;,
      &quot;received_lines&quot;: 7778,
      &quot;on_time_lines&quot;: 2798,
      &quot;on_time_pct&quot;: &quot;35.9733&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;7764f5c5-934e-4407-b99d-9ad38908e5b9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH months(month) AS (SELECT * FROM (VALUES (CAST(&#x27;1996-01-01&#x27; AS DATE)), (CAST(&#x27;1996-02-01&#x27; AS DATE)), (CAST(&#x27;1996-03-01&#x27; AS DATE))) AS _values), monthly AS (SELECT months.month, COUNT(lineitem.l_receiptdate) AS received_lines, COUNT(lineitem.l_receiptdate) FILTER(WHERE lineitem.l_receiptdate &lt;= lineitem.l_commitdate) AS on_time_lines FROM months LEFT JOIN lineitem ON lineitem.l_receiptdate &gt;= months.month AND lineitem.l_receiptdate &lt; months.month + INTERVAL &#x27;1&#x27; MONTH GROUP BY months.month) SELECT month, received_lines, on_time_lines, CAST(ROUND(CAST(100 AS DECIMAL(38, 10)) * on_time_lines / NULLIF(received_lines, 0), 4) AS TEXT) AS on_time_pct FROM monthly ORDER BY month LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [
    {
      &quot;code&quot;: &quot;OTIF_SOURCE_FIELDS_MISSING&quot;,
      &quot;message&quot;: &quot;TPC-H không có số lượng thực nhận và lịch sử các lần giao/nhận để xác minh giao đủ.&quot;,
      &quot;required_data&quot;: [
        &quot;received_quantity&quot;,
        &quot;delivery_event_history&quot;
      ]
    }
  ],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA08-B

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Dùng ngày tham chiếu 01/04/1996 và cửa sổ 90 ngày kết thúc tại mốc đó. Chỉ xét khách có ít nhất 10 đơn trong năm 1995; xếp theo doanh thu thuần năm 1995. Không khẳng định khách đã rời bỏ.

### Reviewer notes

(none)

### Actual answer

Hãy xác nhận kỳ, bộ lọc hoặc tham số còn thiếu để chạy phép phân tích này.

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

## P-BA14-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Chọn theo ngày nhận, đếm dòng có cờ R chia mọi dòng đã nhận trong kỳ theo snapshot. Trả tử số, mẫu số, tỷ lệ và top 5. Cờ R cho biết trạng thái trong snapshot; TPC-H thiếu ngày phát sinh trả hàng. Chỉ lấy loại có ít nhất 40 dòng.

### Reviewer notes

(none)

### Actual answer

ECONOMY POLISHED COPPER có tỷ lệ dòng hàng mang cờ trả cao nhất: 35/54 (64.8148%). Đây là cờ l_returnflag trong snapshot theo ngày nhận, không phải ngày phát sinh trả hàng hay số tiền hoàn.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;returned_line_rate_ranking&quot;,
  &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1995-03-01&quot;,
    &quot;end_date&quot;: &quot;1995-04-01&quot;,
    &quot;label&quot;: &quot;1995-03&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_type&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1995-03-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1995-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ ngày nhận tháng 3/1995 được xác nhận riêng cho snapshot TPC-H golden.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 5,
  &quot;min_sample_size&quot;: 40,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả 1995-03&quot;,
    &quot;columns&quot;: [
      &quot;product_type&quot;,
      &quot;received_lines&quot;,
      &quot;returned_lines&quot;,
      &quot;returned_line_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;product_type&quot;: &quot;ECONOMY POLISHED COPPER&quot;,
        &quot;received_lines&quot;: 54,
        &quot;returned_lines&quot;: 35,
        &quot;returned_line_pct&quot;: 64.8148
      },
      {
        &quot;product_type&quot;: &quot;ECONOMY PLATED BRASS&quot;,
        &quot;received_lines&quot;: 50,
        &quot;returned_lines&quot;: 32,
        &quot;returned_line_pct&quot;: 64.0
      },
      {
        &quot;product_type&quot;: &quot;SMALL BRUSHED NICKEL&quot;,
        &quot;received_lines&quot;: 63,
        &quot;returned_lines&quot;: 40,
        &quot;returned_line_pct&quot;: 63.4921
      },
      {
        &quot;product_type&quot;: &quot;ECONOMY POLISHED STEEL&quot;,
        &quot;received_lines&quot;: 47,
        &quot;returned_lines&quot;: 29,
        &quot;returned_line_pct&quot;: 61.7021
      },
      {
        &quot;product_type&quot;: &quot;STANDARD BURNISHED STEEL&quot;,
        &quot;received_lines&quot;: 47,
        &quot;returned_lines&quot;: 29,
        &quot;returned_line_pct&quot;: 61.7021
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;b193c959-2bac-4a7b-8393-1c75bd3af904&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;ECONOMY POLISHED COPPER&quot;,
    &quot;value&quot;: &quot;64.8148&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 35,
    &quot;denominator&quot;: 54,
    &quot;artifact_id&quot;: &quot;c78908ce-707a-42f6-9c2c-73a504893d9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;ECONOMY POLISHED COPPER&quot;,
      &quot;received_lines&quot;: 54,
      &quot;returned_lines&quot;: 35,
      &quot;returned_line_pct&quot;: 64.8148,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;0513fc39-067f-4fb6-94c2-c4197bd8834d&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;ECONOMY PLATED BRASS&quot;,
    &quot;value&quot;: &quot;64.0000&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 32,
    &quot;denominator&quot;: 50,
    &quot;artifact_id&quot;: &quot;c78908ce-707a-42f6-9c2c-73a504893d9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;ECONOMY PLATED BRASS&quot;,
      &quot;received_lines&quot;: 50,
      &quot;returned_lines&quot;: 32,
      &quot;returned_line_pct&quot;: 64.0,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;3f6cd4e8-1a3b-493b-bf03-2991affadbe8&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;SMALL BRUSHED NICKEL&quot;,
    &quot;value&quot;: &quot;63.4921&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 40,
    &quot;denominator&quot;: 63,
    &quot;artifact_id&quot;: &quot;c78908ce-707a-42f6-9c2c-73a504893d9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;SMALL BRUSHED NICKEL&quot;,
      &quot;received_lines&quot;: 63,
      &quot;returned_lines&quot;: 40,
      &quot;returned_line_pct&quot;: 63.4921,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;eb094508-5e66-4311-9f32-b97407d25f14&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;ECONOMY POLISHED STEEL&quot;,
    &quot;value&quot;: &quot;61.7021&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 29,
    &quot;denominator&quot;: 47,
    &quot;artifact_id&quot;: &quot;c78908ce-707a-42f6-9c2c-73a504893d9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;ECONOMY POLISHED STEEL&quot;,
      &quot;received_lines&quot;: 47,
      &quot;returned_lines&quot;: 29,
      &quot;returned_line_pct&quot;: 61.7021,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;7827fd0b-80f8-4f12-97e5-384394586c58&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;STANDARD BURNISHED STEEL&quot;,
    &quot;value&quot;: &quot;61.7021&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 29,
    &quot;denominator&quot;: 47,
    &quot;artifact_id&quot;: &quot;c78908ce-707a-42f6-9c2c-73a504893d9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * COUNT(*) FILTER (WHERE l_returnflag = &#x27;R&#x27;) / COUNT(*)&quot;,
    &quot;components&quot;: {
      &quot;product_type&quot;: &quot;STANDARD BURNISHED STEEL&quot;,
      &quot;received_lines&quot;: 47,
      &quot;returned_lines&quot;: 29,
      &quot;returned_line_pct&quot;: 61.7021,
      &quot;return_date_limitation&quot;: &quot;TPC-H has snapshot return flags, not return-event dates&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;c78908ce-707a-42f6-9c2c-73a504893d9e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH grouped AS (SELECT p.p_type AS product_type, COUNT(*) AS received_lines, COUNT(*) FILTER(WHERE l.l_returnflag = &#x27;R&#x27;) AS returned_lines FROM lineitem AS l JOIN part AS p ON p.p_partkey = l.l_partkey WHERE l.l_receiptdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND l.l_receiptdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE) GROUP BY p.p_type), result AS (SELECT product_type, received_lines, returned_lines, CAST(ROUND(100 * CAST(returned_lines AS DECIMAL(20, 6)) / NULLIF(received_lines, 0), 4) AS DECIMAL(18, 4)) AS returned_line_pct, CAST(40 AS BIGINT) AS __scope_min_sample_size, CAST(5 AS BIGINT) AS __scope_top_n FROM grouped) SELECT result.product_type, result.received_lines, result.returned_lines, result.returned_line_pct, result.__scope_min_sample_size, result.__scope_top_n, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS product_type, NULL AS received_lines, NULL AS returned_lines, NULL AS returned_line_pct, NULL AS __scope_min_sample_size, NULL AS __scope_top_n, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA19-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Tính lượng theo tháng lịch và đúng loại, xếp top 2 riêng mỗi năm, tháng sớm hơn đứng trước khi bằng lượng. Chỉ ra giao của hai danh sách hoặc xác nhận giao rỗng. Hai năm là tín hiệu tham khảo cho kế hoạch cung ứng.

### Reviewer notes

(none)

### Actual answer

2 tháng có lượng đặt cao nhất theo năm là 1994: tháng 9, 12; 1995: tháng 3, 11. Hai danh sách không có tháng giao nhau. Đây là tín hiệu tham khảo từ hai năm, không phải dự báo mùa vụ.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;monthly_quantity_overlap&quot;,
  &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1995-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-01-01&quot;,
    &quot;label&quot;: &quot;1995&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1994-01-01&quot;,
    &quot;end_date&quot;: &quot;1995-01-01&quot;,
    &quot;label&quot;: &quot;1994&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;product_type&quot;
  ],
  &quot;filters&quot;: [
    {
      &quot;dimension_id&quot;: &quot;product_type&quot;,
      &quot;table&quot;: &quot;part&quot;,
      &quot;column&quot;: &quot;p_type&quot;,
      &quot;values&quot;: [
        &quot;STANDARD BRUSHED TIN&quot;
      ]
    }
  ],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1994-01-01&quot;,
      &quot;1994-02-01&quot;,
      &quot;1994-03-01&quot;,
      &quot;1994-04-01&quot;,
      &quot;1994-05-01&quot;,
      &quot;1994-06-01&quot;,
      &quot;1994-07-01&quot;,
      &quot;1994-08-01&quot;,
      &quot;1994-09-01&quot;,
      &quot;1994-10-01&quot;,
      &quot;1994-11-01&quot;,
      &quot;1994-12-01&quot;,
      &quot;1995-01-01&quot;,
      &quot;1995-02-01&quot;,
      &quot;1995-03-01&quot;,
      &quot;1995-04-01&quot;,
      &quot;1995-05-01&quot;,
      &quot;1995-06-01&quot;,
      &quot;1995-07-01&quot;,
      &quot;1995-08-01&quot;,
      &quot;1995-09-01&quot;,
      &quot;1995-10-01&quot;,
      &quot;1995-11-01&quot;,
      &quot;1995-12-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 2,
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Top tháng theo năm · 1994, 1995&quot;,
    &quot;columns&quot;: [
      &quot;year&quot;,
      &quot;month&quot;,
      &quot;quantity&quot;,
      &quot;month_rank&quot;,
      &quot;top_in_both_years&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;year&quot;: 1994,
        &quot;month&quot;: 9,
        &quot;quantity&quot;: &quot;1818.00&quot;,
        &quot;month_rank&quot;: 1,
        &quot;top_in_both_years&quot;: false
      },
      {
        &quot;year&quot;: 1994,
        &quot;month&quot;: 12,
        &quot;quantity&quot;: &quot;1609.00&quot;,
        &quot;month_rank&quot;: 2,
        &quot;top_in_both_years&quot;: false
      },
      {
        &quot;year&quot;: 1995,
        &quot;month&quot;: 3,
        &quot;quantity&quot;: &quot;1770.00&quot;,
        &quot;month_rank&quot;: 1,
        &quot;top_in_both_years&quot;: false
      },
      {
        &quot;year&quot;: 1995,
        &quot;month&quot;: 11,
        &quot;quantity&quot;: &quot;1611.00&quot;,
        &quot;month_rank&quot;: 2,
        &quot;top_in_both_years&quot;: false
      }
    ],
    &quot;total_row_count&quot;: 4
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;935c84c4-900b-4047-b44b-15a2c3a0a3f8&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1994-09-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1994-10-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1994-09&quot;,
    &quot;value&quot;: &quot;1818.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1c2642af-155f-4eaa-9912-51e794a38b18&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1994,
      &quot;month&quot;: 9,
      &quot;quantity&quot;: &quot;1818.00&quot;,
      &quot;month_rank&quot;: 1,
      &quot;top_in_both_years&quot;: false,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;2cdf2788-0d70-45a8-a0c8-d38d8166127b&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1994-12-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1994-12&quot;,
    &quot;value&quot;: &quot;1609.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1c2642af-155f-4eaa-9912-51e794a38b18&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1994,
      &quot;month&quot;: 12,
      &quot;quantity&quot;: &quot;1609.00&quot;,
      &quot;month_rank&quot;: 2,
      &quot;top_in_both_years&quot;: false,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;a2f058d7-7a59-4fbf-a71c-b03a5a4154c9&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-03&quot;,
    &quot;value&quot;: &quot;1770.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1c2642af-155f-4eaa-9912-51e794a38b18&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1995,
      &quot;month&quot;: 3,
      &quot;quantity&quot;: &quot;1770.00&quot;,
      &quot;month_rank&quot;: 1,
      &quot;top_in_both_years&quot;: false,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;b7a06b6c-2387-48bd-a5b8-ee4a70166be3&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-11-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-12-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-11&quot;,
    &quot;value&quot;: &quot;1611.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1c2642af-155f-4eaa-9912-51e794a38b18&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity)&quot;,
    &quot;components&quot;: {
      &quot;year&quot;: 1995,
      &quot;month&quot;: 11,
      &quot;quantity&quot;: &quot;1611.00&quot;,
      &quot;month_rank&quot;: 2,
      &quot;top_in_both_years&quot;: false,
      &quot;product_type&quot;: &quot;STANDARD BRUSHED TIN&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;1c2642af-155f-4eaa-9912-51e794a38b18&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH years(year) AS (SELECT 1994 UNION ALL SELECT 1995), months AS (SELECT years.year, calendar.month FROM years CROSS JOIN RANGE(1, 13) AS calendar(month)), monthly AS (SELECT months.year, months.month, COALESCE(SUM(lineitem.l_quantity) FILTER(WHERE part.p_type IN (&#x27;STANDARD BRUSHED TIN&#x27;)), 0) AS quantity FROM months LEFT JOIN orders ON EXTRACT(YEAR FROM orders.o_orderdate) = months.year AND EXTRACT(MONTH FROM orders.o_orderdate) = months.month AND orders.o_orderdate &gt;= CAST(&#x27;1994-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-01-01&#x27; AS DATE) LEFT JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey LEFT JOIN part ON part.p_partkey = lineitem.l_partkey GROUP BY months.year, months.month), ranked AS (SELECT year, month, quantity, ROW_NUMBER() OVER (PARTITION BY year ORDER BY quantity DESC, month) AS month_rank FROM monthly), tops AS (SELECT year, month, quantity, month_rank FROM ranked WHERE month_rank &lt;= 2), overlap AS (SELECT month FROM tops GROUP BY month HAVING COUNT(DISTINCT year) = 2) SELECT year, month, CAST(quantity AS TEXT) AS quantity, month_rank, month IN (SELECT month FROM overlap) AS top_in_both_years FROM tops ORDER BY year, month_rank), phase5_evidence AS (SELECT result.\&quot;year\&quot;, result.\&quot;month\&quot;, result.\&quot;quantity\&quot;, result.\&quot;month_rank\&quot;, result.\&quot;top_in_both_years\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;year\&quot;, NULL AS \&quot;month\&quot;, NULL AS \&quot;quantity\&quot;, NULL AS \&quot;month_rank\&quot;, NULL AS \&quot;top_in_both_years\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;year\&quot;, \&quot;month\&quot;, \&quot;quantity\&quot;, \&quot;month_rank\&quot;, \&quot;top_in_both_years\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, year ASC, month_rank ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA21-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Lọc theo ngày nhận trong quý, coi trễ khi ngày nhận sau ngày cam kết. Trả số dòng đã nhận, số dòng trễ và tỷ lệ; xếp theo tỷ lệ chưa làm tròn. Chỉ xét phương thức có tối thiểu 3.300 dòng.

### Reviewer notes

(none)

### Actual answer

Trong Q1/1996, FOB có tỷ lệ dòng hàng nhận trễ cao nhất trong các nhóm có ít nhất 3,300 dòng đã nhận: 65.1051% (2,168/3,330 dòng). Mốc chốt dữ liệu của nguồn chưa được xác nhận.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;delivery_rate_ranking&quot;,
  &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
  &quot;group_by&quot;: [
    &quot;ship_mode&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;unconfirmed&quot;,
    &quot;cutoff_date&quot;: null,
    &quot;is_complete_for_period&quot;: null,
    &quot;source_snapshot_id&quot;: null,
    &quot;complete_months&quot;: [],
    &quot;note&quot;: null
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
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Tỷ lệ dòng hàng nhận trễ theo phương thức vận chuyển · Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;ship_mode&quot;,
      &quot;received_lines&quot;,
      &quot;late_lines&quot;,
      &quot;late_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;ship_mode&quot;: &quot;FOB&quot;,
        &quot;received_lines&quot;: 3330,
        &quot;late_lines&quot;: 2168,
        &quot;late_pct&quot;: 65.1051
      },
      {
        &quot;ship_mode&quot;: &quot;MAIL&quot;,
        &quot;received_lines&quot;: 3303,
        &quot;late_lines&quot;: 2079,
        &quot;late_pct&quot;: 62.9428
      }
    ],
    &quot;total_row_count&quot;: 2
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;061509f4-e1a3-4772-a276-24a50cf4d0bf&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;grain&quot;: &quot;lineitem(l_orderkey, l_linenumber)&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;FOB&quot;,
    &quot;numerator_metric_id&quot;: &quot;late_lines&quot;,
    &quot;numerator&quot;: 2168,
    &quot;denominator_metric_id&quot;: &quot;received_lines&quot;,
    &quot;denominator&quot;: 3330,
    &quot;value&quot;: &quot;65.10510510510510510510510511&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;artifact_id&quot;: &quot;4efb1cf4-03b4-4f63-a47b-58a5f81c0f64&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;09f67650-5c8a-438f-899b-d4322d1099fb&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;grain&quot;: &quot;lineitem(l_orderkey, l_linenumber)&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;MAIL&quot;,
    &quot;numerator_metric_id&quot;: &quot;late_lines&quot;,
    &quot;numerator&quot;: 2079,
    &quot;denominator_metric_id&quot;: &quot;received_lines&quot;,
    &quot;denominator&quot;: 3303,
    &quot;value&quot;: &quot;62.94277929155313351498637602&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;artifact_id&quot;: &quot;4efb1cf4-03b4-4f63-a47b-58a5f81c0f64&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;4efb1cf4-03b4-4f63-a47b-58a5f81c0f64&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH grouped AS (SELECT l_shipmode AS ship_mode, COUNT(*) AS received_lines, COUNT(*) FILTER(WHERE NOT l_receiptdate IS NULL AND l_receiptdate &gt; l_commitdate) AS late_lines FROM lineitem WHERE lineitem.l_receiptdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND lineitem.l_receiptdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) AND NOT l_receiptdate IS NULL GROUP BY l_shipmode HAVING COUNT(*) FILTER(WHERE NOT l_receiptdate IS NULL) &gt;= 3300), ranked AS (SELECT ship_mode, received_lines, late_lines, CAST(late_lines AS DECIMAL(38, 18)) / received_lines AS late_rate, ((2000000 * late_lines + received_lines) // (2 * received_lines)) / 10000.0 AS late_pct, COUNT(*) OVER () AS eligible_group_count FROM grouped) SELECT ship_mode, received_lines, late_lines, late_pct, eligible_group_count FROM ranked ORDER BY late_rate DESC, ship_mode ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA24-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Lấy chênh giữa ngày đặt và ngày nhận muộn nhất của từng đơn. Tính p95 nội suy trên các đơn có mọi dòng được ghi nhận trước 01/04/1996, báo riêng số đơn nhận xong và số chưa xong theo khu vực khách hàng. P95 chỉ đại diện cho các đơn đã nhận xong.

### Reviewer notes

(none)

### Actual answer

Đến trước 1996-04-01, có 418 đơn hoàn tất và 5221 đơn chưa hoàn tất trong Q1/1996. P95 thời gian từ ngày đặt đến lần nhận cuối theo vùng: AFRICA: 77.0 ngày, AMERICA: 82.0 ngày, ASIA: 83.75 ngày, EUROPE: 77.0 ngày, MIDDLE EAST: 76.0 ngày. P95 chỉ tính trên các đơn đã hoàn tất trước ngày chốt; đơn chưa hoàn tất không nằm trong phân vị.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;order_completion_p90&quot;,
  &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;customer_region&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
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
  &quot;completion_cutoff_date&quot;: &quot;1996-04-01&quot;,
  &quot;quantile&quot;: &quot;0.95&quot;,
  &quot;min_ordered_quantity&quot;: null,
  &quot;min_available_quantity&quot;: null,
  &quot;min_eligible_suppliers&quot;: null,
  &quot;simulation_assumption&quot;: null
}
</pre>

### Result tables

<pre>
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;region&quot;,
      &quot;completed_orders&quot;,
      &quot;incomplete_orders&quot;,
      &quot;p95_days&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;region&quot;: &quot;AFRICA&quot;,
        &quot;completed_orders&quot;: 86,
        &quot;incomplete_orders&quot;: 1065,
        &quot;p95_days&quot;: 77.0
      },
      {
        &quot;region&quot;: &quot;AMERICA&quot;,
        &quot;completed_orders&quot;: 81,
        &quot;incomplete_orders&quot;: 1071,
        &quot;p95_days&quot;: 82.0
      },
      {
        &quot;region&quot;: &quot;ASIA&quot;,
        &quot;completed_orders&quot;: 86,
        &quot;incomplete_orders&quot;: 1050,
        &quot;p95_days&quot;: 83.75
      },
      {
        &quot;region&quot;: &quot;EUROPE&quot;,
        &quot;completed_orders&quot;: 87,
        &quot;incomplete_orders&quot;: 1016,
        &quot;p95_days&quot;: 77.0
      },
      {
        &quot;region&quot;: &quot;MIDDLE EAST&quot;,
        &quot;completed_orders&quot;: 78,
        &quot;incomplete_orders&quot;: 1019,
        &quot;p95_days&quot;: 76.0
      }
    ],
    &quot;total_row_count&quot;: 5
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;3c743ec1-d888-4e2f-bceb-829420cc5c0c&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;77.0&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;0f4f43e0-70f6-44c4-8091-411dc4c8ad8c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;AFRICA&quot;,
      &quot;completed_orders&quot;: 86,
      &quot;incomplete_orders&quot;: 1065,
      &quot;p95_days&quot;: 77.0
    }
  },
  {
    &quot;fact_id&quot;: &quot;da38ae84-527f-4ba2-bab4-6e36b6a100ef&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;82.0&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;0f4f43e0-70f6-44c4-8091-411dc4c8ad8c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;AMERICA&quot;,
      &quot;completed_orders&quot;: 81,
      &quot;incomplete_orders&quot;: 1071,
      &quot;p95_days&quot;: 82.0
    }
  },
  {
    &quot;fact_id&quot;: &quot;f93e4ec0-e18d-463a-ad7c-358046d6321f&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;83.75&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;0f4f43e0-70f6-44c4-8091-411dc4c8ad8c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;ASIA&quot;,
      &quot;completed_orders&quot;: 86,
      &quot;incomplete_orders&quot;: 1050,
      &quot;p95_days&quot;: 83.75
    }
  },
  {
    &quot;fact_id&quot;: &quot;0701510b-b123-437e-822d-b82e2dd4c796&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;77.0&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;0f4f43e0-70f6-44c4-8091-411dc4c8ad8c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;EUROPE&quot;,
      &quot;completed_orders&quot;: 87,
      &quot;incomplete_orders&quot;: 1016,
      &quot;p95_days&quot;: 77.0
    }
  },
  {
    &quot;fact_id&quot;: &quot;6042a4ad-9aec-4e0c-9cf7-e107c02eefbc&quot;,
    &quot;metric_id&quot;: &quot;order_lead_time_p90&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;76.0&quot;,
    &quot;unit&quot;: &quot;days&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;0f4f43e0-70f6-44c4-8091-411dc4c8ad8c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;QUANTILE_CONT(last_receipt - o_orderdate, quantile) for completed orders&quot;,
    &quot;components&quot;: {
      &quot;region&quot;: &quot;MIDDLE EAST&quot;,
      &quot;completed_orders&quot;: 78,
      &quot;incomplete_orders&quot;: 1019,
      &quot;p95_days&quot;: 76.0
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;0f4f43e0-70f6-44c4-8091-411dc4c8ad8c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH geography_coverage AS (SELECT COUNT(DISTINCT o.o_orderkey) FILTER(WHERE r.r_name IS NULL) AS unmapped_orders FROM orders AS o LEFT JOIN customer AS c ON c.c_custkey = o.o_custkey LEFT JOIN nation AS n ON n.n_nationkey = c.c_nationkey LEFT JOIN region AS r ON r.r_regionkey = n.n_regionkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)), order_delivery AS (SELECT o.o_orderkey, r.r_name AS region, o.o_orderdate, COUNT(l.l_orderkey) AS line_count, COUNT(l.l_receiptdate) AS dated_line_count, MAX(l.l_receiptdate) AS last_receipt FROM orders AS o LEFT JOIN customer AS c ON c.c_custkey = o.o_custkey LEFT JOIN nation AS n ON n.n_nationkey = c.c_nationkey LEFT JOIN region AS r ON r.r_regionkey = n.n_regionkey LEFT JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY o.o_orderkey, r.r_name, o.o_orderdate), classified AS (SELECT o_orderkey, region, o_orderdate, line_count, dated_line_count, last_receipt, line_count &gt; 0 AND dated_line_count = line_count AND last_receipt &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) AS is_complete, line_count &gt; dated_line_count AS has_missing_receipt FROM order_delivery), regional AS (SELECT region, COUNT(*) FILTER(WHERE is_complete) AS completed_orders, COUNT(*) FILTER(WHERE NOT is_complete) AS incomplete_orders, COUNT(*) AS __total_orders, COUNT(*) FILTER(WHERE has_missing_receipt) AS __missing_receipt_orders, COUNT(*) FILTER(WHERE is_complete AND last_receipt &lt; o_orderdate) AS __negative_lead_time_orders, QUANTILE_CONT(last_receipt - o_orderdate, 0.95) FILTER(WHERE is_complete) AS quantile_days FROM classified GROUP BY region), result AS (SELECT region, completed_orders, incomplete_orders, ROUND(quantile_days, 4) AS p95_days, __total_orders, 0 AS __unmapped_geography_orders, __missing_receipt_orders, __negative_lead_time_orders FROM regional ORDER BY region) SELECT result.region, result.completed_orders, result.incomplete_orders, result.p95_days, result.__total_orders, result.__unmapped_geography_orders, result.__missing_receipt_orders, result.__negative_lead_time_orders, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS region, NULL AS completed_orders, NULL AS incomplete_orders, NULL AS p95_days, COALESCE((SELECT SUM(__total_orders) FROM regional), 0) AS __total_orders, COALESCE((SELECT unmapped_orders FROM geography_coverage), 0) AS __unmapped_geography_orders, COALESCE((SELECT SUM(__missing_receipt_orders) FROM regional), 0) AS __missing_receipt_orders, COALESCE((SELECT SUM(__negative_lead_time_orders) FROM regional), 0) AS __negative_lead_time_orders, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, region ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>

## P-BA28-B

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Đếm nhà cung cấp thực có trên lineitem trong kỳ. Kiểm tra có ít nhất một mã khác trong partsupp với ps_availqty &gt; 0. Trả lượng đặt và số nguồn thay thế còn hàng. Đổi ngưỡng lượng đặt cho single-source thành 125.

### Reviewer notes

(none)

### Actual answer

SKU 17091 có lượng đặt lớn nhất trong nhóm chỉ dùng một nhà cung cấp ở Q1/1996: 160.0 đơn vị; có 3 nguồn thay thế với lượng khả dụng dương. Khả dụng lấy từ snapshot; nguồn thay thế cần xác nhận điều kiện nhà cung cấp, công suất và hợp đồng.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;single_source_exposure&quot;,
  &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Q1/1996&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;part&quot;
  ],
  &quot;filters&quot;: [],
  &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
  &quot;coverage&quot;: {
    &quot;status&quot;: &quot;confirmed&quot;,
    &quot;cutoff_date&quot;: &quot;1998-07-31&quot;,
    &quot;is_complete_for_period&quot;: true,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;complete_months&quot;: [
      &quot;1996-01-01&quot;,
      &quot;1996-02-01&quot;,
      &quot;1996-03-01&quot;
    ],
    &quot;note&quot;: &quot;Độ phủ các tháng được xác nhận theo manifest của snapshot TPC-H golden đã đăng ký.&quot;
  },
  &quot;reference_turn_id&quot;: null,
  &quot;reference_evidence&quot;: null,
  &quot;history_start_date&quot;: null,
  &quot;as_of_date&quot;: null,
  &quot;lookback_days&quot;: null,
  &quot;min_orders&quot;: null,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 10,
  &quot;min_sample_size&quot;: null,
  &quot;discount_threshold_rate&quot;: null,
  &quot;discount_cap_rate&quot;: null,
  &quot;severe_lateness_days&quot;: null,
  &quot;completion_cutoff_date&quot;: null,
  &quot;quantile&quot;: null,
  &quot;min_ordered_quantity&quot;: &quot;125&quot;,
  &quot;min_available_quantity&quot;: null,
  &quot;min_eligible_suppliers&quot;: null,
  &quot;simulation_assumption&quot;: null
}
</pre>

### Result tables

<pre>
[
  {
    &quot;type&quot;: &quot;table&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;title&quot;: &quot;Kết quả Q1/1996&quot;,
    &quot;columns&quot;: [
      &quot;part_id&quot;,
      &quot;used_supplier&quot;,
      &quot;quarter_quantity&quot;,
      &quot;other_available_sources&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;part_id&quot;: 17091,
        &quot;used_supplier&quot;: 626,
        &quot;quarter_quantity&quot;: 160.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 6129,
        &quot;used_supplier&quot;: 642,
        &quot;quarter_quantity&quot;: 147.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 2973,
        &quot;used_supplier&quot;: 730,
        &quot;quarter_quantity&quot;: 139.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 9759,
        &quot;used_supplier&quot;: 537,
        &quot;quarter_quantity&quot;: 133.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 7983,
        &quot;used_supplier&quot;: 984,
        &quot;quarter_quantity&quot;: 128.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 12984,
        &quot;used_supplier&quot;: 509,
        &quot;quarter_quantity&quot;: 127.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 10465,
        &quot;used_supplier&quot;: 726,
        &quot;quarter_quantity&quot;: 125.0,
        &quot;other_available_sources&quot;: 3
      },
      {
        &quot;part_id&quot;: 16046,
        &quot;used_supplier&quot;: 47,
        &quot;quarter_quantity&quot;: 125.0,
        &quot;other_available_sources&quot;: 3
      }
    ],
    &quot;total_row_count&quot;: 8
  }
]
</pre>

### Verified facts

<pre>
[
  {
    &quot;fact_id&quot;: &quot;d03ff2ee-847e-4486-a434-e8cd3390551f&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;17091&quot;,
    &quot;value&quot;: &quot;160.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e8c1197-d4c3-45da-8d50-11fa504705d8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 17091,
      &quot;used_supplier&quot;: 626,
      &quot;quarter_quantity&quot;: 160.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;24ee7fd8-b1f3-4e8e-b4a4-c8b41473ae41&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;6129&quot;,
    &quot;value&quot;: &quot;147.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e8c1197-d4c3-45da-8d50-11fa504705d8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 6129,
      &quot;used_supplier&quot;: 642,
      &quot;quarter_quantity&quot;: 147.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;253f5a57-41c8-48fd-a24b-39f0e0b3e0b8&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;2973&quot;,
    &quot;value&quot;: &quot;139.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e8c1197-d4c3-45da-8d50-11fa504705d8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 2973,
      &quot;used_supplier&quot;: 730,
      &quot;quarter_quantity&quot;: 139.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;6903508a-0283-4859-99bb-c6276bd0ba42&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;9759&quot;,
    &quot;value&quot;: &quot;133.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e8c1197-d4c3-45da-8d50-11fa504705d8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 9759,
      &quot;used_supplier&quot;: 537,
      &quot;quarter_quantity&quot;: 133.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;fe85b0dc-b0b7-445b-a653-ec23854c0d6f&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;7983&quot;,
    &quot;value&quot;: &quot;128.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e8c1197-d4c3-45da-8d50-11fa504705d8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 7983,
      &quot;used_supplier&quot;: 984,
      &quot;quarter_quantity&quot;: 128.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;b2d52ce2-4257-425e-af8a-a0e94d2df9ac&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;12984&quot;,
    &quot;value&quot;: &quot;127.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e8c1197-d4c3-45da-8d50-11fa504705d8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 12984,
      &quot;used_supplier&quot;: 509,
      &quot;quarter_quantity&quot;: 127.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;dd75a6a4-fc7f-459f-94e1-018992931a3b&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;10465&quot;,
    &quot;value&quot;: &quot;125.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e8c1197-d4c3-45da-8d50-11fa504705d8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 10465,
      &quot;used_supplier&quot;: 726,
      &quot;quarter_quantity&quot;: 125.0,
      &quot;other_available_sources&quot;: 3
    }
  },
  {
    &quot;fact_id&quot;: &quot;3906ea86-4bdb-4c9a-9d05-64ed821b0463&quot;,
    &quot;metric_id&quot;: &quot;single_source_ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;part_id&quot;,
    &quot;dimension_value&quot;: &quot;16046&quot;,
    &quot;value&quot;: &quot;125.0&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;9e8c1197-d4c3-45da-8d50-11fa504705d8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_quantity) where COUNT(DISTINCT l_suppkey) = 1&quot;,
    &quot;components&quot;: {
      &quot;part_id&quot;: 16046,
      &quot;used_supplier&quot;: 47,
      &quot;quarter_quantity&quot;: 125.0,
      &quot;other_available_sources&quot;: 3
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;9e8c1197-d4c3-45da-8d50-11fa504705d8&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH used_sources AS (SELECT l.l_partkey AS part_id, MIN(l.l_suppkey) AS used_supplier, SUM(l.l_quantity) AS quarter_quantity FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY l.l_partkey HAVING COUNT(DISTINCT l.l_suppkey) = 1 AND SUM(l.l_quantity) &gt;= 125), alternatives AS (SELECT u.part_id, u.used_supplier, u.quarter_quantity, COUNT(DISTINCT p.ps_suppkey) AS other_available_sources FROM used_sources AS u LEFT JOIN partsupp AS p ON p.ps_partkey = u.part_id AND p.ps_suppkey &lt;&gt; u.used_supplier AND p.ps_availqty &gt; 0 GROUP BY u.part_id, u.used_supplier, u.quarter_quantity), result AS (SELECT part_id, used_supplier, quarter_quantity, other_available_sources, CAST(125 AS DECIMAL(18, 2)) AS __scope_min_ordered_quantity FROM alternatives WHERE other_available_sources &gt; 0 ORDER BY quarter_quantity DESC, part_id ASC LIMIT 10) SELECT result.part_id, result.used_supplier, result.quarter_quantity, result.other_available_sources, result.__scope_min_ordered_quantity, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS part_id, NULL AS used_supplier, NULL AS quarter_quantity, NULL AS other_available_sources, CAST(NULL AS DECIMAL(18, 3)) AS __scope_min_ordered_quantity, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, quarter_quantity DESC, part_id ASC LIMIT 1000&quot;
  }
]
</pre>

### Missing data and readiness

<pre>
{
  &quot;missing_parts&quot;: [],
  &quot;readiness_decision&quot;: null
}
</pre>
