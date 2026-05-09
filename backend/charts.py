from __future__ import annotations

import json

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from analyzer import ensure_categorized


ACCENT = "#7c6cff"
ACCENT2 = "#ff6c8a"
ACCENT3 = "#6cffb8"
TEXT = "#f0eeff"
MUTED = "#7a7899"
SURFACE = "#111118"
PALETTE = ["#7c6cff", "#ff6c8a", "#6cffb8", "#ffca6c", "#6ca8ff", "#ff9f6c", "#c46cff", "#6cffe4"]


def generate_all_charts(df: pd.DataFrame, month: str | None = None) -> dict:
    categorized = ensure_categorized(df)
    selected = _filter_month(categorized, month)
    return {
        "monthly_spending": _monthly_spending_chart(categorized),
        "category_donut": _category_donut_chart(selected),
        "daily_spending": _daily_spending_chart(selected),
        "category_heatmap": _category_heatmap(selected),
    }


def _monthly_spending_chart(df: pd.DataFrame) -> dict:
    monthly = (
        df.groupby(["month", "month_label"], as_index=False)
        .agg(expense=("expense_amount", "sum"), income=("income_amount", "sum"))
        .sort_values("month")
    )

    fig = make_subplots(specs=[[{"secondary_y": False}]])
    fig.add_trace(
        go.Bar(
            x=monthly["month_label"],
            y=monthly["expense"],
            name="Expense",
            marker_color=ACCENT,
            hovertemplate="%{x}<br>Expense: Rp %{y:,.0f}<extra></extra>",
        )
    )

    if monthly["income"].sum() > 0:
        fig.add_trace(
            go.Scatter(
                x=monthly["month_label"],
                y=monthly["income"],
                name="Income",
                mode="lines+markers",
                line={"color": ACCENT3, "width": 3},
                marker={"size": 8},
                hovertemplate="%{x}<br>Income: Rp %{y:,.0f}<extra></extra>",
            )
        )

    _apply_layout(fig, "Monthly Spending")
    fig.update_yaxes(title="Rp", gridcolor="rgba(240,238,255,0.08)")
    return _fig_json(fig)


def _category_donut_chart(df: pd.DataFrame) -> dict:
    expenses = df[df["expense_amount"] > 0]
    grouped = (
        expenses.groupby("category", as_index=False)["expense_amount"]
        .sum()
        .sort_values("expense_amount", ascending=False)
    )

    if len(grouped) > 7:
        top = grouped.head(7).copy()
        rest = pd.DataFrame(
            [{"category": "Others", "expense_amount": grouped.iloc[7:]["expense_amount"].sum()}]
        )
        grouped = pd.concat([top, rest], ignore_index=True)

    fig = go.Figure(
        data=[
            go.Pie(
                labels=grouped["category"] if not grouped.empty else ["No expense"],
                values=grouped["expense_amount"] if not grouped.empty else [1],
                hole=0.62,
                marker={"colors": PALETTE},
                textinfo="label+percent",
                hovertemplate="%{label}<br>Rp %{value:,.0f}<extra></extra>",
            )
        ]
    )
    _apply_layout(fig, "Category Breakdown")
    return _fig_json(fig)


def _daily_spending_chart(df: pd.DataFrame) -> dict:
    daily = (
        df[df["expense_amount"] > 0]
        .groupby("date", as_index=False)["expense_amount"]
        .sum()
        .sort_values("date")
    )

    if daily.empty:
        daily = pd.DataFrame({"date": pd.to_datetime([]), "expense_amount": []})

    daily["rolling_avg"] = daily["expense_amount"].rolling(7, min_periods=1).mean()

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily["date"],
            y=daily["expense_amount"],
            name="Daily spending",
            mode="lines+markers",
            line={"color": ACCENT2, "width": 2},
            marker={"size": 6},
            hovertemplate="%{x|%d %b %Y}<br>Expense: Rp %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["date"],
            y=daily["rolling_avg"],
            name="7-day average",
            mode="lines",
            line={"color": ACCENT3, "width": 3},
            hovertemplate="%{x|%d %b %Y}<br>Average: Rp %{y:,.0f}<extra></extra>",
        )
    )

    for date in daily["date"]:
        if pd.Timestamp(date).dayofweek >= 5:
            fig.add_vrect(
                x0=pd.Timestamp(date),
                x1=pd.Timestamp(date) + pd.Timedelta(days=1),
                fillcolor="rgba(124,108,255,0.10)",
                line_width=0,
                layer="below",
            )

    _apply_layout(fig, "Daily Spending")
    fig.update_xaxes(gridcolor="rgba(240,238,255,0.06)")
    fig.update_yaxes(title="Rp", gridcolor="rgba(240,238,255,0.08)")
    return _fig_json(fig)


def _category_heatmap(df: pd.DataFrame) -> dict:
    expenses = df[df["expense_amount"] > 0].copy()
    if expenses.empty:
        z = [[0]]
        categories = ["No expense"]
        weeks = ["Week 1"]
    else:
        expenses["week_of_month"] = ((expenses["date"].dt.day - 1) // 7 + 1).astype(int)
        pivot = expenses.pivot_table(
            index="category",
            columns="week_of_month",
            values="expense_amount",
            aggfunc="sum",
            fill_value=0,
        )
        pivot = pivot.reindex(sorted(pivot.columns), axis=1)
        z = pivot.values
        categories = pivot.index.tolist()
        weeks = [f"Week {week}" for week in pivot.columns.tolist()]

    fig = go.Figure(
        data=[
            go.Heatmap(
                z=z,
                x=weeks,
                y=categories,
                colorscale=[
                    [0, "#1a1a24"],
                    [0.35, ACCENT],
                    [0.7, ACCENT2],
                    [1, "#ffca6c"],
                ],
                hovertemplate="%{y}<br>%{x}: Rp %{z:,.0f}<extra></extra>",
            )
        ]
    )
    _apply_layout(fig, "Category Heatmap")
    return _fig_json(fig)


def _filter_month(df: pd.DataFrame, month: str | None) -> pd.DataFrame:
    if not month or month == "all":
        return df
    filtered = df[df["month"] == month]
    return filtered if not filtered.empty else df


def _apply_layout(fig: go.Figure, title: str) -> None:
    fig.update_layout(
        title={"text": title, "font": {"color": TEXT, "size": 18}},
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font={"color": TEXT, "family": "Inter, ui-sans-serif, system-ui"},
        margin={"l": 48, "r": 24, "t": 56, "b": 48},
        legend={"orientation": "h", "y": -0.18, "font": {"color": MUTED}},
        hoverlabel={"bgcolor": "#0a0a0f", "font": {"color": TEXT}},
    )
    fig.update_xaxes(color=MUTED, zeroline=False)
    fig.update_yaxes(color=MUTED, zeroline=False)


def _fig_json(fig: go.Figure) -> dict:
    return json.loads(fig.to_json())
