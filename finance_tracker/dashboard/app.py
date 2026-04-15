"""
app.py — Plotly Dash interactive dashboard
Personal Finance Tracker | Dhruv Dedhia
Run:  python dashboard/app.py
Then open http://127.0.0.1:8050
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, Input, Output, dash_table
import dash_bootstrap_components as dbc

from utils.analytics import (
    monthly_summary, category_breakdown,
    daily_spend_trend, top_merchants,
    budget_vs_actual, kpi_snapshot,
    savings_goal_progress
)
from utils.db import get_connection

# ─── Colour palette ───────────────────────────────────────────────────────────
PALETTE = {
    "bg":          "#0f1117",
    "surface":     "#1a1d27",
    "surface2":    "#22263a",
    "accent":      "#00e5a0",
    "accent2":     "#5b7fff",
    "danger":      "#ff6b6b",
    "warning":     "#ffc44d",
    "text":        "#e8e8f0",
    "muted":       "#8888aa",
    "border":      "rgba(255,255,255,0.07)",
}

CAT_COLORS = [
    "#00e5a0","#5b7fff","#ff6b6b","#ffc44d",
    "#a78bfa","#38bdf8","#fb923c","#34d399",
    "#f472b6","#94a3b8","#e879f9","#facc15",
]

def pcolors(n):
    return CAT_COLORS[:n]

# ─── Chart helpers ────────────────────────────────────────────────────────────

def fig_layout(fig, title=""):
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=PALETTE["text"]), x=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=PALETTE["muted"], size=12),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=PALETTE["muted"], size=11)
        ),
        margin=dict(l=8, r=8, t=40, b=8),
        xaxis=dict(gridcolor=PALETTE["border"], zeroline=False),
        yaxis=dict(gridcolor=PALETTE["border"], zeroline=False),
    )
    return fig


def cash_flow_chart():
    df = monthly_summary()
    if df.empty:
        return go.Figure()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Income", x=df["month"], y=df["income"],
        marker_color=PALETTE["accent"], marker_line_width=0,
        hovertemplate="₹%{y:,.0f}<extra>Income</extra>"
    ))
    fig.add_trace(go.Bar(
        name="Expenses", x=df["month"], y=df["expense"],
        marker_color=PALETTE["danger"], marker_line_width=0,
        hovertemplate="₹%{y:,.0f}<extra>Expenses</extra>"
    ))
    fig.add_trace(go.Scatter(
        name="Net Savings", x=df["month"], y=df["net_savings"],
        mode="lines+markers",
        line=dict(color=PALETTE["accent2"], width=2, dash="dot"),
        marker=dict(size=6),
        hovertemplate="₹%{y:,.0f}<extra>Net Savings</extra>"
    ))
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.05)
    return fig_layout(fig, "Monthly Cash Flow")


def donut_chart(month=None):
    df = category_breakdown(month=month)
    if df.empty:
        return go.Figure()

    fig = go.Figure(go.Pie(
        labels=df["category"],
        values=df["total"],
        hole=0.62,
        marker=dict(colors=pcolors(len(df)), line=dict(color=PALETTE["bg"], width=2)),
        textinfo="label+percent",
        textfont=dict(size=11, color=PALETTE["text"]),
        hovertemplate="<b>%{label}</b><br>₹%{value:,.0f} (%{percent})<extra></extra>",
    ))
    return fig_layout(fig, f"Spend by Category{' — ' + month if month else ''}")


def daily_trend_chart():
    df = daily_spend_trend(days=60)
    if df.empty:
        return go.Figure()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df["date"], y=df["amount"],
        name="Daily spend",
        marker_color=PALETTE["surface2"],
        marker_line_width=0,
        hovertemplate="%{x}<br>₹%{y:,.0f}<extra></extra>"
    ))
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["rolling_7d"],
        name="7-day avg",
        line=dict(color=PALETTE["accent"], width=2),
        hovertemplate="%{x}<br>Avg ₹%{y:,.0f}<extra></extra>"
    ))
    return fig_layout(fig, "Daily Spending — Last 60 Days")


def budget_chart(month_str):
    try:
        df = budget_vs_actual(month_str)
    except Exception:
        return go.Figure()
    if df.empty:
        return go.Figure()

    colors = [PALETTE["danger"] if s == "over"
              else PALETTE["warning"] if s == "warning"
              else PALETTE["accent"] for s in df["status"]]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Budget", x=df["category"], y=df["budget_amount"],
        marker_color=PALETTE["surface2"], marker_line_width=0,
    ))
    fig.add_trace(go.Bar(
        name="Actual", x=df["category"], y=df["actual"],
        marker_color=colors, marker_line_width=0,
    ))
    fig.update_layout(barmode="overlay", bargap=0.3)
    return fig_layout(fig, f"Budget vs Actual — {month_str}")


def savings_rate_gauge(rate: float):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=rate,
        number=dict(suffix="%", font=dict(size=32, color=PALETTE["text"])),
        gauge=dict(
            axis=dict(range=[0, 50], tickcolor=PALETTE["muted"],
                      tickfont=dict(color=PALETTE["muted"])),
            bar=dict(color=PALETTE["accent2"]),
            bgcolor=PALETTE["surface2"],
            steps=[
                dict(range=[0, 15],  color=PALETTE["surface"]),
                dict(range=[15, 30], color=PALETTE["surface2"]),
                dict(range=[30, 50], color="rgba(0,229,160,0.06)"),
            ],
            threshold=dict(line=dict(color=PALETTE["accent"], width=3), value=30),
        ),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color=PALETTE["muted"]),
        margin=dict(l=20, r=20, t=20, b=20),
        height=200,
    )
    return fig


# ─── KPI Card component ───────────────────────────────────────────────────────

def kpi_card(label, value, sub="", positive=True):
    sub_color = PALETTE["accent"] if positive else PALETTE["danger"]
    return html.Div([
        html.P(label, style={"fontSize": "12px", "color": PALETTE["muted"],
                             "marginBottom": "6px", "letterSpacing": "0.06em"}),
        html.H3(value, style={"fontSize": "26px", "fontWeight": "700",
                               "color": PALETTE["text"], "margin": "0"}),
        html.P(sub,   style={"fontSize": "12px", "color": sub_color,
                             "marginTop": "4px"}),
    ], style={
        "background": PALETTE["surface"],
        "border": f"1px solid {PALETTE['border']}",
        "borderRadius": "10px", "padding": "18px 20px",
    })


# ─── App layout ───────────────────────────────────────────────────────────────

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    title="Finance Tracker | Dhruv Dedhia",
    suppress_callback_exceptions=True,
)

app.layout = html.Div(
    style={"backgroundColor": PALETTE["bg"], "minHeight": "100vh",
           "fontFamily": "'DM Sans', sans-serif", "color": PALETTE["text"]},
    children=[
        # Header
        html.Div([
            html.Div([
                html.H1("Finance Tracker",
                        style={"fontSize": "22px", "fontWeight": "700",
                               "color": PALETTE["text"], "margin": "0"}),
                html.Span("Personal · Dhruv Dedhia",
                          style={"fontSize": "12px", "color": PALETTE["muted"]}),
            ]),
            html.Div([
                dcc.Dropdown(
                    id="month-filter",
                    placeholder="Filter by month...",
                    clearable=True,
                    style={"width": "180px", "fontSize": "13px"},
                ),
            ]),
        ], style={
            "display": "flex", "justifyContent": "space-between",
            "alignItems": "center",
            "padding": "16px 32px",
            "borderBottom": f"1px solid {PALETTE['border']}",
            "background": PALETTE["surface"],
        }),

        # Main content
        html.Div(style={"padding": "24px 32px"}, children=[

            # KPI row
            html.Div(id="kpi-row", style={
                "display": "grid",
                "gridTemplateColumns": "repeat(4, 1fr)",
                "gap": "16px", "marginBottom": "24px"
            }),

            # Row 1: Cash flow + Donut
            html.Div([
                html.Div([dcc.Graph(id="cashflow-chart", config={"displayModeBar": False})],
                         style={"flex": "1.6"}),
                html.Div([dcc.Graph(id="donut-chart",    config={"displayModeBar": False})],
                         style={"flex": "1"}),
            ], style={"display": "flex", "gap": "16px", "marginBottom": "16px"}),

            # Row 2: Daily trend
            html.Div([
                dcc.Graph(id="daily-chart", config={"displayModeBar": False}),
            ], style={
                "background": PALETTE["surface"],
                "borderRadius": "10px",
                "border": f"1px solid {PALETTE['border']}",
                "padding": "8px",
                "marginBottom": "16px",
            }),

            # Row 3: Budget + Savings gauge
            html.Div([
                html.Div([dcc.Graph(id="budget-chart",  config={"displayModeBar": False})],
                         style={"flex": "1.6"}),
                html.Div([
                    html.P("Savings Rate", style={
                        "fontSize": "12px", "color": PALETTE["muted"],
                        "letterSpacing": "0.06em", "marginBottom": "0",
                        "textAlign": "center",
                    }),
                    dcc.Graph(id="savings-gauge", config={"displayModeBar": False}),
                    html.P("30% target", style={
                        "fontSize": "11px", "color": PALETTE["muted"],
                        "textAlign": "center", "marginTop": "0",
                    }),
                ], style={
                    "flex": "1", "background": PALETTE["surface"],
                    "borderRadius": "10px",
                    "border": f"1px solid {PALETTE['border']}",
                    "padding": "16px",
                    "display": "flex", "flexDirection": "column",
                    "justifyContent": "center",
                }),
            ], style={"display": "flex", "gap": "16px", "marginBottom": "16px"}),

            # Row 4: Transactions table
            html.Div([
                html.P("Recent Transactions", style={
                    "fontSize": "13px", "fontWeight": "500",
                    "color": PALETTE["muted"], "letterSpacing": "0.08em",
                    "marginBottom": "12px",
                }),
                html.Div(id="txn-table"),
            ], style={
                "background": PALETTE["surface"],
                "borderRadius": "10px",
                "border": f"1px solid {PALETTE['border']}",
                "padding": "20px",
            }),
        ]),

        dcc.Interval(id="refresh", interval=60_000, n_intervals=0),
    ]
)


# ─── Callbacks ────────────────────────────────────────────────────────────────

@app.callback(
    Output("month-filter", "options"),
    Input("refresh", "n_intervals"),
)
def update_month_options(_):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT strftime('%b %Y', date) as m FROM transactions ORDER BY date DESC"
        ).fetchall()
    return [{"label": r["m"], "value": r["m"]} for r in rows]


@app.callback(
    Output("kpi-row",       "children"),
    Output("cashflow-chart","figure"),
    Output("donut-chart",   "figure"),
    Output("daily-chart",   "figure"),
    Output("budget-chart",  "figure"),
    Output("savings-gauge", "figure"),
    Output("txn-table",     "children"),
    Input("month-filter",   "value"),
    Input("refresh",        "n_intervals"),
)
def update_all(month, _):
    kpis = kpi_snapshot()

    kpi_children = [
        kpi_card("Total Income",   f"₹{kpis['total_income']:,.0f}",
                 sub="All time", positive=True),
        kpi_card("Total Expenses", f"₹{kpis['total_expense']:,.0f}",
                 sub=f"MoM {kpis['mom_expense_change']:+.1f}%",
                 positive=kpis["mom_expense_change"] <= 0),
        kpi_card("Net Savings",    f"₹{kpis['net_savings']:,.0f}",
                 sub="All time", positive=kpis["net_savings"] >= 0),
        kpi_card("Savings Rate",   f"{kpis['savings_rate_pct']}%",
                 sub="Target: 30%", positive=kpis["savings_rate_pct"] >= 30),
    ]

    current_month_sql = pd.Timestamp.today().strftime("%Y-%m")

    with get_connection() as conn:
        query = "SELECT date, description, category, type, amount, payment_mode FROM transactions"
        if month:
            query += f" WHERE strftime('%b %Y', date) = '{month}'"
        query += " ORDER BY date DESC LIMIT 50"
        txn_df = pd.read_sql_query(query, conn)

    txn_table = dash_table.DataTable(
        data=txn_df.to_dict("records"),
        columns=[
            {"name": "Date",         "id": "date"},
            {"name": "Description",  "id": "description"},
            {"name": "Category",     "id": "category"},
            {"name": "Type",         "id": "type"},
            {"name": "Amount (₹)",   "id": "amount",       "type": "numeric",
             "format": dash_table.FormatTemplate.money(0)},
            {"name": "Mode",         "id": "payment_mode"},
        ],
        style_table={"overflowX": "auto"},
        style_header={
            "backgroundColor": PALETTE["surface2"],
            "color": PALETTE["muted"],
            "fontWeight": "500", "fontSize": "12px",
            "border": f"1px solid {PALETTE['border']}",
        },
        style_cell={
            "backgroundColor": PALETTE["surface"],
            "color": PALETTE["text"],
            "fontSize": "13px",
            "border": f"1px solid {PALETTE['border']}",
            "padding": "10px 12px",
            "textAlign": "left",
        },
        style_data_conditional=[
            {"if": {"filter_query": '{type} = "income"',  "column_id": "amount"},
             "color": PALETTE["accent"]},
            {"if": {"filter_query": '{type} = "expense"', "column_id": "amount"},
             "color": PALETTE["danger"]},
        ],
        page_size=15,
        sort_action="native",
        filter_action="native",
    )

    return (
        kpi_children,
        cash_flow_chart(),
        donut_chart(month=month),
        daily_trend_chart(),
        budget_chart(current_month_sql),
        savings_rate_gauge(kpis["savings_rate_pct"]),
        txn_table,
    )


if __name__ == "__main__":
    app.run(debug=True, port=8050)
