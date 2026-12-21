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
    &quot;fact_id&quot;: &quot;ac3a6f3b-952e-49b1-9550-6f18221571a6&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;50530987.1414&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;608c8502-c14a-46aa-a636-f79fea337a01&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;54761440.3124&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;bcf8d5ca-55f8-412f-a829-47b100d25085&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;-4230453.1710&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;e77b60b0-ca68-4d6b-a10a-8f4a41f2a937&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;48236102.1896&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;db2879e2-073b-4641-a14a-e0488bb531ae&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;50000934.3838&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;4680f370-369d-48fd-b70e-809bcc85dcd4&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;-1764832.1942&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;90aee46f-e2cd-4217-9d3c-ed843f4f4f1c&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;51464208.2448&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;f6d14c82-b5fd-4e8f-8fab-43f481fb83a1&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;53337094.3517&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;c113955c-86ac-4365-a3cf-2aa0eb24e10b&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;-1872886.1069&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;4240c219-c757-4154-a916-83dd8c9601e0&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;50547244.2731&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;d06ea16e-b085-4b6c-bb95-c893cfdc7f32&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;49200897.0309&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;3c23154f-b598-48c2-88a3-2c4f3e5c9d0c&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;1346347.2422&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;9c08a3b6-2bce-466d-8237-0cff8758b546&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;54605808.5526&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;14849979-f9be-4d91-8ae8-25ea8cc82821&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;56521759.4463&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;3e0936c3-61bf-4b98-9014-c9cb6e91f2f5&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;-1915950.8937&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;148090fb-4aa3-4b2d-b7e7-6c70d7718905&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;255384350.4015&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;c9413c82-3914-483e-b4ce-66095e05737c&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;263822125.5251&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;e77ad230-718a-44a3-a6b2-e154409bde68&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;-8437775.1236&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;artifact_id&quot;: &quot;1cb69f63-6d90-4355-9a60-c4787c8a4bc5&quot;,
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
    &quot;fact_id&quot;: &quot;61b6362e-6e26-45cb-930d-bd3c4774fd4b&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-03-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-02&quot;,
    &quot;value&quot;: 1762,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;08b0c39e-2058-442b-9308-04a0c6340c4f&quot;,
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
    &quot;fact_id&quot;: &quot;2cdc3f6b-873a-48c9-a563-6ed35b36ba53&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-03&quot;,
    &quot;value&quot;: 1923,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;08b0c39e-2058-442b-9308-04a0c6340c4f&quot;,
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
    &quot;artifact_id&quot;: &quot;08b0c39e-2058-442b-9308-04a0c6340c4f&quot;,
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
    &quot;fact_id&quot;: &quot;59c73716-9c7a-476a-8021-fcc07aed2d52&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-02-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-01&quot;,
    &quot;value&quot;: &quot;258549593.2963&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
    &quot;fact_id&quot;: &quot;81688143-0e1c-4c7a-b11b-1edc4db9de75&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-02-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-01&quot;,
    &quot;value&quot;: 1914,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
    &quot;fact_id&quot;: &quot;2aa3ce8b-b17a-46eb-83ab-6a813259eda6&quot;,
    &quot;metric_id&quot;: &quot;average_order_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-02-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-01&quot;,
    &quot;value&quot;: &quot;135083.3821&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
    &quot;fact_id&quot;: &quot;9f23f7a4-d1b8-435f-88a8-9524dcef5a5e&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-03-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-02&quot;,
    &quot;value&quot;: &quot;239744055.5279&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
    &quot;fact_id&quot;: &quot;09216f69-0bcc-4dfc-8b2e-41aa23a9d737&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-03-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-02&quot;,
    &quot;value&quot;: 1759,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
    &quot;fact_id&quot;: &quot;dfa8d033-683f-413f-a8d3-7d5653111f3e&quot;,
    &quot;metric_id&quot;: &quot;average_order_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-03-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-02&quot;,
    &quot;value&quot;: &quot;136295.6541&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
    &quot;fact_id&quot;: &quot;4e1b0bd1-d5a7-4720-8d3e-9b1504fc6220&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-03&quot;,
    &quot;value&quot;: &quot;270586210.6273&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
    &quot;fact_id&quot;: &quot;b679f72f-8c14-44b4-8b1e-653a69c49acd&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-03&quot;,
    &quot;value&quot;: 1966,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
    &quot;fact_id&quot;: &quot;aa35479e-d577-4641-895c-30865167825c&quot;,
    &quot;metric_id&quot;: &quot;average_order_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1996-03&quot;,
    &quot;value&quot;: &quot;137632.8640&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
    &quot;artifact_id&quot;: &quot;d2f09595-4938-4dab-9938-894708c0954e&quot;,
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
  &quot;reference_turn_id&quot;: &quot;a4110ada-1cb4-4776-9263-a8c0008328af&quot;,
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
    &quot;fact_id&quot;: &quot;ac074001-c421-4b86-8c93-6673f4ea8335&quot;,
    &quot;metric_id&quot;: &quot;net_revenue_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;-8437775.1236&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d629b78c-0443-46b8-be50-dcae276209bd&quot;,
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
    &quot;fact_id&quot;: &quot;edaa1aa6-11fd-42c5-8bfb-2919bba4ceae&quot;,
    &quot;metric_id&quot;: &quot;order_count_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: 1923,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d629b78c-0443-46b8-be50-dcae276209bd&quot;,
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
    &quot;fact_id&quot;: &quot;e443c8d4-b451-497b-87e3-962899c3c941&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: 1880,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d629b78c-0443-46b8-be50-dcae276209bd&quot;,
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
    &quot;fact_id&quot;: &quot;d5ab9f39-2c31-400e-88ef-b767738672db&quot;,
    &quot;metric_id&quot;: &quot;average_order_value_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;137192.9930&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d629b78c-0443-46b8-be50-dcae276209bd&quot;,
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
    &quot;fact_id&quot;: &quot;53298ef3-7b4c-47b4-a83c-246d421ab44a&quot;,
    &quot;metric_id&quot;: &quot;average_order_value&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-04-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;135842.7396&quot;,
    &quot;unit&quot;: &quot;currency_per_order&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d629b78c-0443-46b8-be50-dcae276209bd&quot;,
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
    &quot;fact_id&quot;: &quot;b2aece9f-4c80-47fb-bbed-ea7b07ee2c40&quot;,
    &quot;metric_id&quot;: &quot;order_count_effect&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;-5870268.2502&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d629b78c-0443-46b8-be50-dcae276209bd&quot;,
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
    &quot;fact_id&quot;: &quot;4ec7fa4f-f988-4c27-bde4-74b450cc78a9&quot;,
    &quot;metric_id&quot;: &quot;aov_effect&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-05-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;-2567506.8734&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d629b78c-0443-46b8-be50-dcae276209bd&quot;,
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
    &quot;artifact_id&quot;: &quot;d629b78c-0443-46b8-be50-dcae276209bd&quot;,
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
    &quot;fact_id&quot;: &quot;338db1ef-cdd6-43f0-9f34-4fc51fcbcc58&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AMERICA&quot;,
    &quot;value&quot;: &quot;159485136.2071&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d80b2e38-bc88-4156-a93a-2d6a7f852a30&quot;,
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
    &quot;fact_id&quot;: &quot;cc60a54f-00bf-4c4b-bd43-57fb76e25816&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;AFRICA&quot;,
    &quot;value&quot;: &quot;156051733.2648&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d80b2e38-bc88-4156-a93a-2d6a7f852a30&quot;,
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
    &quot;fact_id&quot;: &quot;e93f606e-e251-432a-8ac3-1f1cd6ee11d9&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;EUROPE&quot;,
    &quot;value&quot;: &quot;153527565.0785&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d80b2e38-bc88-4156-a93a-2d6a7f852a30&quot;,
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
    &quot;fact_id&quot;: &quot;d2f229e2-710e-428a-8065-a7a1b564aea0&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;ASIA&quot;,
    &quot;value&quot;: &quot;150253012.2499&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d80b2e38-bc88-4156-a93a-2d6a7f852a30&quot;,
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
    &quot;fact_id&quot;: &quot;eda3b5e0-2c2f-48e2-a26b-2cb9d158e809&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer_region&quot;,
    &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
    &quot;value&quot;: &quot;149562412.6512&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;d80b2e38-bc88-4156-a93a-2d6a7f852a30&quot;,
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
    &quot;artifact_id&quot;: &quot;d80b2e38-bc88-4156-a93a-2d6a7f852a30&quot;,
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
