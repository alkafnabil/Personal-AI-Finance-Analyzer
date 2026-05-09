from __future__ import annotations

import re
from difflib import SequenceMatcher

import pandas as pd


CATEGORIES = {
    "Food & Dining": [
        "makan",
        "resto",
        "restaurant",
        "cafe",
        "kfc",
        "mcd",
        "mcdonalds",
        "starbucks",
        "warung",
        "grab food",
        "gofood",
        "shopeefood",
        "pizza",
        "burger",
        "sushi",
        "bakery",
        "bread",
        "coffee",
    ],
    "Transportation": [
        "grab",
        "gojek",
        "uber",
        "taxi",
        "bensin",
        "bbm",
        "pertamina",
        "shell",
        "parkir",
        "tol",
        "busway",
        "krl",
        "commuter",
        "ojek",
        "transjakarta",
        "damri",
    ],
    "Shopping": [
        "shopee",
        "tokopedia",
        "lazada",
        "blibli",
        "amazon",
        "alfamart",
        "indomaret",
        "supermarket",
        "hypermart",
        "carrefour",
        "ikea",
        "h&m",
        "uniqlo",
        "zara",
        "mall",
    ],
    "Bills & Utilities": [
        "listrik",
        "pln",
        "air",
        "pdam",
        "internet",
        "wifi",
        "telkom",
        "indihome",
        "bolt",
        "xl",
        "telkomsel",
        "simpati",
        "im3",
        "gas",
        "bpjs",
        "insurance",
        "asuransi",
    ],
    "Entertainment": [
        "netflix",
        "spotify",
        "youtube",
        "steam",
        "game",
        "bioskop",
        "cinema",
        "cgv",
        "xxi",
        "disney",
        "tiktok",
        "vidio",
    ],
    "Health": [
        "apotek",
        "pharmacy",
        "obat",
        "dokter",
        "rumah sakit",
        "klinik",
        "hospital",
        "lab",
        "vitamin",
        "gym",
        "fitness",
    ],
    "Education": [
        "kursus",
        "course",
        "udemy",
        "coursera",
        "buku",
        "book",
        "kampus",
        "spp",
        "ukt",
        "sekolah",
        "les",
    ],
    "Transfer & Payment": ["transfer", "bayar", "payment", "cicilan", "kredit", "credit"],
    "Income": ["gaji", "salary", "bonus", "transfer masuk", "topup", "deposit", "freelance"],
    "Others": [],
}

CATEGORY_NAMES = list(CATEGORIES.keys())


def categorize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    categorized = df.copy()
    results = categorized.apply(
        lambda row: categorize_transaction(row.get("description", ""), row.get("amount", 0)),
        axis=1,
        result_type="expand",
    )
    categorized["category"] = results[0]
    categorized["category_confidence"] = results[1]
    return categorized


def categorize_transaction(description: str, amount: float = 0) -> tuple[str, float]:
    text = _normalize_text(description)

    if amount > 0 and _contains_income_keyword(text):
        return "Income", 1.0

    for category, keywords in CATEGORIES.items():
        if category == "Others":
            continue

        for keyword in keywords:
            normalized_keyword = _normalize_text(keyword)
            if normalized_keyword and normalized_keyword in text:
                return category, 1.0

        for keyword in keywords:
            if _partial_keyword_match(text, keyword):
                return category, 0.5

    if amount > 0:
        return "Income", 0.5

    return "Others", 0.0


def category_spending_summary(df: pd.DataFrame) -> list[dict]:
    if "category" not in df.columns:
        df = categorize_dataframe(df)

    expenses = df[df["expense_amount"] > 0]
    grouped = (
        expenses.groupby("category", as_index=False)["expense_amount"]
        .sum()
        .sort_values("expense_amount", ascending=False)
    )
    total = grouped["expense_amount"].sum()
    grouped["percentage"] = grouped["expense_amount"].apply(lambda value: (value / total * 100) if total else 0)
    return grouped.rename(columns={"expense_amount": "amount"}).to_dict(orient="records")


def _normalize_text(value: str) -> str:
    text = str(value or "").lower()
    text = re.sub(r"[^a-z0-9&]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _contains_income_keyword(text: str) -> bool:
    return any(_normalize_text(keyword) in text for keyword in CATEGORIES["Income"])


def _partial_keyword_match(text: str, keyword: str) -> bool:
    normalized_keyword = _normalize_text(keyword)
    if len(normalized_keyword) < 5:
        return False

    text_tokens = text.split()
    keyword_tokens = normalized_keyword.split()
    if any(len(token) >= 5 and token in text_tokens for token in keyword_tokens):
        return True

    return any(SequenceMatcher(None, token, normalized_keyword).ratio() >= 0.82 for token in text_tokens)
