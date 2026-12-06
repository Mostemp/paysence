from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone

from flask import current_app
from openai import OpenAI

from backend.services.forecast import get_latest_or_compute_forecast


def compute_weekly_statistics(db: sqlite3.Connection, user_id: int) -> dict:
    """Compute deterministic weekly statistics from stored transactions and forecast."""
    rows = db.execute(
        """
        SELECT ts, amount, direction, category
        FROM transactions
        WHERE user_id = ?
        ORDER BY ts ASC
        """,
        (user_id,),
    ).fetchall()

    if not rows:
        return {
            "avg_daily_sales": 0.0,
            "projected_low_balance_date": None,
            "top_spending_category": "none",
            "top_spending_amount": 0.0,
            "open_flags_count": 0,
            "peak_sales_day": "Friday",
        }

    sales_by_day: dict[str, float] = {}
    sales_by_weekday: dict[str, float] = {}
    spend_by_cat: dict[str, float] = {}

    for r in rows:
        dt = datetime.fromisoformat(r["ts"])
        day_key = dt.strftime("%Y-%m-%d")
        weekday = dt.strftime("%A")
        if r["direction"] == "in" and r["category"] == "sales income":
            sales_by_day[day_key] = sales_by_day.get(day_key, 0.0) + float(r["amount"])
            sales_by_weekday[weekday] = sales_by_weekday.get(weekday, 0.0) + float(r["amount"])
        elif r["direction"] == "out":
            cat = r["category"] or "personal"
            spend_by_cat[cat] = spend_by_cat.get(cat, 0.0) + float(r["amount"])

    avg_daily_sales = round(sum(sales_by_day.values()) / max(len(sales_by_day), 1), 2)
    peak_day = max(sales_by_weekday, key=sales_by_weekday.get) if sales_by_weekday else "Friday"

    if spend_by_cat:
        top_cat = max(spend_by_cat, key=spend_by_cat.get)
        top_cat_amt = round(spend_by_cat[top_cat], 2)
    else:
        top_cat = "none"
        top_cat_amt = 0.0

    flags_row = db.execute(
        "SELECT COUNT(*) AS cnt FROM alerts WHERE user_id = ? AND status = 'open'",
        (user_id,),
    ).fetchone()
    open_flags = int(flags_row["cnt"]) if flags_row else 0

    forecast = get_latest_or_compute_forecast(db, user_id)

    return {
        "avg_daily_sales": avg_daily_sales,
        "projected_low_balance_date": forecast.get("low_balance_date"),
        "top_spending_category": top_cat,
        "top_spending_amount": top_cat_amt,
        "open_flags_count": open_flags,
        "peak_sales_day": peak_day,
    }


def _fallback_advice(stats: dict) -> str:
    """Generate concise, plain-language advice purely from pre-computed statistics."""
    parts = [
        f"Your sales average ${stats['avg_daily_sales']:.2f} per day, peaking on {stats['peak_sales_day']}s.",
        f"Your biggest expense is {stats['top_spending_category']} (${stats['top_spending_amount']:.2f}).",
    ]
    if stats.get("projected_low_balance_date"):
        parts.append(
            f"Balance may dip below safety level around {stats['projected_low_balance_date']} — set aside cash before then."
        )
    else:
        parts.append("Your 14-day balance looks steady — keep setting aside a small restock buffer.")
    if stats.get("open_flags_count", 0) > 0:
        parts.append(f"Review {stats['open_flags_count']} flagged transaction(s) in Alerts.")
    return " ".join(parts)


def generate_weekly_advice(db: sqlite3.Connection, user_id: int) -> dict:
    """Generate weekly plain-language advice from computed stats (CAIMEx LLM with fallback)."""
    stats = compute_weekly_statistics(db, user_id)
    week_start = (datetime.now(timezone.utc) - timedelta(days=datetime.now(timezone.utc).weekday())).strftime("%Y-%m-%d")

    api_key = current_app.config.get("CAIMEX_API_KEY", "")
    model_id = current_app.config.get("MODEL_ID", "")
    base_url = current_app.config.get("CAIMEX_BASE_URL", "https://api.caimex.ai/v1")

    advice_text = ""
    source = "deterministic"

    if api_key and model_id and not api_key.startswith("your_"):
        try:
            client = OpenAI(api_key=api_key, base_url=base_url, timeout=15.0)
            resp = client.chat.completions.create(
                model=model_id,
                temperature=0.3,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are Paysence, a cashflow coach for small traders in Zimbabwe. "
                            "Write under 80 words in simple English with 1-2 practical actions based ONLY on the JSON stats provided. "
                            "Do not invent numbers, make guarantees, or give credit/investment advice."
                        ),
                    },
                    {"role": "user", "content": json.dumps(stats)},
                ],
            )
            candidate = (resp.choices[0].message.content or "").strip()
            if candidate:
                advice_text = candidate
                source = "llm"
        except Exception:
            advice_text = ""

    if not advice_text:
        advice_text = _fallback_advice(stats)

    db.execute(
        "INSERT INTO advice (user_id, week_start, text, stats_json) VALUES (?, ?, ?, ?)",
        (user_id, week_start, advice_text, json.dumps(stats)),
    )
    db.commit()

    return {
        "week_start": week_start,
        "text": advice_text,
        "stats": stats,
        "source": source,
        "disclaimer": "Guidance only, not financial advice.",
    }
