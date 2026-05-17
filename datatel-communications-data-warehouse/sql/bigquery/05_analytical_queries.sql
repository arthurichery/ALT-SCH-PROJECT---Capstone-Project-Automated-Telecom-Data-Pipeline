-- sql/bigquery/05_analytical_queries.sql
-- Stage 5: analytical queries (warehouse datamart)

-- 8.1 Top 10 by revenue
SELECT customer_id, customer_name, email, total_revenue
FROM `__BQ_WAREHOUSE_FULL__.dw_user_analytics`
ORDER BY total_revenue DESC
LIMIT 10;

-- 8.2 Segmentation
SELECT
  *,
  CASE
    WHEN total_revenue > 5000000 THEN 'High Value'
    WHEN total_revenue > 1000000 THEN 'Mid Value'
    ELSE 'Low Value'
  END AS customer_segment
FROM `__BQ_WAREHOUSE_FULL__.dw_user_analytics`;

-- 8.3 Churn risk
SELECT
  *,
  CASE
    WHEN total_sessions < 5 AND total_revenue < 1000 THEN 'High Risk'
    ELSE 'Active'
  END AS churn_risk
FROM `__BQ_WAREHOUSE_FULL__.dw_user_analytics`;

-- 8.4 Usage vs revenue mismatch
SELECT customer_id, customer_name, email, total_data_used_mb, total_revenue
FROM `__BQ_WAREHOUSE_FULL__.dw_user_analytics`
WHERE total_data_used_mb > 10000
  AND total_revenue < 500;
