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
    &quot;fact_id&quot;: &quot;9d82b627-7e71-45b2-902d-05601749d127&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;27b38eab-f9e3-4177-aec6-8d3168508012&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;2fe40006-1f4d-46bb-b1b4-d9d6fdd9355c&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;1f9fb26b-541b-40e3-b757-bba0a59afb71&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;ef40b277-e247-407a-bb45-b860fb9d00b2&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;aa49c022-be51-4428-ad6a-c5bea34a7742&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;7bf062e2-7f2e-4c6e-b925-c67981a4c8fd&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;a481281f-d2ce-40b6-9ee0-2c69bb8a7a59&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;983a3644-43c5-407e-890f-becd1f0cf115&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;2a87dd45-7e2d-450c-b05d-d1a76f1c7225&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;7f25036d-485e-4d8a-833a-49deb7c136fa&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;68cb080a-f648-4f89-8b1d-c1eee4e8e665&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;5250f592-b1b1-4bc6-ad1e-1de75d233789&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;db6d4f64-6acf-409f-8ced-61045b4e32b0&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;e570f0b1-dde4-453e-ab9e-e09ba1bbed67&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;aed6a66e-1346-4fec-a8a8-28ff117336cf&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;fe03ebfb-4520-4c1b-ac59-9fcad3092621&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;fact_id&quot;: &quot;f2ffe9b5-3782-41ee-a1a9-ba6b36b9be8b&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;artifact_id&quot;: &quot;ce83ee41-1454-4b7e-8a21-3145e2b71db3&quot;,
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
    &quot;title&quot;: &quot;Doanh thu, số đơn và AOV · 1995-02-01..1995-04-01&quot;,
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
    &quot;fact_id&quot;: &quot;9009661e-83dd-458a-b779-08a4e6ff3622&quot;,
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
    &quot;artifact_id&quot;: &quot;a7ace218-ce30-412c-9e07-bae5847cf368&quot;,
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
    &quot;fact_id&quot;: &quot;e579dc96-ddca-4e6f-bce6-5aa560f895f5&quot;,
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
    &quot;artifact_id&quot;: &quot;a7ace218-ce30-412c-9e07-bae5847cf368&quot;,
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
    &quot;artifact_id&quot;: &quot;a7ace218-ce30-412c-9e07-bae5847cf368&quot;,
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
    &quot;fact_id&quot;: &quot;13718874-9f93-4800-92eb-a645133a201e&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
    &quot;fact_id&quot;: &quot;5f841a62-deed-45a9-912e-e869c32f999f&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
    &quot;fact_id&quot;: &quot;a0d1869b-da39-4f7b-81bb-5ccd58d11e4e&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
    &quot;fact_id&quot;: &quot;9cbd524b-62ed-4cf4-b139-e834cf24afe7&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
    &quot;fact_id&quot;: &quot;e9ca395a-1887-4196-bfb3-92b94e64e620&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
    &quot;fact_id&quot;: &quot;96ba184a-f185-4aae-9bba-7cebc7a895b4&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
    &quot;fact_id&quot;: &quot;9aea5083-fe0a-42bb-8c25-ddb6fed5a088&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
    &quot;fact_id&quot;: &quot;1b2cf4ed-60cf-48c6-929e-147f16c5c985&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
    &quot;fact_id&quot;: &quot;253b7dae-59b4-497e-b547-04b70843ddb7&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
    &quot;artifact_id&quot;: &quot;8a53943c-96d7-4bd9-82f4-619987d6468f&quot;,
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
  &quot;reference_turn_id&quot;: &quot;5eb5e426-e27d-44bd-9206-a2d7d9034707&quot;,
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
    &quot;fact_id&quot;: &quot;6ddf438a-88ff-473d-b6c7-a222426d0374&quot;,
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
    &quot;artifact_id&quot;: &quot;693c786a-819d-4b19-ae49-be4b8e524cc3&quot;,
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
    &quot;fact_id&quot;: &quot;1bc944da-7448-4011-b7c8-99f684ab048f&quot;,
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
    &quot;artifact_id&quot;: &quot;693c786a-819d-4b19-ae49-be4b8e524cc3&quot;,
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
    &quot;fact_id&quot;: &quot;ad39b7b0-f6dd-4601-8cee-54b0aad3fb35&quot;,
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
    &quot;artifact_id&quot;: &quot;693c786a-819d-4b19-ae49-be4b8e524cc3&quot;,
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
    &quot;fact_id&quot;: &quot;99b71e9f-05ad-408f-9e5e-f4d2b2af241c&quot;,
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
    &quot;artifact_id&quot;: &quot;693c786a-819d-4b19-ae49-be4b8e524cc3&quot;,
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
    &quot;fact_id&quot;: &quot;5916f292-b8e2-4459-aafb-35b6fb925ea1&quot;,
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
    &quot;artifact_id&quot;: &quot;693c786a-819d-4b19-ae49-be4b8e524cc3&quot;,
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
    &quot;fact_id&quot;: &quot;86b8ed91-bf76-4f8d-9b62-8c9645732065&quot;,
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
    &quot;artifact_id&quot;: &quot;693c786a-819d-4b19-ae49-be4b8e524cc3&quot;,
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
    &quot;fact_id&quot;: &quot;4f154c42-9dd7-49cb-9c8c-e23b2d950518&quot;,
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
    &quot;artifact_id&quot;: &quot;693c786a-819d-4b19-ae49-be4b8e524cc3&quot;,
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
    &quot;artifact_id&quot;: &quot;693c786a-819d-4b19-ae49-be4b8e524cc3&quot;,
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
    &quot;fact_id&quot;: &quot;38a98633-d37e-425d-ad2e-746aa4f42fde&quot;,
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
    &quot;artifact_id&quot;: &quot;017e6ed7-07ad-4771-9cd4-d0afeb4f65f7&quot;,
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
    &quot;fact_id&quot;: &quot;9c06aecb-51dc-45d4-a9ee-2f9a6d538835&quot;,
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
    &quot;artifact_id&quot;: &quot;017e6ed7-07ad-4771-9cd4-d0afeb4f65f7&quot;,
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
    &quot;fact_id&quot;: &quot;d3bdd114-0fff-43b6-9b70-1b843a14a1da&quot;,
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
    &quot;artifact_id&quot;: &quot;017e6ed7-07ad-4771-9cd4-d0afeb4f65f7&quot;,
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
    &quot;fact_id&quot;: &quot;1751871f-0024-4c28-bb02-2b72f6d56aa6&quot;,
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
    &quot;artifact_id&quot;: &quot;017e6ed7-07ad-4771-9cd4-d0afeb4f65f7&quot;,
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
    &quot;fact_id&quot;: &quot;2570a669-51ab-40d8-99e4-b2a514db375f&quot;,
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
    &quot;artifact_id&quot;: &quot;017e6ed7-07ad-4771-9cd4-d0afeb4f65f7&quot;,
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
    &quot;artifact_id&quot;: &quot;017e6ed7-07ad-4771-9cd4-d0afeb4f65f7&quot;,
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
    &quot;fact_id&quot;: &quot;3cc71728-0d45-420d-8135-352eaa7409b1&quot;,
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
    &quot;artifact_id&quot;: &quot;a9a6da35-4494-4aa3-abc0-8db6b7e16b18&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
      &quot;new_customers&quot;: 87
    }
  },
  {
    &quot;fact_id&quot;: &quot;07a4f31c-c37d-4274-a1b1-919c0b41e8fd&quot;,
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
    &quot;artifact_id&quot;: &quot;a9a6da35-4494-4aa3-abc0-8db6b7e16b18&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;FURNITURE&quot;,
      &quot;new_customers&quot;: 81
    }
  },
  {
    &quot;fact_id&quot;: &quot;73f9d940-9a15-4035-a785-c1ba72239618&quot;,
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
    &quot;artifact_id&quot;: &quot;a9a6da35-4494-4aa3-abc0-8db6b7e16b18&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
      &quot;new_customers&quot;: 80
    }
  },
  {
    &quot;fact_id&quot;: &quot;715d7a7d-b940-4596-aca6-76f6afa253f1&quot;,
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
    &quot;artifact_id&quot;: &quot;a9a6da35-4494-4aa3-abc0-8db6b7e16b18&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;MACHINERY&quot;,
      &quot;new_customers&quot;: 79
    }
  },
  {
    &quot;fact_id&quot;: &quot;2ade9e85-9440-4d34-8b05-36418ebf2a15&quot;,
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
    &quot;artifact_id&quot;: &quot;a9a6da35-4494-4aa3-abc0-8db6b7e16b18&quot;,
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
    &quot;artifact_id&quot;: &quot;a9a6da35-4494-4aa3-abc0-8db6b7e16b18&quot;,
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
    &quot;fact_id&quot;: &quot;fdd2f69c-2859-4623-bf1b-859f9f9c026d&quot;,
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
    &quot;artifact_id&quot;: &quot;4d8f8fdd-f8f1-4e54-9786-3038a9460397&quot;,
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
    &quot;fact_id&quot;: &quot;a51d49e9-16b3-4cc1-a855-3d2b6d4fe659&quot;,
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
    &quot;artifact_id&quot;: &quot;4d8f8fdd-f8f1-4e54-9786-3038a9460397&quot;,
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
    &quot;fact_id&quot;: &quot;436f61d7-532b-4fb6-85fd-0d6220f762df&quot;,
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
    &quot;artifact_id&quot;: &quot;4d8f8fdd-f8f1-4e54-9786-3038a9460397&quot;,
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
    &quot;fact_id&quot;: &quot;a8c5d004-0539-43f2-9e9a-81ea449339ae&quot;,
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
    &quot;artifact_id&quot;: &quot;4d8f8fdd-f8f1-4e54-9786-3038a9460397&quot;,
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
    &quot;fact_id&quot;: &quot;e49c2593-e116-4060-9418-47e75845aaaa&quot;,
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
    &quot;artifact_id&quot;: &quot;4d8f8fdd-f8f1-4e54-9786-3038a9460397&quot;,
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
    &quot;artifact_id&quot;: &quot;4d8f8fdd-f8f1-4e54-9786-3038a9460397&quot;,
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
    &quot;fact_id&quot;: &quot;b858ae35-2ac2-4b1a-95a6-7e089543bd58&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;8ab07bdd-adea-48b5-9d02-9169649c72a2&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;f72db67b-6a78-43fc-a09a-54883cfc21a5&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;76b7c12d-a81e-4377-9637-3e4471fcb4d6&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;d3a2ab5f-4f02-4ad5-ac11-3a8e1157fe1b&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;0b08f9f6-d5a1-4ee9-884b-c343af7be7f0&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;30ea1d0a-ada1-4980-a747-5451951163bb&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;358cfb8e-1aad-4353-a9b0-8f857d04da7c&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;8277b9c1-3c70-4373-b856-291faddbab7a&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;35517129-1986-4926-8ffb-5ef7b40966c4&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;artifact_id&quot;: &quot;fb08093a-997d-4657-aff1-0209e5988275&quot;,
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
    &quot;fact_id&quot;: &quot;1150fde5-fcc0-4c52-8dc9-ebf72e41c308&quot;,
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
    &quot;artifact_id&quot;: &quot;ad609039-f7f8-4246-83b1-058a90e90515&quot;,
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
    &quot;fact_id&quot;: &quot;029cfdc1-2737-4aab-9ad2-36aebe2337cd&quot;,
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
    &quot;artifact_id&quot;: &quot;ad609039-f7f8-4246-83b1-058a90e90515&quot;,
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
    &quot;fact_id&quot;: &quot;496f5a3d-2c3a-4207-928a-34a072fcf9b0&quot;,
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
    &quot;artifact_id&quot;: &quot;ad609039-f7f8-4246-83b1-058a90e90515&quot;,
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
    &quot;fact_id&quot;: &quot;279ff628-b4ff-4a85-a8cf-6c3757e43c42&quot;,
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
    &quot;artifact_id&quot;: &quot;ad609039-f7f8-4246-83b1-058a90e90515&quot;,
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
    &quot;fact_id&quot;: &quot;be1b84b6-0fbc-4d17-af30-a87ec0a0aab0&quot;,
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
    &quot;artifact_id&quot;: &quot;ad609039-f7f8-4246-83b1-058a90e90515&quot;,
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
    &quot;artifact_id&quot;: &quot;ad609039-f7f8-4246-83b1-058a90e90515&quot;,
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
    &quot;start_date&quot;: &quot;2026-11-01&quot;,
    &quot;end_date&quot;: &quot;2026-12-01&quot;,
    &quot;label&quot;: &quot;Tháng 11/2026&quot;,
    &quot;source&quot;: &quot;relative&quot;,
    &quot;reference_date&quot;: &quot;2026-12-01&quot;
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
    &quot;fact_id&quot;: &quot;8aa1be75-0e2b-44b6-a224-98cec6c0662c&quot;,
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
    &quot;artifact_id&quot;: &quot;f88b4a9e-d2d1-4f18-933e-8b7e34e20337&quot;,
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
    &quot;fact_id&quot;: &quot;7a95bc69-2bd8-4087-8d51-f944bcc3ed77&quot;,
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
    &quot;artifact_id&quot;: &quot;f88b4a9e-d2d1-4f18-933e-8b7e34e20337&quot;,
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
    &quot;fact_id&quot;: &quot;76aeb7ef-c39e-49e1-bc74-c9f3495af06c&quot;,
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
    &quot;artifact_id&quot;: &quot;f88b4a9e-d2d1-4f18-933e-8b7e34e20337&quot;,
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
    &quot;fact_id&quot;: &quot;36ac4091-8cfa-4f12-81af-b8b567a2bce9&quot;,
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
    &quot;artifact_id&quot;: &quot;f88b4a9e-d2d1-4f18-933e-8b7e34e20337&quot;,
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
    &quot;fact_id&quot;: &quot;0a52721c-9eb7-4d50-95e8-ca2612908015&quot;,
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
    &quot;artifact_id&quot;: &quot;f88b4a9e-d2d1-4f18-933e-8b7e34e20337&quot;,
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
    &quot;artifact_id&quot;: &quot;f88b4a9e-d2d1-4f18-933e-8b7e34e20337&quot;,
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
    &quot;fact_id&quot;: &quot;697e0191-db5c-4d91-88f5-b7da15a247f9&quot;,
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
    &quot;artifact_id&quot;: &quot;0dd6ec29-a0c0-46f9-8d3e-e8554146386f&quot;,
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
    &quot;fact_id&quot;: &quot;12287a85-76cb-411d-aed5-7f9c3059b365&quot;,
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
    &quot;artifact_id&quot;: &quot;0dd6ec29-a0c0-46f9-8d3e-e8554146386f&quot;,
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
    &quot;artifact_id&quot;: &quot;0dd6ec29-a0c0-46f9-8d3e-e8554146386f&quot;,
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
    &quot;fact_id&quot;: &quot;32213a74-7618-4933-b8d7-cf54917092d3&quot;,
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
    &quot;artifact_id&quot;: &quot;06888a51-3e3d-481b-adb7-88455b84085c&quot;,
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
    &quot;artifact_id&quot;: &quot;06888a51-3e3d-481b-adb7-88455b84085c&quot;,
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
    &quot;fact_id&quot;: &quot;0d9a5e82-415c-4df5-9970-77f9b258e440&quot;,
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
    &quot;artifact_id&quot;: &quot;794ab916-fed8-47a3-b350-68445626a061&quot;,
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
    &quot;fact_id&quot;: &quot;ff02059b-8d00-4d0a-ada1-f77b0558c890&quot;,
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
    &quot;artifact_id&quot;: &quot;794ab916-fed8-47a3-b350-68445626a061&quot;,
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
    &quot;fact_id&quot;: &quot;ede6d4b8-c47f-4ef1-8711-17a804382fae&quot;,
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
    &quot;artifact_id&quot;: &quot;794ab916-fed8-47a3-b350-68445626a061&quot;,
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
    &quot;fact_id&quot;: &quot;c3df1044-b248-4547-b8a3-b340da75b6a3&quot;,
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
    &quot;artifact_id&quot;: &quot;794ab916-fed8-47a3-b350-68445626a061&quot;,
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
    &quot;fact_id&quot;: &quot;869181ea-c8a4-43f6-a1a0-4b40d4d20842&quot;,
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
    &quot;artifact_id&quot;: &quot;794ab916-fed8-47a3-b350-68445626a061&quot;,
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
    &quot;artifact_id&quot;: &quot;794ab916-fed8-47a3-b350-68445626a061&quot;,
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
    &quot;fact_id&quot;: &quot;8da7601d-83e6-45d0-b59f-52f6b446722f&quot;,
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
    &quot;artifact_id&quot;: &quot;909be3fb-96eb-4737-b9cd-c201f7a7d81b&quot;,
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
    &quot;fact_id&quot;: &quot;17bb72ae-0162-4d2f-ab66-12ae18e8af58&quot;,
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
    &quot;artifact_id&quot;: &quot;909be3fb-96eb-4737-b9cd-c201f7a7d81b&quot;,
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
    &quot;fact_id&quot;: &quot;911df993-4473-4d1d-8a01-26edc494f8e5&quot;,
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
    &quot;artifact_id&quot;: &quot;909be3fb-96eb-4737-b9cd-c201f7a7d81b&quot;,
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
    &quot;fact_id&quot;: &quot;75c35a90-57eb-4955-80f9-3ba397af40b4&quot;,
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
    &quot;artifact_id&quot;: &quot;909be3fb-96eb-4737-b9cd-c201f7a7d81b&quot;,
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
    &quot;fact_id&quot;: &quot;34c04203-ae7d-4bd2-b836-3ad84228a4e1&quot;,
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
    &quot;artifact_id&quot;: &quot;909be3fb-96eb-4737-b9cd-c201f7a7d81b&quot;,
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
    &quot;artifact_id&quot;: &quot;909be3fb-96eb-4737-b9cd-c201f7a7d81b&quot;,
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
    &quot;fact_id&quot;: &quot;e72539a7-aa22-4924-9ecf-9c41046f5a7c&quot;,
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
    &quot;artifact_id&quot;: &quot;4eb71923-c62a-4d88-a0e6-a42d7dd8d549&quot;,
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
    &quot;fact_id&quot;: &quot;e4dbb496-b395-4126-bdca-a884bed8dfea&quot;,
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
    &quot;artifact_id&quot;: &quot;4eb71923-c62a-4d88-a0e6-a42d7dd8d549&quot;,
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
    &quot;fact_id&quot;: &quot;aefe2916-33e8-446d-899f-0694745c72ce&quot;,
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
    &quot;artifact_id&quot;: &quot;4eb71923-c62a-4d88-a0e6-a42d7dd8d549&quot;,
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
    &quot;fact_id&quot;: &quot;bc6dbaf8-32e5-4ede-a7bc-34326d044b42&quot;,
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
    &quot;artifact_id&quot;: &quot;4eb71923-c62a-4d88-a0e6-a42d7dd8d549&quot;,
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
    &quot;fact_id&quot;: &quot;28e1229f-87c8-49d7-a902-70c1a09538ad&quot;,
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
    &quot;artifact_id&quot;: &quot;4eb71923-c62a-4d88-a0e6-a42d7dd8d549&quot;,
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
    &quot;artifact_id&quot;: &quot;4eb71923-c62a-4d88-a0e6-a42d7dd8d549&quot;,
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
    &quot;fact_id&quot;: &quot;35bb820f-c039-465d-b6d3-70e0a0b806b0&quot;,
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
    &quot;artifact_id&quot;: &quot;3d06fa92-39f9-4794-972b-8e251f5e60d4&quot;,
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
    &quot;fact_id&quot;: &quot;c2913dac-6adb-4833-adc6-4d54713cc570&quot;,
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
    &quot;artifact_id&quot;: &quot;3d06fa92-39f9-4794-972b-8e251f5e60d4&quot;,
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
    &quot;fact_id&quot;: &quot;6f04c1cd-b8ab-4bb6-835d-45ab3ad66f74&quot;,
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
    &quot;artifact_id&quot;: &quot;3d06fa92-39f9-4794-972b-8e251f5e60d4&quot;,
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
    &quot;fact_id&quot;: &quot;1f5b0f9a-1eb5-43ad-8454-9f42b7e25729&quot;,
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
    &quot;artifact_id&quot;: &quot;3d06fa92-39f9-4794-972b-8e251f5e60d4&quot;,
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
    &quot;fact_id&quot;: &quot;b412aa38-824e-4bdc-81a5-4a20283ce3d7&quot;,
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
    &quot;artifact_id&quot;: &quot;3d06fa92-39f9-4794-972b-8e251f5e60d4&quot;,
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
    &quot;artifact_id&quot;: &quot;3d06fa92-39f9-4794-972b-8e251f5e60d4&quot;,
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
    &quot;title&quot;: &quot;Kết quả 1994&quot;,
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
    &quot;fact_id&quot;: &quot;ebab2fe9-077c-4f23-bbec-105e81ec2dfa&quot;,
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
    &quot;artifact_id&quot;: &quot;245ba784-459a-4111-8ef4-b0fe40fffef8&quot;,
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
    &quot;fact_id&quot;: &quot;5c709671-50ed-4219-a846-cb1a4bceee66&quot;,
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
    &quot;artifact_id&quot;: &quot;245ba784-459a-4111-8ef4-b0fe40fffef8&quot;,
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
    &quot;fact_id&quot;: &quot;ae7cd28f-2b36-4336-9b48-39ba2240a0c1&quot;,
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
    &quot;artifact_id&quot;: &quot;245ba784-459a-4111-8ef4-b0fe40fffef8&quot;,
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
    &quot;fact_id&quot;: &quot;6ae53976-972e-4670-812d-11e322312139&quot;,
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
    &quot;artifact_id&quot;: &quot;245ba784-459a-4111-8ef4-b0fe40fffef8&quot;,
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
    &quot;fact_id&quot;: &quot;3891dd78-0710-49bd-8d4d-4c9f51b019c0&quot;,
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
    &quot;artifact_id&quot;: &quot;245ba784-459a-4111-8ef4-b0fe40fffef8&quot;,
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
    &quot;fact_id&quot;: &quot;7490d9e6-b89d-46b5-996e-de9f9a950c1f&quot;,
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
    &quot;artifact_id&quot;: &quot;245ba784-459a-4111-8ef4-b0fe40fffef8&quot;,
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
    &quot;artifact_id&quot;: &quot;245ba784-459a-4111-8ef4-b0fe40fffef8&quot;,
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
    &quot;fact_id&quot;: &quot;ef1c8928-f00b-42ba-b672-f8ed2f309de5&quot;,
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
    &quot;artifact_id&quot;: &quot;cd0b8eba-6c3a-4b7c-b682-7881e39043f1&quot;,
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
    &quot;fact_id&quot;: &quot;bdc69af7-09de-4cba-9f4f-d26fcf5df354&quot;,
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
    &quot;artifact_id&quot;: &quot;cd0b8eba-6c3a-4b7c-b682-7881e39043f1&quot;,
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
    &quot;fact_id&quot;: &quot;74566749-53d9-4bbe-8fd8-bba6135dab09&quot;,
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
    &quot;artifact_id&quot;: &quot;cd0b8eba-6c3a-4b7c-b682-7881e39043f1&quot;,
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
    &quot;fact_id&quot;: &quot;9b99f657-7bab-478f-96fa-21e13d594d8c&quot;,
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
    &quot;artifact_id&quot;: &quot;cd0b8eba-6c3a-4b7c-b682-7881e39043f1&quot;,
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
    &quot;fact_id&quot;: &quot;2f5b2318-1525-4671-8eea-19466660a04b&quot;,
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
    &quot;artifact_id&quot;: &quot;cd0b8eba-6c3a-4b7c-b682-7881e39043f1&quot;,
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
    &quot;artifact_id&quot;: &quot;cd0b8eba-6c3a-4b7c-b682-7881e39043f1&quot;,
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
    &quot;fact_id&quot;: &quot;6a9d0e28-ff9f-4c00-a27c-5c149b289c9c&quot;,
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
    &quot;artifact_id&quot;: &quot;7cd8ec18-c9d5-4963-a8db-cd53ffdfc54b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;59630731-b530-4870-aa1f-c9d28fdd8f3f&quot;,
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
    &quot;artifact_id&quot;: &quot;7cd8ec18-c9d5-4963-a8db-cd53ffdfc54b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;4df4c8d5-51bd-4915-a990-27a588e7db91&quot;,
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
    &quot;artifact_id&quot;: &quot;7cd8ec18-c9d5-4963-a8db-cd53ffdfc54b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;6c82f3d3-8785-4281-9c37-d734963b5451&quot;,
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
    &quot;artifact_id&quot;: &quot;7cd8ec18-c9d5-4963-a8db-cd53ffdfc54b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;ef357c6e-16a4-49ca-9053-957524297287&quot;,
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
    &quot;artifact_id&quot;: &quot;7cd8ec18-c9d5-4963-a8db-cd53ffdfc54b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;b0a99ed3-de95-4c1c-8087-ff7a420529db&quot;,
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
    &quot;artifact_id&quot;: &quot;7cd8ec18-c9d5-4963-a8db-cd53ffdfc54b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;22a4d665-f632-4970-954f-47eb0570de09&quot;,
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
    &quot;artifact_id&quot;: &quot;7cd8ec18-c9d5-4963-a8db-cd53ffdfc54b&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;7cd8ec18-c9d5-4963-a8db-cd53ffdfc54b&quot;,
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
  &quot;reference_turn_id&quot;: &quot;aa155814-0c5d-4ad4-b9d0-476f7c70c567&quot;,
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
    &quot;fact_id&quot;: &quot;093b6546-ff6e-43d9-a137-4c59e5ddbbeb&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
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
    &quot;fact_id&quot;: &quot;11b8e5f4-6d3e-4802-9683-00120f27045f&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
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
    &quot;fact_id&quot;: &quot;1374774c-1388-440d-bc12-b639cf4564ac&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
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
    &quot;fact_id&quot;: &quot;5b6a9d53-ba82-436e-8cf1-f5be8d8b8b46&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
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
    &quot;fact_id&quot;: &quot;974fc81f-11c0-4a3d-9da5-df43d070818c&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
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
    &quot;fact_id&quot;: &quot;5a9a8b83-2740-4400-a810-76bca1b1df3f&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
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
    &quot;fact_id&quot;: &quot;bfd88753-ea4c-429c-9ef6-021883f9b7fc&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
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
    &quot;fact_id&quot;: &quot;bf731316-7366-4e8f-bd65-11a0daa0d2ac&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * late_lines / received_lines&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;382a85d6-f6b9-48d8-b21e-55c423456318&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * late_lines / received_lines&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;5969b7aa-ca09-43e1-8e6f-e3ed81c1d686&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;rate_march - rate_feb&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;5ae20c60-96ec-4e12-ac5c-75bab6272803&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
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
    &quot;artifact_id&quot;: &quot;acbdb39f-3a1a-4821-95ba-4e306907229a&quot;,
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
    &quot;fact_id&quot;: &quot;4bfee407-2823-4756-bdea-692c8710ff8e&quot;,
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
    &quot;artifact_id&quot;: &quot;6aa9bd11-a30f-4ea4-b613-298ef77a3b39&quot;,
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
    &quot;fact_id&quot;: &quot;4f636849-c6ff-4e1f-a115-d553bad0c80e&quot;,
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
    &quot;artifact_id&quot;: &quot;6aa9bd11-a30f-4ea4-b613-298ef77a3b39&quot;,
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
    &quot;fact_id&quot;: &quot;d4ef0b52-eae1-4bfd-a8e5-ec7bd40d1d36&quot;,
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
    &quot;artifact_id&quot;: &quot;6aa9bd11-a30f-4ea4-b613-298ef77a3b39&quot;,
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
    &quot;fact_id&quot;: &quot;03830a53-3fb9-411d-8c47-5fec9b5b4787&quot;,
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
    &quot;artifact_id&quot;: &quot;6aa9bd11-a30f-4ea4-b613-298ef77a3b39&quot;,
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
    &quot;fact_id&quot;: &quot;b62f6d6b-0b6e-4961-b7a2-d50424f5c258&quot;,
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
    &quot;artifact_id&quot;: &quot;6aa9bd11-a30f-4ea4-b613-298ef77a3b39&quot;,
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
    &quot;artifact_id&quot;: &quot;6aa9bd11-a30f-4ea4-b613-298ef77a3b39&quot;,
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
    &quot;fact_id&quot;: &quot;fe064168-7b4d-44a1-9758-3f48e65f19c5&quot;,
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
    &quot;artifact_id&quot;: &quot;da5f7a04-8d3e-4349-a5eb-4c5813f87186&quot;,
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
    &quot;fact_id&quot;: &quot;36fb8ad4-d0ed-47bc-b824-708c931ed1d9&quot;,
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
    &quot;artifact_id&quot;: &quot;da5f7a04-8d3e-4349-a5eb-4c5813f87186&quot;,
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
    &quot;fact_id&quot;: &quot;cabb23df-f83d-4667-8d3c-d344e2ac961e&quot;,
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
    &quot;artifact_id&quot;: &quot;da5f7a04-8d3e-4349-a5eb-4c5813f87186&quot;,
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
    &quot;fact_id&quot;: &quot;bff421ec-d551-4f4d-b7ad-f2d1e6ff629e&quot;,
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
    &quot;artifact_id&quot;: &quot;da5f7a04-8d3e-4349-a5eb-4c5813f87186&quot;,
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
    &quot;fact_id&quot;: &quot;38799e20-e246-4fdd-ac54-e4079a6949d3&quot;,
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
    &quot;artifact_id&quot;: &quot;da5f7a04-8d3e-4349-a5eb-4c5813f87186&quot;,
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
    &quot;artifact_id&quot;: &quot;da5f7a04-8d3e-4349-a5eb-4c5813f87186&quot;,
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
    &quot;fact_id&quot;: &quot;816f3f44-df3b-46b9-b6fb-968720b1576b&quot;,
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
    &quot;artifact_id&quot;: &quot;0ec46524-5261-498b-8ccb-1b913ef474a1&quot;,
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
    &quot;fact_id&quot;: &quot;bba174cf-4019-4cbc-98b5-9bb03e1656f8&quot;,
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
    &quot;artifact_id&quot;: &quot;0ec46524-5261-498b-8ccb-1b913ef474a1&quot;,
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
    &quot;fact_id&quot;: &quot;ffdba8e1-670e-418f-9958-713fa60fa18d&quot;,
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
    &quot;artifact_id&quot;: &quot;0ec46524-5261-498b-8ccb-1b913ef474a1&quot;,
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
    &quot;artifact_id&quot;: &quot;0ec46524-5261-498b-8ccb-1b913ef474a1&quot;,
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
    &quot;fact_id&quot;: &quot;5180a597-3a44-4e86-ab05-3693c1d0a478&quot;,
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
    &quot;artifact_id&quot;: &quot;f0c5355e-9ad0-4632-932e-2ec37115826f&quot;,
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
    &quot;fact_id&quot;: &quot;70123ee9-9ac8-4ddf-8a90-bc48e217d91d&quot;,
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
    &quot;artifact_id&quot;: &quot;f0c5355e-9ad0-4632-932e-2ec37115826f&quot;,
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
    &quot;fact_id&quot;: &quot;b95ccd95-9b40-4c6a-a551-d2b63d1ac689&quot;,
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
    &quot;artifact_id&quot;: &quot;f0c5355e-9ad0-4632-932e-2ec37115826f&quot;,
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
    &quot;fact_id&quot;: &quot;eae87e96-3ac6-4c0b-81c1-805208899695&quot;,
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
    &quot;artifact_id&quot;: &quot;f0c5355e-9ad0-4632-932e-2ec37115826f&quot;,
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
    &quot;fact_id&quot;: &quot;500e801b-1336-4e92-aec7-e49ae4df0536&quot;,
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
    &quot;artifact_id&quot;: &quot;f0c5355e-9ad0-4632-932e-2ec37115826f&quot;,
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
    &quot;artifact_id&quot;: &quot;f0c5355e-9ad0-4632-932e-2ec37115826f&quot;,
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
    &quot;fact_id&quot;: &quot;e33da539-bd52-4017-acdf-bec7b32f5bee&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;2fed8c62-9b9e-4b7b-b01e-dcac5bae9aa9&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;5c26991b-4c6d-4635-bf49-4dc23b1585b8&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;35c5dc16-554a-43fe-9b8a-49bce8644e07&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;0ba59f0b-e942-409b-9374-f088425b86f1&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;9ffb1c33-e52e-4a91-9243-6c86df51cb85&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;409c2b0b-3d1e-4937-8266-2d04099377e1&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;137c1783-85d7-4c26-bac1-efc865a41104&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;e6839c4c-c5e6-49c5-b611-ffed1ddda7f3&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;0cd0fc1b-e402-48fa-8b34-945a6dfa6277&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;artifact_id&quot;: &quot;139a6671-42be-4bea-be83-29266ca2fbd9&quot;,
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
    &quot;fact_id&quot;: &quot;ac9dbee4-992b-4950-b3d2-60fd40d6c954&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;eb8d531d-fb24-4d3a-abd6-ba0fcfd280d8&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;014aab62-d4a7-4118-8779-d95c7b381b74&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;4e9237e0-d84f-4bc9-bfcd-eee00992c8c2&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;038319e5-0158-4899-9d6e-cdaa59dbb520&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;518bac90-8b14-44ed-b9f1-5d8a590a55bb&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;6d8afd77-86e5-4654-8f9c-58d18ea633da&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;ee279a8b-7655-4c7e-a7e8-4f58d67fa7c3&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;e3f3d21e-207c-4815-95f4-c9da65e7d11d&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;f0488fc8-00e9-4310-9834-ae5263c5023c&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;artifact_id&quot;: &quot;0943af8b-aa4d-4b60-9f13-5d114b8b4c0c&quot;,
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
    &quot;fact_id&quot;: &quot;8b326f02-0b3a-43d7-830d-657b15a4b2d0&quot;,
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
    &quot;artifact_id&quot;: &quot;07049ae0-1efd-4d20-b094-424b1b2c5ee2&quot;,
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
    &quot;fact_id&quot;: &quot;a70ff636-e4c0-411b-8998-957a7741605d&quot;,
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
    &quot;artifact_id&quot;: &quot;07049ae0-1efd-4d20-b094-424b1b2c5ee2&quot;,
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
    &quot;fact_id&quot;: &quot;3feba91b-1122-41f2-b622-671744127fa7&quot;,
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
    &quot;artifact_id&quot;: &quot;07049ae0-1efd-4d20-b094-424b1b2c5ee2&quot;,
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
    &quot;fact_id&quot;: &quot;5f506b8f-54a2-4001-b113-25841b46cc94&quot;,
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
    &quot;artifact_id&quot;: &quot;07049ae0-1efd-4d20-b094-424b1b2c5ee2&quot;,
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
    &quot;fact_id&quot;: &quot;0aa0d39a-b860-4cc7-9521-dbc8aa287d35&quot;,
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
    &quot;artifact_id&quot;: &quot;07049ae0-1efd-4d20-b094-424b1b2c5ee2&quot;,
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
    &quot;artifact_id&quot;: &quot;07049ae0-1efd-4d20-b094-424b1b2c5ee2&quot;,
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
