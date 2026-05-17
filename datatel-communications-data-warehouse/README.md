# DataTel Communications — data warehouse

End-to-end pipeline for DataTel: **synthetic/raw data in PostgreSQL**, **validation in Python**, **staging and aggregates in BigQuery (staging dataset)**, **wide datamart in BigQuery (warehouse dataset)**, and **analytical SQL** for segmentation, churn, ARPU, and mismatch analysis.

This layout matches the reference architecture:

1. **`scripts/generate_data.py`** — builds PostgreSQL `raw` schema and loads `src_*` tables (stand-in for the Google Drive seed script in the brief).  
2. **PostgreSQL** — `raw.src_customers`, `raw.src_billing_transactions`, `raw.src_network_sessions`.  
3. **`scripts/validate.py`** — null-key checks + duplicate counts → console **PASS / FAIL** report.  
4. **`scripts/pipeline.py`** — reads `raw.*` from Postgres, loads `src_*` into **BigQuery staging**, runs SQL for `stg_*` / `agg_*` / `session_buckets` in **staging**, builds **`dw_user_analytics`** in **warehouse**.  
5. **`sql/bigquery/05_analytical_queries.sql`** — run in the BigQuery UI (or split per query); not executed by `pipeline.py` because it is four standalone `SELECT`s.

## Repository layout

| Path | Purpose |
|------|---------|
| `config/env.example` | Copy to **`.env`** in the project root and fill in credentials |
| `sql/postgres/00_raw_schema.sql` | DDL for PostgreSQL `raw` schema |
| `sql/bigquery/01_*.sql` … `07_*.sql` | BigQuery pipeline SQL (placeholders `__BQ_STAGING_FULL__`, `__BQ_WAREHOUSE_FULL__`) |
| `scripts/generate_data.py` | Populate PostgreSQL |
| `scripts/validate.py` | Stage 1 quality checks on PostgreSQL |
| `scripts/pipeline.py` | PG → BQ load + core BigQuery DDL |
| `scripts/lib/` | Shared settings and BigQuery SQL helpers |

**Placeholder replacement:** in SQL files, `__BQ_STAGING_FULL__` becomes `GCP_PROJECT.BQ_STAGING_DATASET` and `__BQ_WAREHOUSE_FULL__` becomes `GCP_PROJECT.BQ_WAREHOUSE_DATASET` (no backticks inside the token; the SQL wraps each full table id in a single pair of backticks).

## Quick start

1. Create a PostgreSQL database and a GCP project with BigQuery enabled.  
2. `copy config\env.example .env` and set `PG*`, `GCP_PROJECT`, `BQ_STAGING_DATASET`, `BQ_WAREHOUSE_DATASET`.  
3. `pip install -r requirements.txt`  
4. `python scripts/generate_data.py`  
5. `python scripts/validate.py`  
6. Authenticate to GCP (`gcloud auth application-default login` or a service account).  
7. `python scripts/pipeline.py`  
8. Open `sql/bigquery/05_analytical_queries.sql` in the BigQuery console (replace placeholders the same way as in other files, or run from an IDE using the same substitution rule).

Optional: `python scripts/pipeline.py --extension` (country extension), `python scripts/pipeline.py --incremental` (billing incremental + freshness; usually scheduled **after** the initial full staging load). Use `--bq-location US` if you cannot create datasets in `EU`.

## Design notes (concise)

- **`ROW_NUMBER()`** for billing dedupe — deterministic “latest wins”; `DISTINCT` cannot encode that rule.  
- **ARPU** — `NULLIF` + `SAFE_DIVIDE` avoids divide-by-zero when there are zero distinct active months.  
- **`dw_user_analytics`** — `stg_customers` anchor + **LEFT JOIN** + **COALESCE** so CRM-only customers remain and metrics are numeric.  
- **Churn rule** — naive threshold; mislabels new subscribers; improve with tenure, recency, and plan context.  
- **Orphan billing keys** (not in CRM) — excluded from the datamart with the current anchor design; see discussion in the original brief.

## External seed script

The course brief links a Google Drive script to populate PostgreSQL; **`generate_data.py`** is an in-repo alternative so the pipeline runs without that download.
