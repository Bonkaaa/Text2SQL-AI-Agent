# Business analytics manual review

Status: pending_review

Review the answer prose, scope, caveats, verified facts, and evidence for each case.

## BA01

- Manual status: pending_review
- Automated status: failed

### Expected rubric

Tính theo ngày đặt hàng và khu vực của khách hàng. Nêu tổng hai kỳ, chênh lệch tuyệt đối và %, khu vực có mức giảm tuyệt đối lớn nhất, và chiều biến động của doanh thu bình quân theo 31 và 30 ngày. Phân rã theo khu vực phải khớp chênh lệch tổng.

### Reviewer notes

(none)

### Actual answer

Doanh thu thuần giảm 8,437,775.1236 (−8,437,775.1236), từ 263,822,125.5251 đến 255,384,350.4015, tương ứng 3.1983%, từ 1995-03-01..1995-04-01 đến 1995-04-01..1995-05-01. Bình quân ngày tăng, từ 8,510,391.1460 lên 8,512,811.6801. AFRICA có mức đóng góp cùng chiều lớn nhất (−4,230,453.1710).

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
      &quot;dimension_value&quot;,
      &quot;baseline_value&quot;,
      &quot;period_value&quot;,
      &quot;delta&quot;,
      &quot;change_pct&quot;,
      &quot;baseline_per_day&quot;,
      &quot;period_per_day&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;dimension_value&quot;: &quot;TOTAL&quot;,
        &quot;baseline_value&quot;: &quot;263822125.5251&quot;,
        &quot;period_value&quot;: &quot;255384350.4015&quot;,
        &quot;delta&quot;: &quot;-8437775.1236&quot;,
        &quot;change_pct&quot;: &quot;-3.1983&quot;,
        &quot;baseline_per_day&quot;: &quot;8510391.1460&quot;,
        &quot;period_per_day&quot;: &quot;8512811.6801&quot;
      },
      {
        &quot;dimension_value&quot;: &quot;AFRICA&quot;,
        &quot;baseline_value&quot;: &quot;54761440.3124&quot;,
        &quot;period_value&quot;: &quot;50530987.1414&quot;,
        &quot;delta&quot;: &quot;-4230453.1710&quot;,
        &quot;change_pct&quot;: &quot;-7.7252&quot;,
        &quot;baseline_per_day&quot;: &quot;1766498.0746&quot;,
        &quot;period_per_day&quot;: &quot;1684366.2380&quot;
      },
      {
        &quot;dimension_value&quot;: &quot;AMERICA&quot;,
        &quot;baseline_value&quot;: &quot;50000934.3838&quot;,
        &quot;period_value&quot;: &quot;48236102.1896&quot;,
        &quot;delta&quot;: &quot;-1764832.1942&quot;,
        &quot;change_pct&quot;: &quot;-3.5296&quot;,
        &quot;baseline_per_day&quot;: &quot;1612933.3672&quot;,
        &quot;period_per_day&quot;: &quot;1607870.0730&quot;
      },
      {
        &quot;dimension_value&quot;: &quot;ASIA&quot;,
        &quot;baseline_value&quot;: &quot;53337094.3517&quot;,
        &quot;period_value&quot;: &quot;51464208.2448&quot;,
        &quot;delta&quot;: &quot;-1872886.1069&quot;,
        &quot;change_pct&quot;: &quot;-3.5114&quot;,
        &quot;baseline_per_day&quot;: &quot;1720551.4307&quot;,
        &quot;period_per_day&quot;: &quot;1715473.6082&quot;
      },
      {
        &quot;dimension_value&quot;: &quot;EUROPE&quot;,
        &quot;baseline_value&quot;: &quot;49200897.0309&quot;,
        &quot;period_value&quot;: &quot;50547244.2731&quot;,
        &quot;delta&quot;: &quot;1346347.2422&quot;,
        &quot;change_pct&quot;: &quot;2.7364&quot;,
        &quot;baseline_per_day&quot;: &quot;1587125.7107&quot;,
        &quot;period_per_day&quot;: &quot;1684908.1424&quot;
      },
      {
        &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
        &quot;baseline_value&quot;: &quot;56521759.4463&quot;,
        &quot;period_value&quot;: &quot;54605808.5526&quot;,
        &quot;delta&quot;: &quot;-1915950.8937&quot;,
        &quot;change_pct&quot;: &quot;-3.3898&quot;,
        &quot;baseline_per_day&quot;: &quot;1823282.5628&quot;,
        &quot;period_per_day&quot;: &quot;1820193.6184&quot;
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
    &quot;fact_id&quot;: &quot;d5605353-10ae-430b-9057-1cfec255ab96&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;2e37cb68-3949-4e3e-89d3-8d57190426eb&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;848501ec-b046-4b24-ad40-597b35901bc2&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;2242b23f-1002-479e-be56-9587f8d36bfb&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;3a3940a3-5e25-426f-9add-85c5dbd319b9&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;c3ba73f7-7624-483f-adfc-a4fcbc888300&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;7f1bb87c-4a6d-4d5e-a832-fdaa2fb34c65&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;d22869be-c11f-4043-a0c0-e426228ed300&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;db46cc4d-20c5-424d-81e6-90f2cc531654&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;17a0689e-babf-48ec-b188-57f260f79fa8&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;fc2e82f6-00fd-481e-ab9e-13d6f1bd6767&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;22ac83c1-b67d-4889-b926-d32963dae2c3&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;f8409daf-aeb3-439a-b640-c5b792a1f1e7&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;1d59e608-74f7-467c-9e3e-6ad3ccbd0def&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;a4276b6f-6450-4ff7-b974-e550cf52fc78&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
    &quot;fact_id&quot;: &quot;3ca328f5-fcc3-43dc-9ffc-44e094e4155d&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;0b95d56e-6369-4ee9-946e-5337436964c4&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;5672fdc6-9b0e-4715-a38a-8814402e82ca&quot;,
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
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;56100985-9f8d-4340-b24d-b0f9e7d8e4c7&quot;,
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
- Automated status: failed

### Expected rubric

Đếm đơn theo khóa đơn hàng, dùng 28 ngày cho tháng 2 và 31 cho tháng 3. Sửa tiền đề nếu số đơn thực tế tăng. Báo hướng của chỉ số theo ngày riêng với tổng tháng.

### Reviewer notes

(none)

### Actual answer

Số đơn tăng 161 (+161), từ 1,762 đến 1,923, tương ứng 9.1373%, từ 1995-02-01..1995-03-01 đến 1995-03-01..1995-04-01. Bình quân ngày giảm, từ 62.9286 xuống 62.0323.

### Analysis scope

<pre>
{
  &quot;source_id&quot;: &quot;tpch&quot;,
  &quot;analysis_type&quot;: &quot;period_comparison&quot;,
  &quot;metric_id&quot;: &quot;order_count&quot;,
  &quot;metric_version&quot;: &quot;1.0&quot;,
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;1995-03-01&quot;,
    &quot;end_date&quot;: &quot;1995-04-01&quot;,
    &quot;label&quot;: &quot;1995-03-01..1995-04-01&quot;,
    &quot;source&quot;: &quot;explicit&quot;,
    &quot;reference_date&quot;: null
  },
  &quot;baseline_period&quot;: {
    &quot;start_date&quot;: &quot;1995-02-01&quot;,
    &quot;end_date&quot;: &quot;1995-03-01&quot;,
    &quot;label&quot;: &quot;1995-02-01..1995-03-01&quot;,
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
    &quot;title&quot;: &quot;order_count theo kỳ&quot;,
    &quot;columns&quot;: [
      &quot;dimension_value&quot;,
      &quot;baseline_value&quot;,
      &quot;period_value&quot;,
      &quot;delta&quot;,
      &quot;change_pct&quot;,
      &quot;baseline_per_day&quot;,
      &quot;period_per_day&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;dimension_value&quot;: &quot;TOTAL&quot;,
        &quot;baseline_value&quot;: &quot;1762&quot;,
        &quot;period_value&quot;: &quot;1923&quot;,
        &quot;delta&quot;: &quot;161&quot;,
        &quot;change_pct&quot;: &quot;9.1373&quot;,
        &quot;baseline_per_day&quot;: &quot;62.9286&quot;,
        &quot;period_per_day&quot;: &quot;62.0323&quot;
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
    &quot;fact_id&quot;: &quot;e7d791eb-f25f-4e30-b2ca-c793af2178a4&quot;,
    &quot;metric_id&quot;: &quot;order_count&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;1923&quot;,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;b261f642-bd1d-42bc-94db-b9c32e72701c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;1762&quot;,
      &quot;period_value&quot;: &quot;1923&quot;,
      &quot;baseline_order_count&quot;: 1762,
      &quot;period_order_count&quot;: 1923,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;161&quot;,
      &quot;change_pct&quot;: &quot;9.1373&quot;,
      &quot;baseline_per_day&quot;: &quot;62.9286&quot;,
      &quot;period_per_day&quot;: &quot;62.0323&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;9c0b9bb6-76b9-40da-97ed-6aedd210f59f&quot;,
    &quot;metric_id&quot;: &quot;order_count_baseline&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-03-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;1762&quot;,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;b261f642-bd1d-42bc-94db-b9c32e72701c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT o_orderkey)&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;1762&quot;,
      &quot;period_value&quot;: &quot;1923&quot;,
      &quot;baseline_order_count&quot;: 1762,
      &quot;period_order_count&quot;: 1923,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;161&quot;,
      &quot;change_pct&quot;: &quot;9.1373&quot;,
      &quot;baseline_per_day&quot;: &quot;62.9286&quot;,
      &quot;period_per_day&quot;: &quot;62.0323&quot;
    }
  },
  {
    &quot;fact_id&quot;: &quot;d4b5c519-2637-4a7a-9bd1-c0fb7e564b7f&quot;,
    &quot;metric_id&quot;: &quot;order_count_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;all&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;161&quot;,
    &quot;unit&quot;: &quot;orders&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;b261f642-bd1d-42bc-94db-b9c32e72701c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;period value - baseline value&quot;,
    &quot;components&quot;: {
      &quot;dimension_key&quot;: &quot;TOTAL&quot;,
      &quot;dimension_value&quot;: &quot;TOTAL&quot;,
      &quot;baseline_value&quot;: &quot;1762&quot;,
      &quot;period_value&quot;: &quot;1923&quot;,
      &quot;baseline_order_count&quot;: 1762,
      &quot;period_order_count&quot;: 1923,
      &quot;is_total&quot;: true,
      &quot;delta&quot;: &quot;161&quot;,
      &quot;change_pct&quot;: &quot;9.1373&quot;,
      &quot;baseline_per_day&quot;: &quot;62.9286&quot;,
      &quot;period_per_day&quot;: &quot;62.0323&quot;
    }
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;b261f642-bd1d-42bc-94db-b9c32e72701c&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;sql&quot;: &quot;WITH control AS (SELECT CAST(COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-02-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-03-01&#x27; AS DATE)) AS TEXT) AS control_baseline_value, CAST(COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS TEXT) AS control_period_value, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-02-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-03-01&#x27; AS DATE)) AS control_baseline_order_count, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS control_period_order_count FROM orders WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-02-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) SELECT CAST(COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-02-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-03-01&#x27; AS DATE)) AS TEXT) AS baseline_value, CAST(COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS TEXT) AS period_value, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-02-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-03-01&#x27; AS DATE)) AS baseline_order_count, COUNT(DISTINCT orders.o_orderkey) FILTER(WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-03-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE)) AS period_order_count, (SELECT control_baseline_value FROM control) AS control_baseline_value, (SELECT control_period_value FROM control) AS control_period_value, (SELECT control_baseline_order_count FROM control) AS control_baseline_order_count, (SELECT control_period_order_count FROM control) AS control_period_order_count FROM orders WHERE orders.o_orderdate &gt;= CAST(&#x27;1995-02-01&#x27; AS DATE) AND orders.o_orderdate &lt; CAST(&#x27;1995-04-01&#x27; AS DATE) LIMIT 1000&quot;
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
- Automated status: failed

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
      &quot;average_order_value&quot;,
      &quot;coverage_status&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;month&quot;: &quot;1996-01-01&quot;,
        &quot;net_revenue&quot;: &quot;258549593.2963&quot;,
        &quot;order_count&quot;: 1914,
        &quot;average_order_value&quot;: &quot;135083.3821&quot;,
        &quot;coverage_status&quot;: &quot;Đủ độ phủ&quot;
      },
      {
        &quot;month&quot;: &quot;1996-02-01&quot;,
        &quot;net_revenue&quot;: &quot;239744055.5279&quot;,
        &quot;order_count&quot;: 1759,
        &quot;average_order_value&quot;: &quot;136295.6541&quot;,
        &quot;coverage_status&quot;: &quot;Đủ độ phủ&quot;
      },
      {
        &quot;month&quot;: &quot;1996-03-01&quot;,
        &quot;net_revenue&quot;: &quot;270586210.6273&quot;,
        &quot;order_count&quot;: 1966,
        &quot;average_order_value&quot;: &quot;137632.8640&quot;,
        &quot;coverage_status&quot;: &quot;Đủ độ phủ&quot;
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
    &quot;fact_id&quot;: &quot;e6a3a860-500d-4767-857a-01cca178a828&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
    &quot;fact_id&quot;: &quot;9ba348b2-2f72-4d3b-9699-6d800eb5a82c&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
    &quot;fact_id&quot;: &quot;ac0573d9-8c13-43e9-a2b0-5d4b7ccf8898&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
    &quot;fact_id&quot;: &quot;fee5e868-8cc6-46a1-b563-a744933e1e60&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
    &quot;fact_id&quot;: &quot;576e5471-3aa1-4506-8a81-26e65353b2e6&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
    &quot;fact_id&quot;: &quot;29a26a38-5e0c-4ff2-b5d8-ba1393656f05&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
    &quot;fact_id&quot;: &quot;7a342128-1970-4d95-b86d-cdc4db754788&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
    &quot;fact_id&quot;: &quot;9dc51804-99b5-4b5e-a01c-ca97362cec5e&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
    &quot;fact_id&quot;: &quot;38ed965c-7d1e-4a8d-97fd-87c44f667177&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
    &quot;artifact_id&quot;: &quot;42e23bfd-76d0-443b-99cf-dec2847bc991&quot;,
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
- Automated status: failed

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
  &quot;reference_turn_id&quot;: &quot;45fa0a77-de91-4f9f-91fb-a8f253a6d76d&quot;,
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
      &quot;baseline_order_count&quot;,
      &quot;period_order_count&quot;,
      &quot;baseline_aov&quot;,
      &quot;period_aov&quot;,
      &quot;revenue_delta&quot;,
      &quot;order_count_effect&quot;,
      &quot;aov_effect&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;baseline_order_count&quot;: 1923,
        &quot;period_order_count&quot;: 1880,
        &quot;baseline_aov&quot;: &quot;137192.9930&quot;,
        &quot;period_aov&quot;: &quot;135842.7396&quot;,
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
    &quot;fact_id&quot;: &quot;1a0926c2-c081-430e-aaea-06162d2e14c8&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;,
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
    &quot;fact_id&quot;: &quot;f166d17b-66d9-4633-a731-0f4cb6440213&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;,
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
    &quot;fact_id&quot;: &quot;13d06824-2099-4509-9719-7d34f6648b11&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;,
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
    &quot;fact_id&quot;: &quot;8c90e5dd-b455-4de1-b98b-0d401ebb436c&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;,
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
    &quot;fact_id&quot;: &quot;6f393008-8566-4963-8159-65e8b870829f&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;,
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
    &quot;fact_id&quot;: &quot;d578302e-bec2-4674-bfb1-75757fe81acc&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;,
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
    &quot;fact_id&quot;: &quot;d891590b-d390-450e-9433-af6e18ad26cb&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;,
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
    &quot;fact_id&quot;: &quot;5f56a937-722d-4bee-b229-94a3b81f5a19&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;,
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
    &quot;fact_id&quot;: &quot;423e2f64-2436-40ec-8579-85b9b0c42928&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
      &quot;period_per_day&quot;: &quot;8512811.6801&quot;,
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
    &quot;artifact_id&quot;: &quot;9c1abad3-dc2d-43af-a6c9-cab5f2a7b116&quot;,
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
- Automated status: failed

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
      &quot;dimension_value&quot;,
      &quot;actual&quot;,
      &quot;target&quot;,
      &quot;variance&quot;,
      &quot;achievement_pct&quot;
    ],
    &quot;column_formats&quot;: {},
    &quot;rows&quot;: [
      {
        &quot;dimension_value&quot;: &quot;AMERICA&quot;,
        &quot;actual&quot;: &quot;159485136.2071&quot;,
        &quot;target&quot;: null,
        &quot;variance&quot;: null,
        &quot;achievement_pct&quot;: null
      },
      {
        &quot;dimension_value&quot;: &quot;AFRICA&quot;,
        &quot;actual&quot;: &quot;156051733.2648&quot;,
        &quot;target&quot;: null,
        &quot;variance&quot;: null,
        &quot;achievement_pct&quot;: null
      },
      {
        &quot;dimension_value&quot;: &quot;EUROPE&quot;,
        &quot;actual&quot;: &quot;153527565.0785&quot;,
        &quot;target&quot;: null,
        &quot;variance&quot;: null,
        &quot;achievement_pct&quot;: null
      },
      {
        &quot;dimension_value&quot;: &quot;ASIA&quot;,
        &quot;actual&quot;: &quot;150253012.2499&quot;,
        &quot;target&quot;: null,
        &quot;variance&quot;: null,
        &quot;achievement_pct&quot;: null
      },
      {
        &quot;dimension_value&quot;: &quot;MIDDLE EAST&quot;,
        &quot;actual&quot;: &quot;149562412.6512&quot;,
        &quot;target&quot;: null,
        &quot;variance&quot;: null,
        &quot;achievement_pct&quot;: null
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
    &quot;fact_id&quot;: &quot;45272a9e-96df-4db4-9639-8ed741890afe&quot;,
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
    &quot;artifact_id&quot;: &quot;4930b6de-65c4-46a1-9d98-2a92509061af&quot;,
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
    &quot;fact_id&quot;: &quot;4bbae4bd-00a1-45ac-8194-a48dfe7a5ec8&quot;,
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
    &quot;artifact_id&quot;: &quot;4930b6de-65c4-46a1-9d98-2a92509061af&quot;,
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
    &quot;fact_id&quot;: &quot;3d40e9ef-c804-4cc5-8117-e92b1ba87cfe&quot;,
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
    &quot;artifact_id&quot;: &quot;4930b6de-65c4-46a1-9d98-2a92509061af&quot;,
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
    &quot;fact_id&quot;: &quot;177149b4-fbc2-40a6-ac34-152afc9ab8dd&quot;,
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
    &quot;artifact_id&quot;: &quot;4930b6de-65c4-46a1-9d98-2a92509061af&quot;,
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
    &quot;fact_id&quot;: &quot;fbf5ce14-a08b-4ab4-955b-cbd05bb9b69e&quot;,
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
    &quot;artifact_id&quot;: &quot;4930b6de-65c4-46a1-9d98-2a92509061af&quot;,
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
    &quot;artifact_id&quot;: &quot;4930b6de-65c4-46a1-9d98-2a92509061af&quot;,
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
    &quot;fact_id&quot;: &quot;87b8082a-499e-4247-bc81-3e9b180b59ce&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;HOUSEHOLD&quot;,
    &quot;value&quot;: 87,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 87,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;60c9e0f5-00dd-484e-9df8-087ac1b721fd&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;HOUSEHOLD&quot;,
      &quot;new_customers&quot;: 87
    }
  },
  {
    &quot;fact_id&quot;: &quot;2136001b-2925-48a9-b566-0721c87895d1&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;FURNITURE&quot;,
    &quot;value&quot;: 81,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 81,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;60c9e0f5-00dd-484e-9df8-087ac1b721fd&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;FURNITURE&quot;,
      &quot;new_customers&quot;: 81
    }
  },
  {
    &quot;fact_id&quot;: &quot;05262b7c-4a73-4842-b45d-c28584fb0c37&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;AUTOMOBILE&quot;,
    &quot;value&quot;: 80,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 80,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;60c9e0f5-00dd-484e-9df8-087ac1b721fd&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;AUTOMOBILE&quot;,
      &quot;new_customers&quot;: 80
    }
  },
  {
    &quot;fact_id&quot;: &quot;65578028-c9a9-4902-8cc3-25d356c98b00&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;MACHINERY&quot;,
    &quot;value&quot;: 79,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 79,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;60c9e0f5-00dd-484e-9df8-087ac1b721fd&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;COUNT(DISTINCT c_custkey) WHERE MIN(o_orderdate) IN period&quot;,
    &quot;components&quot;: {
      &quot;segment&quot;: &quot;MACHINERY&quot;,
      &quot;new_customers&quot;: 79
    }
  },
  {
    &quot;fact_id&quot;: &quot;ae54e978-105b-4787-8065-70a4fcb586d9&quot;,
    &quot;metric_id&quot;: &quot;customer_acquisition&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;BUILDING&quot;,
    &quot;value&quot;: 75,
    &quot;unit&quot;: &quot;customers&quot;,
    &quot;numerator&quot;: 75,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;60c9e0f5-00dd-484e-9df8-087ac1b721fd&quot;,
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
    &quot;artifact_id&quot;: &quot;60c9e0f5-00dd-484e-9df8-087ac1b721fd&quot;,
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
    &quot;fact_id&quot;: &quot;6ba03a3f-030c-4c60-a768-35fd237fb86e&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;FURNITURE&quot;,
    &quot;value&quot;: &quot;41.6361&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 341,
    &quot;denominator&quot;: 819,
    &quot;artifact_id&quot;: &quot;5d426a2e-9a77-436b-949c-65bd1daa61ed&quot;,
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
    &quot;fact_id&quot;: &quot;384c1e0f-bdd9-4750-9efb-aec29c74f982&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;HOUSEHOLD&quot;,
    &quot;value&quot;: &quot;41.6667&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 350,
    &quot;denominator&quot;: 840,
    &quot;artifact_id&quot;: &quot;5d426a2e-9a77-436b-949c-65bd1daa61ed&quot;,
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
    &quot;fact_id&quot;: &quot;8756c455-5d4c-43ba-8770-8cc6460b906a&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;BUILDING&quot;,
    &quot;value&quot;: &quot;45.3057&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 415,
    &quot;denominator&quot;: 916,
    &quot;artifact_id&quot;: &quot;5d426a2e-9a77-436b-949c-65bd1daa61ed&quot;,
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
    &quot;fact_id&quot;: &quot;a37060ba-66d9-4235-8777-e5599ceccfa9&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;AUTOMOBILE&quot;,
    &quot;value&quot;: &quot;46.3244&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 397,
    &quot;denominator&quot;: 857,
    &quot;artifact_id&quot;: &quot;5d426a2e-9a77-436b-949c-65bd1daa61ed&quot;,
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
    &quot;fact_id&quot;: &quot;8a4e182d-a269-4b23-95a0-1bee2dae54f4&quot;,
    &quot;metric_id&quot;: &quot;repeat_purchase_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;MACHINERY&quot;,
    &quot;value&quot;: &quot;47.619&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 420,
    &quot;denominator&quot;: 882,
    &quot;artifact_id&quot;: &quot;5d426a2e-9a77-436b-949c-65bd1daa61ed&quot;,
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
    &quot;artifact_id&quot;: &quot;5d426a2e-9a77-436b-949c-65bd1daa61ed&quot;,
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
    &quot;fact_id&quot;: &quot;dd344c2f-287d-470d-8f9e-6896e74c8da4&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;2257&quot;,
    &quot;value&quot;: &quot;1790357.9606&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;a8cdc310-a063-42b6-8e09-3c6f4ff6675a&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;1495&quot;,
    &quot;value&quot;: &quot;1506564.6845&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;80465b74-05c2-4f7e-a693-a1497de0758b&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;6055&quot;,
    &quot;value&quot;: &quot;1433729.5981&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;54276b75-d19a-46a4-af2c-890cabf9413f&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;6160&quot;,
    &quot;value&quot;: &quot;1417362.2676&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;28c5b402-48cc-4a10-a540-204a6a141e83&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;907&quot;,
    &quot;value&quot;: &quot;1411450.8384&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;f8f89212-167e-49da-ba82-8a6c7f25528d&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;4894&quot;,
    &quot;value&quot;: &quot;1404991.9478&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;e79127e1-69cc-48cf-a819-e44e667ee62c&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;2176&quot;,
    &quot;value&quot;: &quot;1389275.1842&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;feb22f3f-e263-4f84-87f7-fd3d1c871549&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;12547&quot;,
    &quot;value&quot;: &quot;1379876.5043&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;64010bef-b346-40e5-9813-df24a33a748a&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;2359&quot;,
    &quot;value&quot;: &quot;1367079.3436&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;953bddc6-21b5-4418-bd92-c057fd77ec6c&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;customer&quot;,
    &quot;dimension_value&quot;: &quot;13609&quot;,
    &quot;value&quot;: &quot;1364676.0221&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;artifact_id&quot;: &quot;7524a616-8148-4427-872f-2781a31dd457&quot;,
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
    &quot;fact_id&quot;: &quot;7a57f54b-6052-4830-995e-0778f71a9889&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;AUTOMOBILE&quot;,
    &quot;value&quot;: &quot;25.4643&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;38796033.8742&quot;,
    &quot;denominator&quot;: &quot;152354597.0970&quot;,
    &quot;artifact_id&quot;: &quot;5820f364-e429-4240-81ec-d232511c7be6&quot;,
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
    &quot;fact_id&quot;: &quot;1803a998-db38-4b76-a760-258a58a5376c&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;BUILDING&quot;,
    &quot;value&quot;: &quot;25.3155&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;39100449.3941&quot;,
    &quot;denominator&quot;: &quot;154452402.2917&quot;,
    &quot;artifact_id&quot;: &quot;5820f364-e429-4240-81ec-d232511c7be6&quot;,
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
    &quot;fact_id&quot;: &quot;c67f74df-498a-4fd1-bacb-1600fa03a3f6&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;MACHINERY&quot;,
    &quot;value&quot;: &quot;25.1704&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;40242160.9296&quot;,
    &quot;denominator&quot;: &quot;159878677.8181&quot;,
    &quot;artifact_id&quot;: &quot;5820f364-e429-4240-81ec-d232511c7be6&quot;,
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
    &quot;fact_id&quot;: &quot;486e9965-c2b0-4044-82d9-c8c4bde4eb10&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;FURNITURE&quot;,
    &quot;value&quot;: &quot;25.0844&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;38348269.5719&quot;,
    &quot;denominator&quot;: &quot;152876939.9319&quot;,
    &quot;artifact_id&quot;: &quot;5820f364-e429-4240-81ec-d232511c7be6&quot;,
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
    &quot;fact_id&quot;: &quot;b6705a2c-800f-4a96-9cbe-9da3357c05b1&quot;,
    &quot;metric_id&quot;: &quot;customer_concentration_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;HOUSEHOLD&quot;,
    &quot;value&quot;: &quot;24.534&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;36633417.8801&quot;,
    &quot;denominator&quot;: &quot;149317242.3128&quot;,
    &quot;artifact_id&quot;: &quot;5820f364-e429-4240-81ec-d232511c7be6&quot;,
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
    &quot;artifact_id&quot;: &quot;5820f364-e429-4240-81ec-d232511c7be6&quot;,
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
  &quot;period&quot;: {
    &quot;start_date&quot;: &quot;2026-10-01&quot;,
    &quot;end_date&quot;: &quot;2026-11-01&quot;,
    &quot;label&quot;: &quot;Tháng 10/2026&quot;,
    &quot;source&quot;: &quot;relative&quot;,
    &quot;reference_date&quot;: &quot;2026-11-30&quot;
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
    &quot;fact_id&quot;: &quot;91a849b0-9c8d-4a06-851a-64c39880ccf8&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE BURNISHED TIN&quot;,
    &quot;value&quot;: &quot;53.6646&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;2032719.5372&quot;,
    &quot;denominator&quot;: &quot;3787823.3272&quot;,
    &quot;artifact_id&quot;: &quot;98188d42-03a8-4163-88a3-059e6f1ae9b4&quot;,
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
    &quot;fact_id&quot;: &quot;7e11963b-1e73-480b-abcd-d3dd61a461ca&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE ANODIZED TIN&quot;,
    &quot;value&quot;: &quot;55.7654&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;3077142.0912&quot;,
    &quot;denominator&quot;: &quot;5518015.5212&quot;,
    &quot;artifact_id&quot;: &quot;98188d42-03a8-4163-88a3-059e6f1ae9b4&quot;,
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
    &quot;fact_id&quot;: &quot;4e7242f9-bc74-4860-98df-392c5583b1e0&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;PROMO ANODIZED COPPER&quot;,
    &quot;value&quot;: &quot;57.8611&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;2263226.9915&quot;,
    &quot;denominator&quot;: &quot;3911482.0915&quot;,
    &quot;artifact_id&quot;: &quot;98188d42-03a8-4163-88a3-059e6f1ae9b4&quot;,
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
    &quot;fact_id&quot;: &quot;f2afed89-79f4-4b19-b84d-d84e6218d0d3&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;SMALL ANODIZED NICKEL&quot;,
    &quot;value&quot;: &quot;58.1813&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;3631229.8194&quot;,
    &quot;denominator&quot;: &quot;6241234.0494&quot;,
    &quot;artifact_id&quot;: &quot;98188d42-03a8-4163-88a3-059e6f1ae9b4&quot;,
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
    &quot;fact_id&quot;: &quot;abc8a153-0e30-481e-b7bc-cef806cc77ed&quot;,
    &quot;metric_id&quot;: &quot;estimated_gross_margin&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;SMALL ANODIZED COPPER&quot;,
    &quot;value&quot;: &quot;58.3927&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;3570264.0004&quot;,
    &quot;denominator&quot;: &quot;6114228.1804&quot;,
    &quot;artifact_id&quot;: &quot;98188d42-03a8-4163-88a3-059e6f1ae9b4&quot;,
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
    &quot;artifact_id&quot;: &quot;98188d42-03a8-4163-88a3-059e6f1ae9b4&quot;,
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
    &quot;fact_id&quot;: &quot;d8687386-ed3b-46bc-9813-f28f06200ab0&quot;,
    &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;BUILDING&quot;,
    &quot;value&quot;: &quot;5.0552&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;8223660.4483&quot;,
    &quot;denominator&quot;: &quot;162676062.74&quot;,
    &quot;artifact_id&quot;: &quot;f542d9f6-bc02-4833-be52-f1628842c0ef&quot;,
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
    &quot;fact_id&quot;: &quot;ab4661fb-41bf-40c5-a39a-fdcb0d1adeae&quot;,
    &quot;metric_id&quot;: &quot;weighted_discount_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;market_segment&quot;,
    &quot;dimension_value&quot;: &quot;AUTOMOBILE&quot;,
    &quot;value&quot;: &quot;5.0175&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;8048140.063&quot;,
    &quot;denominator&quot;: &quot;160402737.16&quot;,
    &quot;artifact_id&quot;: &quot;f542d9f6-bc02-4833-be52-f1628842c0ef&quot;,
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
    &quot;artifact_id&quot;: &quot;f542d9f6-bc02-4833-be52-f1628842c0ef&quot;,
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
    &quot;fact_id&quot;: &quot;d91e082d-6bca-4987-923a-49505cb3becc&quot;,
    &quot;metric_id&quot;: &quot;net_revenue&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;total&quot;,
    &quot;dimension_value&quot;: &quot;total&quot;,
    &quot;value&quot;: &quot;10894355.043&quot;,
    &quot;unit&quot;: &quot;currency&quot;,
    &quot;numerator&quot;: &quot;10894355.043&quot;,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;77229cb1-a85e-4832-bfe7-40d148bad24c&quot;,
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
    &quot;artifact_id&quot;: &quot;77229cb1-a85e-4832-bfe7-40d148bad24c&quot;,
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
    &quot;fact_id&quot;: &quot;d8e35b5b-0c1c-4b66-bab1-a4a6846f185c&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;ECONOMY POLISHED COPPER&quot;,
    &quot;value&quot;: &quot;64.8148&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 35,
    &quot;denominator&quot;: 54,
    &quot;artifact_id&quot;: &quot;524c69a6-126e-4022-84b6-e9a4e7979884&quot;,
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
    &quot;fact_id&quot;: &quot;3d6d1c08-6ed8-49b4-832b-33016cadb427&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;ECONOMY PLATED BRASS&quot;,
    &quot;value&quot;: &quot;64.0000&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 32,
    &quot;denominator&quot;: 50,
    &quot;artifact_id&quot;: &quot;524c69a6-126e-4022-84b6-e9a4e7979884&quot;,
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
    &quot;fact_id&quot;: &quot;4d259033-e74b-4631-bccc-fa28f807612e&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;SMALL BRUSHED NICKEL&quot;,
    &quot;value&quot;: &quot;63.4921&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 40,
    &quot;denominator&quot;: 63,
    &quot;artifact_id&quot;: &quot;524c69a6-126e-4022-84b6-e9a4e7979884&quot;,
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
    &quot;fact_id&quot;: &quot;af1897ff-e011-4125-b32a-20bf636ec274&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM BRUSHED NICKEL&quot;,
    &quot;value&quot;: &quot;62.1622&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 23,
    &quot;denominator&quot;: 37,
    &quot;artifact_id&quot;: &quot;524c69a6-126e-4022-84b6-e9a4e7979884&quot;,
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
    &quot;fact_id&quot;: &quot;92fe6cf5-75c5-43f0-bcf6-4e90e83616c6&quot;,
    &quot;metric_id&quot;: &quot;returned_line_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;ECONOMY POLISHED STEEL&quot;,
    &quot;value&quot;: &quot;61.7021&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 29,
    &quot;denominator&quot;: 47,
    &quot;artifact_id&quot;: &quot;524c69a6-126e-4022-84b6-e9a4e7979884&quot;,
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
    &quot;artifact_id&quot;: &quot;524c69a6-126e-4022-84b6-e9a4e7979884&quot;,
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
    &quot;fact_id&quot;: &quot;cd4d6a6b-33e6-45e5-ae99-319074401c11&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#54&quot;,
    &quot;value&quot;: &quot;2468.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8ef6c90b-dd42-4665-9be2-c0e996d8fbeb&quot;,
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
    &quot;fact_id&quot;: &quot;79b958ba-ac4a-4e56-bd99-3022de2598c9&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#14&quot;,
    &quot;value&quot;: &quot;2359.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8ef6c90b-dd42-4665-9be2-c0e996d8fbeb&quot;,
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
    &quot;fact_id&quot;: &quot;ed73c5a0-b5b5-460e-b898-ecc688d61e80&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#42&quot;,
    &quot;value&quot;: &quot;1895.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8ef6c90b-dd42-4665-9be2-c0e996d8fbeb&quot;,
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
    &quot;fact_id&quot;: &quot;a6640094-5d65-4053-833e-94aece0772cc&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#34&quot;,
    &quot;value&quot;: &quot;1771.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8ef6c90b-dd42-4665-9be2-c0e996d8fbeb&quot;,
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
    &quot;fact_id&quot;: &quot;8bb637da-40ed-43a3-bea0-91418c881afd&quot;,
    &quot;metric_id&quot;: &quot;brand_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#23&quot;,
    &quot;value&quot;: &quot;1765.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;8ef6c90b-dd42-4665-9be2-c0e996d8fbeb&quot;,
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
    &quot;artifact_id&quot;: &quot;8ef6c90b-dd42-4665-9be2-c0e996d8fbeb&quot;,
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
    &quot;fact_id&quot;: &quot;98cbcdff-d65b-4747-a40a-f8027e046157&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#13&quot;,
    &quot;value&quot;: &quot;18.2382&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 147,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;3a4d8c76-fdf9-41bd-9666-31af722636b3&quot;,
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
    &quot;fact_id&quot;: &quot;a41ba5fb-c072-47fb-af59-d0742076f8e3&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#42&quot;,
    &quot;value&quot;: &quot;17.9901&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 145,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;3a4d8c76-fdf9-41bd-9666-31af722636b3&quot;,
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
    &quot;fact_id&quot;: &quot;0ee6e94c-6223-4ff8-9528-286337c28793&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#32&quot;,
    &quot;value&quot;: &quot;17.3697&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 140,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;3a4d8c76-fdf9-41bd-9666-31af722636b3&quot;,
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
    &quot;fact_id&quot;: &quot;b1f32717-6d8b-4a19-9e0c-80a2a6d1571d&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#15&quot;,
    &quot;value&quot;: &quot;16.3772&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 132,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;3a4d8c76-fdf9-41bd-9666-31af722636b3&quot;,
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
    &quot;fact_id&quot;: &quot;4a50dc8a-3764-4510-ab0b-812c765169c9&quot;,
    &quot;metric_id&quot;: &quot;brand_attach_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_brand&quot;,
    &quot;dimension_value&quot;: &quot;Brand#25&quot;,
    &quot;value&quot;: &quot;16.129&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 130,
    &quot;denominator&quot;: 806,
    &quot;artifact_id&quot;: &quot;3a4d8c76-fdf9-41bd-9666-31af722636b3&quot;,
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
    &quot;artifact_id&quot;: &quot;3a4d8c76-fdf9-41bd-9666-31af722636b3&quot;,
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
    &quot;fact_id&quot;: &quot;79e8bde7-02d5-4685-9ad8-f44abe046ffc&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE ANODIZED TIN&quot;,
    &quot;value&quot;: &quot;283.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;697de3ef-0f35-46c6-999c-63139f7f49e0&quot;,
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
    &quot;fact_id&quot;: &quot;a7bf1864-2bf7-4566-b639-c6feb6361095&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;STANDARD BRUSHED COPPER&quot;,
    &quot;value&quot;: &quot;126.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;697de3ef-0f35-46c6-999c-63139f7f49e0&quot;,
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
    &quot;fact_id&quot;: &quot;b34fb083-6456-4b46-80de-230dbb5ce361&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM ANODIZED BRASS&quot;,
    &quot;value&quot;: &quot;121.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;697de3ef-0f35-46c6-999c-63139f7f49e0&quot;,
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
    &quot;fact_id&quot;: &quot;4daa9bb9-1aad-4907-9ce8-2aafdac7b2f5&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM BURNISHED BRASS&quot;,
    &quot;value&quot;: &quot;97.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;697de3ef-0f35-46c6-999c-63139f7f49e0&quot;,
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
    &quot;fact_id&quot;: &quot;7a74e862-927a-4da9-afe8-f2bc7a94dddf&quot;,
    &quot;metric_id&quot;: &quot;product_type_quantity_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM POLISHED COPPER&quot;,
    &quot;value&quot;: &quot;81.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;697de3ef-0f35-46c6-999c-63139f7f49e0&quot;,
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
    &quot;artifact_id&quot;: &quot;697de3ef-0f35-46c6-999c-63139f7f49e0&quot;,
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
    &quot;fact_id&quot;: &quot;ffbc1702-3572-4124-a342-8fd032024f5b&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1994-09-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1994-10-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1994-09&quot;,
    &quot;value&quot;: &quot;1818.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;c744783b-d5ad-4aa4-8d3a-ad7844e1db8f&quot;,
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
    &quot;fact_id&quot;: &quot;9584c503-c415-484e-b9d2-1b15f5a08ae8&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1994-12-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-01-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1994-12&quot;,
    &quot;value&quot;: &quot;1609.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;c744783b-d5ad-4aa4-8d3a-ad7844e1db8f&quot;,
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
    &quot;fact_id&quot;: &quot;9d75893c-9bab-4f24-98c5-e149e4c8e031&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1994-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1994-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1994-03&quot;,
    &quot;value&quot;: &quot;1505.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;c744783b-d5ad-4aa4-8d3a-ad7844e1db8f&quot;,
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
    &quot;fact_id&quot;: &quot;ec64ca9e-6dff-4092-8d04-bce99ab06375&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-03&quot;,
    &quot;value&quot;: &quot;1770.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;c744783b-d5ad-4aa4-8d3a-ad7844e1db8f&quot;,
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
    &quot;fact_id&quot;: &quot;46801eff-1258-4b51-b809-fea3a98af01d&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-11-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-12-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-11&quot;,
    &quot;value&quot;: &quot;1611.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;c744783b-d5ad-4aa4-8d3a-ad7844e1db8f&quot;,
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
    &quot;fact_id&quot;: &quot;9be82d8c-1055-4826-9a68-bc7f2e21d4a5&quot;,
    &quot;metric_id&quot;: &quot;ordered_quantity&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1995-08-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1995-09-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;month&quot;,
    &quot;dimension_value&quot;: &quot;1995-08&quot;,
    &quot;value&quot;: &quot;1528.00&quot;,
    &quot;unit&quot;: &quot;quantity&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;c744783b-d5ad-4aa4-8d3a-ad7844e1db8f&quot;,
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
    &quot;artifact_id&quot;: &quot;c744783b-d5ad-4aa4-8d3a-ad7844e1db8f&quot;,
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
    &quot;fact_id&quot;: &quot;b4dbe62f-fa56-4d9f-8979-55879bc61f7b&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;STANDARD BRUSHED COPPER&quot;,
    &quot;value&quot;: &quot;5.8992&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;185.00&quot;,
    &quot;denominator&quot;: &quot;3136.00&quot;,
    &quot;artifact_id&quot;: &quot;61437a60-8e7d-44c1-a5a6-91ce924689df&quot;,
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
    &quot;fact_id&quot;: &quot;905fae70-b607-4686-828f-93a7a3c3709e&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE BURNISHED NICKEL&quot;,
    &quot;value&quot;: &quot;5.7558&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;206.00&quot;,
    &quot;denominator&quot;: &quot;3579.00&quot;,
    &quot;artifact_id&quot;: &quot;61437a60-8e7d-44c1-a5a6-91ce924689df&quot;,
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
    &quot;fact_id&quot;: &quot;e398d5d2-8839-4188-93f8-3a621bdbc271&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;MEDIUM ANODIZED COPPER&quot;,
    &quot;value&quot;: &quot;5.3302&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;201.00&quot;,
    &quot;denominator&quot;: &quot;3771.00&quot;,
    &quot;artifact_id&quot;: &quot;61437a60-8e7d-44c1-a5a6-91ce924689df&quot;,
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
    &quot;fact_id&quot;: &quot;f0b53fe2-a109-4552-9d80-b0ec3247ebeb&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;LARGE PLATED STEEL&quot;,
    &quot;value&quot;: &quot;4.3776&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;217.00&quot;,
    &quot;denominator&quot;: &quot;4957.00&quot;,
    &quot;artifact_id&quot;: &quot;61437a60-8e7d-44c1-a5a6-91ce924689df&quot;,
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
    &quot;fact_id&quot;: &quot;ab3a16c4-7243-4193-9fb4-53b3b6274e9a&quot;,
    &quot;metric_id&quot;: &quot;first_sale_quantity_share&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1993-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1993-04-01&quot;,
    &quot;date_column&quot;: &quot;orders.o_orderdate&quot;,
    &quot;dimension_id&quot;: &quot;product_type&quot;,
    &quot;dimension_value&quot;: &quot;PROMO ANODIZED COPPER&quot;,
    &quot;value&quot;: &quot;4.1325&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: &quot;136.00&quot;,
    &quot;denominator&quot;: &quot;3291.00&quot;,
    &quot;artifact_id&quot;: &quot;61437a60-8e7d-44c1-a5a6-91ce924689df&quot;,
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
    &quot;artifact_id&quot;: &quot;61437a60-8e7d-44c1-a5a6-91ce924689df&quot;,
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
    &quot;fact_id&quot;: &quot;8a6c70c7-1856-4842-8c1c-99307fcef282&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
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
    &quot;artifact_id&quot;: &quot;acb1f224-8f12-45a8-8c65-0a2899d8a5b4&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;41aea513-3a5a-4c13-a643-7f8c8a3db87f&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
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
    &quot;artifact_id&quot;: &quot;acb1f224-8f12-45a8-8c65-0a2899d8a5b4&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;d832878b-ca75-475b-be3a-59ffa3b6c681&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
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
    &quot;artifact_id&quot;: &quot;acb1f224-8f12-45a8-8c65-0a2899d8a5b4&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;530e3673-5584-405d-9e01-428b17d9b517&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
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
    &quot;artifact_id&quot;: &quot;acb1f224-8f12-45a8-8c65-0a2899d8a5b4&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;a0a08dd6-6b92-4ebd-9fff-26e7f9e5dc45&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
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
    &quot;artifact_id&quot;: &quot;acb1f224-8f12-45a8-8c65-0a2899d8a5b4&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;3fa43050-d367-40c5-9eb6-0b1e2b923a6f&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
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
    &quot;artifact_id&quot;: &quot;acb1f224-8f12-45a8-8c65-0a2899d8a5b4&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  },
  {
    &quot;fact_id&quot;: &quot;92744638-3343-4741-9916-8f2163e081a7&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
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
    &quot;artifact_id&quot;: &quot;acb1f224-8f12-45a8-8c65-0a2899d8a5b4&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100.0 * (COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL AND l_receiptdate &gt; l_commitdate)) / NULLIF((COUNT(*) FILTER (WHERE l_receiptdate IS NOT NULL)), 0)&quot;
  }
]
</pre>

### Executed evidence

<pre>
[
  {
    &quot;artifact_id&quot;: &quot;acb1f224-8f12-45a8-8c65-0a2899d8a5b4&quot;,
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
  &quot;reference_turn_id&quot;: &quot;c647ce09-0aa3-477d-b6a1-3ed265e3457d&quot;,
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
    &quot;fact_id&quot;: &quot;c264d28a-77cb-4541-8ffc-73d2d594caaa&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;RAIL&quot;,
    &quot;value&quot;: 98,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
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
    &quot;fact_id&quot;: &quot;01c2bccc-b268-40d4-b5d7-39320042239b&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;REG AIR&quot;,
    &quot;value&quot;: 67,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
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
    &quot;fact_id&quot;: &quot;7117acd4-c51b-406c-9933-67a9e477ca42&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;MAIL&quot;,
    &quot;value&quot;: 57,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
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
    &quot;fact_id&quot;: &quot;5a323b51-183d-4cf7-bc2b-73dc5100e310&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;SHIP&quot;,
    &quot;value&quot;: 50,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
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
    &quot;fact_id&quot;: &quot;f54b7839-43b1-4739-9393-4d861835d969&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;AIR&quot;,
    &quot;value&quot;: 42,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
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
    &quot;fact_id&quot;: &quot;d9813fce-83ae-414f-8619-5f062349464f&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;FOB&quot;,
    &quot;value&quot;: 33,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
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
    &quot;fact_id&quot;: &quot;620afda9-8d1d-457b-9e8d-6a43b0b1bd7a&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;TRUCK&quot;,
    &quot;value&quot;: 21,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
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
    &quot;fact_id&quot;: &quot;5bd45e6c-e687-4a9c-861f-d531680ebebf&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-03-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;scope&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;63.5174&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 4612,
    &quot;denominator&quot;: 7261,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * late_lines / received_lines&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;e217787d-0686-4ea9-8969-37ef001dc4e0&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-03-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;scope&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;64.0267&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 4980,
    &quot;denominator&quot;: 7778,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;100 * late_lines / received_lines&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;71b8c15b-a083-4de6-9923-ed237a30f343&quot;,
    &quot;metric_id&quot;: &quot;late_delivery_rate_change&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;scope&quot;,
    &quot;dimension_value&quot;: &quot;TOTAL&quot;,
    &quot;value&quot;: &quot;0.5093&quot;,
    &quot;unit&quot;: &quot;percentage_points&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
    &quot;task_id&quot;: &quot;task_1&quot;,
    &quot;formula&quot;: &quot;rate_march - rate_feb&quot;,
    &quot;components&quot;: {}
  },
  {
    &quot;fact_id&quot;: &quot;e457fbbd-c772-47f6-845c-02b16771cd67&quot;,
    &quot;metric_id&quot;: &quot;late_lines_delta_contribution&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-02-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;ship_mode&quot;,
    &quot;dimension_value&quot;: &quot;RAIL&quot;,
    &quot;value&quot;: 98,
    &quot;unit&quot;: &quot;lines&quot;,
    &quot;numerator&quot;: null,
    &quot;denominator&quot;: null,
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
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
    &quot;artifact_id&quot;: &quot;3ac8e383-09c1-4d69-ae72-54febe66b060&quot;,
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
- Automated status: not_run

### Expected rubric

Dùng chênh ngày nhận trừ ngày cam kết lớn hơn bảy ngày. Trả số dòng nhận, số dòng trễ nặng và tỷ lệ. Xếp theo số dòng trễ nặng, dùng mã nhà cung cấp khi đồng hạng. Tín hiệu dùng để ưu tiên kiểm tra quy trình.

### Reviewer notes

(none)

No live response was recorded for this case.

## BA24

- Manual status: pending_review
- Automated status: not_run

### Expected rubric

Lấy chênh giữa ngày đặt và ngày nhận muộn nhất của từng đơn. Tính p90 nội suy trên các đơn có mọi dòng được ghi nhận trước 01/04/1996, báo riêng số đơn nhận xong và số chưa xong theo khu vực khách hàng. p90 chỉ đại diện cho các đơn đã nhận xong.

### Reviewer notes

(none)

No live response was recorded for this case.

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
    &quot;fact_id&quot;: &quot;f15077f4-fe80-4f14-a86c-fe568dc912a2&quot;,
    &quot;metric_id&quot;: &quot;on_time_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;receipt_month&quot;,
    &quot;dimension_value&quot;: &quot;1996-01-01&quot;,
    &quot;value&quot;: &quot;36.8822&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 2903,
    &quot;denominator&quot;: 7871,
    &quot;artifact_id&quot;: &quot;8fdbf353-d458-4dec-b529-ad925b62bf8e&quot;,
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
    &quot;fact_id&quot;: &quot;28e09246-64a5-4b47-86c9-75d3bea89859&quot;,
    &quot;metric_id&quot;: &quot;on_time_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;receipt_month&quot;,
    &quot;dimension_value&quot;: &quot;1996-02-01&quot;,
    &quot;value&quot;: &quot;36.4826&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 2649,
    &quot;denominator&quot;: 7261,
    &quot;artifact_id&quot;: &quot;8fdbf353-d458-4dec-b529-ad925b62bf8e&quot;,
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
    &quot;fact_id&quot;: &quot;dae7d332-7612-4417-9e01-3d799b435fea&quot;,
    &quot;metric_id&quot;: &quot;on_time_delivery_rate&quot;,
    &quot;metric_version&quot;: &quot;1.0&quot;,
    &quot;source_id&quot;: &quot;tpch&quot;,
    &quot;period_start&quot;: &quot;1996-01-01&quot;,
    &quot;period_end_exclusive&quot;: &quot;1996-04-01&quot;,
    &quot;date_column&quot;: &quot;lineitem.l_receiptdate&quot;,
    &quot;dimension_id&quot;: &quot;receipt_month&quot;,
    &quot;dimension_value&quot;: &quot;1996-03-01&quot;,
    &quot;value&quot;: &quot;35.9733&quot;,
    &quot;unit&quot;: &quot;percent&quot;,
    &quot;numerator&quot;: 2798,
    &quot;denominator&quot;: 7778,
    &quot;artifact_id&quot;: &quot;8fdbf353-d458-4dec-b529-ad925b62bf8e&quot;,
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
    &quot;artifact_id&quot;: &quot;8fdbf353-d458-4dec-b529-ad925b62bf8e&quot;,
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
- Automated status: not_run

### Expected rubric

Tính lượng đặt × ps_supplycost theo cặp SKU–nhà cung cấp. Trả giá vốn từng nguồn và tỷ trọng trên toàn bộ giá vốn quý. Trả cộng dồn cả năm nguồn theo mẫu số toàn nguồn. KPI là ước tính trên dòng đặt hàng, TPC-H không có hóa đơn mua hàng.

### Reviewer notes

(none)

No live response was recorded for this case.

## BA27

- Manual status: pending_review
- Automated status: not_run

### Expected rubric

Lọc khối lượng đặt quý theo SKU và lọc ps_availqty ở cấp cặp SKU–nhà cung cấp trước khi so sánh. Trả lượng đặt, các mã nguồn rẻ/đắt nhất, giá và chênh giá trên một đơn vị. Mức cung ứng và giá lấy từ snapshot danh mục.

### Reviewer notes

(none)

No live response was recorded for this case.

## BA28

- Manual status: pending_review
- Automated status: not_run

### Expected rubric

Đếm nhà cung cấp thực có trên lineitem trong kỳ. Kiểm tra có ít nhất một mã khác trong partsupp với ps_availqty &gt; 0. Trả lượng đặt và số nguồn khác. Danh mục chỉ gợi ý nguồn để xác minh khả năng thay thế.

### Reviewer notes

(none)

No live response was recorded for this case.

## BA29

- Manual status: pending_review
- Automated status: not_run

### Expected rubric

Tính ps_availqty × ps_supplycost cho từng cặp SKU–nhà cung cấp rồi nhóm theo khu vực của nhà cung cấp. Mẫu số là tổng giá trị cùng snapshot. Nêu đúng bản chất là lượng sẵn cung ứng, không suy diễn tồn kho nội bộ hay cuối kỳ.

### Reviewer notes

(none)

No live response was recorded for this case.

## BA30

- Manual status: pending_review
- Automated status: not_run

### Expected rubric

Nêu thiếu tồn kho theo SKU, kho và thời gian, cùng dữ liệu nhu cầu không được đáp ứng như đơn hủy, đơn chờ hoặc lượt thử đặt hàng. ps_availqty là số liệu theo cặp SKU–nhà cung cấp trong snapshot. Không dùng doanh số bằng 0 để suy ra đã hết hàng, cũng không đưa ra số mất doanh thu.

### Reviewer notes

(none)

No live response was recorded for this case.
