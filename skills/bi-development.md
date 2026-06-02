# SKILL: BI Development — Genie Space and AI/BI Dashboard Patterns
# Applies to: Agents building Genie Spaces or AI/BI dashboards on Databricks

## Purpose
Patterns for preparing Gold tables for Genie Space queries and building AI/BI dashboards.

---

## 1. Genie Space Table Requirements

Genie Space uses table and column comments to understand data. Without them, queries fail.

### Mandatory table setup checklist:
- [ ] Table is in Gold layer (`gold_<domain>.<kpi>`)
- [ ] Table has rich `COMMENT ON TABLE` describing grain, contents, and usage
- [ ] All columns have `COMMENT` set
- [ ] PII columns are excluded or masked
- [ ] Row count is reasonable (< 50M rows for direct Genie queries)
- [ ] Table is registered in Unity Catalog (not just a temp view)

### SQL template:
```sql
-- Run after Gold table is created by pipeline
COMMENT ON TABLE main_prod.gold_sales.daily_revenue IS
'Daily revenue aggregation for the Sales domain.
Grain: one row per calendar date.
Includes: total_revenue (USD), order_count, unique_customers, avg_order_value.
Scope: only confirmed, shipped, and delivered orders.
Updated: daily at 04:00 UTC by orders-pipeline.
Use for: revenue trends, period-over-period analysis, executive KPI dashboards.
Owner: data-engineering@company.com.';

ALTER TABLE main_prod.gold_sales.daily_revenue
  ALTER COLUMN date COMMENT 'Calendar date. One row per day.';

ALTER TABLE main_prod.gold_sales.daily_revenue
  ALTER COLUMN total_revenue COMMENT 'Sum of order amounts in USD for confirmed/shipped/delivered orders.';

ALTER TABLE main_prod.gold_sales.daily_revenue
  ALTER COLUMN order_count COMMENT 'Number of orders placed on this date with a final status.';

ALTER TABLE main_prod.gold_sales.daily_revenue
  ALTER COLUMN unique_customers COMMENT 'Count of distinct customers who placed at least one qualifying order.';

ALTER TABLE main_prod.gold_sales.daily_revenue
  ALTER COLUMN avg_order_value COMMENT 'Average order amount in USD for this date.';
```

---

## 2. Genie Space Query Examples

Genie interprets natural language. Write column names and comments that match business vocabulary:

| Natural language query              | Required column/table comment hint     |
|-------------------------------------|----------------------------------------|
| "Revenue last 30 days"              | `date` + `total_revenue` columns       |
| "Top 10 customers by spend"         | `customer_lifetime_value` table         |
| "Compare this month vs last month"  | `date` partitioned with monthly grain   |
| "Orders by status"                  | `status` column with valid values       |

**Pattern for AI-friendly column names:**
```python
# In Gold aggregation function:
.agg(
    sum("amount").alias("total_revenue_usd"),          # Include unit in name
    count("order_id").alias("order_count"),             # Explicit count
    countDistinct("customer_id").alias("unique_customers"),  # distinct vs total
)
```

---

## 3. AI/BI Dashboard Structure

```
Dashboard
├── KPI Header Row (4 cards: Revenue, Orders, Customers, Avg Order)
├── Revenue Trend (line chart: date vs total_revenue)
├── Orders by Status (bar chart: status vs order_count)
├── Top Customers (table: customer_id, total_spent, order_count)
└── Filters: date range, status, domain
```

**SQL for KPI header:**
```sql
-- Current period KPIs (last 30 days)
SELECT
    SUM(total_revenue)      AS period_revenue,
    SUM(order_count)        AS period_orders,
    SUM(unique_customers)   AS period_customers,
    AVG(avg_order_value)    AS period_aov
FROM main_prod.gold_sales.daily_revenue
WHERE date >= CURRENT_DATE - INTERVAL 30 DAYS;
```

**SQL for trend chart:**
```sql
SELECT
    date,
    total_revenue,
    SUM(total_revenue) OVER (ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
        AS revenue_7d_rolling_avg
FROM main_prod.gold_sales.daily_revenue
WHERE date >= CURRENT_DATE - INTERVAL 90 DAYS
ORDER BY date;
```

---

## 4. Databricks SQL Alerts

Set alerts on Gold tables to monitor business KPIs:

```sql
-- Alert: Revenue drop > 20% vs yesterday
WITH today AS (
    SELECT total_revenue FROM main_prod.gold_sales.daily_revenue
    WHERE date = CURRENT_DATE - 1
),
yesterday AS (
    SELECT total_revenue FROM main_prod.gold_sales.daily_revenue
    WHERE date = CURRENT_DATE - 2
)
SELECT
    today.total_revenue AS today_revenue,
    yesterday.total_revenue AS yesterday_revenue,
    (today.total_revenue - yesterday.total_revenue) / yesterday.total_revenue AS pct_change
FROM today, yesterday
WHERE pct_change < -0.20  -- Alert if > 20% drop
```

---

## 5. Data Freshness Widget

Add to every dashboard to show data currency:

```sql
SELECT
    MAX(_updated_at) AS last_updated,
    DATEDIFF(MINUTE, MAX(_updated_at), NOW()) AS minutes_since_update,
    CASE
        WHEN DATEDIFF(MINUTE, MAX(_updated_at), NOW()) <= 60 THEN 'Fresh ✓'
        WHEN DATEDIFF(MINUTE, MAX(_updated_at), NOW()) <= 240 THEN 'Stale ⚠'
        ELSE 'Critical ✗'
    END AS freshness_status
FROM main_prod.gold_sales.daily_revenue;
```

---

## 6. Parameterized Dashboard Queries

```sql
-- Use {{param}} syntax for Databricks SQL dashboard parameters
SELECT
    date,
    total_revenue,
    order_count
FROM main_prod.gold_sales.daily_revenue
WHERE date BETWEEN '{{start_date}}' AND '{{end_date}}'
  AND total_revenue > {{min_revenue}}
ORDER BY date DESC;
```

**Parameter defaults:**
```
start_date: CURRENT_DATE - 30
end_date: CURRENT_DATE - 1
min_revenue: 0
```
