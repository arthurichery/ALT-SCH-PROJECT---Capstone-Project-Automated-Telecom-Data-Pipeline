-- sql/bigquery/01_source_quality_checks.sql
-- Stage 1 (BigQuery): optional checks on src_* after PG → BQ load.
-- Placeholders __BQ_STAGING_FULL__ / __BQ_WAREHOUSE_FULL__ replaced by scripts/pipeline.py

-- -----------------------------------------------------------------------------
-- 4.1a Null check — src_billing_transactions
-- -----------------------------------------------------------------------------
SELECT *
FROM `__BQ_STAGING_FULL__.src_billing_transactions`
WHERE transaction_id IS NULL
   OR customer_id IS NULL;

-- -----------------------------------------------------------------------------
-- 4.1b Null check — src_network_sessions
-- -----------------------------------------------------------------------------
SELECT *
FROM `__BQ_STAGING_FULL__.src_network_sessions`
WHERE session_id IS NULL
   OR customer_id IS NULL;

-- -----------------------------------------------------------------------------
-- 4.2a Duplicate check — src_billing_transactions
-- -----------------------------------------------------------------------------
SELECT transaction_id, COUNT(*) AS occurrence_count
FROM `__BQ_STAGING_FULL__.src_billing_transactions`
GROUP BY transaction_id
HAVING COUNT(*) > 1;

-- -----------------------------------------------------------------------------
-- 4.2b Duplicate check — src_network_sessions
-- -----------------------------------------------------------------------------
SELECT session_id, COUNT(*) AS occurrence_count
FROM `__BQ_STAGING_FULL__.src_network_sessions`
GROUP BY session_id
HAVING COUNT(*) > 1;
