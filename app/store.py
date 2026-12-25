"""Parameterized persistence and predefined read-only analytics."""
import csv
import json
import sqlite3
from contextlib import contextmanager
from app.config import DATA, database_url

@contextmanager
def connection():
    url = database_url()
    postgres = url.startswith(("postgresql://", "postgres://"))
    if postgres:
        import psycopg
        conn = psycopg.connect(url, connect_timeout=5)
    else:
        conn = sqlite3.connect(url, timeout=10)
    try:
        yield conn, "%s" if postgres else "?"
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def initialize():
    with connection() as (conn, p):
        conn.execute("""CREATE TABLE IF NOT EXISTS runs (
            id TEXT PRIMARY KEY, created_at TEXT NOT NULL, payload TEXT NOT NULL,
            status TEXT NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS sales (
            month TEXT NOT NULL, region TEXT NOT NULL, product TEXT NOT NULL,
            revenue_inr INTEGER NOT NULL, orders INTEGER NOT NULL,
            PRIMARY KEY(month, region, product))""")
        with (DATA / "sales.csv").open() as f:
            rows = csv.DictReader(f)
            for r in rows:
                conn.execute(
                    f"INSERT INTO sales VALUES ({','.join([p]*5)}) ON CONFLICT DO NOTHING",
                    (r["month"], r["region"], r["product"], int(r["revenue_inr"]), int(r["orders"])))

def aggregate(group):
    # Never interpolate a user-supplied identifier.
    column = {"region":"region", "month":"month", "product":"product"}[group]
    with connection() as (conn, _):
        rows = conn.execute(f"""SELECT {column}, SUM(revenue_inr), SUM(orders)
            FROM sales GROUP BY {column} ORDER BY {column}""").fetchall()
    return [{"label": x[0], "revenue_inr": int(x[1]), "orders": int(x[2])} for x in rows]

def save(run):
    with connection() as (conn, p):
        conn.execute(f"INSERT INTO runs VALUES ({p},{p},{p},{p})",
                     (run["id"], run["created_at"], json.dumps(run), run["status"]))

def history(limit=20):
    with connection() as (conn, p):
        rows = conn.execute(f"SELECT payload,status FROM runs ORDER BY created_at DESC LIMIT {p}", (limit,)).fetchall()
    return [dict(json.loads(payload), status=status) for payload,status in rows]

def get(run_id):
    with connection() as (conn, p):
        row = conn.execute(f"SELECT payload,status FROM runs WHERE id={p}", (run_id,)).fetchone()
    return dict(json.loads(row[0]), status=row[1]) if row else None

def decide(run_id, decision):
    # Compare-and-set prevents replay / concurrent double approval.
    with connection() as (conn, p):
        changed = conn.execute(
            f"UPDATE runs SET status={p} WHERE id={p} AND status='awaiting_approval'",
            (decision, run_id)).rowcount
    return get(run_id) if changed else None
