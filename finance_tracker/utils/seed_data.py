"""
seed_data.py — Generate realistic synthetic transactions for demo & testing
Personal Finance Tracker | Dhruv Dedhia
"""

import pandas as pd
import numpy as np
import random
from datetime import date, timedelta
from utils.db import get_connection, init_db

random.seed(42)
np.random.seed(42)

MERCHANTS = {
    "Food & Dining":       [("Zomato Order",         150, 900),
                             ("Swiggy Delivery",       120, 700),
                             ("Zepto Groceries",       400, 2500),
                             ("Blinkit",               300, 1800),
                             ("Local Cafe",             80, 350)],
    "Transport":           [("Ola Cab",                80, 600),
                             ("Uber Ride",              90, 700),
                             ("Mumbai Metro",           10,  80),
                             ("Petrol Pump",           500, 2500),
                             ("Rapido Bike",            40, 200)],
    "Shopping":            [("Amazon Purchase",        200, 4000),
                             ("Myntra Order",           400, 3500),
                             ("Flipkart Order",         300, 5000),
                             ("Ajio Fashion",           500, 2500)],
    "Housing & Utilities": [("Monthly Rent",         15000, 15000),
                             ("Electricity Bill",      800, 2200),
                             ("Jio Broadband",         699,  699),
                             ("Society Maintenance",   500, 1500)],
    "Health & Fitness":    [("Apollo Pharmacy",        100, 800),
                             ("Gym Membership",        1000, 2000),
                             ("Doctor Consultation",   500, 1500)],
    "Entertainment":       [("Netflix Subscription",  649,  649),
                             ("Spotify Premium",       119,  119),
                             ("BookMyShow",            250, 1200),
                             ("Amazon Prime",          299,  299)],
    "Education":           [("Udemy Course",          500, 2000),
                             ("Coursera Subscription", 999, 999)],
    "Travel":              [("IRCTC Train Ticket",    400, 2000),
                             ("MakeMyTrip Hotel",     2000, 8000),
                             ("IndiGo Flight",        2500, 9000)],
}

INCOME_EVENTS = [
    ("Salary Credit",   65000, 75000),
    ("Freelance Payment", 5000, 20000),
    ("Interest Credit",   200,  800),
]


def _random_transactions(start: date, end: date) -> list[dict]:
    rows = []
    current = start
    while current <= end:
        # Income: salary on 1st of month
        if current.day == 1:
            amt = random.randint(65000, 72000)
            rows.append({
                "date": current.isoformat(),
                "description": "Salary Credit",
                "amount": amt,
                "type": "income",
                "category": "Salary",
                "payment_mode": "netbanking",
            })

        # Freelance income — random ~2x per month
        if random.random() < 0.07:
            amt = random.randint(4000, 15000)
            rows.append({
                "date": current.isoformat(),
                "description": "Freelance Payment",
                "amount": amt,
                "type": "income",
                "category": "Freelance",
                "payment_mode": "UPI",
            })

        # Expenses: 0–4 per day
        n_exp = np.random.poisson(1.8)
        cats  = random.choices(list(MERCHANTS.keys()),
                               weights=[8, 6, 4, 3, 2, 2, 1, 1], k=n_exp)
        for cat in cats:
            merchant, lo, hi = random.choice(MERCHANTS[cat])
            amt = round(random.uniform(lo, hi), -1)
            mode = random.choice(["UPI", "UPI", "card", "cash"])
            rows.append({
                "date": current.isoformat(),
                "description": merchant,
                "amount": amt,
                "type": "expense",
                "category": cat,
                "payment_mode": mode,
            })

        current += timedelta(days=1)
    return rows


def seed_database(months: int = 6) -> None:
    """Insert N months of synthetic transactions into the DB."""
    init_db()
    end   = date.today()
    start = date(end.year, end.month, 1) - pd.DateOffset(months=months - 1)
    start = start.date()

    rows = _random_transactions(start, end)
    df   = pd.DataFrame(rows)

    with get_connection() as conn:
        # Clear existing demo data
        conn.execute("DELETE FROM transactions")
        df.to_sql("transactions", conn, if_exists="append", index=False)

    print(f"[seed] Inserted {len(df):,} synthetic transactions ({start} → {end}).")

    # Seed budgets for current month
    month_str = end.strftime("%Y-%m")
    budgets = {
        "Food & Dining":       18000,
        "Transport":            7000,
        "Shopping":            12000,
        "Housing & Utilities": 18000,
        "Health & Fitness":     4000,
        "Entertainment":        2000,
        "Education":            3000,
        "Travel":               5000,
    }
    with get_connection() as conn:
        conn.execute("DELETE FROM budgets WHERE month = ?", (month_str,))
        for cat, amt in budgets.items():
            conn.execute(
                "INSERT OR IGNORE INTO budgets (category, month, budget_amount) VALUES (?,?,?)",
                (cat, month_str, amt)
            )
    print(f"[seed] Budgets set for {month_str}.")


if __name__ == "__main__":
    seed_database(months=6)
