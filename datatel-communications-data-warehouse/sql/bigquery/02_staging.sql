-- sql/bigquery/02_staging.sql
-- Stage 2: staging — clean, cast, dedupe (all tables in staging dataset)

CREATE OR REPLACE TABLE `__BQ_STAGING_FULL__.stg_billing` AS
WITH parsed AS (
  SELECT
    transaction_id,
    customer_id,
    COALESCE(amount, 0) AS amount_naira,
    SAFE_CAST(transaction_date AS TIMESTAMP) AS transaction_ts
  FROM `__BQ_STAGING_FULL__.src_billing_transactions`
),
ranked AS (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY transaction_id
      ORDER BY transaction_ts DESC, customer_id DESC
    ) AS rn
  FROM parsed
)
SELECT transaction_id, customer_id, amount_naira, transaction_ts
FROM ranked
WHERE rn = 1;

CREATE OR REPLACE TABLE `__BQ_STAGING_FULL__.stg_sessions` AS
WITH parsed AS (
  SELECT
    session_id,
    customer_id,
    SAFE_CAST(start_time AS TIMESTAMP) AS start_ts,
    SAFE_CAST(end_time AS TIMESTAMP) AS end_ts,
    COALESCE(data_used_mb, 0) AS data_used_mb
  FROM `__BQ_STAGING_FULL__.src_network_sessions`
)
SELECT
  session_id,
  customer_id,
  start_ts,
  end_ts,
  data_used_mb,
  CASE
    WHEN end_ts > start_ts THEN TIMESTAMP_DIFF(end_ts, start_ts, SECOND)
    ELSE 0
  END AS session_duration_sec
FROM parsed;

CREATE OR REPLACE TABLE `__BQ_STAGING_FULL__.stg_customers` AS
SELECT
  customer_id,
  INITCAP(TRIM(name)) AS customer_name,
  LOWER(TRIM(email)) AS email,
  COALESCE(country, 'Nigeria') AS country,
  SAFE_CAST(created_at AS TIMESTAMP) AS created_ts
FROM `__BQ_STAGING_FULL__.src_customers`;
