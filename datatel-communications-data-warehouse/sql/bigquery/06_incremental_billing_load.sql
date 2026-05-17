-- sql/bigquery/06_incremental_billing_load.sql
-- Stage 6: incremental append to stg_billing (staging) + freshness

INSERT INTO `__BQ_STAGING_FULL__.stg_billing` (
  transaction_id,
  customer_id,
  amount_naira,
  transaction_ts
)
WITH source_parsed AS (
  SELECT
    transaction_id,
    customer_id,
    COALESCE(amount, 0) AS amount_naira,
    SAFE_CAST(transaction_date AS TIMESTAMP) AS transaction_ts
  FROM `__BQ_STAGING_FULL__.src_billing_transactions`
  WHERE
    (SELECT MAX(transaction_ts) FROM `__BQ_STAGING_FULL__.stg_billing`) IS NULL
    OR SAFE_CAST(transaction_date AS TIMESTAMP) > (
      SELECT MAX(transaction_ts) FROM `__BQ_STAGING_FULL__.stg_billing`
    )
),
ranked AS (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY transaction_id
      ORDER BY transaction_ts DESC, customer_id DESC
    ) AS rn
  FROM source_parsed
)
SELECT transaction_id, customer_id, amount_naira, transaction_ts
FROM ranked
WHERE rn = 1;

SELECT MAX(transaction_ts) AS latest_staged_transaction_ts
FROM `__BQ_STAGING_FULL__.stg_billing`;
