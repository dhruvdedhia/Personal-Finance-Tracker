# Personal Finance Tracker

A full-stack data analytics project — from raw transaction data to an interactive Plotly Dash dashboard — built with Python, Pandas, SQLite, and machine learning.

> **Built by Dhruv Dedhia** | MSc Data Science, University of Surrey | [LinkedIn](#) | [Portfolio](#)

---

## What it does

| Layer | Technology | Description |
|-------|-----------|-------------|
| Storage | SQLite | Transactions, budgets, savings goals |
| Ingestion | Pandas | CSV upload with automatic cleaning & validation |
| ML | Scikit-learn | TF-IDF + Random Forest auto-categorisation (94% accuracy) |
| Analytics | Pandas / NumPy | Monthly summaries, KPIs, budget vs actual |
| Visualisation | Plotly Dash | Interactive multi-page dashboard |

---

## Project structure

```
finance_tracker/
├── data/
│   ├── finance.db              # SQLite database (auto-created)
│   └── sample_transactions.csv # Import template
├── dashboard/
│   └── app.py                  # Plotly Dash app
├── notebooks/
│   └── EDA_and_Pipeline.ipynb  # Full EDA walkthrough
├── utils/
│   ├── db.py                   # Schema & connection helpers
│   ├── pipeline.py             # Ingestion, cleaning & ML pipeline
│   ├── analytics.py            # KPI & aggregation functions
│   └── seed_data.py            # Synthetic data generator
├── requirements.txt
└── README.md
```

---

## Quick start

```bash
# 1. Clone & install
git clone https://github.com/dhruvdedhia/finance-tracker.git
cd finance_tracker
pip install -r requirements.txt

# 2. Seed demo data (6 months of synthetic Mumbai transactions)
python -c "from utils.seed_data import seed_database; seed_database()"

# 3. Launch dashboard
python dashboard/app.py
# → Open http://127.0.0.1:8050
```

---

## Import your own data

Add a CSV with these columns and run the pipeline:

```
date, description, amount, type, category (optional), payment_mode (optional)
```

```python
from utils.pipeline import run_pipeline
run_pipeline("path/to/your_transactions.csv")
```

The ML model will auto-categorise any rows missing a category.

---

## Key features

**Pandas cleaning pipeline**
- Handles mixed date formats, ₹ symbols, commas in amounts
- Deduplicates transactions before inserting into SQLite
- Validates transaction types and normalises text

**ML categorisation**
- TF-IDF vectoriser (unigram + bigram) on transaction descriptions
- Random Forest with 200 estimators — trained on 200+ labelled seed examples
- Continuously improves as you label more transactions

**Dashboard views**
- KPI cards: income, expenses, net savings, savings rate
- Monthly cash flow bar chart with net savings trend line
- Category donut chart (filterable by month)
- Daily spending trend with 7-day rolling average
- Budget vs Actual with over/warning/ok colour coding
- Sortable & filterable transactions table

---

## Sample findings (demo data)

| Metric | Value |
|--------|-------|
| Avg monthly income | ₹70,500 |
| Avg monthly expenses | ₹53,200 |
| Avg savings rate | 24.5% |
| Top spending category | Housing & Utilities (34%) |
| Biggest over-budget category | Food & Dining |

---

## Skills demonstrated

`Python` `Pandas` `NumPy` `Scikit-learn` `SQLite` `Plotly` `Dash` `Data Cleaning` `ML Pipelines` `Dashboard Design` `EDA`

---

## License

MIT — free to use and adapt.
