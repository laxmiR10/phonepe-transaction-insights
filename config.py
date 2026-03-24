"""
config.py — Project Configuration
===================================
Central config for database credentials, paths, and constants.
MySQL password is read from the PHONEPE_DB_PASSWORD system environment variable.
"""

import os

# ── MySQL Connection ───────────────────────────────────────────────────────────
# Reads password from system environment variable PHONEPE_DB_PASSWORD
# To verify it's set, run in terminal: echo %PHONEPE_DB_PASSWORD%
_mysql_pwd = os.environ.get("PHONEPE_DB_PASSWORD", "")
if not _mysql_pwd:
    raise EnvironmentError(
        "\n❌ PHONEPE_DB_PASSWORD environment variable not found.\n"
        "   Set it via: System Properties → Environment Variables → PHONEPE_DB_PASSWORD\n"
        "   Then restart VS Code for the change to take effect."
    )

DB_CONFIG = {
    "host":     "localhost",
    "port":     3306,
    "user":     "root",          # ← update if your MySQL user is different
    "password": _mysql_pwd,
    "database": "phonepe_pulse",
}

# ── PhonePe Pulse GitHub Data Path ────────────────────────────────────────────
PULSE_DATA_PATH = "./data/pulse/data"

# ── Output directories ─────────────────────────────────────────────────────────
OUTPUT_DIR  = "./outputs"
PLOTS_DIR   = os.path.join(OUTPUT_DIR, "plots")

# ── Colour palette ─────────────────────────────────────────────────────────────
COLORS = {
    "primary":   "#5C2D91",
    "secondary": "#00BAF2",
    "accent":    "#F5A623",
    "success":   "#2ECC71",
    "danger":    "#E74C3C",
    "palette": [
        "#5C2D91", "#00BAF2", "#F5A623", "#2ECC71",
        "#E74C3C", "#3498DB", "#9B59B6", "#1ABC9C",
    ],
}

# ── Table names ────────────────────────────────────────────────────────────────
TABLES = {
    "agg_transaction":  "aggregated_transaction",
    "agg_user":         "aggregated_user",
    "agg_insurance":    "aggregated_insurance",
    "map_transaction":  "map_transaction",
    "map_user":         "map_user",
    "map_insurance":    "map_insurance",
    "top_transaction":  "top_transaction",
    "top_user":         "top_user",
    "top_insurance":    "top_insurance",
}
