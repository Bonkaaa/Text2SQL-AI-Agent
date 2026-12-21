# Business analytics manual review

Status: pending_review

Review the answer prose, scope, caveats, verified facts, and evidence for each case.

## BA24

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Lấy chênh giữa ngày đặt và ngày nhận muộn nhất của từng đơn. Tính p90 nội suy trên các đơn có mọi dòng được ghi nhận trước 01/04/1996, báo riêng số đơn nhận xong và số chưa xong theo khu vực khách hàng. p90 chỉ đại diện cho các đơn đã nhận xong.

### Reviewer notes

(none)

### Actual answer

Đến trước 1996-04-01, có 418 đơn hoàn tất và 5221 đơn chưa hoàn tất trong Q1/1996. P90.0 thời gian từ ngày đặt đến lần nhận cuối theo vùng: AFRICA: 73.0 ngày, AMERICA: 74.0 ngày, ASIA: 81.5 ngày, EUROPE: 76.4 ngày, MIDDLE EAST: 70.0 ngày.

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
    &quot;fact_id&quot;: &quot;b5d25b60-1232-4b73-b50c-10a15d1498e1&quot;,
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
    &quot;artifact_id&quot;: &quot;911ca1d4-265b-4775-9df7-422a429bfb5e&quot;,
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
    &quot;fact_id&quot;: &quot;91fa73f6-a644-44b3-b8a3-91d9d10d83f8&quot;,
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
    &quot;artifact_id&quot;: &quot;911ca1d4-265b-4775-9df7-422a429bfb5e&quot;,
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
    &quot;fact_id&quot;: &quot;8aa6a1ce-10d3-479f-b43f-58c2bdcf88a6&quot;,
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
    &quot;artifact_id&quot;: &quot;911ca1d4-265b-4775-9df7-422a429bfb5e&quot;,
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
    &quot;fact_id&quot;: &quot;020a9256-0355-4de9-b078-2c6057d8264a&quot;,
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
    &quot;artifact_id&quot;: &quot;911ca1d4-265b-4775-9df7-422a429bfb5e&quot;,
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
    &quot;fact_id&quot;: &quot;31b1c53e-1817-4260-8058-0ce9ffcf5c0c&quot;,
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
    &quot;artifact_id&quot;: &quot;911ca1d4-265b-4775-9df7-422a429bfb5e&quot;,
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
    &quot;artifact_id&quot;: &quot;911ca1d4-265b-4775-9df7-422a429bfb5e&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH order_delivery AS (SELECT o.o_orderkey, r.r_name AS region, o.o_orderdate, COUNT(l.l_orderkey) AS line_count, COUNT(l.l_receiptdate) AS dated_line_count, MAX(l.l_receiptdate) AS last_receipt FROM orders AS o JOIN customer AS c ON c.c_custkey = o.o_custkey JOIN nation AS n ON n.n_nationkey = c.c_nationkey JOIN region AS r ON r.r_regionkey = n.n_regionkey LEFT JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY o.o_orderkey, r.r_name, o.o_orderdate), classified AS (SELECT o_orderkey, region, o_orderdate, line_count, dated_line_count, last_receipt, line_count &gt; 0 AND dated_line_count = line_count AND last_receipt &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) AS is_complete, line_count &gt; dated_line_count AS has_missing_receipt FROM order_delivery), regional AS (SELECT region, COUNT(*) FILTER(WHERE is_complete) AS completed_orders, COUNT(*) FILTER(WHERE NOT is_complete) AS incomplete_orders, COUNT(*) AS __total_orders, COUNT(*) FILTER(WHERE has_missing_receipt) AS __missing_receipt_orders, COUNT(*) FILTER(WHERE is_complete AND last_receipt &lt; o_orderdate) AS __negative_lead_time_orders, QUANTILE_CONT(last_receipt - o_orderdate, 0.9) FILTER(WHERE is_complete) AS p90_days FROM classified GROUP BY region), result AS (SELECT region, completed_orders, incomplete_orders, ROUND(p90_days, 4) AS p90_days, __total_orders, __missing_receipt_orders, __negative_lead_time_orders FROM regional ORDER BY region) SELECT result.region, result.completed_orders, result.incomplete_orders, result.p90_days, result.__total_orders, result.__missing_receipt_orders, result.__negative_lead_time_orders, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS region, NULL AS completed_orders, NULL AS incomplete_orders, NULL AS p90_days, COALESCE((SELECT SUM(__total_orders) FROM regional), 0) AS __total_orders, COALESCE((SELECT SUM(__missing_receipt_orders) FROM regional), 0) AS __missing_receipt_orders, COALESCE((SELECT SUM(__negative_lead_time_orders) FROM regional), 0) AS __negative_lead_time_orders, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC LIMIT 1000&quot;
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

## BA29

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Tính ps_availqty × ps_supplycost cho từng cặp SKU–nhà cung cấp rồi nhóm theo khu vực của nhà cung cấp. Mẫu số là tổng giá trị cùng snapshot. Nêu đúng bản chất là lượng sẵn cung ứng, không suy diễn tồn kho nội bộ hay cuối kỳ.

### Reviewer notes

(none)

### Actual answer

Phase 7 result failed verification: Supplier-region values are not deterministically sorted.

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
