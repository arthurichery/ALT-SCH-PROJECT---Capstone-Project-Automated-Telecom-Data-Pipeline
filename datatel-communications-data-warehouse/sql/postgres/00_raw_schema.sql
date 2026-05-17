-- PostgreSQL raw layer (operational replica / landing zone)
-- Schema: raw — matches "PostgreSQL raw schema" in the pipeline diagram.

CREATE SCHEMA IF NOT EXISTS raw;

DROP TABLE IF EXISTS raw.src_billing_transactions CASCADE;
DROP TABLE IF EXISTS raw.src_network_sessions CASCADE;
DROP TABLE IF EXISTS raw.src_customers CASCADE;

CREATE TABLE raw.src_billing_transactions (
  transaction_id TEXT,
  customer_id TEXT,
  amount NUMERIC(18, 2),
  transaction_date TEXT
);

CREATE TABLE raw.src_network_sessions (
  session_id TEXT,
  customer_id TEXT,
  start_time TEXT,
  end_time TEXT,
  data_used_mb NUMERIC(18, 4)
);

CREATE TABLE raw.src_customers (
  customer_id TEXT PRIMARY KEY,
  name TEXT,
  email TEXT,
  country TEXT,
  created_at TEXT
);
