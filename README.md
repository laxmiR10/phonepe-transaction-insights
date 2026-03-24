# 💜 PhonePe Transaction Insights

End-to-end analysis of India's digital payment ecosystem using PhonePe Pulse data.

---

## 📁 Project Structure

```
phonepe_project/
├── config.py               # DB credentials, paths, constants
├── db_utils.py             # MySQL connection & query helpers
├── 01_setup_db.py          # Create database & 9 tables
├── 02_etl.py               # Clone Pulse repo & load JSON → MySQL
├── 03_business_cases.py    # 5 business case SQL analyses + plots
├── app.py                  # Streamlit dashboard (8 pages)
├── PhonePe_Analysis.ipynb  # Jupyter Notebook with full analysis
├── requirements.txt
├── README.md
└── outputs/
    └── plots/              # Auto-generated chart images
```

---

## 🚀 Quick Start

### 1. Set up environment

```bash
cd phonepe_project
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac/Linux
pip install -r requirements.txt
```

### 2. Update MySQL credentials

Edit `config.py`:
```python
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "YOUR_PASSWORD",   # ← update this
    "database": "phonepe_pulse",
}
```

### 3. Create database & tables

```bash
python 01_setup_db.py
```

### 4. Clone PhonePe Pulse & load data

```bash
# Option A: Auto-clone + load
python 02_etl.py --clone

# Option B: If already cloned
python 02_etl.py --data_path ./data/pulse/data
```

> ⏱ ETL takes ~5–10 minutes depending on data size.

### 5. Run business case analyses

```bash
python 03_business_cases.py
```

### 6. Launch Streamlit dashboard

```bash
streamlit run app.py
```

### 7. Open Jupyter Notebook

```bash
jupyter notebook PhonePe_Analysis.ipynb
```

---

## 📊 Database Schema (9 Tables)

| Category | Tables |
|---|---|
| **Aggregated** | aggregated_transaction, aggregated_user, aggregated_insurance |
| **Map** | map_transaction, map_user, map_insurance |
| **Top** | top_transaction, top_user, top_insurance |

---

## 🔍 5 Business Case Studies

| # | Title | Key SQL Operations |
|---|---|---|
| **BC1** | Transaction Dynamics | GROUP BY state/quarter, SUM, ORDER BY |
| **BC2** | Device & User Engagement | JOIN map_user, engagement ratio calc |
| **BC3** | Insurance Penetration | JOIN insurance + transaction, penetration % |
| **BC4** | Market Expansion | Subquery YoY growth, avg value, district top |
| **BC5** | User Growth Strategy | HAVING clause, dormant user detection |

---

## 🖥️ Streamlit Dashboard Pages

| Page | Content |
|---|---|
| 🏠 Overview | KPIs, top states bar, type pie, quarterly trend |
| 📊 BC1 | Transaction dynamics with year filter |
| 📱 BC2 | Device brands, engagement ratio, growth area |
| 🛡️ BC3 | Insurance state heatmap, growth line chart |
| 🗺️ BC4 | Bubble scatter, district bar, state table |
| 👥 BC5 | User registration, district bar, reg vs opens trend |
| 🔎 Explorer | Browse any table, download as CSV |
| ℹ️ About | Project overview, schema, tech stack |

---

## 📦 Dependencies

`mysql-connector-python` · `pandas` · `numpy` · `matplotlib` · `seaborn` · `plotly` · `streamlit` · `jupyter`

---

## 📄 Data Source

[PhonePe Pulse GitHub](https://github.com/PhonePe/pulse) — Open-source dataset of PhonePe transaction, user, and insurance data across Indian states and districts.
