# Business analytics manual review

Status: pending_review

Review the answer prose, scope, caveats, verified facts, and evidence for each case.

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
    &quot;fact_id&quot;: &quot;e1c7f210-8136-457d-80d3-ceb8e7b6d360&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;fact_id&quot;: &quot;a1a50175-9f6d-4203-8de0-fee333868264&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;fact_id&quot;: &quot;c5e54abb-83c7-4d1d-a382-97e6a67e25ee&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;fact_id&quot;: &quot;bede1419-6df8-44ad-b932-dadefd71debe&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;fact_id&quot;: &quot;ef1334ea-edec-48c3-beb7-6da7c1feb9a0&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;fact_id&quot;: &quot;906adfc7-4681-495a-b64f-30a31ee409f3&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;fact_id&quot;: &quot;d839da83-491e-4ac0-b573-d4e23ad53ae4&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;fact_id&quot;: &quot;b1cab61e-de9f-4867-8856-e2424c56b0e4&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;fact_id&quot;: &quot;3788b8c9-14c4-43ca-8559-52d99101417a&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;fact_id&quot;: &quot;32329695-1cb8-4588-9d21-ace63c5b7fa6&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
    &quot;artifact_id&quot;: &quot;8d9e4100-bae1-4764-a231-fa8815f0d163&quot;,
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
