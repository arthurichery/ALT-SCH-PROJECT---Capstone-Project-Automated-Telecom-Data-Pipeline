"""Load environment for DataTel pipeline scripts."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_ROOT / ".env")


def _req(name: str) -> str:
    v = os.getenv(name)
    if not v:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return v


def pg_conn_kwargs() -> dict:
    return {
        "host": os.getenv("PGHOST", "localhost"),
        "port": int(os.getenv("PGPORT", "5432")),
        "dbname": _req("PGDATABASE"),
        "user": _req("PGUSER"),
        "password": os.getenv("PGPASSWORD", ""),
    }


def pg_schema() -> str:
    return os.getenv("PGSCHEMA", "raw")


def gcp_project() -> str:
    return _req("GCP_PROJECT")


def bq_staging_dataset() -> str:
    return _req("BQ_STAGING_DATASET")


def bq_warehouse_dataset() -> str:
    return _req("BQ_WAREHOUSE_DATASET")


def bq_staging_fqn() -> str:
    return f"{gcp_project()}.{bq_staging_dataset()}"


def bq_warehouse_fqn() -> str:
    return f"{gcp_project()}.{bq_warehouse_dataset()}"
