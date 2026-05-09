from __future__ import annotations

import asyncio
import json
import os
import re
from typing import Any

import httpx

from analyzer import format_rp
from classifier import CATEGORY_NAMES


GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.1-8b-instant"


async def generate_budget_recommendation(stats: dict) -> dict:
    prompt = f"""
You are a personal finance advisor. Analyze this spending data and give actionable budget recommendations.

User's Financial Data (last {stats.get('months_count', 0)} months):
- Average monthly income: Rp {stats.get('monthly_income_avg', 0):,.0f}
- Average monthly expenses: Rp {stats.get('monthly_expense_avg', 0):,.0f}
- Savings rate: {stats.get('savings_rate', 0):.1f}%
- Top spending categories:
{_format_categories(stats.get('top_categories', []))}

Apply the 50/30/20 rule adjusted to Indonesian living standards.
Return a JSON object with this exact structure:
{{
  "summary": "2-3 sentence overall assessment",
  "savings_rate_status": "good|ok|poor",
  "recommendations": [
    {{
      "category": "category name",
      "current_spend": number,
      "suggested_budget": number,
      "tip": "specific actionable tip in Bahasa Indonesia"
    }}
  ],
  "monthly_savings_target": number,
  "emergency_fund_target": number,
  "priority_actions": ["action 1", "action 2", "action 3"]
}}
"""
    messages = [
        {"role": "system", "content": "Return valid JSON only. Do not wrap it in markdown."},
        {"role": "user", "content": prompt},
    ]

    try:
        content = await _chat_completion(messages, temperature=0.2)
        parsed = _extract_json(content)
        return _normalize_budget_response(parsed, stats)
    except Exception:
        return _fallback_budget(stats)


async def answer_question(data_summary: dict, question: str, history: list[dict] | None = None) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "You are a personal finance assistant. You have access to the user's transaction data "
                "summary below. Answer questions concisely and helpfully in the same language the user "
                "uses (Indonesian or English).\n\n"
                f"Transaction Summary:\n{json.dumps(data_summary, indent=2)}\n\n"
                "Rules:\n"
                "- Always cite specific numbers from the data\n"
                "- If asked about something not in the data, say so clearly\n"
                "- Keep answers under 150 words unless asked for detail\n"
                "- Format currency as Rp X.XXX.XXX"
            ),
        }
    ]

    for message in (history or [])[-6:]:
        role = message.get("role")
        content = message.get("content")
        if role in {"user", "assistant"} and content:
            messages.append({"role": role, "content": str(content)})

    messages.append({"role": "user", "content": question})

    try:
        return await _chat_completion(messages, temperature=0.25)
    except Exception:
        return _fallback_chat_answer(data_summary, question)


async def recategorize_transactions(transactions: list[dict]) -> list[dict]:
    if not transactions:
        return []

    trimmed = [
        {
            "transaction_id": item["transaction_id"],
            "description": item["description"],
            "amount": item["amount"],
        }
        for item in transactions[:20]
    ]
    messages = [
        {
            "role": "system",
            "content": (
                "You are a transaction categorizer. Categorize each transaction into exactly one of: "
                f"{CATEGORY_NAMES}. Return JSON array only with transaction_id, category, confidence."
            ),
        },
        {"role": "user", "content": json.dumps(trimmed, ensure_ascii=False)},
    ]

    try:
        content = await _chat_completion(messages, temperature=0)
        parsed = _extract_json(content)
        if isinstance(parsed, list):
            return [
                item
                for item in parsed
                if item.get("category") in CATEGORY_NAMES and item.get("transaction_id")
            ]
    except Exception:
        return []

    return []


async def _chat_completion(messages: list[dict], temperature: float) -> str:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured")

    payload: dict[str, Any] = {
        "model": os.getenv("GROQ_MODEL", DEFAULT_MODEL),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": int(os.getenv("MAX_TOKENS", "1024")),
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=45) as client:
        for attempt in range(5):
            response = await client.post(GROQ_API_URL, json=payload, headers=headers)
            if response.status_code == 429 or response.status_code >= 500:
                await asyncio.sleep(min(2**attempt, 12))
                continue

            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()

    raise RuntimeError("Groq API retry limit exceeded")


def _extract_json(content: str) -> Any:
    cleaned = re.sub(r"^```(?:json)?|```$", "", content.strip(), flags=re.MULTILINE).strip()
    if cleaned.startswith("{") or cleaned.startswith("["):
        return json.loads(cleaned)

    object_start = cleaned.find("{")
    array_start = cleaned.find("[")
    starts = [position for position in [object_start, array_start] if position >= 0]
    if not starts:
        raise ValueError("No JSON found in LLM response")

    start = min(starts)
    end = cleaned.rfind("}" if cleaned[start] == "{" else "]")
    if end < start:
        raise ValueError("Malformed JSON in LLM response")

    return json.loads(cleaned[start : end + 1])


def _normalize_budget_response(response: dict, stats: dict) -> dict:
    fallback = _fallback_budget(stats)
    if not isinstance(response, dict):
        return fallback

    return {
        "summary": str(response.get("summary") or fallback["summary"]),
        "savings_rate_status": response.get("savings_rate_status") or fallback["savings_rate_status"],
        "recommendations": response.get("recommendations") or fallback["recommendations"],
        "monthly_savings_target": float(
            response.get("monthly_savings_target") or fallback["monthly_savings_target"]
        ),
        "emergency_fund_target": float(
            response.get("emergency_fund_target") or fallback["emergency_fund_target"]
        ),
        "priority_actions": response.get("priority_actions") or fallback["priority_actions"],
        "source": "groq",
    }


def _fallback_budget(stats: dict) -> dict:
    income = float(stats.get("monthly_income_avg") or 0)
    expense = float(stats.get("monthly_expense_avg") or 0)
    savings_rate = float(stats.get("savings_rate") or 0)
    target_savings = income * 0.2 if income else max(expense * 0.15, 0)
    status = "good" if savings_rate >= 20 else "ok" if savings_rate >= 10 else "poor"

    recommendations = []
    for item in stats.get("top_categories", [])[:5]:
        current = float(item.get("amount", 0)) / max(int(stats.get("months_count") or 1), 1)
        suggested = current * 0.9 if status != "good" else current
        recommendations.append(
            {
                "category": item.get("category", "Others"),
                "current_spend": round(current, 2),
                "suggested_budget": round(suggested, 2),
                "tip": "Tetapkan batas mingguan dan cek transaksi kecil yang berulang.",
            }
        )

    return {
        "summary": (
            f"Rata-rata pemasukan bulanan {format_rp(income)} dan pengeluaran {format_rp(expense)}. "
            f"Tingkat tabungan saat ini {savings_rate:.1f}%."
        ),
        "savings_rate_status": status,
        "recommendations": recommendations,
        "monthly_savings_target": round(target_savings, 2),
        "emergency_fund_target": round(expense * 6, 2),
        "priority_actions": [
            "Pisahkan rekening tabungan di awal bulan.",
            "Review 3 kategori pengeluaran terbesar setiap minggu.",
            "Buat batas otomatis untuk transaksi non-esensial.",
        ],
        "source": "local_fallback",
    }


def _fallback_chat_answer(summary: dict, question: str) -> str:
    lower = question.lower()
    total_expense = format_rp(summary.get("total_expense", 0))
    total_income = format_rp(summary.get("total_income", 0))
    categories = summary.get("by_category", {})
    monthly = summary.get("monthly_breakdown", [])

    if "kategori" in lower or "boros" in lower or "category" in lower:
        if not categories:
            return "Belum ada data kategori pengeluaran yang bisa dianalisis."
        name, amount = max(categories.items(), key=lambda item: item[1])
        return f"Kategori terbesar adalah {name} dengan total {format_rp(amount)} dari periode {summary.get('period', '-') }."

    if "bulan" in lower or "month" in lower:
        if not monthly:
            return "Belum ada breakdown bulanan pada data."
        latest = monthly[-1]
        return (
            f"Pada {latest['month']}, pengeluaran kamu {format_rp(latest['expense'])} "
            f"dan pemasukan {format_rp(latest['income'])}."
        )

    if "hemat" in lower or "save" in lower or "transportasi" in lower:
        transport = categories.get("Transportation", 0)
        return (
            f"Total pengeluaran transportasi tercatat {format_rp(transport)}. "
            "Mulai dari membatasi ride-hailing harian dan gabungkan perjalanan yang berdekatan."
        )

    return (
        f"Selama {summary.get('period', '-')}, total pengeluaran kamu {total_expense} "
        f"dan pemasukan {total_income}. Data berisi {summary.get('total_transactions', 0)} transaksi."
    )


def _format_categories(categories: list[dict]) -> str:
    if not categories:
        return "- No category data"
    return "\n".join(
        f"- {item.get('category')}: Rp {item.get('amount', 0):,.0f}" for item in categories
    )
