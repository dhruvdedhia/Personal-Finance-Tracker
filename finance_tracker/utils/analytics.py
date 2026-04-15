"""
analytics.py — KPI calculations and aggregation helpers
Personal Finance Tracker | Dhruv Dedhia
"""

import pandas as pd
import numpy as np
from utils.db import get_connection


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _load_df() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM transactions", conn)
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M")
    df["month_str"] = df["date"].dt.strftime("%b %Y")
    df["week"] = df["date"].dt.to_period("W")
    df["year"] = df["date"].dt.year
    return df


# ─── Monthly Summary ──────────────────────────────────────────────────────────

def monthly_summary(df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Returns month-by-month income, expenses, net savings, and savings rate.
    """
    if df is None:
        df = _load_df()

    income  = df[df["type"] == "income" ].groupby("month_str")["amount"].sum()
    expense = df[df["type"] == "expense"].groupby("month_str")["amount"].sum()

    summary = pd.DataFrame({"income": income, "expense": expense}).fillna(0)
    summary["net_savings"]  = summary["income"] - summary["expense"]
    summary["savings_rate"] = (summary["net_savings"] / summary["income"] * 100).round(1)
    summary = summary.reset_index().rename(columns={"month_str": "month"})
    return summary


# ─── Category Breakdown ───────────────────────────────────────────────────────

def category_breakdown(df: pd.DataFrame = None,
                        month: str = None) -> pd.DataFrame:
    """
    Expense totals by category.
    Pass month='Apr 2026' to filter to a single month.
    """
    if df is None:
        df = _load_df()

    expenses = df[df["type"] == "expense"].copy()
    if month:
        expenses = expenses[expenses["month_str"] == month]

    cat = (
        expenses.groupby("category")["amount"]
        .sum()
        .reset_index()
        .rename(columns={"amount": "total"})
        .sort_values("total", ascending=False)
    )
    cat["pct"] = (cat["total"] / cat["total"].sum() * 100).round(1)
    return cat


# ─── Budget vs Actual ─────────────────────────────────────────────────────────

def budget_vs_actual(month: str) -> pd.DataFrame:
    """Compare budgeted vs actual spend per category for a given month."""
    with get_connection() as conn:
        budgets = pd.read_sql_query(
            "SELECT category, budget_amount FROM budgets WHERE month = ?",
            conn, params=(month,)
        )
        actuals_raw = pd.read_sql_query(
            """
            SELECT category, SUM(amount) as actual
            FROM transactions
            WHERE type='expense' AND strftime('%Y-%m', date) = ?
            GROUP BY category
            """,
            conn, params=(month,)
        )

    merged = pd.merge(budgets, actuals_raw, on="category", how="outer").fillna(0)
    merged["variance"]   = merged["budget_amount"] - merged["actual"]
    merged["utilisation"] = (merged["actual"] / merged["budget_amount"] * 100).round(1)
    merged["status"] = merged["utilisation"].apply(
        lambda x: "over"    if x > 100
        else      "warning"  if x > 80
        else      "ok"
    )
    return merged


# ─── Daily Spend Trend ────────────────────────────────────────────────────────

def daily_spend_trend(df: pd.DataFrame = None,
                      days: int = 30) -> pd.DataFrame:
    """Daily expense totals for the last N days with 7-day rolling average."""
    if df is None:
        df = _load_df()

    expenses = df[df["type"] == "expense"].copy()
    cutoff   = expenses["date"].max() - pd.Timedelta(days=days)
    expenses = expenses[expenses["date"] >= cutoff]

    daily = (
        expenses.groupby("date")["amount"]
        .sum()
        .reset_index()
        .sort_values("date")
    )
    daily["rolling_7d"] = daily["amount"].rolling(7, min_periods=1).mean().round(0)
    return daily


# ─── Top Merchants / Descriptions ─────────────────────────────────────────────

def top_merchants(df: pd.DataFrame = None, top_n: int = 10) -> pd.DataFrame:
    if df is None:
        df = _load_df()
    return (
        df[df["type"] == "expense"]
        .groupby("description")["amount"]
        .agg(["sum", "count"])
        .reset_index()
        .rename(columns={"sum": "total_spent", "count": "transactions"})
        .sort_values("total_spent", ascending=False)
        .head(top_n)
    )


# ─── Savings Goal Progress ────────────────────────────────────────────────────

def savings_goal_progress() -> pd.DataFrame:
    with get_connection() as conn:
        goals = pd.read_sql_query("SELECT * FROM savings_goals", conn)
    if goals.empty:
        return goals
    goals["pct_complete"] = (goals["saved_amount"] / goals["target_amount"] * 100).round(1)
    goals["remaining"]    = goals["target_amount"] - goals["saved_amount"]
    return goals


# ─── KPI Snapshot ─────────────────────────────────────────────────────────────

def kpi_snapshot() -> dict:
    """Single-call KPI dict for the dashboard header cards."""
    df = _load_df()
    current_month = df["month_str"].iloc[0] if not df.empty else None

    income  = df[df["type"] == "income" ]["amount"].sum()
    expense = df[df["type"] == "expense"]["amount"].sum()
    net     = income - expense
    rate    = round(net / income * 100, 1) if income else 0

    cur_exp = df[
        (df["type"] == "expense") & (df["month_str"] == current_month)
    ]["amount"].sum()

    prev_month = df["month_str"].unique()[1] if len(df["month_str"].unique()) > 1 else None
    prev_exp = df[
        (df["type"] == "expense") & (df["month_str"] == prev_month)
    ]["amount"].sum() if prev_month else 0

    mom_change = round((cur_exp - prev_exp) / prev_exp * 100, 1) if prev_exp else 0

    return {
        "total_income":      round(income,   2),
        "total_expense":     round(expense,  2),
        "net_savings":       round(net,      2),
        "savings_rate_pct":  rate,
        "current_month":     current_month,
        "cur_month_expense": round(cur_exp,  2),
        "mom_expense_change": mom_change,
    }
