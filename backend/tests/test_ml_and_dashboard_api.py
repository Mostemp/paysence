from backend.ml.models import detect_anomalies, forecast_cashflow


def test_forecast_short_history_uses_seasonal_naive():
    txs = [
        {"id": 1, "ts": "2026-12-01T10:00:00", "amount": 20.0, "direction": "in", "balance_after": 120.0, "counterparty_hash": "a", "category": "sales income"},
        {"id": 2, "ts": "2026-12-02T10:00:00", "amount": 10.0, "direction": "out", "balance_after": 110.0, "counterparty_hash": "b", "category": "transport"},
    ]
    res = forecast_cashflow(txs, horizon_days=14)
    assert res["low_history_warning"] is True
    assert res["model_used"] == "seasonal_naive"
    assert len(res["days"]) == 14


def test_anomaly_detection_flags_duplicate_and_large_amount():
    txs = [
        {"id": 1, "ts": "2026-12-01T09:00:00", "amount": 10.0, "direction": "out", "balance_after": 200.0, "counterparty_hash": "sup1", "category": "stock purchase"},
        {"id": 2, "ts": "2026-12-01T10:00:00", "amount": 12.0, "direction": "out", "balance_after": 188.0, "counterparty_hash": "sup1", "category": "stock purchase"},
        {"id": 3, "ts": "2026-12-02T14:00:00", "amount": 45.0, "direction": "out", "balance_after": 143.0, "counterparty_hash": "sup2", "category": "stock purchase"},
        {"id": 4, "ts": "2026-12-02T14:04:00", "amount": 45.0, "direction": "out", "balance_after": 98.0, "counterparty_hash": "sup2", "category": "stock purchase"},
        {"id": 5, "ts": "2026-12-03T02:30:00", "amount": 200.0, "direction": "out", "balance_after": 50.0, "counterparty_hash": "new_cp", "category": "personal"},
    ]
    scored = {item["tx_id"]: item for item in detect_anomalies(txs)}
    assert scored[4]["flagged"] is True
    assert "duplicate" in scored[4]["reason"].lower()
    assert scored[5]["flagged"] is True
    assert scored[5]["reason"] != ""


def test_dashboard_endpoints_after_sample_import(client, auth_headers):
    imp = client.post(
        "/api/transactions/import",
        headers=auth_headers,
        json={"sample_data": True},
    )
    assert imp.status_code == 201
    assert imp.get_json()["flagged_count"] >= 3

    forecast = client.get("/api/forecast", headers=auth_headers)
    assert forecast.status_code == 200
    f_body = forecast.get_json()
    assert f_body["low_history_warning"] is False
    assert len(f_body["days"]) == 14
    assert "backtest_mae" in f_body

    alerts = client.get("/api/alerts?status=open", headers=auth_headers)
    assert alerts.status_code == 200
    alert_list = alerts.get_json()["alerts"]
    assert len(alert_list) >= 3

    first_id = alert_list[0]["id"]
    resolved = client.post(f"/api/alerts/{first_id}/resolve", headers=auth_headers)
    assert resolved.status_code == 200
    assert resolved.get_json()["status"] == "resolved"

    advice = client.get("/api/advice/latest", headers=auth_headers)
    assert advice.status_code == 200
    adv_body = advice.get_json()
    assert adv_body["text"]
    assert "not financial advice" in adv_body["disclaimer"].lower()
