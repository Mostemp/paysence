from __future__ import annotations

import numpy as np
import pandas as pd


def aggregate_daily_cashflow(transactions: list[dict]) -> pd.DataFrame:
    """Aggregate raw transactions into a continuous daily cashflow DataFrame.

    Columns returned: date, net_cashflow, income, expense, end_balance.
    """
    if not transactions:
        return pd.DataFrame(columns=["date", "net_cashflow", "income", "expense", "end_balance"])

    df = pd.DataFrame(transactions)
    df["dt"] = pd.to_datetime(df["ts"])
    df["date"] = df["dt"].dt.floor("D")
    df["signed_amount"] = np.where(df["direction"] == "in", df["amount"], -df["amount"])
    df["income"] = np.where(df["direction"] == "in", df["amount"], 0.0)
    df["expense"] = np.where(df["direction"] == "out", df["amount"], 0.0)

    df = df.sort_values("dt")
    daily = (
        df.groupby("date", as_index=False)
        .agg(
            net_cashflow=("signed_amount", "sum"),
            income=("income", "sum"),
            expense=("expense", "sum"),
            end_balance=("balance_after", "last"),
        )
        .sort_values("date")
    )

    full_idx = pd.date_range(daily["date"].min(), daily["date"].max(), freq="D")
    daily = daily.set_index("date").reindex(full_idx)
    daily.index.name = "date"
    daily["net_cashflow"] = daily["net_cashflow"].fillna(0.0)
    daily["income"] = daily["income"].fillna(0.0)
    daily["expense"] = daily["expense"].fillna(0.0)
    daily["end_balance"] = daily["end_balance"].ffill().fillna(0.0)
    return daily.reset_index()


def build_forecast_features(daily_df: pd.DataFrame) -> pd.DataFrame:
    """Build calendar and rolling mean features for cashflow forecasting."""
    feat = daily_df.copy()
    dates = pd.to_datetime(feat["date"])
    feat["day_of_week"] = dates.dt.dayofweek
    feat["day_of_month"] = dates.dt.day
    feat["is_month_end"] = (dates.dt.day >= 25).astype(int)
    feat["rolling_7d_mean"] = feat["net_cashflow"].shift(1).rolling(7, min_periods=1).mean().fillna(0.0)
    feat["rolling_28d_mean"] = feat["net_cashflow"].shift(1).rolling(28, min_periods=1).mean().fillna(0.0)
    return feat
