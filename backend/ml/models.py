from __future__ import annotations

from datetime import timedelta
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, IsolationForest
from sklearn.linear_model import Ridge

from backend.ml.backtest import backtest_seasonal_naive, compute_mae, seasonal_naive_predict
from backend.ml.features import aggregate_daily_cashflow, build_forecast_features

FEATURE_COLS = [
    "day_of_week",
    "day_of_month",
    "is_month_end",
    "rolling_7d_mean",
    "rolling_28d_mean",
]


def forecast_cashflow(
    transactions: list[dict],
    horizon_days: int = 14,
    safety_threshold: float = 50.0,
) -> dict[str, Any]:
    """Generate a 14-day daily net cashflow and balance forecast with prediction range."""
    daily_df = aggregate_daily_cashflow(transactions)
    if daily_df.empty:
        return {
            "horizon_days": horizon_days,
            "current_balance": 0.0,
            "safety_threshold": safety_threshold,
            "model_used": "none",
            "low_history_warning": True,
            "backtest_mae": 0.0,
            "baseline_mae": 0.0,
            "low_balance_date": None,
            "days": [],
        }

    current_balance = round(float(daily_df["end_balance"].iloc[-1]), 2)
    history_days = len(daily_df)
    low_history = history_days < 30

    baseline_mae = backtest_seasonal_naive(daily_df, val_days=min(14, max(1, history_days // 3)))

    if low_history:
        daily_preds = seasonal_naive_predict(daily_df["net_cashflow"], horizon=horizon_days)
        residuals = daily_df["net_cashflow"].to_numpy(dtype=float) - float(daily_df["net_cashflow"].mean())
        model_used = "seasonal_naive"
        backtest_mae = baseline_mae
    else:
        feat_df = build_forecast_features(daily_df)
        val_days = 14
        train_df = feat_df.iloc[:-val_days]
        val_df = feat_df.iloc[-val_days:]

        candidates = {
            "ridge": Ridge(alpha=1.0),
            "gradient_boosting": GradientBoostingRegressor(
                n_estimators=60, max_depth=3, learning_rate=0.08, random_state=42
            ),
        }

        best_name = "seasonal_naive"
        best_mae = baseline_mae
        best_model = None
        best_residuals = None

        for name, model in candidates.items():
            model.fit(train_df[FEATURE_COLS], train_df["net_cashflow"])
            val_preds = model.predict(val_df[FEATURE_COLS])
            mae = compute_mae(val_df["net_cashflow"].to_numpy(dtype=float), val_preds)
            if mae <= best_mae:
                best_mae = mae
                best_name = name
                best_model = model
                best_residuals = val_df["net_cashflow"].to_numpy(dtype=float) - val_preds

        if best_model is None:
            daily_preds = seasonal_naive_predict(daily_df["net_cashflow"], horizon=horizon_days)
            residuals = val_df["net_cashflow"].to_numpy(dtype=float) - seasonal_naive_predict(
                train_df["net_cashflow"], horizon=val_days
            )
            model_used = "seasonal_naive"
            backtest_mae = baseline_mae
        else:
            # Refit winning model on full history for forward forecast
            best_model.fit(feat_df[FEATURE_COLS], feat_df["net_cashflow"])
            residuals = best_residuals if best_residuals is not None else np.array([0.0])
            model_used = best_name
            backtest_mae = best_mae

            # Iteratively step forward so rolling means update
            rolling_history = list(daily_df["net_cashflow"].to_numpy(dtype=float))
            last_date = pd.to_datetime(daily_df["date"].iloc[-1])
            preds_list = []
            for step in range(1, horizon_days + 1):
                target_date = last_date + timedelta(days=step)
                r7 = float(np.mean(rolling_history[-7:]))
                r28 = float(np.mean(rolling_history[-28:]))
                row_x = pd.DataFrame(
                    [
                        {
                            "day_of_week": target_date.dayofweek,
                            "day_of_month": target_date.day,
                            "is_month_end": int(target_date.day >= 25),
                            "rolling_7d_mean": r7,
                            "rolling_28d_mean": r28,
                        }
                    ]
                )
                pred_val = float(best_model.predict(row_x)[0])
                preds_list.append(pred_val)
                rolling_history.append(pred_val)
            daily_preds = np.array(preds_list, dtype=float)

    q_low = float(np.quantile(residuals, 0.15)) if len(residuals) > 0 else -15.0
    q_high = float(np.quantile(residuals, 0.85)) if len(residuals) > 0 else 15.0

    last_date = pd.to_datetime(daily_df["date"].iloc[-1])
    running_balance = current_balance
    running_low = current_balance
    running_high = current_balance
    low_balance_date: str | None = None

    days_out: list[dict[str, Any]] = []
    for i in range(horizon_days):
        d = (last_date + timedelta(days=i + 1)).strftime("%Y-%m-%d")
        net_p = round(float(daily_preds[i]), 2)
        running_balance = round(running_balance + net_p, 2)
        running_low = round(running_low + net_p + q_low * 0.5, 2)
        running_high = round(running_high + net_p + q_high * 0.5, 2)

        if low_balance_date is None and running_balance < safety_threshold:
            low_balance_date = d

        days_out.append(
            {
                "date": d,
                "predicted_net": net_p,
                "predicted_balance": running_balance,
                "balance_low": min(running_low, running_balance),
                "balance_high": max(running_high, running_balance),
            }
        )

    return {
        "horizon_days": horizon_days,
        "current_balance": current_balance,
        "safety_threshold": safety_threshold,
        "model_used": model_used,
        "low_history_warning": low_history,
        "history_days": history_days,
        "backtest_mae": backtest_mae,
        "baseline_mae": baseline_mae,
        "low_balance_date": low_balance_date,
        "days": days_out,
    }


def detect_anomalies(transactions: list[dict]) -> list[dict[str, Any]]:
    """Run Isolation Forest + deterministic rules to flag suspicious transactions."""
    if not transactions:
        return []

    df = pd.DataFrame(transactions).sort_values("ts").reset_index(drop=True)
    df["dt"] = pd.to_datetime(df["ts"])
    df["hour"] = df["dt"].dt.hour
    df["log_amount"] = np.log1p(df["amount"].astype(float))

    cp_counts = df["counterparty_hash"].fillna("unknown").value_counts().to_dict()
    df["cp_freq"] = df["counterparty_hash"].fillna("unknown").map(cp_counts)

    cat_medians = df.groupby("category")["amount"].median().to_dict()
    df["rel_cat_median"] = df.apply(
        lambda r: float(r["amount"]) / max(float(cat_medians.get(r["category"], r["amount"])), 1.0),
        axis=1,
    )

    user_median = float(df["amount"].median()) if len(df) > 0 else 1.0

    # Isolation Forest scoring
    if len(df) >= 10:
        iso_features = df[["log_amount", "hour", "cp_freq", "rel_cat_median"]].to_numpy(dtype=float)
        iso = IsolationForest(contamination=0.03, random_state=42)
        iso.fit(iso_features)
        raw_scores = -iso.score_samples(iso_features)
        iso_preds = iso.predict(iso_features)  # -1 = anomaly
    else:
        raw_scores = np.zeros(len(df), dtype=float)
        iso_preds = np.ones(len(df), dtype=int)

    results: list[dict[str, Any]] = []
    for idx, row in df.iterrows():
        reasons: list[str] = []
        alert_type = "anomaly"

        # Rule 1: Exact duplicate within 10 minutes
        if idx > 0:
            prev = df.iloc[idx - 1]
            delta_mins = (row["dt"] - prev["dt"]).total_seconds() / 60.0
            if (
                0 <= delta_mins <= 10.0
                and float(row["amount"]) == float(prev["amount"])
                and row["direction"] == prev["direction"]
                and row["counterparty_hash"] == prev["counterparty_hash"]
            ):
                reasons.append(f"Possible duplicate payment of ${row['amount']:.2f} within {int(max(1, round(delta_mins)))} min")
                alert_type = "duplicate"

        # Rule 2: Amount > 5x user's median
        if user_median > 0 and float(row["amount"]) > 5.0 * user_median:
            mult = int(round(float(row["amount"]) / user_median))
            reasons.append(f"Amount is {mult}x your usual transaction median")
            if alert_type == "anomaly":
                alert_type = "large_amount"

        # Rule 3: Unusual hour (midnight to 05:00)
        if 0 <= int(row["hour"]) < 5 and row["direction"] == "out":
            reasons.append(f"Unusual late-night outgoing transfer at {row['dt'].strftime('%H:%M')}")
            if alert_type == "anomaly":
                alert_type = "unusual_hour"

        # Rule 4: New counterparty with large amount (> 3x median)
        if int(row["cp_freq"]) == 1 and float(row["amount"]) > 3.0 * user_median and row["direction"] == "out":
            reasons.append("New recipient with an unusually large outgoing amount")
            if alert_type == "anomaly":
                alert_type = "new_counterparty"

        is_flagged = bool(reasons) or (int(iso_preds[idx]) == -1 and float(row["amount"]) > 2.5 * user_median)
        if is_flagged and not reasons:
            reasons.append("Unusual combination of amount, time, and recipient pattern")

        results.append(
            {
                "tx_id": int(row["id"]),
                "anomaly_score": round(float(raw_scores[idx]), 4),
                "flagged": is_flagged,
                "type": alert_type,
                "reason": "; ".join(reasons) if reasons else "",
            }
        )

    return results
