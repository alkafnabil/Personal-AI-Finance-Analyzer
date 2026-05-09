from __future__ import annotations

import hashlib
import io
import re
from typing import Iterable

import numpy as np
import pandas as pd


DATE_COLUMNS = ["date", "tanggal", "transaction_date", "Date"]
AMOUNT_COLUMNS = ["amount", "jumlah", "nominal", "Amount"]
DESCRIPTION_COLUMNS = ["description", "keterangan", "narasi", "merchant", "Description"]
DEBIT_COLUMNS = ["debit", "withdrawal", "expense", "keluar"]
CREDIT_COLUMNS = ["credit", "kredit", "deposit", "income", "masuk"]
TYPE_COLUMNS = ["type", "jenis", "transaction_type", "direction"]

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y%m%d")
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024


class CleaningError(ValueError):
    """Raised when a CSV cannot be normalized into transaction rows."""


def clean_transactions(csv_bytes: bytes) -> pd.DataFrame:
    if len(csv_bytes) > MAX_FILE_SIZE_BYTES:
        raise CleaningError("CSV terlalu besar. Maksimal ukuran file adalah 10MB.")

    try:
        df = pd.read_csv(io.BytesIO(csv_bytes))
    except Exception as exc:  # pandas surfaces parser-specific exceptions
        raise CleaningError(f"CSV tidak bisa dibaca: {exc}") from exc

    if df.empty:
        raise CleaningError("CSV kosong. Upload file dengan minimal satu baris transaksi.")

    date_col = _find_column(df.columns, DATE_COLUMNS)
    description_col = _find_column(df.columns, DESCRIPTION_COLUMNS)
    debit_col = _find_column(df.columns, DEBIT_COLUMNS)
    credit_col = _find_column(df.columns, CREDIT_COLUMNS)
    amount_col = _find_column(df.columns, AMOUNT_COLUMNS)
    type_col = _find_column(df.columns, TYPE_COLUMNS)

    if date_col is None:
        raise CleaningError(
            "Kolom tanggal tidak ditemukan. Gunakan salah satu: date, tanggal, transaction_date."
        )

    if amount_col is None and debit_col is None and credit_col is None:
        raise CleaningError(
            "Kolom nominal tidak ditemukan. Gunakan amount/jumlah/nominal atau pasangan debit/credit."
        )

    cleaned = pd.DataFrame()
    cleaned["date"] = df[date_col].apply(_parse_date_value)
    cleaned["description"] = (
        df[description_col].fillna("Unknown").astype(str).str.strip()
        if description_col is not None
        else "Unknown"
    )

    if debit_col is not None or credit_col is not None:
        debit = _parse_amount_series(df[debit_col]) if debit_col is not None else pd.Series(0, index=df.index)
        credit = _parse_amount_series(df[credit_col]) if credit_col is not None else pd.Series(0, index=df.index)
        cleaned["amount"] = credit.fillna(0) - debit.fillna(0)
    else:
        amount = _parse_amount_series(df[amount_col])
        if type_col is not None:
            direction = df[type_col].fillna("").astype(str).str.lower()
            expense_mask = direction.str.contains("debit|expense|keluar|withdraw|out", regex=True)
            income_mask = direction.str.contains("credit|kredit|income|masuk|deposit|in", regex=True)
            amount = amount.abs().where(~expense_mask, -amount.abs())
            amount = amount.where(~income_mask, amount.abs())
        cleaned["amount"] = amount

    cleaned = cleaned.replace([np.inf, -np.inf], np.nan)
    cleaned = cleaned.dropna(subset=["date", "amount"])
    cleaned = cleaned[cleaned["amount"] != 0]

    if cleaned.empty:
        raise CleaningError("Tidak ada transaksi valid setelah pembersihan data.")

    cleaned["date"] = pd.to_datetime(cleaned["date"]).dt.normalize()
    cleaned["description"] = cleaned["description"].replace("", "Unknown")
    cleaned = cleaned.drop_duplicates(subset=["date", "description", "amount"]).reset_index(drop=True)

    cleaned["transaction_id"] = cleaned.apply(_transaction_hash, axis=1)
    cleaned["direction"] = np.where(cleaned["amount"] < 0, "expense", "income")
    cleaned["expense_amount"] = cleaned["amount"].clip(upper=0).abs()
    cleaned["income_amount"] = cleaned["amount"].clip(lower=0)
    cleaned["month"] = cleaned["date"].dt.to_period("M").astype(str)
    cleaned["month_label"] = cleaned["date"].dt.strftime("%b %Y")
    cleaned["week"] = cleaned["date"].dt.isocalendar().week.astype(int)
    cleaned["day_of_week"] = cleaned["date"].dt.dayofweek.astype(int)
    cleaned["day_name"] = cleaned["date"].dt.day_name()
    cleaned["is_weekend"] = cleaned["day_of_week"].isin([5, 6])

    return cleaned.sort_values("date").reset_index(drop=True)


def _find_column(columns: Iterable[str], candidates: Iterable[str]) -> str | None:
    normalized = {_normalize_column_name(column): column for column in columns}
    for candidate in candidates:
        match = normalized.get(_normalize_column_name(candidate))
        if match is not None:
            return match
    return None


def _normalize_column_name(column: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(column).strip().lower()).strip("_")


def _parse_date_value(value) -> pd.Timestamp | pd.NaT:
    if pd.isna(value):
        return pd.NaT

    text = str(value).strip()
    if not text:
        return pd.NaT

    for date_format in DATE_FORMATS:
        parsed = pd.to_datetime(text, format=date_format, errors="coerce")
        if not pd.isna(parsed):
            return parsed

    return pd.to_datetime(text, errors="coerce", dayfirst=True)


def _parse_amount_series(series: pd.Series) -> pd.Series:
    return series.apply(_parse_amount_value).astype(float)


def _parse_amount_value(value) -> float:
    if pd.isna(value):
        return np.nan

    if isinstance(value, (int, float, np.integer, np.floating)):
        return float(value)

    text = str(value).strip()
    if not text:
        return np.nan

    is_negative = text.startswith("-") or (text.startswith("(") and text.endswith(")"))
    text = text.replace("Rp", "").replace("rp", "")
    text = re.sub(r"[\s.,]", "", text)
    text = re.sub(r"[^0-9-]", "", text)
    text = text.replace("-", "")

    if not text:
        return np.nan

    amount = float(text)
    return -amount if is_negative else amount


def _transaction_hash(row: pd.Series) -> str:
    raw = f"{row['date'].date()}|{row['description']}|{row['amount']:.2f}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]
