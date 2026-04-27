"""
db_utils.py — MySQL Database Utilities
=======================================
Provides connection management, query execution, and table creation helpers.
"""

import pandas as pd
import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG


# ── Connection ─────────────────────────────────────────────────────────────────

def get_connection(include_db: bool = True):
    """Return a MySQL connection. Set include_db=False to connect without DB."""
    cfg = DB_CONFIG.copy()
    if not include_db:
        cfg.pop("database", None)
    try:
        conn = mysql.connector.connect(**cfg)
        return conn
    except Error as e:
        raise ConnectionError(f"MySQL connection failed: {e}")


def create_database():
    """Create the phonepe_pulse database if it doesn't exist."""
    conn = get_connection(include_db=False)
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
    print(f"  ✅ Database '{DB_CONFIG['database']}' ready.")
    cursor.close()
    conn.close()


# ── Query helpers ──────────────────────────────────────────────────────────────

def run_query(sql: str, params=None) -> pd.DataFrame:
    """Execute a SELECT query and return a DataFrame."""
    conn = get_connection()
    try:
        df = pd.read_sql(sql, conn, params=params)
        return df
    finally:
        conn.close()


def execute(sql: str, params=None, many: bool = False, data=None):
    """Execute a non-SELECT statement (INSERT / CREATE / etc.)."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        if many and data:
            cursor.executemany(sql, data)
        else:
            cursor.execute(sql, params or ())
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def table_exists(table_name: str) -> bool:
    """Check if a table exists in the database."""
    df = run_query(
        "SELECT COUNT(*) AS cnt FROM information_schema.tables "
        "WHERE table_schema = %s AND table_name = %s",
        params=(DB_CONFIG["database"], table_name),
    )
    return df["cnt"].iloc[0] > 0


def get_table_info():
    """Return row counts for all PhonePe tables."""
    from config import TABLES
    info = {}
    for key, tbl in TABLES.items():
        try:
            df = run_query(f"SELECT COUNT(*) AS cnt FROM {tbl}")
            info[tbl] = int(df["cnt"].iloc[0])
        except Exception:
            info[tbl] = 0
    return info


def get_table_counts() -> dict:
    """Return row counts for all PhonePe tables (alias for get_table_info)."""
    tables = [
        "aggregated_transaction", "aggregated_user", "aggregated_insurance",
        "map_transaction", "map_user", "map_insurance",
        "top_transaction", "top_user", "top_insurance",
    ]
    counts = {}
    for tbl in tables:
        try:
            df = run_query(f"SELECT COUNT(*) AS cnt FROM {tbl}")
            counts[tbl] = int(df["cnt"].iloc[0])
        except Exception:
            counts[tbl] = 0
    return counts
