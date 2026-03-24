"""
02_etl.py — ETL Pipeline: PhonePe Pulse JSON → MySQL
======================================================
Clones (or reads existing) PhonePe Pulse GitHub data and loads all
JSON files into the MySQL tables.

Data source: https://github.com/PhonePe/pulse

Usage:
    python 02_etl.py --data_path ./data/pulse/data
    python 02_etl.py --clone      # auto-clones the repo first
"""

import os
import json
import argparse
import mysql.connector
from config import DB_CONFIG, PULSE_DATA_PATH

# ── Helpers ────────────────────────────────────────────────────────────────────

def get_conn():
    return mysql.connector.connect(**DB_CONFIG)


def insert_many(cursor, sql: str, rows: list):
    if rows:
        cursor.executemany(sql, rows)


def list_states(base: str) -> list:
    return [s for s in os.listdir(base) if os.path.isdir(os.path.join(base, s))]


def list_years(state_path: str) -> list:
    return [int(y) for y in os.listdir(state_path) if y.isdigit()]


def list_quarters(year_path: str) -> list:
    return [int(f.replace(".json", "")) for f in os.listdir(year_path) if f.endswith(".json")]


def read_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ══════════════════════════════════════════════════════════════════════════════
# AGGREGATED — TRANSACTION
# ══════════════════════════════════════════════════════════════════════════════

def load_agg_transaction(data_path: str, cursor):
    base = os.path.join(data_path, "aggregated", "transaction", "country", "india", "state")
    if not os.path.exists(base):
        print("  [SKIP] aggregated/transaction not found")
        return 0

    sql = """INSERT INTO aggregated_transaction
             (state, year, quarter, transaction_type, transaction_count, transaction_amount)
             VALUES (%s, %s, %s, %s, %s, %s)"""
    rows, n = [], 0

    for state in list_states(base):
        state_path = os.path.join(base, state)
        for year in list_years(state_path):
            year_path = os.path.join(state_path, str(year))
            for quarter in list_quarters(year_path):
                data = read_json(os.path.join(year_path, f"{quarter}.json"))
                txns = (data.get("data") or {}).get("transactionData") or []
                for txn in txns:
                    rows.append((
                        state, year, quarter,
                        txn.get("name"),
                        txn.get("paymentInstruments", [{}])[0].get("count", 0),
                        txn.get("paymentInstruments", [{}])[0].get("amount", 0.0),
                    ))
                    n += 1

    insert_many(cursor, sql, rows)
    return n


# ══════════════════════════════════════════════════════════════════════════════
# AGGREGATED — USER
# ══════════════════════════════════════════════════════════════════════════════

def load_agg_user(data_path: str, cursor):
    base = os.path.join(data_path, "aggregated", "user", "country", "india", "state")
    if not os.path.exists(base):
        print("  [SKIP] aggregated/user not found")
        return 0

    sql = """INSERT INTO aggregated_user
             (state, year, quarter, brand, user_count, user_percentage)
             VALUES (%s, %s, %s, %s, %s, %s)"""
    rows, n = [], 0

    for state in list_states(base):
        state_path = os.path.join(base, state)
        for year in list_years(state_path):
            year_path = os.path.join(state_path, str(year))
            for quarter in list_quarters(year_path):
                data = read_json(os.path.join(year_path, f"{quarter}.json"))
                user_data = (data.get("data") or {}).get("usersByDevice") or []
                for item in (user_data or []):
                    rows.append((
                        state, year, quarter,
                        item.get("brand"),
                        item.get("count", 0),
                        item.get("percentage", 0.0),
                    ))
                    n += 1

    insert_many(cursor, sql, rows)
    return n


# ══════════════════════════════════════════════════════════════════════════════
# AGGREGATED — INSURANCE
# ══════════════════════════════════════════════════════════════════════════════

def load_agg_insurance(data_path: str, cursor):
    base = os.path.join(data_path, "aggregated", "insurance", "country", "india", "state")
    if not os.path.exists(base):
        print("  [SKIP] aggregated/insurance not found")
        return 0

    sql = """INSERT INTO aggregated_insurance
             (state, year, quarter, insurance_type, insurance_count, insurance_amount)
             VALUES (%s, %s, %s, %s, %s, %s)"""
    rows, n = [], 0

    for state in list_states(base):
        state_path = os.path.join(base, state)
        for year in list_years(state_path):
            year_path = os.path.join(state_path, str(year))
            for quarter in list_quarters(year_path):
                data = read_json(os.path.join(year_path, f"{quarter}.json"))
                txns = (data.get("data") or {}).get("transactionData") or []
                for txn in txns:
                    rows.append((
                        state, year, quarter,
                        txn.get("name"),
                        txn.get("paymentInstruments", [{}])[0].get("count", 0),
                        txn.get("paymentInstruments", [{}])[0].get("amount", 0.0),
                    ))
                    n += 1

    insert_many(cursor, sql, rows)
    return n


# ══════════════════════════════════════════════════════════════════════════════
# MAP — TRANSACTION
# ══════════════════════════════════════════════════════════════════════════════

def load_map_transaction(data_path: str, cursor):
    base = os.path.join(data_path, "map", "transaction", "hover", "country", "india", "state")
    if not os.path.exists(base):
        print("  [SKIP] map/transaction not found")
        return 0

    sql = """INSERT INTO map_transaction
             (state, year, quarter, district, transaction_count, transaction_amount)
             VALUES (%s, %s, %s, %s, %s, %s)"""
    rows, n = [], 0

    for state in list_states(base):
        state_path = os.path.join(base, state)
        for year in list_years(state_path):
            year_path = os.path.join(state_path, str(year))
            for quarter in list_quarters(year_path):
                data = read_json(os.path.join(year_path, f"{quarter}.json"))
                districts = (data.get("data") or {}).get("hoverDataList") or []
                for d in districts:
                    metric = (d.get("metric") or [{}])[0]
                    rows.append((
                        state, year, quarter,
                        d.get("name"),
                        metric.get("count", 0),
                        metric.get("amount", 0.0),
                    ))
                    n += 1

    insert_many(cursor, sql, rows)
    return n


# ══════════════════════════════════════════════════════════════════════════════
# MAP — USER
# ══════════════════════════════════════════════════════════════════════════════

def load_map_user(data_path: str, cursor):
    base = os.path.join(data_path, "map", "user", "hover", "country", "india", "state")
    if not os.path.exists(base):
        print("  [SKIP] map/user not found")
        return 0

    sql = """INSERT INTO map_user
             (state, year, quarter, district, registered_users, app_opens)
             VALUES (%s, %s, %s, %s, %s, %s)"""
    rows, n = [], 0

    for state in list_states(base):
        state_path = os.path.join(base, state)
        for year in list_years(state_path):
            year_path = os.path.join(state_path, str(year))
            for quarter in list_quarters(year_path):
                data = read_json(os.path.join(year_path, f"{quarter}.json"))
                districts = (data.get("data") or {}).get("hoverData") or {}
                for district, vals in districts.items():
                    rows.append((
                        state, year, quarter,
                        district,
                        vals.get("registeredUsers", 0),
                        vals.get("appOpens", 0),
                    ))
                    n += 1

    insert_many(cursor, sql, rows)
    return n


# ══════════════════════════════════════════════════════════════════════════════
# MAP — INSURANCE
# ══════════════════════════════════════════════════════════════════════════════

def load_map_insurance(data_path: str, cursor):
    base = os.path.join(data_path, "map", "insurance", "hover", "country", "india", "state")
    if not os.path.exists(base):
        print("  [SKIP] map/insurance not found")
        return 0

    sql = """INSERT INTO map_insurance
             (state, year, quarter, district, insurance_count, insurance_amount)
             VALUES (%s, %s, %s, %s, %s, %s)"""
    rows, n = [], 0

    for state in list_states(base):
        state_path = os.path.join(base, state)
        for year in list_years(state_path):
            year_path = os.path.join(state_path, str(year))
            for quarter in list_quarters(year_path):
                data = read_json(os.path.join(year_path, f"{quarter}.json"))
                districts = (data.get("data") or {}).get("hoverDataList") or []
                for d in districts:
                    metric = (d.get("metric") or [{}])[0]
                    rows.append((
                        state, year, quarter,
                        d.get("name"),
                        metric.get("count", 0),
                        metric.get("amount", 0.0),
                    ))
                    n += 1

    insert_many(cursor, sql, rows)
    return n


# ══════════════════════════════════════════════════════════════════════════════
# TOP — TRANSACTION
# ══════════════════════════════════════════════════════════════════════════════

def load_top_transaction(data_path: str, cursor):
    base = os.path.join(data_path, "top", "transaction", "country", "india", "state")
    if not os.path.exists(base):
        print("  [SKIP] top/transaction not found")
        return 0

    sql = """INSERT INTO top_transaction
             (state, year, quarter, entity_name, entity_type, transaction_count, transaction_amount)
             VALUES (%s, %s, %s, %s, %s, %s, %s)"""
    rows, n = [], 0

    for state in list_states(base):
        state_path = os.path.join(base, state)
        for year in list_years(state_path):
            year_path = os.path.join(state_path, str(year))
            for quarter in list_quarters(year_path):
                data = read_json(os.path.join(year_path, f"{quarter}.json"))
                top_data = data.get("data") or {}
                for entity_type, items in [("district", top_data.get("districts") or []),
                                            ("pincode",  top_data.get("pincodes")  or [])]:
                    for item in items:
                        rows.append((
                            state, year, quarter,
                            item.get("entityName"),
                            entity_type,
                            item.get("metric", {}).get("count", 0),
                            item.get("metric", {}).get("amount", 0.0),
                        ))
                        n += 1

    insert_many(cursor, sql, rows)
    return n


# ══════════════════════════════════════════════════════════════════════════════
# TOP — USER
# ══════════════════════════════════════════════════════════════════════════════

def load_top_user(data_path: str, cursor):
    base = os.path.join(data_path, "top", "user", "country", "india", "state")
    if not os.path.exists(base):
        print("  [SKIP] top/user not found")
        return 0

    sql = """INSERT INTO top_user
             (state, year, quarter, entity_name, entity_type, registered_users)
             VALUES (%s, %s, %s, %s, %s, %s)"""
    rows, n = [], 0

    for state in list_states(base):
        state_path = os.path.join(base, state)
        for year in list_years(state_path):
            year_path = os.path.join(state_path, str(year))
            for quarter in list_quarters(year_path):
                data = read_json(os.path.join(year_path, f"{quarter}.json"))
                top_data = data.get("data") or {}
                for entity_type, items in [("district", top_data.get("districts") or []),
                                            ("pincode",  top_data.get("pincodes")  or [])]:
                    for item in items:
                        rows.append((
                            state, year, quarter,
                            item.get("name"),
                            entity_type,
                            item.get("registeredUsers", 0),
                        ))
                        n += 1

    insert_many(cursor, sql, rows)
    return n


# ══════════════════════════════════════════════════════════════════════════════
# TOP — INSURANCE
# ══════════════════════════════════════════════════════════════════════════════

def load_top_insurance(data_path: str, cursor):
    base = os.path.join(data_path, "top", "insurance", "country", "india", "state")
    if not os.path.exists(base):
        print("  [SKIP] top/insurance not found")
        return 0

    sql = """INSERT INTO top_insurance
             (state, year, quarter, entity_name, entity_type, insurance_count, insurance_amount)
             VALUES (%s, %s, %s, %s, %s, %s, %s)"""
    rows, n = [], 0

    for state in list_states(base):
        state_path = os.path.join(base, state)
        for year in list_years(state_path):
            year_path = os.path.join(state_path, str(year))
            for quarter in list_quarters(year_path):
                data = read_json(os.path.join(year_path, f"{quarter}.json"))
                top_data = data.get("data") or {}
                for entity_type, items in [("district", top_data.get("districts") or []),
                                            ("pincode",  top_data.get("pincodes")  or [])]:
                    for item in items:
                        rows.append((
                            state, year, quarter,
                            item.get("entityName"),
                            entity_type,
                            item.get("metric", {}).get("count", 0),
                            item.get("metric", {}).get("amount", 0.0),
                        ))
                        n += 1

    insert_many(cursor, sql, rows)
    return n


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

LOADERS = [
    ("aggregated_transaction", load_agg_transaction),
    ("aggregated_user",        load_agg_user),
    ("aggregated_insurance",   load_agg_insurance),
    ("map_transaction",        load_map_transaction),
    ("map_user",               load_map_user),
    ("map_insurance",          load_map_insurance),
    ("top_transaction",        load_top_transaction),
    ("top_user",               load_top_user),
    ("top_insurance",          load_top_insurance),
]


def run_etl(data_path: str):
    print(f"\n[INFO] Starting ETL from: {data_path}")
    conn   = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # Truncate all tables before reload
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    for tbl, _ in LOADERS:
        cursor.execute(f"TRUNCATE TABLE {tbl}")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    conn.commit()

    total = 0
    for tbl, loader in LOADERS:
        print(f"\n[ETL] Loading {tbl} …")
        n = loader(data_path, cursor)
        conn.commit()
        print(f"  → {n:,} rows inserted")
        total += n

    cursor.close()
    conn.close()
    print(f"\n✅ ETL complete! Total rows loaded: {total:,}")


def clone_repo():
    import subprocess
    os.makedirs("./data", exist_ok=True)
    print("[INFO] Cloning PhonePe Pulse repository …")
    subprocess.run(
        ["git", "clone", "--depth=1",
         "https://github.com/PhonePe/pulse.git",
         "./data/pulse"],
        check=True
    )
    print("  ✅ Cloned → ./data/pulse")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_path", default=PULSE_DATA_PATH)
    parser.add_argument("--clone", action="store_true",
                        help="Clone PhonePe Pulse repo before loading")
    args = parser.parse_args()

    if args.clone:
        clone_repo()

    run_etl(args.data_path)
