"""
01_setup_db.py — Database & Table Setup
=========================================
Creates the phonepe_pulse MySQL database and all 9 required tables.

Usage:
    python 01_setup_db.py
"""

from db_utils import create_database, execute, get_connection
from config import DB_CONFIG

DDL = {

# ── Aggregated Tables ──────────────────────────────────────────────────────────

"aggregated_transaction": """
CREATE TABLE IF NOT EXISTS aggregated_transaction (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    state               VARCHAR(100),
    year                INT,
    quarter             INT,
    transaction_type    VARCHAR(100),
    transaction_count   BIGINT,
    transaction_amount  DOUBLE,
    INDEX idx_state_year (state, year),
    INDEX idx_year_quarter (year, quarter)
)""",

"aggregated_user": """
CREATE TABLE IF NOT EXISTS aggregated_user (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    state           VARCHAR(100),
    year            INT,
    quarter         INT,
    brand           VARCHAR(100),
    user_count      BIGINT,
    user_percentage DOUBLE,
    INDEX idx_state (state),
    INDEX idx_brand (brand)
)""",

"aggregated_insurance": """
CREATE TABLE IF NOT EXISTS aggregated_insurance (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    state               VARCHAR(100),
    year                INT,
    quarter             INT,
    insurance_type      VARCHAR(100),
    insurance_count     BIGINT,
    insurance_amount    DOUBLE,
    INDEX idx_state_year (state, year)
)""",

# ── Map Tables ─────────────────────────────────────────────────────────────────

"map_transaction": """
CREATE TABLE IF NOT EXISTS map_transaction (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    state               VARCHAR(100),
    year                INT,
    quarter             INT,
    district            VARCHAR(100),
    transaction_count   BIGINT,
    transaction_amount  DOUBLE,
    INDEX idx_state_district (state, district)
)""",

"map_user": """
CREATE TABLE IF NOT EXISTS map_user (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    state           VARCHAR(100),
    year            INT,
    quarter         INT,
    district        VARCHAR(100),
    registered_users BIGINT,
    app_opens       BIGINT,
    INDEX idx_state_district (state, district)
)""",

"map_insurance": """
CREATE TABLE IF NOT EXISTS map_insurance (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    state               VARCHAR(100),
    year                INT,
    quarter             INT,
    district            VARCHAR(100),
    insurance_count     BIGINT,
    insurance_amount    DOUBLE,
    INDEX idx_state_district (state, district)
)""",

# ── Top Tables ─────────────────────────────────────────────────────────────────

"top_transaction": """
CREATE TABLE IF NOT EXISTS top_transaction (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    state               VARCHAR(100),
    year                INT,
    quarter             INT,
    entity_name         VARCHAR(200),
    entity_type         VARCHAR(50),
    transaction_count   BIGINT,
    transaction_amount  DOUBLE,
    INDEX idx_state_type (state, entity_type)
)""",

"top_user": """
CREATE TABLE IF NOT EXISTS top_user (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    state           VARCHAR(100),
    year            INT,
    quarter         INT,
    entity_name     VARCHAR(200),
    entity_type     VARCHAR(50),
    registered_users BIGINT,
    INDEX idx_state_type (state, entity_type)
)""",

"top_insurance": """
CREATE TABLE IF NOT EXISTS top_insurance (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    state               VARCHAR(100),
    year                INT,
    quarter             INT,
    entity_name         VARCHAR(200),
    entity_type         VARCHAR(50),
    insurance_count     BIGINT,
    insurance_amount    DOUBLE,
    INDEX idx_state_type (state, entity_type)
)""",
}


def setup():
    print("[INFO] Setting up PhonePe Pulse database …")
    create_database()

    conn = __import__("mysql.connector", fromlist=["connect"]).connect(**DB_CONFIG)
    cursor = conn.cursor()

    for table, ddl in DDL.items():
        cursor.execute(ddl)
        print(f"  ✅ Table '{table}' ready.")

    conn.commit()
    cursor.close()
    conn.close()
    print("\n✅ Database setup complete!")


if __name__ == "__main__":
    setup()
