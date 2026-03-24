"""
fix_tables.py — Drop and recreate all tables with correct schema
Run this once to fix the column mismatch, then re-run 02_etl.py
"""

import mysql.connector
from config import DB_CONFIG

DDL = {
"aggregated_transaction": """
CREATE TABLE aggregated_transaction (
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
CREATE TABLE aggregated_user (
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
CREATE TABLE aggregated_insurance (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    state               VARCHAR(100),
    year                INT,
    quarter             INT,
    insurance_type      VARCHAR(100),
    insurance_count     BIGINT,
    insurance_amount    DOUBLE,
    INDEX idx_state_year (state, year)
)""",

"map_transaction": """
CREATE TABLE map_transaction (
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
CREATE TABLE map_user (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    state            VARCHAR(100),
    year             INT,
    quarter          INT,
    district         VARCHAR(100),
    registered_users BIGINT,
    app_opens        BIGINT,
    INDEX idx_state_district (state, district)
)""",

"map_insurance": """
CREATE TABLE map_insurance (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    state               VARCHAR(100),
    year                INT,
    quarter             INT,
    district            VARCHAR(100),
    insurance_count     BIGINT,
    insurance_amount    DOUBLE,
    INDEX idx_state_district (state, district)
)""",

"top_transaction": """
CREATE TABLE top_transaction (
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
CREATE TABLE top_user (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    state            VARCHAR(100),
    year             INT,
    quarter          INT,
    entity_name      VARCHAR(200),
    entity_type      VARCHAR(50),
    registered_users BIGINT,
    INDEX idx_state_type (state, entity_type)
)""",

"top_insurance": """
CREATE TABLE top_insurance (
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

def fix():
    conn   = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    print("[INFO] Dropping and recreating all tables …")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

    for table, ddl in DDL.items():
        cursor.execute(f"DROP TABLE IF EXISTS {table}")
        cursor.execute(ddl)
        print(f"  ✅ {table} recreated.")

    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    conn.commit()
    cursor.close()
    conn.close()
    print("\n✅ All tables fixed! Now run: python 02_etl.py --data_path ./data/pulse/data")

if __name__ == "__main__":
    fix()
