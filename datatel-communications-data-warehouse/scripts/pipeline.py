"""
Orchestrate PostgreSQL → BigQuery and run warehouse SQL (staging + warehouse datasets).

Flow (matches architecture diagram):
  1) Read raw.src_* from PostgreSQL
  2) Load into BigQuery staging dataset as native tables
  3) Execute sql/bigquery/02–04 (staging → aggregates → datamart in warehouse)

Usage:
  python scripts/pipeline.py

Optional:
  python scripts/pipeline.py --extension    # run 07 after core
  python scripts/pipeline.py --incremental  # run 06 (after initial staging load)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import psycopg2
from google.cloud import bigquery
from google.cloud.exceptions import NotFound

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.bigquery_sql import run_sql_file
from lib.settings import (
    bq_staging_dataset,
    bq_warehouse_dataset,
    gcp_project,
    pg_conn_kwargs,
    pg_schema,
)


def _ensure_dataset(client: bigquery.Client, project: str, dataset_id: str, location: str = "EU") -> None:
    ref = bigquery.Dataset(f"{project}.{dataset_id}")
    ref.location = location
    try:
        client.get_dataset(ref.reference)
    except NotFound:
        client.create_dataset(ref, exists_ok=True)


def _load_frame(
    client: bigquery.Client,
    df: pd.DataFrame,
    *,
    project: str,
    dataset_id: str,
    table_id: str,
) -> None:
    full = f"{project}.{dataset_id}.{table_id}"
    job_config = bigquery.LoadJobConfig(write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE)
    job = client.load_table_from_dataframe(df, full, job_config=job_config)
    job.result()


def main() -> None:
    parser = argparse.ArgumentParser(description="DataTel PG → BigQuery pipeline")
    parser.add_argument("--extension", action="store_true", help="Run 07_extension_country_revenue.sql")
    parser.add_argument("--incremental", action="store_true", help="Run 06_incremental_billing_load.sql")
    parser.add_argument("--bq-location", default="EU", help="BigQuery dataset location for create")
    args = parser.parse_args()

    project = gcp_project()
    staging_ds = bq_staging_dataset()
    wh_ds = bq_warehouse_dataset()
    schema = pg_schema()
    staging_fqn = f"{project}.{staging_ds}"
    warehouse_fqn = f"{project}.{wh_ds}"

    root = Path(__file__).resolve().parents[1]
    sql_dir = root / "sql" / "bigquery"

    conn = psycopg2.connect(**pg_conn_kwargs())
    billing = pd.read_sql_query(f"SELECT * FROM {schema}.src_billing_transactions", conn)
    sessions = pd.read_sql_query(f"SELECT * FROM {schema}.src_network_sessions", conn)
    customers = pd.read_sql_query(f"SELECT * FROM {schema}.src_customers", conn)
    conn.close()

    client = bigquery.Client(project=project)
    _ensure_dataset(client, project, staging_ds, args.bq_location)
    _ensure_dataset(client, project, wh_ds, args.bq_location)

    _load_frame(client, billing, project=project, dataset_id=staging_ds, table_id="src_billing_transactions")
    _load_frame(client, sessions, project=project, dataset_id=staging_ds, table_id="src_network_sessions")
    _load_frame(client, customers, project=project, dataset_id=staging_ds, table_id="src_customers")
    print("Loaded src_* tables into BigQuery staging dataset.")

    for name in (
        "02_staging.sql",
        "03_transformations.sql",
        "04_datamart_dw_user_analytics.sql",
    ):
        jid = run_sql_file(
            client,
            sql_dir / name,
            staging_fqn=staging_fqn,
            warehouse_fqn=warehouse_fqn,
        )
        print(f"OK {name} (job {jid})")

    if args.incremental:
        jid = run_sql_file(
            client,
            sql_dir / "06_incremental_billing_load.sql",
            staging_fqn=staging_fqn,
            warehouse_fqn=warehouse_fqn,
        )
        print(f"OK 06_incremental_billing_load.sql (job {jid})")

    if args.extension:
        jid = run_sql_file(
            client,
            sql_dir / "07_extension_country_revenue.sql",
            staging_fqn=staging_fqn,
            warehouse_fqn=warehouse_fqn,
        )
        print(f"OK 07_extension_country_revenue.sql (job {jid})")

    print("Pipeline finished.")


if __name__ == "__main__":
    main()
