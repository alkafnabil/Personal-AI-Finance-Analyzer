from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from analyzer import (
    build_data_summary,
    compute_budget_stats,
    compute_summary,
    detect_anomalies,
    ensure_categorized,
)
from charts import generate_all_charts
from cleaner import CleaningError, MAX_FILE_SIZE_BYTES, clean_transactions
from classifier import CATEGORY_NAMES, categorize_dataframe, category_spending_summary
from llm import answer_question, generate_budget_recommendation, recategorize_transactions


load_dotenv()

app = FastAPI(
    title="Personal AI Finance Analyzer",
    version="1.0.0",
    description="CSV transaction analyzer with categorization, anomaly detection, charts, and Groq-powered Q&A.",
)

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SESSION: dict[str, pd.DataFrame | None] = {"df": None}


class CategorizeRequest(BaseModel):
    use_llm: bool = Field(default=False, description="Use Groq to classify up to 20 Others rows.")


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    history: list[ChatMessage] = Field(default_factory=list)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/api/upload")
async def upload_csv(file: UploadFile = File(...)) -> dict:
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Upload file CSV dengan ekstensi .csv.")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="CSV terlalu besar. Maksimal ukuran file adalah 10MB.")

    try:
        df = clean_transactions(content)
    except CleaningError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    SESSION["df"] = df
    summary = compute_summary(df)
    return {
        "message": "CSV berhasil diproses.",
        "summary": summary,
        "transactions": dataframe_records(df),
    }


@app.post("/api/categorize")
async def categorize(request: CategorizeRequest | None = None) -> dict:
    df = _require_data()
    categorized = categorize_dataframe(df)

    if request and request.use_llm:
        others = categorized[categorized["category"].eq("Others")].head(20)
        updates = await recategorize_transactions(dataframe_records(others))
        for update in updates:
            mask = categorized["transaction_id"].eq(update["transaction_id"])
            categorized.loc[mask, "category"] = update["category"]
            categorized.loc[mask, "category_confidence"] = float(update.get("confidence", 0.75))

    SESSION["df"] = categorized
    return {
        "message": "Kategori transaksi berhasil diperbarui.",
        "categories": CATEGORY_NAMES,
        "summary": compute_summary(categorized),
        "category_summary": category_spending_summary(categorized),
        "transactions": dataframe_records(categorized),
    }


@app.get("/api/summary")
async def summary() -> dict:
    df = ensure_categorized(_require_data())
    return {"summary": compute_summary(df), "transactions": dataframe_records(df)}


@app.get("/api/charts/monthly")
async def charts(month: str | None = Query(default=None, description="YYYY-MM month or all")) -> dict:
    df = ensure_categorized(_require_data())
    return {"charts": generate_all_charts(df, month)}


@app.get("/api/anomalies")
async def anomalies() -> dict:
    df = ensure_categorized(_require_data())
    results = detect_anomalies(df)
    return {"count": len(results), "anomalies": results}


@app.post("/api/budget-recommend")
async def budget_recommendation() -> dict:
    df = ensure_categorized(_require_data())
    stats = compute_budget_stats(df)
    plan = await generate_budget_recommendation(stats)
    return {"stats": stats, "plan": plan}


@app.post("/api/chat")
async def chat(request: ChatRequest) -> dict:
    df = ensure_categorized(_require_data())
    anomaly_count = len(detect_anomalies(df))
    data_summary = build_data_summary(df, anomalies_count=anomaly_count)
    answer = await answer_question(
        data_summary,
        request.message,
        [message.model_dump() for message in request.history],
    )
    return {"answer": answer}


@app.get("/api/sample")
async def sample_csv() -> FileResponse:
    sample_path = Path(__file__).with_name("sample_transactions.csv")
    if not sample_path.exists():
        raise HTTPException(status_code=404, detail="Sample CSV tidak ditemukan.")
    return FileResponse(sample_path, media_type="text/csv", filename="sample_transactions.csv")


static_dir = Path(__file__).with_name("static")
if static_dir.exists():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")


def _require_data() -> pd.DataFrame:
    df = SESSION.get("df")
    if df is None or df.empty:
        raise HTTPException(status_code=404, detail="Belum ada data. Upload CSV transaksi terlebih dahulu.")
    return df.copy()


def dataframe_records(df: pd.DataFrame) -> list[dict]:
    records = []
    for record in df.to_dict(orient="records"):
        cleaned = {}
        for key, value in record.items():
            if isinstance(value, pd.Timestamp):
                cleaned[key] = value.date().isoformat()
            elif isinstance(value, (np.integer,)):
                cleaned[key] = int(value)
            elif isinstance(value, (np.floating,)):
                cleaned[key] = None if math.isnan(float(value)) else float(value)
            elif isinstance(value, (np.bool_,)):
                cleaned[key] = bool(value)
            elif isinstance(value, float) and math.isnan(value):
                cleaned[key] = None
            else:
                cleaned[key] = value
        records.append(cleaned)
    return records
