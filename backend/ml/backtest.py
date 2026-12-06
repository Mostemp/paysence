from __future__ import annotations

import numpy as np
import pandas as pd


def seasonal_naive_predict(history: pd.Series, horizon: int = 14) -> np.ndarray:
    """Predict future daily net cashflow using same-day-last-week seasonal naive baseline."""
    vals = history.to_numpy(dtype=float)
    if len(vals) == 0:
        return np.zeros(horizon, dtype=float)
    if len(vals) < 7:
        return np.full(horizon, float(np.mean(vals)), dtype=float)
    last_week = vals[-7:]
    return np.array([last_week[i % 7] for i in range(horizon)], dtype=float)


def compute_mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Compute Mean Absolute Error rounded to 2 decimal places."""
    if len(y_true) == 0:
        return 0.0
    return round(float(np.mean(np.abs(y_true - y_pred))), 2)


def backtest_seasonal_naive(daily_df: pd.DataFrame, val_days: int = 14) -> float:
    """Evaluate seasonal-naive baseline on a time-based holdout split."""
    if len(daily_df) <= val_days:
        return 0.0
    train = daily_df["net_cashflow"].iloc[:-val_days]
    val = daily_df["net_cashflow"].iloc[-val_days:].to_numpy(dtype=float)
    preds = seasonal_naive_predict(train, horizon=val_days)
    return compute_mae(val, preds)
