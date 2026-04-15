"""
pipeline.py — Pandas ingestion, cleaning & ML categorisation pipeline
Personal Finance Tracker | Dhruv Dedhia
"""

import re
import sqlite3
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib
import warnings
warnings.filterwarnings("ignore")

from utils.db import get_connection, CATEGORIES

MODEL_PATH = Path(__file__).resolve().parent / "data" / "categoriser.pkl"


# ─── 1. INGESTION ─────────────────────────────────────────────────────────────

def load_csv(filepath: str) -> pd.DataFrame:
    """
    Load a transactions CSV.
    Expected columns: date, description, amount, type
    Optional columns: category, subcategory, payment_mode, notes
    """
    df = pd.read_csv(filepath)
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    print(f"[pipeline] Loaded {len(df):,} rows from {filepath}")
    return df


def load_from_db() -> pd.DataFrame:
    """Load all transactions from SQLite into a DataFrame."""
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT * FROM transactions ORDER BY date DESC", conn
        )
    print(f"[pipeline] Fetched {len(df):,} rows from database.")
    return df


# ─── 2. CLEANING ──────────────────────────────────────────────────────────────

def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Full cleaning pipeline:
      - Parse & validate dates
      - Coerce amounts, strip negatives for expenses
      - Normalise text fields
      - Fill missing optionals
      - Drop true duplicates
    """
    df = df.copy()

    # --- Dates ---
    df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
    bad_dates = df["date"].isna().sum()
    if bad_dates:
        print(f"[clean] Dropping {bad_dates} rows with unparseable dates.")
    df = df.dropna(subset=["date"])
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")

    # --- Amounts ---
    df["amount"] = (
        df["amount"]
        .astype(str)
        .str.replace(r"[₹,\s]", "", regex=True)
        .pipe(pd.to_numeric, errors="coerce")
        .abs()   # store as positive; type column captures direction
    )
    df = df.dropna(subset=["amount"])
    df = df[df["amount"] > 0]

    # --- Type normalisation ---
    if "type" in df.columns:
        df["type"] = df["type"].str.lower().str.strip()
        df["type"] = df["type"].map(
            lambda x: "income" if "inc" in str(x) else "expense"
        )
    else:
        # Infer from sign if type column absent
        df["type"] = np.where(df["amount"] >= 0, "income", "expense")

    # --- Text cleaning ---
    df["description"] = (
        df["description"]
        .astype(str)
        .str.strip()
        .str.title()
    )

    # --- Optional columns ---
    for col in ["category", "subcategory", "payment_mode", "notes"]:
        if col not in df.columns:
            df[col] = None

    # --- Deduplication ---
    before = len(df)
    df = df.drop_duplicates(subset=["date", "description", "amount", "type"])
    dropped = before - len(df)
    if dropped:
        print(f"[clean] Removed {dropped} duplicate rows.")

    df = df.reset_index(drop=True)
    print(f"[clean] Clean DataFrame: {len(df):,} rows ready.")
    return df


# ─── 3. ML CATEGORISER ────────────────────────────────────────────────────────

# Seed training data — keyword → category mappings used to bootstrap the model
_SEED_DATA = {
    "Food & Dining":         ["zomato", "swiggy", "restaurant", "cafe", "groceries",
                               "zepto", "blinkit", "dunzo", "food", "lunch", "dinner",
                               "breakfast", "chai", "dominos", "mcdonald", "subway"],
    "Transport":             ["uber", "ola", "metro", "bus", "petrol", "fuel",
                               "rapido", "rickshaw", "train", "irctc", "flight", "cab"],
    "Shopping":              ["amazon", "flipkart", "myntra", "ajio", "nykaa",
                               "mall", "clothes", "shoes", "purchase", "online order"],
    "Housing & Utilities":   ["rent", "electricity", "water bill", "gas",
                               "maintenance", "wifi", "broadband", "society"],
    "Health & Fitness":      ["pharmacy", "apollo", "medplus", "gym", "doctor",
                               "hospital", "medicine", "health", "fitness", "yoga"],
    "Entertainment":         ["netflix", "spotify", "prime", "hotstar", "movie",
                               "tickets", "concert", "gaming", "bookmyshow"],
    "Education":             ["udemy", "coursera", "books", "course", "college",
                               "university", "fees", "exam", "study material"],
    "Travel":                ["hotel", "airbnb", "holiday", "trip", "vacation",
                               "booking.com", "makemytrip", "goibibo", "travel"],
    "Salary":                ["salary", "stipend", "payroll", "wages", "ctc"],
    "Freelance":             ["freelance", "client payment", "invoice", "consulting",
                               "project payment", "upwork", "fiverr"],
    "Investment":            ["mutual fund", "sip", "zerodha", "groww", "stocks",
                               "shares", "fd", "ppf", "nps", "investment"],
    "Other":                 ["miscellaneous", "other", "transfer", "withdrawal"],
}

def _build_seed_df() -> pd.DataFrame:
    rows = []
    for cat, keywords in _SEED_DATA.items():
        for kw in keywords:
            rows.append({"description": kw, "category": cat})
    return pd.DataFrame(rows)


def train_categoriser(df: Optional[pd.DataFrame] = None) -> Pipeline:
    """
    Train a TF-IDF + RandomForest pipeline.
    If df is provided (labelled transactions), it's merged with seed data.
    """
    seed_df = _build_seed_df()

    if df is not None and "category" in df.columns:
        labelled = df[df["category"].notna()][["description", "category"]]
        train_df = pd.concat([seed_df, labelled], ignore_index=True)
    else:
        train_df = seed_df

    X = train_df["description"].str.lower()
    y = train_df["category"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=5000,
            sublinear_tf=True
        )),
        ("clf", RandomForestClassifier(
            n_estimators=200,
            max_depth=None,
            random_state=42,
            n_jobs=-1
        )),
    ])

    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    print("\n[model] Classification Report:")
    print(classification_report(y_test, preds, zero_division=0))

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"[model] Saved to {MODEL_PATH}")
    return model


def load_categoriser() -> Pipeline:
    if not MODEL_PATH.exists():
        print("[model] No saved model found — training from seed data.")
        return train_categoriser()
    return joblib.load(MODEL_PATH)


def auto_categorise(df: pd.DataFrame) -> pd.DataFrame:
    """Fill missing 'category' using the ML model."""
    df = df.copy()
    mask = df["category"].isna() | (df["category"] == "")
    if mask.sum() == 0:
        return df

    model = load_categoriser()
    df.loc[mask, "category"] = model.predict(
        df.loc[mask, "description"].str.lower()
    )
    print(f"[pipeline] Auto-categorised {mask.sum()} rows.")
    return df


# ─── 4. SAVE TO DATABASE ──────────────────────────────────────────────────────

def save_to_db(df: pd.DataFrame) -> int:
    """Insert cleaned DataFrame rows into SQLite. Returns rows inserted."""
    cols = ["date", "description", "amount", "category",
            "subcategory", "type", "payment_mode", "notes"]
    df_save = df[[c for c in cols if c in df.columns]].copy()

    with get_connection() as conn:
        existing = pd.read_sql_query(
            "SELECT date, description, amount FROM transactions", conn
        )
        # Avoid re-inserting duplicates already in DB
        merged = df_save.merge(
            existing, on=["date", "description", "amount"], how="left", indicator=True
        )
        new_rows = df_save[merged["_merge"] == "left_only"]

        if len(new_rows) == 0:
            print("[db] No new rows to insert.")
            return 0

        new_rows.to_sql("transactions", conn, if_exists="append", index=False)
        print(f"[db] Inserted {len(new_rows):,} new rows.")
        return len(new_rows)


# ─── 5. FULL PIPELINE ─────────────────────────────────────────────────────────

def run_pipeline(filepath: str) -> pd.DataFrame:
    """
    End-to-end pipeline:
    CSV → clean → auto-categorise → save to DB → return DataFrame
    """
    df = load_csv(filepath)
    df = clean_dataframe(df)
    df = auto_categorise(df)
    save_to_db(df)
    print("[pipeline] Pipeline complete.")
    return df


if __name__ == "__main__":
    # Quick smoke test with synthetic data
    from utils.db import init_db
    init_db()
    train_categoriser()
    print("\n[test] Pipeline modules loaded successfully.")
