-- sql/bigquery/04_datamart_dw_user_analytics.sql
-- Stage 4: datamart lives in warehouse dataset; reads staging aggregates.

CREATE OR REPLACE TABLE `__BQ_WAREHOUSE_FULL__.dw_user_analytics` AS
SELECT
  c.customer_id,
  c.customer_name,
  c.email,
  c.country,
  COALESCE(r.total_revenue, 0) AS total_revenue,
  COALESCE(r.total_transactions, 0) AS total_transactions,
  COALESCE(u.total_data_used_mb, 0) AS total_data_used_mb,
  COALESCE(u.avg_session_duration_sec, 0) AS avg_session_duration_sec,
  COALESCE(u.total_sessions, 0) AS total_sessions,
  COALESCE(a.arpu, 0) AS arpu,
  COALESCE(s.short_sessions, 0) AS short_sessions,
  COALESCE(s.medium_sessions, 0) AS medium_sessions,
  COALESCE(s.long_sessions, 0) AS long_sessions,
  COALESCE(SAFE_DIVIDE(u.total_data_used_mb, NULLIF(u.total_sessions, 0)), 0)
    AS avg_data_per_session_mb
FROM `__BQ_STAGING_FULL__.stg_customers` AS c
LEFT JOIN `__BQ_STAGING_FULL__.agg_user_revenue` AS r
  ON c.customer_id = r.customer_id
LEFT JOIN `__BQ_STAGING_FULL__.agg_user_usage` AS u
  ON c.customer_id = u.customer_id
LEFT JOIN `__BQ_STAGING_FULL__.agg_arpu` AS a
  ON c.customer_id = a.customer_id
LEFT JOIN `__BQ_STAGING_FULL__.agg_session_distribution` AS s
  ON c.customer_id = s.customer_id;
