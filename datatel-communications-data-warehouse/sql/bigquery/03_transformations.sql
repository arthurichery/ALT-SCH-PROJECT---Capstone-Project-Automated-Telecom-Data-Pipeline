-- sql/bigquery/03_transformations.sql
-- Stage 3: aggregates + session buckets (staging dataset)

CREATE OR REPLACE TABLE `__BQ_STAGING_FULL__.agg_user_revenue` AS
SELECT
  customer_id,
  SUM(amount_naira) AS total_revenue,
  COUNT(*) AS total_transactions
FROM `__BQ_STAGING_FULL__.stg_billing`
GROUP BY customer_id;

CREATE OR REPLACE TABLE `__BQ_STAGING_FULL__.agg_user_usage` AS
SELECT
  customer_id,
  SUM(data_used_mb) AS total_data_used_mb,
  AVG(session_duration_sec) AS avg_session_duration_sec,
  COUNT(*) AS total_sessions
FROM `__BQ_STAGING_FULL__.stg_sessions`
GROUP BY customer_id;

CREATE OR REPLACE TABLE `__BQ_STAGING_FULL__.agg_monthly_revenue` AS
SELECT
  customer_id,
  DATE_TRUNC(DATE(transaction_ts), MONTH) AS revenue_month,
  SUM(amount_naira) AS monthly_revenue
FROM `__BQ_STAGING_FULL__.stg_billing`
GROUP BY customer_id, DATE_TRUNC(DATE(transaction_ts), MONTH);

CREATE OR REPLACE TABLE `__BQ_STAGING_FULL__.agg_arpu` AS
SELECT
  customer_id,
  SAFE_DIVIDE(
    SUM(amount_naira),
    NULLIF(COUNT(DISTINCT DATE_TRUNC(DATE(transaction_ts), MONTH)), 0)
  ) AS arpu
FROM `__BQ_STAGING_FULL__.stg_billing`
GROUP BY customer_id;

CREATE OR REPLACE TABLE `__BQ_STAGING_FULL__.session_buckets` AS
SELECT
  session_id,
  customer_id,
  start_ts,
  end_ts,
  data_used_mb,
  session_duration_sec,
  CASE
    WHEN session_duration_sec < 60 THEN 'short'
    WHEN session_duration_sec BETWEEN 60 AND 299 THEN 'medium'
    ELSE 'long'
  END AS session_bucket
FROM `__BQ_STAGING_FULL__.stg_sessions`;

CREATE OR REPLACE TABLE `__BQ_STAGING_FULL__.agg_session_distribution` AS
SELECT
  customer_id,
  COUNTIF(session_bucket = 'short') AS short_sessions,
  COUNTIF(session_bucket = 'medium') AS medium_sessions,
  COUNTIF(session_bucket = 'long') AS long_sessions
FROM `__BQ_STAGING_FULL__.session_buckets`
GROUP BY customer_id;
