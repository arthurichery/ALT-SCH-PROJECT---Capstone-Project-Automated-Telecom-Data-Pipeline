"""
Generate synthetic raw data into PostgreSQL (raw schema).

Populates src_* tables with realistic quirks (duplicates, bad ordering, messy text,
NULL amounts) for pipeline testing. Primary keys (transaction_id, session_id,
customer_id on sessions) are always present so validate.py can pass null checks;
uncomment optional blocks in the source to exercise NULL-key failures.

Usage:
  python scripts/generate_data.py
"""

from __future__ import annotations

import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_batch

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.settings import pg_conn_kwargs, pg_schema


def _iso(ts: datetime) -> str:
    return ts.strftime("%Y-%m-%d %H:%M:%S")


def main() -> None:
    schema = pg_schema()
    root = Path(__file__).resolve().parents[1]
    ddl_path = root / "sql" / "postgres" / "00_raw_schema.sql"

    conn = psycopg2.connect(**pg_conn_kwargs())
    try:
        with conn.cursor() as cur:
            cur.execute(ddl_path.read_text(encoding="utf-8"))

        random.seed(42)
        base = datetime(2024, 1, 1, 8, 0, 0)
        customers: list[tuple] = []
        for i in range(1, 501):
            cid = f"CUST-{i:05d}"
            raw_names = [
                ("AMINU SULE", "aminu.sule@datatel.ng"),
                ("fatima bello", "Fatima.Bello@Datatel.NG"),
                ("Chidi Okafor", "chidi.okafor@datatel.ng"),
            ]
            name, email_tpl = raw_names[i % 3]
            country = "Nigeria" if i % 17 != 0 else None
            created = base + timedelta(days=i % 400, hours=i % 12)
            customers.append(
                (cid, name, email_tpl.lower() if i % 2 else email_tpl, country, _iso(created))
            )

        billing_rows: list[tuple] = []
        tx = 1
        for i in range(1, 4001):
            cid = f"CUST-{(i % 500) + 1:05d}"
            amt = round(random.uniform(50, 5000), 2)
            ts = base + timedelta(days=i % 200, minutes=i * 3)
            tid = f"TX-{tx:08d}"
            billing_rows.append((tid, cid, amt, _iso(ts)))
            tx += 1
            if i % 211 == 0:
                dup_tid = f"TX-{tx:08d}"
                billing_rows.append((dup_tid, cid, amt, _iso(ts - timedelta(minutes=5))))
                billing_rows.append((dup_tid, cid, amt + 10, _iso(ts)))
                tx += 1
            if i % 401 == 0:
                billing_rows.append((f"TX-{tx:08d}", cid, None, _iso(ts)))
                tx += 1

        session_rows: list[tuple] = []
        sid = 1
        for i in range(1, 8001):
            cid = f"CUST-{(i % 500) + 1:05d}"
            start = base + timedelta(days=i % 150, seconds=i * 7)
            dur_sec = random.choice([15, 45, 90, 180, 400, 1200])
            end_ok = start + timedelta(seconds=dur_sec)
            session_id = f"SES-{sid:09d}"
            session_rows.append(
                (session_id, cid, _iso(start), _iso(end_ok), round(random.uniform(0.5, 500), 4))
            )
            sid += 1
            if i % 199 == 0:
                dup = f"SES-{sid:09d}"
                session_rows.append((dup, cid, _iso(start), _iso(start + timedelta(seconds=30)), 12.0))
                session_rows.append((dup, cid, _iso(start), _iso(start + timedelta(seconds=45)), 12.5))
                sid += 1
            if i % 251 == 0:
                session_rows.append(
                    (
                        f"SES-{sid:09d}",
                        cid,
                        _iso(start),
                        _iso(start - timedelta(seconds=10)),
                        5.0,
                    )
                )
                sid += 1
            if i % 333 == 0:
                session_rows.append((f"SES-{sid:09d}", cid, _iso(start), _iso(end_ok), None))
                sid += 1

        with conn.cursor() as cur:
            execute_batch(
                cur,
                f"""
                INSERT INTO {schema}.src_customers (customer_id, name, email, country, created_at)
                VALUES (%s, %s, %s, %s, %s)
                """,
                customers,
                page_size=500,
            )
            execute_batch(
                cur,
                f"""
                INSERT INTO {schema}.src_billing_transactions (transaction_id, customer_id, amount, transaction_date)
                VALUES (%s, %s, %s, %s)
                """,
                billing_rows,
                page_size=2000,
            )
            execute_batch(
                cur,
                f"""
                INSERT INTO {schema}.src_network_sessions (session_id, customer_id, start_time, end_time, data_used_mb)
                VALUES (%s, %s, %s, %s, %s)
                """,
                session_rows,
                page_size=2000,
            )
        conn.commit()
    finally:
        conn.close()

    print(
        f"Loaded {len(customers)} customers, {len(billing_rows)} billing rows, "
        f"{len(session_rows)} sessions into PostgreSQL schema {schema!r}."
    )


if __name__ == "__main__":
    main()
