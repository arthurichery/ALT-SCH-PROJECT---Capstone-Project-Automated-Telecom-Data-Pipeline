"""Apply BigQuery FQN placeholders and run multi-statement SQL jobs."""

from __future__ import annotations

from pathlib import Path

from google.cloud import bigquery


def render_sql(sql_text: str, *, staging_fqn: str, warehouse_fqn: str) -> str:
    """Replace staging / warehouse fully-qualified dataset prefixes (no backticks)."""
    return (
        sql_text.replace("__BQ_STAGING_FULL__", staging_fqn)
        .replace("__BQ_WAREHOUSE_FULL__", warehouse_fqn)
    )


def run_sql_file(
    client: bigquery.Client,
    path: Path,
    *,
    staging_fqn: str,
    warehouse_fqn: str,
) -> str:
    text = path.read_text(encoding="utf-8")
    job = client.query(render_sql(text, staging_fqn=staging_fqn, warehouse_fqn=warehouse_fqn))
    job.result()
    return job.job_id
