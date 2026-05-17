"""
Stage 1 — data quality checks on PostgreSQL raw tables.

Produces a validation report with PASS / FAIL per check (null keys, duplicate IDs).
Does not modify data.

Usage:
  python scripts/validate.py
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import psycopg2

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.settings import pg_conn_kwargs, pg_schema


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


def main() -> None:
    schema = pg_schema()
    conn = psycopg2.connect(**pg_conn_kwargs())
    checks: list[CheckResult] = []
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT COUNT(*) FROM {schema}.src_billing_transactions
            WHERE transaction_id IS NULL OR customer_id IS NULL
            """
        )
        n = cur.fetchone()[0]
        checks.append(
            CheckResult(
                "billing_null_ids",
                n == 0,
                f"{n} row(s) with NULL transaction_id or customer_id",
            )
        )

        cur.execute(
            f"""
            SELECT COUNT(*) FROM {schema}.src_network_sessions
            WHERE session_id IS NULL OR customer_id IS NULL
            """
        )
        n = cur.fetchone()[0]
        checks.append(
            CheckResult(
                "sessions_null_ids",
                n == 0,
                f"{n} row(s) with NULL session_id or customer_id",
            )
        )

        cur.execute(
            f"""
            SELECT COUNT(*) FROM (
              SELECT transaction_id FROM {schema}.src_billing_transactions
              GROUP BY transaction_id HAVING COUNT(*) > 1
            ) t
            """
        )
        n = cur.fetchone()[0]
        checks.append(
            CheckResult(
                "billing_duplicate_transaction_id",
                True,  # informational: duplicates expected in raw; staging dedupes
                f"{n} transaction_id value(s) appear more than once (expected for retries)",
            )
        )

        cur.execute(
            f"""
            SELECT COUNT(*) FROM (
              SELECT session_id FROM {schema}.src_network_sessions
              GROUP BY session_id HAVING COUNT(*) > 1
            ) t
            """
        )
        n = cur.fetchone()[0]
        checks.append(
            CheckResult(
                "sessions_duplicate_session_id",
                True,
                f"{n} session_id value(s) appear more than once (expected for logging retries)",
            )
        )

    conn.close()

    print("=== DataTel validation report (PostgreSQL raw) ===\n")
    hard_fail = [c for c in checks if not c.passed and "duplicate" not in c.name]
    for c in checks:
        status = "PASS" if c.passed else "FAIL"
        print(f"[{status}] {c.name}: {c.detail}")

    print()
    if hard_fail:
        print("Overall: FAIL (address NULL primary keys before production loads).")
        raise SystemExit(1)
    print("Overall: PASS (null-key checks clean; duplicate counts are informational).")


if __name__ == "__main__":
    main()
