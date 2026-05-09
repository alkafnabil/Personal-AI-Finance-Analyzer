from __future__ import annotations

import math
import re

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import IsolationForest

from classifier import categorize_dataframe


def ensure_categorized(df: pd.DataFrame) -> pd.DataFrame:
    return df if "category" in df.columns else categorize_dataframe(df)


def compute_summary(df: pd.DataFrame) -> dict:
    categorized = ensure_categorized(df)
    total_income = float(categorized["income_amount"].sum())
    total_expense = float(categorized["expense_amount"].sum())
    net_savings = total_income - total_expense
    savings_rate = (net_savings / total_income * 100) if total_income else 0

    months = (
        categorized[["month", "month_label"]]
        .drop_duplicates()
        .sort_values("month")
        .to_dict(orient="records")
    )

    return {
        "period": _period_label(categorized),
        "total_transactions": int(len(categorized)),
        "total_income": round(total_income, 2),
        "total_expense": round(total_expense, 2),
        "net_savings": round(net_savings, 2),
        "savings_rate": round(savings_rate, 2),
        "months": months,
        "top_categories": _top_categories(categorized, 5),
        "top_merchants": _top_merchants(categorized, 5),
    }


def compute_budget_stats(df: pd.DataFrame) -> dict:
    categorized = ensure_categorized(df)
    monthly = categorized.groupby("month", as_index=False).agg(
        income=("income_amount", "sum"),
        expense=("expense_amount", "sum"),
    )

    monthly_income_avg = float(monthly["income"].mean()) if not monthly.empty else 0
    monthly_expense_avg = float(monthly["expense"].mean()) if not monthly.empty else 0
    savings_rate = (
        (monthly_income_avg - monthly_expense_avg) / monthly_income_avg * 100
        if monthly_income_avg
        else 0
    )

    expense_rows = categorized[categorized["expense_amount"] > 0]
    highest_single_expense = (
        expense_rows.sort_values("expense_amount", ascending=False).iloc[0].to_dict()
        if not expense_rows.empty
        else None
    )

    return {
        "months_count": int(monthly["month"].nunique()) if not monthly.empty else 0,
        "monthly_income_avg": round(monthly_income_avg, 2),
        "monthly_expense_avg": round(monthly_expense_avg, 2),
        "top_categories": _top_categories(categorized, 5),
        "savings_rate": round(savings_rate, 2),
        "highest_single_expense": _serialize_row(highest_single_expense) if highest_single_expense else None,
    }


def build_data_summary(df: pd.DataFrame, anomalies_count: int = 0) -> dict:
    categorized = ensure_categorized(df)
    monthly = (
        categorized.groupby(["month", "month_label"], as_index=False)
        .agg(expense=("expense_amount", "sum"), income=("income_amount", "sum"))
        .sort_values("month")
    )
    by_category = (
        categorized[categorized["expense_amount"] > 0]
        .groupby("category")["expense_amount"]
        .sum()
        .sort_values(ascending=False)
        .to_dict()
    )

    return {
        "period": _period_label(categorized),
        "total_transactions": int(len(categorized)),
        "total_expense": float(categorized["expense_amount"].sum()),
        "total_income": float(categorized["income_amount"].sum()),
        "by_category": {key: float(value) for key, value in by_category.items()},
        "monthly_breakdown": [
            {
                "month": row["month_label"],
                "expense": float(row["expense"]),
                "income": float(row["income"]),
            }
            for _, row in monthly.iterrows()
        ],
        "top_merchants": _top_merchants(categorized, 5),
        "anomalies_count": anomalies_count,
    }


def detect_anomalies(df: pd.DataFrame) -> list[dict]:
    categorized = ensure_categorized(df).copy()
    if categorized.empty:
        return []

    anomalies: dict[str, dict] = {}
    _add_statistical_anomalies(categorized, anomalies)
    _add_isolation_forest_anomalies(categorized, anomalies)
    _add_new_merchant_anomalies(categorized, anomalies)

    ranked = sorted(
        anomalies.values(),
        key=lambda item: (_severity_rank(item["severity"]), item["expense_amount"]),
        reverse=True,
    )
    return ranked[:30]


def _add_statistical_anomalies(df: pd.DataFrame, anomalies: dict[str, dict]) -> None:
    expenses = df[df["expense_amount"] > 0]
    for category, group in expenses.groupby("category"):
        if len(group) < 3 or group["expense_amount"].std(ddof=0) == 0:
            continue

        z_scores = np.abs(stats.zscore(group["expense_amount"], nan_policy="omit"))
        flagged = group[z_scores > 2.5]
        for _, row in flagged.iterrows():
            mean = group["expense_amount"].mean()
            anomalies[row["transaction_id"]] = {
                **_serialize_row(row),
                "anomaly_type": "unusually_high",
                "explanation": (
                    f"Transaksi ini jauh di atas rata-rata kategori {category} "
                    f"({format_rp(row['expense_amount'])} vs rata-rata {format_rp(mean)})."
                ),
                "severity": _severity(row["expense_amount"], group["expense_amount"]),
                "method": "z_score",
            }


def _add_isolation_forest_anomalies(df: pd.DataFrame, anomalies: dict[str, dict]) -> None:
    if len(df) < 10:
        return

    working = df.copy()
    working["category_encoded"] = pd.factorize(working.get("category", "Others"))[0]
    features = working[["expense_amount", "income_amount", "day_of_week", "is_weekend", "category_encoded"]].copy()
    features["is_weekend"] = features["is_weekend"].astype(int)

    if features.nunique().sum() <= len(features.columns):
        return

    contamination = min(0.05, max(1 / len(working), 0.02))
    model = IsolationForest(contamination=contamination, random_state=42)
    predictions = model.fit_predict(features)
    scores = model.decision_function(features)

    p95 = working["expense_amount"].quantile(0.95)
    for index, prediction in enumerate(predictions):
        if prediction != -1:
            continue

        row = working.iloc[index]
        anomaly_type = "unusual_timing" if bool(row["is_weekend"]) else "unusually_high"
        if row["expense_amount"] >= p95:
            anomaly_type = "unusually_high"

        existing = anomalies.get(row["transaction_id"])
        if existing and existing["severity"] == "high":
            continue

        anomalies[row["transaction_id"]] = {
            **_serialize_row(row),
            "anomaly_type": anomaly_type,
            "explanation": (
                "Pola transaksi ini berbeda dari kebiasaan berdasarkan nominal, hari transaksi, "
                "dan kategorinya."
            ),
            "severity": "high" if row["expense_amount"] >= p95 and row["expense_amount"] > 0 else "medium",
            "method": "isolation_forest",
            "anomaly_score": round(float(scores[index]), 4),
        }


def _add_new_merchant_anomalies(df: pd.DataFrame, anomalies: dict[str, dict]) -> None:
    expenses = df[df["expense_amount"] > 0].copy()
    if len(expenses) < 8:
        return

    expenses["merchant_key"] = expenses["description"].apply(_merchant_key)
    counts = expenses["merchant_key"].value_counts()
    median_expense = expenses["expense_amount"].median()

    candidates = expenses[
        expenses["merchant_key"].map(counts).eq(1) & (expenses["expense_amount"] > median_expense * 2)
    ]
    for _, row in candidates.iterrows():
        if row["transaction_id"] in anomalies:
            continue

        anomalies[row["transaction_id"]] = {
            **_serialize_row(row),
            "anomaly_type": "new_merchant",
            "explanation": (
                f"Merchant ini baru muncul satu kali dan nominalnya lebih besar dari kebiasaan "
                f"({format_rp(row['expense_amount'])})."
            ),
            "severity": "medium",
            "method": "merchant_frequency",
        }


def _top_categories(df: pd.DataFrame, limit: int) -> list[dict]:
    expenses = df[df["expense_amount"] > 0]
    if expenses.empty:
        return []

    grouped = (
        expenses.groupby("category", as_index=False)["expense_amount"]
        .sum()
        .sort_values("expense_amount", ascending=False)
        .head(limit)
    )
    return [
        {"category": row["category"], "amount": round(float(row["expense_amount"]), 2)}
        for _, row in grouped.iterrows()
    ]


def _top_merchants(df: pd.DataFrame, limit: int) -> list[str]:
    expenses = df[df["expense_amount"] > 0]
    if expenses.empty:
        return []

    merchants = expenses["description"].apply(_merchant_key)
    return merchants.value_counts().head(limit).index.tolist()


def _period_label(df: pd.DataFrame) -> str:
    if df.empty:
        return "-"
    start = df["date"].min().strftime("%b %Y")
    end = df["date"].max().strftime("%b %Y")
    return start if start == end else f"{start} - {end}"


def _merchant_key(description: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9& ]+", " ", str(description)).strip()
    text = re.sub(r"\s+", " ", text)
    tokens = [token for token in text.split() if token.lower() not in {"trx", "payment", "transfer", "debit"}]
    return " ".join(tokens[:2]) if tokens else "Unknown"


def _serialize_row(row: pd.Series | dict) -> dict:
    data = dict(row)
    if isinstance(data.get("date"), pd.Timestamp):
        data["date"] = data["date"].date().isoformat()
    for key, value in list(data.items()):
        if isinstance(value, (np.integer,)):
            data[key] = int(value)
        elif isinstance(value, (np.floating,)):
            data[key] = float(value)
        elif isinstance(value, (np.bool_,)):
            data[key] = bool(value)
        elif isinstance(value, float) and math.isnan(value):
            data[key] = None
    return data


def _severity(amount: float, distribution: pd.Series) -> str:
    if amount >= distribution.quantile(0.97):
        return "high"
    if amount >= distribution.quantile(0.9):
        return "medium"
    return "low"


def _severity_rank(severity: str) -> int:
    return {"low": 1, "medium": 2, "high": 3}.get(severity, 0)


def format_rp(value: float) -> str:
    return f"Rp {float(value):,.0f}".replace(",", ".")
