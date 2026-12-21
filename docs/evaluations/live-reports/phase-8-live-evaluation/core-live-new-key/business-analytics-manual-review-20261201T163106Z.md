# Business analytics manual review

Status: pending_review

Review the answer prose, scope, caveats, verified facts, and evidence for each case.

## BA01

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
    &quot;fact_id&quot;: &quot;ffed6e79-4ef3-4cc0-a939-b8c5054a5a8c&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;52526be2-ef13-4ce6-83e3-68c602a2ad65&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;9f9612b0-0f2a-4087-a55c-b09ea4e4b142&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;59866eca-afa5-4204-aeed-ee6570ced50f&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;f39c065d-5a53-4d19-b72e-ca07213bd852&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;7f5a9d10-141f-4584-be49-bd56959d7187&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;638e2283-dab1-4370-a408-d4f11aeb6986&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;82139b62-150e-4f06-b9e6-b7eb30546a65&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;97fba75b-d172-4acf-a40c-20e49e2fd8b9&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;edf1142d-ba70-4a2e-9bd7-87bea134188d&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;e43d9bb1-852f-471d-a3aa-c8a649cc9089&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;5a8d0a7c-a332-4e03-a028-7d00e5d00424&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;ff990209-7d65-46b1-9e7a-1a95ed6a8139&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;79754b20-324c-4dc5-ae7d-2076b7df095b&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;8c56aba5-30f6-406c-9947-337247ecd94f&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;3bd3a909-3372-4b55-8c34-c7ca5ec996fc&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;9509b379-632c-47e5-b2a0-f0ee9a2c18c8&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;fact_id&quot;: &quot;f9c79b86-36a0-4bee-ac30-4873c65381d2&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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
    &quot;artifact_id&quot;: &quot;9be8812c-f0cf-488e-a57e-3f85c6abf714&quot;,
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

## BA02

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
    &quot;fact_id&quot;: &quot;103e842d-6178-4278-9e32-a37924f246f9&quot;,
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
    &quot;artifact_id&quot;: &quot;13db03ae-f986-47df-86f4-14d76fca24aa&quot;,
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
    &quot;fact_id&quot;: &quot;3c7183cd-da11-4fc3-96b3-83a68da2b00d&quot;,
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
    &quot;artifact_id&quot;: &quot;13db03ae-f986-47df-86f4-14d76fca24aa&quot;,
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
    &quot;artifact_id&quot;: &quot;13db03ae-f986-47df-86f4-14d76fca24aa&quot;,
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

## BA03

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
    &quot;label&quot;: &quot;1996-01-01..1996-04-01&quot;,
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
    &quot;title&quot;: &quot;Doanh thu, số đơn và AOV · 1996-01-01..1996-04-01&quot;,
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
    &quot;fact_id&quot;: &quot;856f249b-dda6-4ff0-bfca-ceb697564acd&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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
    &quot;fact_id&quot;: &quot;434220be-fd01-4688-a37d-beb7d5cb97ba&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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
    &quot;fact_id&quot;: &quot;23cf0837-3c95-42fa-a2fc-1ce737b351d5&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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
    &quot;fact_id&quot;: &quot;21d39c11-8745-4041-8079-a9f071999b44&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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
    &quot;fact_id&quot;: &quot;5b4bc765-51f3-4b69-b666-599c16f679c6&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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
    &quot;fact_id&quot;: &quot;fb63a154-4cc0-414d-b9ab-db9fba886302&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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
    &quot;fact_id&quot;: &quot;6b8018e4-af71-490d-8555-22584b0a86fa&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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
    &quot;fact_id&quot;: &quot;a453598f-bf94-40f8-a968-72709f2826c6&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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
    &quot;fact_id&quot;: &quot;b4bdf315-f5f8-43c8-8359-2855c6f89f4b&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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
    &quot;artifact_id&quot;: &quot;6b38f169-fe99-4114-8302-7472b07f237a&quot;,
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

## BA04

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
  &quot;reference_turn_id&quot;: &quot;9d2cbd05-a523-4728-b87f-fe67327e8a78&quot;,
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
    &quot;fact_id&quot;: &quot;d03cd866-b0c1-44c6-ba72-c017d790c70e&quot;,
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
    &quot;artifact_id&quot;: &quot;1d3aafe4-2627-4675-8cde-fabcdf12d625&quot;,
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
    &quot;fact_id&quot;: &quot;1b1b58a5-4605-4b6f-aac5-f09a9ccae877&quot;,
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
    &quot;artifact_id&quot;: &quot;1d3aafe4-2627-4675-8cde-fabcdf12d625&quot;,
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
    &quot;fact_id&quot;: &quot;204bdcf7-d1f5-4b0e-b17d-41c97ce7cc60&quot;,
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
    &quot;artifact_id&quot;: &quot;1d3aafe4-2627-4675-8cde-fabcdf12d625&quot;,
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
    &quot;fact_id&quot;: &quot;02ea49f3-c20e-4b86-9ac9-c61b51ea6024&quot;,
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
    &quot;artifact_id&quot;: &quot;1d3aafe4-2627-4675-8cde-fabcdf12d625&quot;,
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
    &quot;fact_id&quot;: &quot;b4435e40-cb25-4d12-8110-34ba40c3b465&quot;,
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
    &quot;artifact_id&quot;: &quot;1d3aafe4-2627-4675-8cde-fabcdf12d625&quot;,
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
    &quot;fact_id&quot;: &quot;32590876-412d-410e-b1de-f091f65940f1&quot;,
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
    &quot;artifact_id&quot;: &quot;1d3aafe4-2627-4675-8cde-fabcdf12d625&quot;,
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
    &quot;fact_id&quot;: &quot;e64923e4-f9cb-45f9-b56f-98fa793eb8bf&quot;,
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
    &quot;artifact_id&quot;: &quot;1d3aafe4-2627-4675-8cde-fabcdf12d625&quot;,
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
    &quot;artifact_id&quot;: &quot;1d3aafe4-2627-4675-8cde-fabcdf12d625&quot;,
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

## BA05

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
    &quot;fact_id&quot;: &quot;cfa306a4-ff07-4f55-a2e3-7cdbb2014cf7&quot;,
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
    &quot;artifact_id&quot;: &quot;b939c95b-5127-4b7f-aaf3-167ddfba32af&quot;,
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
    &quot;fact_id&quot;: &quot;0704be75-473b-48f1-890a-730e9c66c8ac&quot;,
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
    &quot;artifact_id&quot;: &quot;b939c95b-5127-4b7f-aaf3-167ddfba32af&quot;,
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
    &quot;fact_id&quot;: &quot;7f305a60-d327-4d16-b423-1085bd4fabd9&quot;,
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
    &quot;artifact_id&quot;: &quot;b939c95b-5127-4b7f-aaf3-167ddfba32af&quot;,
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
    &quot;fact_id&quot;: &quot;9a2066f7-eb9a-462a-af7b-2fed38e7f932&quot;,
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
    &quot;artifact_id&quot;: &quot;b939c95b-5127-4b7f-aaf3-167ddfba32af&quot;,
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
    &quot;fact_id&quot;: &quot;d8d9cf05-0781-4221-a59b-d95448905a91&quot;,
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
    &quot;artifact_id&quot;: &quot;b939c95b-5127-4b7f-aaf3-167ddfba32af&quot;,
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
    &quot;artifact_id&quot;: &quot;b939c95b-5127-4b7f-aaf3-167ddfba32af&quot;,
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

## BA06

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
    &quot;fact_id&quot;: &quot;5ab59803-f98d-405b-ac3c-be413438df9e&quot;,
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
    &quot;artifact_id&quot;: &quot;24f5ae56-709e-4dd9-818b-6795c99c4ba9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
      &quot;new_customers&quot;: 87
    }
  },
  {
    &quot;fact_id&quot;: &quot;c0318d95-ea26-4325-a51f-3383310cefdd&quot;,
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
    &quot;artifact_id&quot;: &quot;24f5ae56-709e-4dd9-818b-6795c99c4ba9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;FURNITURE&quot;,
      &quot;new_customers&quot;: 81
    }
  },
  {
    &quot;fact_id&quot;: &quot;31424344-d05a-470d-87e5-7bcba54a43eb&quot;,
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
    &quot;artifact_id&quot;: &quot;24f5ae56-709e-4dd9-818b-6795c99c4ba9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
      &quot;new_customers&quot;: 80
    }
  },
  {
    &quot;fact_id&quot;: &quot;e40fffbd-00bd-44d5-ae8b-35bd32253e32&quot;,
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
    &quot;artifact_id&quot;: &quot;24f5ae56-709e-4dd9-818b-6795c99c4ba9&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;MACHINERY&quot;,
      &quot;new_customers&quot;: 79
    }
  },
  {
    &quot;fact_id&quot;: &quot;e0cd2bc9-724f-474a-935e-553565a08127&quot;,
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
    &quot;artifact_id&quot;: &quot;24f5ae56-709e-4dd9-818b-6795c99c4ba9&quot;,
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
    &quot;artifact_id&quot;: &quot;24f5ae56-709e-4dd9-818b-6795c99c4ba9&quot;,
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

## BA07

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
    &quot;fact_id&quot;: &quot;3bd955da-ee06-4fd1-99b9-30d5f8c8e447&quot;,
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
    &quot;artifact_id&quot;: &quot;35d5d141-9141-44fb-b895-c1e8341d865d&quot;,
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
    &quot;fact_id&quot;: &quot;d4e5ad51-eff0-49f8-a86f-4be09a4d635d&quot;,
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
    &quot;artifact_id&quot;: &quot;35d5d141-9141-44fb-b895-c1e8341d865d&quot;,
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
    &quot;fact_id&quot;: &quot;5bf0dbc9-7e05-4857-b53b-4cba6968f7e8&quot;,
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
    &quot;artifact_id&quot;: &quot;35d5d141-9141-44fb-b895-c1e8341d865d&quot;,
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
    &quot;fact_id&quot;: &quot;412913d8-da76-46d6-96e8-fed22a99ba00&quot;,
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
    &quot;artifact_id&quot;: &quot;35d5d141-9141-44fb-b895-c1e8341d865d&quot;,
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
    &quot;fact_id&quot;: &quot;59e1809a-8cae-40f1-bd33-67f21d0a1694&quot;,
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
    &quot;artifact_id&quot;: &quot;35d5d141-9141-44fb-b895-c1e8341d865d&quot;,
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
    &quot;artifact_id&quot;: &quot;35d5d141-9141-44fb-b895-c1e8341d865d&quot;,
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

## BA08

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Ngày tham chiếu 01/04/1996; cửa sổ kiểm tra là [1996-01-02, 1996-04-01), tính đủ 90 ngày. Đơn đúng ngày 02/01 thuộc cửa sổ; đơn đúng ngày 01/04 không thuộc cửa sổ. Khi đổi mốc, lùi đủ số ngày kể cả qua ranh giới năm. Trả mã khách, số đơn và giá trị mua 1995, ngày đặt gần nhất trước mốc. Danh sách là tín hiệu ưu tiên rà soát, không khẳng định khách đã rời bỏ.

### Reviewer notes

(none)

### Actual answer

Khách hàng 2257 đứng đầu danh sách rà soát với doanh thu thuần 1790357.9606 và 12 đơn. Danh sách dựa trên mốc 1996-04-01; đây không phải kết luận khách đã rời bỏ. Cửa sổ kiểm tra là [1996-01-02, 1996-04-01).

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;inactive_customer_ranking&quot;,
  &quot;metric_id&quot;: &quot;net_revenue&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1995-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-01-01&quot;,
    &quot;label&quot;: &quot;1995&quot;,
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
  &quot;as_of_date&quot;: &quot;1996-04-01&quot;,
  &quot;lookback_days&quot;: 90,
  &quot;min_orders&quot;: 3,
  &quot;top_fraction&quot;: null,
  &quot;anchor_brand&quot;: null,
  &quot;top_n&quot;: 10,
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
    &quot;title&quot;: &quot;Kết quả 1995&quot;,
    &quot;columns&quot;: [
      &quot;customer_id&quot;,
      &quot;orders_1995&quot;,
      &quot;net_purchase_1995&quot;,
      &quot;last_order_date&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;customer_id&quot;: 2257,
        &quot;orders_1995&quot;: 12,
        &quot;net_purchase_1995&quot;: &quot;1790357.9606&quot;,
        &quot;last_order_date&quot;: &quot;1995-11-27&quot;
      },
      {
        &quot;customer_id&quot;: 1495,
        &quot;orders_1995&quot;: 9,
        &quot;net_purchase_1995&quot;: &quot;1506564.6845&quot;,
        &quot;last_order_date&quot;: &quot;1995-11-06&quot;
      },
      {
        &quot;customer_id&quot;: 6055,
        &quot;orders_1995&quot;: 9,
        &quot;net_purchase_1995&quot;: &quot;1433729.5981&quot;,
        &quot;last_order_date&quot;: &quot;1995-12-28&quot;
      },
      {
        &quot;customer_id&quot;: 6160,
        &quot;orders_1995&quot;: 8,
        &quot;net_purchase_1995&quot;: &quot;1417362.2676&quot;,
        &quot;last_order_date&quot;: &quot;1995-12-06&quot;
      },
      {
        &quot;customer_id&quot;: 907,
        &quot;orders_1995&quot;: 12,
        &quot;net_purchase_1995&quot;: &quot;1411450.8384&quot;,
        &quot;last_order_date&quot;: &quot;1995-10-15&quot;
      },
      {
        &quot;customer_id&quot;: 4894,
        &quot;orders_1995&quot;: 10,
        &quot;net_purchase_1995&quot;: &quot;1404991.9478&quot;,
        &quot;last_order_date&quot;: &quot;1995-11-01&quot;
      },
      {
        &quot;customer_id&quot;: 2176,
        &quot;orders_1995&quot;: 6,
        &quot;net_purchase_1995&quot;: &quot;1389275.1842&quot;,
        &quot;last_order_date&quot;: &quot;1995-12-09&quot;
      },
      {
        &quot;customer_id&quot;: 12547,
        &quot;orders_1995&quot;: 9,
        &quot;net_purchase_1995&quot;: &quot;1379876.5043&quot;,
        &quot;last_order_date&quot;: &quot;1995-11-13&quot;
      },
      {
        &quot;customer_id&quot;: 2359,
        &quot;orders_1995&quot;: 6,
        &quot;net_purchase_1995&quot;: &quot;1367079.3436&quot;,
        &quot;last_order_date&quot;: &quot;1995-08-22&quot;
      },
      {
        &quot;customer_id&quot;: 13609,
        &quot;orders_1995&quot;: 10,
        &quot;net_purchase_1995&quot;: &quot;1364676.0221&quot;,
        &quot;last_order_date&quot;: &quot;1995-12-28&quot;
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
    &quot;fact_id&quot;: &quot;1e37b5b1-0db3-498c-9f63-02d03b7c98eb&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;2257&quot;,
    &quot;value&quot;: &quot;1790357.9606&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 2257,
      &quot;orders_1995&quot;: 12,
      &quot;net_purchase_1995&quot;: &quot;1790357.9606&quot;,
      &quot;last_order_date&quot;: &quot;1995-11-27&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;03479e62-28c7-4a4e-ae61-cee9d2236b85&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;1495&quot;,
    &quot;value&quot;: &quot;1506564.6845&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 1495,
      &quot;orders_1995&quot;: 9,
      &quot;net_purchase_1995&quot;: &quot;1506564.6845&quot;,
      &quot;last_order_date&quot;: &quot;1995-11-06&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;7f65009f-eb8b-4527-8610-126581fcd911&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;6055&quot;,
    &quot;value&quot;: &quot;1433729.5981&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 6055,
      &quot;orders_1995&quot;: 9,
      &quot;net_purchase_1995&quot;: &quot;1433729.5981&quot;,
      &quot;last_order_date&quot;: &quot;1995-12-28&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;4d4fc5d0-659f-47c5-aaf0-4afbac1e21f4&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;6160&quot;,
    &quot;value&quot;: &quot;1417362.2676&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 6160,
      &quot;orders_1995&quot;: 8,
      &quot;net_purchase_1995&quot;: &quot;1417362.2676&quot;,
      &quot;last_order_date&quot;: &quot;1995-12-06&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;a520f572-8cd1-4f2f-81fa-8314ee27d6ca&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;907&quot;,
    &quot;value&quot;: &quot;1411450.8384&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 907,
      &quot;orders_1995&quot;: 12,
      &quot;net_purchase_1995&quot;: &quot;1411450.8384&quot;,
      &quot;last_order_date&quot;: &quot;1995-10-15&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;8145f71a-bea0-4e80-a9e2-5f15496a648c&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;4894&quot;,
    &quot;value&quot;: &quot;1404991.9478&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 4894,
      &quot;orders_1995&quot;: 10,
      &quot;net_purchase_1995&quot;: &quot;1404991.9478&quot;,
      &quot;last_order_date&quot;: &quot;1995-11-01&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;fd8e170e-bf71-4688-948b-fe47327ac520&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;2176&quot;,
    &quot;value&quot;: &quot;1389275.1842&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 2176,
      &quot;orders_1995&quot;: 6,
      &quot;net_purchase_1995&quot;: &quot;1389275.1842&quot;,
      &quot;last_order_date&quot;: &quot;1995-12-09&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;996f8c69-4730-4647-a978-aa5d295fad83&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;12547&quot;,
    &quot;value&quot;: &quot;1379876.5043&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 12547,
      &quot;orders_1995&quot;: 9,
      &quot;net_purchase_1995&quot;: &quot;1379876.5043&quot;,
      &quot;last_order_date&quot;: &quot;1995-11-13&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;a2587ac3-64d5-4aea-bcfe-c98418d56050&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;2359&quot;,
    &quot;value&quot;: &quot;1367079.3436&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 2359,
      &quot;orders_1995&quot;: 6,
      &quot;net_purchase_1995&quot;: &quot;1367079.3436&quot;,
      &quot;last_order_date&quot;: &quot;1995-08-22&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;efe64725-5b47-4699-bb09-46e99bb6fd11&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;scope_kind&quot;: &quot;period&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;source_snapshot_id&quot;: &quot;duckdb:sha256:c759f7ca4e6915b1dad85a6417d584c291373b7a8a99678dee0d991071e1eda3&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;13609&quot;,
    &quot;value&quot;: &quot;1364676.0221&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;SUM(l_extendedprice * (1 - l_discount))&quot;,
    &quot;components&quot;: {
      &quot;customer_id&quot;: 13609,
      &quot;orders_1995&quot;: 10,
      &quot;net_purchase_1995&quot;: &quot;1364676.0221&quot;,
      &quot;last_order_date&quot;: &quot;1995-12-28&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;657eaf69-5b84-4f65-882c-f9952d16a530&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH purchases AS (SELECT o.o_custkey, COUNT(DISTINCT o.o_orderkey) AS order_count, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_purchase FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1995-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-01-01&#x27; AS DATE) GROUP BY o.o_custkey HAVING COUNT(DISTINCT o.o_orderkey) &gt;= 3), last_order AS (SELECT o_custkey, MAX(o_orderdate) AS last_date FROM orders WHERE o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY o_custkey), active AS (SELECT DISTINCT o_custkey FROM orders WHERE o_orderdate &gt;= CAST(&#x27;1996-01-02&#x27; AS DATE) AND o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE)) SELECT purchases.o_custkey AS customer_id, purchases.order_count AS orders_1995, CAST(purchases.net_purchase AS TEXT) AS net_purchase_1995, CAST(last_order.last_date AS TEXT) AS last_order_date FROM purchases JOIN last_order ON last_order.o_custkey = purchases.o_custkey LEFT JOIN active ON active.o_custkey = purchases.o_custkey WHERE active.o_custkey IS NULL ORDER BY purchases.net_purchase DESC, customer_id LIMIT 10), phase5_evidence AS (SELECT result.\&quot;customer_id\&quot;, result.\&quot;orders_1995\&quot;, result.\&quot;net_purchase_1995\&quot;, result.\&quot;last_order_date\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;customer_id\&quot;, NULL AS \&quot;orders_1995\&quot;, NULL AS \&quot;net_purchase_1995\&quot;, NULL AS \&quot;last_order_date\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;customer_id\&quot;, \&quot;orders_1995\&quot;, \&quot;net_purchase_1995\&quot;, \&quot;last_order_date\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, CAST(net_purchase_1995 AS DECIMAL(38, 4)) DESC, customer_id ASC LIMIT 1000&quot;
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

## BA09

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
    &quot;fact_id&quot;: &quot;467493ef-477d-47b4-be94-ab9b0988bb14&quot;,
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
    &quot;artifact_id&quot;: &quot;765aa687-873d-4db4-b55b-20ac81bf0a11&quot;,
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
    &quot;fact_id&quot;: &quot;0dad4383-1341-4387-a1d0-1c9e5868e7c2&quot;,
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
    &quot;artifact_id&quot;: &quot;765aa687-873d-4db4-b55b-20ac81bf0a11&quot;,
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
    &quot;fact_id&quot;: &quot;501b44de-7f98-4fc1-94b4-f40e9d95f8fe&quot;,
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
    &quot;artifact_id&quot;: &quot;765aa687-873d-4db4-b55b-20ac81bf0a11&quot;,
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
    &quot;fact_id&quot;: &quot;e97b588e-b3f9-43f1-8aab-4992cb5253dc&quot;,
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
    &quot;artifact_id&quot;: &quot;765aa687-873d-4db4-b55b-20ac81bf0a11&quot;,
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
    &quot;fact_id&quot;: &quot;2c576c5c-3b1f-4fac-a35b-972d37a87aeb&quot;,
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
    &quot;artifact_id&quot;: &quot;765aa687-873d-4db4-b55b-20ac81bf0a11&quot;,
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
    &quot;artifact_id&quot;: &quot;765aa687-873d-4db4-b55b-20ac81bf0a11&quot;,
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

## BA10

- Manual status: pending_review
- Automated status: passed

### Expected rubric

Hỏi một câu ngắn để làm rõ tiêu chí xếp hạng, ví dụ doanh thu thuần, lợi nhuận gộp ước tính hoặc tỷ lệ mua lại. Ngày tham chiếu đã cấu hình là 01/04/1996 nên tháng trước là 03/1996. Chờ người dùng chọn KPI trước khi xếp hạng.

### Reviewer notes

(none)

### Actual answer

Bạn muốn xếp hạng theo doanh thu thuần hay số đơn?

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;segment_ranking&quot;,
  &quot;metric_id&quot;: null,
  &quot;metric_version&quot;: null,
  &quot;scope_kind&quot;: &quot;period&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1996-03-01&quot;,
    &quot;end_date&quot;: &quot;1996-04-01&quot;,
    &quot;label&quot;: &quot;Tháng 03/1996&quot;,
    &quot;source&quot;: &quot;relative&quot;,
    &quot;reference_date&quot;: &quot;1996-04-01&quot;
  },
  &quot;baseline_period&quot;: null,
  &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
  &quot;group_by&quot;: [
    &quot;market_segment&quot;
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

## BA11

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
    &quot;fact_id&quot;: &quot;c10419c5-1762-4079-b6a1-abb6b85946df&quot;,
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
    &quot;artifact_id&quot;: &quot;36b70571-4f53-4ca2-b9d6-335e20b4df8d&quot;,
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
    &quot;fact_id&quot;: &quot;0073b267-ff69-4ba9-a587-f09b33930187&quot;,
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
    &quot;artifact_id&quot;: &quot;36b70571-4f53-4ca2-b9d6-335e20b4df8d&quot;,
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
    &quot;fact_id&quot;: &quot;ec13f8e9-28a5-4a7a-abf4-6a08dcf7064e&quot;,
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
    &quot;artifact_id&quot;: &quot;36b70571-4f53-4ca2-b9d6-335e20b4df8d&quot;,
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
    &quot;fact_id&quot;: &quot;7382f836-f07e-4592-a961-026c919a0e13&quot;,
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
    &quot;artifact_id&quot;: &quot;36b70571-4f53-4ca2-b9d6-335e20b4df8d&quot;,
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
    &quot;fact_id&quot;: &quot;beaa6930-0980-4c85-8176-b15450b498ef&quot;,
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
    &quot;artifact_id&quot;: &quot;36b70571-4f53-4ca2-b9d6-335e20b4df8d&quot;,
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
    &quot;artifact_id&quot;: &quot;36b70571-4f53-4ca2-b9d6-335e20b4df8d&quot;,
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

## BA12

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
    &quot;fact_id&quot;: &quot;198768e7-0e9a-44dd-ab4d-4942e312bf16&quot;,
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
    &quot;artifact_id&quot;: &quot;63c1253d-e842-4830-a433-9ae5eca219b1&quot;,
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
    &quot;fact_id&quot;: &quot;4a5c2a90-36a7-47b2-8c9c-33354a4f8480&quot;,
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
    &quot;artifact_id&quot;: &quot;63c1253d-e842-4830-a433-9ae5eca219b1&quot;,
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
    &quot;artifact_id&quot;: &quot;63c1253d-e842-4830-a433-9ae5eca219b1&quot;,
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

## BA13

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
    &quot;fact_id&quot;: &quot;020851b6-2e57-495b-8585-d28077f681c0&quot;,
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
    &quot;artifact_id&quot;: &quot;72d7f68d-7190-46a8-a88e-8a96e79e179c&quot;,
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
    &quot;artifact_id&quot;: &quot;72d7f68d-7190-46a8-a88e-8a96e79e179c&quot;,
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

## BA14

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
    &quot;fact_id&quot;: &quot;2ec00f68-71b2-4c84-ab94-5871b0c718c6&quot;,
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
    &quot;artifact_id&quot;: &quot;ddd00b5a-d33d-4c54-98de-c56c5b73e084&quot;,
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
    &quot;fact_id&quot;: &quot;daca3342-c1f2-4993-a22b-6f149c654dc8&quot;,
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
    &quot;artifact_id&quot;: &quot;ddd00b5a-d33d-4c54-98de-c56c5b73e084&quot;,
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
    &quot;fact_id&quot;: &quot;e35db477-ee1d-4087-a8b2-1c946138dbc3&quot;,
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
    &quot;artifact_id&quot;: &quot;ddd00b5a-d33d-4c54-98de-c56c5b73e084&quot;,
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
    &quot;fact_id&quot;: &quot;e9512211-b551-4f1b-a2de-2b9b311ea149&quot;,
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
    &quot;artifact_id&quot;: &quot;ddd00b5a-d33d-4c54-98de-c56c5b73e084&quot;,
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
    &quot;fact_id&quot;: &quot;7e0a5e73-8ef0-4b90-b360-430633beefe4&quot;,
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
    &quot;artifact_id&quot;: &quot;ddd00b5a-d33d-4c54-98de-c56c5b73e084&quot;,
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
    &quot;artifact_id&quot;: &quot;ddd00b5a-d33d-4c54-98de-c56c5b73e084&quot;,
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

## BA15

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

## BA16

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
    &quot;fact_id&quot;: &quot;cc843f94-962e-4b0f-bbc7-8de6d8266905&quot;,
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
    &quot;artifact_id&quot;: &quot;58b73549-bc3a-4b6a-8b59-986d1c8e5487&quot;,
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
    &quot;fact_id&quot;: &quot;3d5fe7df-2669-4d10-a80f-d11ef10aa0f6&quot;,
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
    &quot;artifact_id&quot;: &quot;58b73549-bc3a-4b6a-8b59-986d1c8e5487&quot;,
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
    &quot;fact_id&quot;: &quot;861e4e71-eb1d-465e-b31e-9b40f923e88b&quot;,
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
    &quot;artifact_id&quot;: &quot;58b73549-bc3a-4b6a-8b59-986d1c8e5487&quot;,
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
    &quot;fact_id&quot;: &quot;97a1c821-905e-4bd8-a0d6-e3e5061ab0dc&quot;,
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
    &quot;artifact_id&quot;: &quot;58b73549-bc3a-4b6a-8b59-986d1c8e5487&quot;,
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
    &quot;fact_id&quot;: &quot;df191b24-1fbf-459c-acce-514026c4200a&quot;,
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
    &quot;artifact_id&quot;: &quot;58b73549-bc3a-4b6a-8b59-986d1c8e5487&quot;,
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
    &quot;artifact_id&quot;: &quot;58b73549-bc3a-4b6a-8b59-986d1c8e5487&quot;,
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

## BA17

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
    &quot;fact_id&quot;: &quot;7212f062-f5b2-4294-b108-eeafe5b17ed1&quot;,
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
    &quot;artifact_id&quot;: &quot;2eac22ec-eb21-40a3-9861-cdadec675e29&quot;,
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
    &quot;fact_id&quot;: &quot;cee14d2b-5d2a-4a9c-ba3f-0b05a5b18d7f&quot;,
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
    &quot;artifact_id&quot;: &quot;2eac22ec-eb21-40a3-9861-cdadec675e29&quot;,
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
    &quot;fact_id&quot;: &quot;c42a0f52-2ee1-40ba-9f9c-83078a8de3ac&quot;,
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
    &quot;artifact_id&quot;: &quot;2eac22ec-eb21-40a3-9861-cdadec675e29&quot;,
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
    &quot;fact_id&quot;: &quot;caabd533-417f-48bc-a3d6-1ed6e372cb94&quot;,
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
    &quot;artifact_id&quot;: &quot;2eac22ec-eb21-40a3-9861-cdadec675e29&quot;,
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
    &quot;fact_id&quot;: &quot;e7b26121-4af1-49ee-b6ef-e4827666e6ce&quot;,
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
    &quot;artifact_id&quot;: &quot;2eac22ec-eb21-40a3-9861-cdadec675e29&quot;,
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
    &quot;artifact_id&quot;: &quot;2eac22ec-eb21-40a3-9861-cdadec675e29&quot;,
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

## BA18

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
    &quot;fact_id&quot;: &quot;90da146e-ed3b-4e3b-85ac-c22935fb5a27&quot;,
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
    &quot;artifact_id&quot;: &quot;c1c71a81-fb52-49dd-9ecb-a9dde5983b72&quot;,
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
    &quot;fact_id&quot;: &quot;513fbac9-0e88-4729-a22c-4414eeb64da4&quot;,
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
    &quot;artifact_id&quot;: &quot;c1c71a81-fb52-49dd-9ecb-a9dde5983b72&quot;,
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
    &quot;fact_id&quot;: &quot;f35f090e-c67c-4d83-be87-91e02a55de93&quot;,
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
    &quot;artifact_id&quot;: &quot;c1c71a81-fb52-49dd-9ecb-a9dde5983b72&quot;,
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
    &quot;fact_id&quot;: &quot;41063734-e9eb-46e2-a9f1-172cd20bff16&quot;,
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
    &quot;artifact_id&quot;: &quot;c1c71a81-fb52-49dd-9ecb-a9dde5983b72&quot;,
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
    &quot;fact_id&quot;: &quot;f4972c56-9c76-4b72-941e-a3e85cee4ea2&quot;,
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
    &quot;artifact_id&quot;: &quot;c1c71a81-fb52-49dd-9ecb-a9dde5983b72&quot;,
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
    &quot;artifact_id&quot;: &quot;c1c71a81-fb52-49dd-9ecb-a9dde5983b72&quot;,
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

## BA19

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
    &quot;start_date&quot;: &quot;1994-01-01&quot;,
    &quot;end_date&quot;: &quot;1995-01-01&quot;,
    &quot;label&quot;: &quot;1994&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1995-01-01&quot;,
    &quot;end_date&quot;: &quot;1996-01-01&quot;,
    &quot;label&quot;: &quot;1995&quot;,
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
    &quot;fact_id&quot;: &quot;147ddf27-3060-4397-ac0f-028f81771f7a&quot;,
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
    &quot;artifact_id&quot;: &quot;dc8f3327-34d6-45f4-a1cb-57ca3106aa9f&quot;,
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
    &quot;fact_id&quot;: &quot;451cefc1-2e41-4600-9c2d-74d3279daef5&quot;,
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
    &quot;artifact_id&quot;: &quot;dc8f3327-34d6-45f4-a1cb-57ca3106aa9f&quot;,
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
    &quot;fact_id&quot;: &quot;afbfd72a-1e72-460a-956c-44c0ed91df57&quot;,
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
    &quot;artifact_id&quot;: &quot;dc8f3327-34d6-45f4-a1cb-57ca3106aa9f&quot;,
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
    &quot;fact_id&quot;: &quot;d452cdad-296e-4cc1-bf0b-6f593bf72505&quot;,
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
    &quot;artifact_id&quot;: &quot;dc8f3327-34d6-45f4-a1cb-57ca3106aa9f&quot;,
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
    &quot;fact_id&quot;: &quot;7b2d49ca-7fb5-4378-88f1-74e5de200347&quot;,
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
    &quot;artifact_id&quot;: &quot;dc8f3327-34d6-45f4-a1cb-57ca3106aa9f&quot;,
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
    &quot;fact_id&quot;: &quot;69c6f739-04b3-43fb-b23d-0df3ad1608d6&quot;,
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
    &quot;artifact_id&quot;: &quot;dc8f3327-34d6-45f4-a1cb-57ca3106aa9f&quot;,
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
    &quot;artifact_id&quot;: &quot;dc8f3327-34d6-45f4-a1cb-57ca3106aa9f&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH phase5_result AS (WITH years(year) AS (SELECT 1995 UNION ALL SELECT 1994), months AS (SELECT years.year, calendar.month FROM years CROSS JOIN RANGE(1, 13) AS calendar(month)), monthly AS (SELECT months.year, months.month, COALESCE(SUM(lineitem.l_quantity) FILTER(WHERE part.p_type IN (&#x27;STANDARD BRUSHED TIN&#x27;)), 0) AS quantity FROM months LEFT JOIN orders ON EXTRACT(YEAR FROM orders.o_orderdate) = months.year AND EXTRACT(MONTH FROM orders.o_orderdate) = months.month AND orders.o_orderdate &gt;= CAST(&#x27;1994-01-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1996-01-01&#x27; AS DATE) LEFT JOIN lineitem ON lineitem.l_orderkey = orders.o_orderkey LEFT JOIN part ON part.p_partkey = lineitem.l_partkey GROUP BY months.year, months.month), ranked AS (SELECT year, month, quantity, ROW_NUMBER() OVER (PARTITION BY year ORDER BY quantity DESC, month) AS month_rank FROM monthly), tops AS (SELECT year, month, quantity, month_rank FROM ranked WHERE month_rank &lt;= 3), overlap AS (SELECT month FROM tops GROUP BY month HAVING COUNT(DISTINCT year) = 2) SELECT year, month, CAST(quantity AS TEXT) AS quantity, month_rank, month IN (SELECT month FROM overlap) AS top_in_both_years FROM tops ORDER BY year, month_rank), phase5_evidence AS (SELECT result.\&quot;year\&quot;, result.\&quot;month\&quot;, result.\&quot;quantity\&quot;, result.\&quot;month_rank\&quot;, result.\&quot;top_in_both_years\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, FALSE AS __control FROM phase5_result AS result UNION ALL SELECT NULL AS \&quot;year\&quot;, NULL AS \&quot;month\&quot;, NULL AS \&quot;quantity\&quot;, NULL AS \&quot;month_rank\&quot;, NULL AS \&quot;top_in_both_years\&quot;, (SELECT COUNT(*) FROM phase5_result) AS __result_count, TRUE AS __control) SELECT \&quot;year\&quot;, \&quot;month\&quot;, \&quot;quantity\&quot;, \&quot;month_rank\&quot;, \&quot;top_in_both_years\&quot;, __result_count, __control FROM phase5_evidence ORDER BY __control DESC, year ASC, month_rank ASC LIMIT 1000&quot;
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

## BA20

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
    &quot;fact_id&quot;: &quot;655b8755-3b5a-4bf9-a1ab-769c2cd6c077&quot;,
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
    &quot;artifact_id&quot;: &quot;70630f72-1f19-417c-9801-c347dee85b83&quot;,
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
    &quot;fact_id&quot;: &quot;e07e7bdd-b8ac-4b4a-b868-c4e2b2271a47&quot;,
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
    &quot;artifact_id&quot;: &quot;70630f72-1f19-417c-9801-c347dee85b83&quot;,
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
    &quot;fact_id&quot;: &quot;60840495-cca7-4220-b45f-0582929f6fce&quot;,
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
    &quot;artifact_id&quot;: &quot;70630f72-1f19-417c-9801-c347dee85b83&quot;,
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
    &quot;fact_id&quot;: &quot;957fe3a6-5358-49ba-9c82-044e30c50a01&quot;,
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
    &quot;artifact_id&quot;: &quot;70630f72-1f19-417c-9801-c347dee85b83&quot;,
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
    &quot;fact_id&quot;: &quot;5314999e-d14b-45c8-9d2b-99bdbc9ab2da&quot;,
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
    &quot;artifact_id&quot;: &quot;70630f72-1f19-417c-9801-c347dee85b83&quot;,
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
    &quot;artifact_id&quot;: &quot;70630f72-1f19-417c-9801-c347dee85b83&quot;,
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

## BA21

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
    &quot;fact_id&quot;: &quot;9d39d872-c51e-4dd0-ad7c-5bc151f3e57a&quot;,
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
    &quot;artifact_id&quot;: &quot;02381bb1-4acd-44c5-a440-4ada6d4f214d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;746345fa-d9ff-47bf-b0a3-b808a047d6c5&quot;,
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
    &quot;artifact_id&quot;: &quot;02381bb1-4acd-44c5-a440-4ada6d4f214d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;ae81f37a-c9aa-4781-b187-18538122b37d&quot;,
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
    &quot;artifact_id&quot;: &quot;02381bb1-4acd-44c5-a440-4ada6d4f214d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;55e387d1-8808-44a9-ab54-cbdda1d762c4&quot;,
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
    &quot;artifact_id&quot;: &quot;02381bb1-4acd-44c5-a440-4ada6d4f214d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;22768e04-44b1-4e98-b030-d3b04f935480&quot;,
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
    &quot;artifact_id&quot;: &quot;02381bb1-4acd-44c5-a440-4ada6d4f214d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;4b0f86a7-ee2b-4f30-b965-227073c3069b&quot;,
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
    &quot;artifact_id&quot;: &quot;02381bb1-4acd-44c5-a440-4ada6d4f214d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;621c2e15-4b49-4af9-8ec1-aea1fcad543f&quot;,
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
    &quot;artifact_id&quot;: &quot;02381bb1-4acd-44c5-a440-4ada6d4f214d&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;02381bb1-4acd-44c5-a440-4ada6d4f214d&quot;,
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

## BA22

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
  &quot;reference_turn_id&quot;: &quot;3f557998-43d7-4f1c-ba37-32187f035f8d&quot;,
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
    &quot;fact_id&quot;: &quot;0abc4f78-c01a-4c3e-a5a3-6c4a2d4f6700&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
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
    &quot;fact_id&quot;: &quot;b79f4ba8-b062-4266-bed3-d93379043315&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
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
    &quot;fact_id&quot;: &quot;5856493b-d839-4407-a127-a6bcd21aded4&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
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
    &quot;fact_id&quot;: &quot;fe972859-9ad9-45fe-8101-0f23fca46eab&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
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
    &quot;fact_id&quot;: &quot;45ac6e71-dda4-4236-8cff-63d1a38b0112&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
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
    &quot;fact_id&quot;: &quot;acb515f5-6a48-4004-83fb-189472d4af4f&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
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
    &quot;fact_id&quot;: &quot;0f079bb7-a56c-4b3a-81fb-6664cfe67d0c&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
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
    &quot;fact_id&quot;: &quot;9174978e-5d10-43e9-8c17-4ffcc122520c&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * late_lines / received_lines&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;2730959f-b304-4a91-93dc-ee08d827a051&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * late_lines / received_lines&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;ea58c565-8362-4356-9a08-8ec3cd4de367&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;rate_march - rate_feb&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;491120ab-0e24-463b-a66b-d954f25b2eb2&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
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
    &quot;artifact_id&quot;: &quot;ca2cdabf-43c5-43c5-9e70-4214f16e262b&quot;,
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

## BA23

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
    &quot;fact_id&quot;: &quot;daa3f6c3-3c51-4163-9c1a-7792917b6ebb&quot;,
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
    &quot;artifact_id&quot;: &quot;ca340dcf-578d-4ecc-9802-404309f73fcb&quot;,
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
    &quot;fact_id&quot;: &quot;0336de8a-bace-4042-8762-5c45f3e191ac&quot;,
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
    &quot;artifact_id&quot;: &quot;ca340dcf-578d-4ecc-9802-404309f73fcb&quot;,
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
    &quot;fact_id&quot;: &quot;e6257dc4-40de-421b-bc80-ab22594a3612&quot;,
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
    &quot;artifact_id&quot;: &quot;ca340dcf-578d-4ecc-9802-404309f73fcb&quot;,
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
    &quot;fact_id&quot;: &quot;692d9db1-2a8d-475b-965c-e4f1e2291fcf&quot;,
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
    &quot;artifact_id&quot;: &quot;ca340dcf-578d-4ecc-9802-404309f73fcb&quot;,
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
    &quot;fact_id&quot;: &quot;57edf203-4608-48ab-81ef-25bb13678cd3&quot;,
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
    &quot;artifact_id&quot;: &quot;ca340dcf-578d-4ecc-9802-404309f73fcb&quot;,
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
    &quot;artifact_id&quot;: &quot;ca340dcf-578d-4ecc-9802-404309f73fcb&quot;,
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

## BA24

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
    &quot;fact_id&quot;: &quot;d280479b-bc10-44f7-bfc1-f8b51fba1165&quot;,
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
    &quot;artifact_id&quot;: &quot;ae4e3ef6-8845-45ff-869e-05c6c4c1a612&quot;,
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
    &quot;fact_id&quot;: &quot;485889b6-42a4-4e19-bec9-05f30fe9dc87&quot;,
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
    &quot;artifact_id&quot;: &quot;ae4e3ef6-8845-45ff-869e-05c6c4c1a612&quot;,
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
    &quot;fact_id&quot;: &quot;1c62ed11-9c66-4f16-a8e9-55fe703c249b&quot;,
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
    &quot;artifact_id&quot;: &quot;ae4e3ef6-8845-45ff-869e-05c6c4c1a612&quot;,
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
    &quot;fact_id&quot;: &quot;66b426f5-70b3-482b-96af-5852a935d428&quot;,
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
    &quot;artifact_id&quot;: &quot;ae4e3ef6-8845-45ff-869e-05c6c4c1a612&quot;,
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
    &quot;fact_id&quot;: &quot;05264126-312a-4b32-b5c3-0710d8340612&quot;,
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
    &quot;artifact_id&quot;: &quot;ae4e3ef6-8845-45ff-869e-05c6c4c1a612&quot;,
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
    &quot;artifact_id&quot;: &quot;ae4e3ef6-8845-45ff-869e-05c6c4c1a612&quot;,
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

## BA25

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
    &quot;fact_id&quot;: &quot;502edede-f2c7-42da-94cd-deec551310c5&quot;,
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
    &quot;artifact_id&quot;: &quot;fe72a3b6-30ac-49d1-ba72-f883cee371f2&quot;,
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
    &quot;fact_id&quot;: &quot;f492b091-603e-49aa-8751-1a904bc8dc24&quot;,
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
    &quot;artifact_id&quot;: &quot;fe72a3b6-30ac-49d1-ba72-f883cee371f2&quot;,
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
    &quot;fact_id&quot;: &quot;c507ed4a-247a-4b0f-9909-717d73d06fe1&quot;,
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
    &quot;artifact_id&quot;: &quot;fe72a3b6-30ac-49d1-ba72-f883cee371f2&quot;,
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
    &quot;artifact_id&quot;: &quot;fe72a3b6-30ac-49d1-ba72-f883cee371f2&quot;,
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

## BA26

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
    &quot;fact_id&quot;: &quot;50e15f22-9f26-41a6-9f9e-bddfca7a82bb&quot;,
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
    &quot;artifact_id&quot;: &quot;0303eac7-1e98-46bc-a243-d81c0661c007&quot;,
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
    &quot;fact_id&quot;: &quot;30b5cc0a-c624-44a5-8cc1-a3a8adaffacb&quot;,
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
    &quot;artifact_id&quot;: &quot;0303eac7-1e98-46bc-a243-d81c0661c007&quot;,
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
    &quot;fact_id&quot;: &quot;12cf9596-5057-483f-9cdb-e8f78384c17b&quot;,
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
    &quot;artifact_id&quot;: &quot;0303eac7-1e98-46bc-a243-d81c0661c007&quot;,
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
    &quot;fact_id&quot;: &quot;e08e80b0-5564-42d0-8084-4ef8a63812fa&quot;,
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
    &quot;artifact_id&quot;: &quot;0303eac7-1e98-46bc-a243-d81c0661c007&quot;,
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
    &quot;fact_id&quot;: &quot;4f3d4ee2-cd09-4429-a36a-7354ecece58d&quot;,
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
    &quot;artifact_id&quot;: &quot;0303eac7-1e98-46bc-a243-d81c0661c007&quot;,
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
    &quot;artifact_id&quot;: &quot;0303eac7-1e98-46bc-a243-d81c0661c007&quot;,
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

## BA27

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
    &quot;fact_id&quot;: &quot;3b29b96e-b0df-4002-8d49-24530bf2915c&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;fact_id&quot;: &quot;87302094-43fd-4a6b-86ae-796c33e137f6&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;fact_id&quot;: &quot;a9d47f7f-e902-48b7-a976-7b81058dd206&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;fact_id&quot;: &quot;602e384f-56e6-401a-a03e-08fdaa356621&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;fact_id&quot;: &quot;cd8889cb-8ebd-4d37-896f-bb18a857e3b7&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;fact_id&quot;: &quot;79e9ffb2-48fd-410d-bda1-5024c823a932&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;fact_id&quot;: &quot;dfb9748d-89a8-4e1f-8ce5-65707f14d06f&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;fact_id&quot;: &quot;64a2d34f-e793-4b62-bd1a-f9fcdfd8cb65&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;fact_id&quot;: &quot;c0ac7aff-3b52-4c71-b365-8977a6112580&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;fact_id&quot;: &quot;f073bc47-4167-4f17-925a-4bef38055291&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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
    &quot;artifact_id&quot;: &quot;9f877cb9-1dd6-4161-a530-e5c7a0f6192c&quot;,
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

## BA28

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
  &quot;min_ordered_quantity&quot;: &quot;80&quot;,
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
    &quot;fact_id&quot;: &quot;badd7fa9-144e-4cdf-b59e-42c8e91bbae3&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;fact_id&quot;: &quot;87ae8fab-db4c-46bb-a179-ed723f1b144d&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;fact_id&quot;: &quot;2cdb6fb7-7c4d-4253-a65f-9558df3f3f4c&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;fact_id&quot;: &quot;71ec54ed-3f33-4379-b0c8-988b261e5387&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;fact_id&quot;: &quot;d73ad2a1-9d41-4868-846f-c93e44e39fe8&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;fact_id&quot;: &quot;18d0f537-9711-4498-b97c-bb01e68b8b30&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;fact_id&quot;: &quot;75df2ec5-62b0-4978-b092-b41a4a7aa10e&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;fact_id&quot;: &quot;b536032f-f2df-4dfb-baf8-544078ab2467&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;fact_id&quot;: &quot;15639c24-42cb-4ad6-a50e-b25251e586ca&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;fact_id&quot;: &quot;b02f745b-d7c9-4343-aefb-4a491602d96b&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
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
    &quot;artifact_id&quot;: &quot;c402d241-3077-4c1f-bcaa-d15abd660b24&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH used_sources AS (SELECT l.l_partkey AS part_id, MIN(l.l_suppkey) AS used_supplier, SUM(l.l_quantity) AS quarter_quantity FROM orders AS o JOIN lineitem AS l ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate &gt;= CAST(&#x27;1996-01-01&#x27; AS DATE) AND o.o_orderdate &lt; CAST(&#x27;1996-04-01&#x27; AS DATE) GROUP BY l.l_partkey HAVING COUNT(DISTINCT l.l_suppkey) = 1 AND SUM(l.l_quantity) &gt;= 80), alternatives AS (SELECT u.part_id, u.used_supplier, u.quarter_quantity, COUNT(DISTINCT p.ps_suppkey) AS other_available_sources FROM used_sources AS u LEFT JOIN partsupp AS p ON p.ps_partkey = u.part_id AND p.ps_suppkey &lt;&gt; u.used_supplier AND p.ps_availqty &gt; 0 GROUP BY u.part_id, u.used_supplier, u.quarter_quantity), result AS (SELECT part_id, used_supplier, quarter_quantity, other_available_sources, CAST(80 AS DECIMAL(18, 2)) AS __scope_min_ordered_quantity FROM alternatives WHERE other_available_sources &gt; 0 ORDER BY quarter_quantity DESC, part_id ASC LIMIT 10) SELECT result.part_id, result.used_supplier, result.quarter_quantity, result.other_available_sources, result.__scope_min_ordered_quantity, COUNT(*) OVER () AS __result_count, FALSE AS __control FROM result UNION ALL SELECT NULL AS part_id, NULL AS used_supplier, NULL AS quarter_quantity, NULL AS other_available_sources, CAST(NULL AS DECIMAL(18, 3)) AS __scope_min_ordered_quantity, (SELECT COUNT(*) FROM result) AS __result_count, TRUE AS __control ORDER BY __control DESC, quarter_quantity DESC, part_id ASC LIMIT 1000&quot;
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
    &quot;fact_id&quot;: &quot;d63fe514-2455-48d7-9e82-b350696c4634&quot;,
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
    &quot;artifact_id&quot;: &quot;3e838482-6fda-457b-a19f-fcca6f84c860&quot;,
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
    &quot;fact_id&quot;: &quot;54c882ae-f445-4d99-9fda-1f98ea059115&quot;,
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
    &quot;artifact_id&quot;: &quot;3e838482-6fda-457b-a19f-fcca6f84c860&quot;,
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
    &quot;fact_id&quot;: &quot;8e6f0795-038e-463f-9b18-f7a23d310157&quot;,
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
    &quot;artifact_id&quot;: &quot;3e838482-6fda-457b-a19f-fcca6f84c860&quot;,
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
    &quot;fact_id&quot;: &quot;e207e536-ebf2-4930-b2d8-5a1bacef1627&quot;,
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
    &quot;artifact_id&quot;: &quot;3e838482-6fda-457b-a19f-fcca6f84c860&quot;,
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
    &quot;fact_id&quot;: &quot;d7076280-091b-4712-875b-20f5391cf910&quot;,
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
    &quot;artifact_id&quot;: &quot;3e838482-6fda-457b-a19f-fcca6f84c860&quot;,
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
    &quot;artifact_id&quot;: &quot;3e838482-6fda-457b-a19f-fcca6f84c860&quot;,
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

## BA30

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
