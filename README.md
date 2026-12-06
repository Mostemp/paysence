# Paysence

AI cashflow coach for small traders in Zimbabwe (Econet E-Novate Expo 2026).

## Repository Structure

```
paysence/
├── backend/
│   ├── app.py
│   ├── routes/
│   ├── services/        (import, categorise, forecast, anomaly, advice)
│   ├── ml/              (models, features, backtest)
│   ├── connectors/      (csv_connector, ecocash_mock)
│   ├── tests/
│   └── .env.example     (CAIMEX_API_KEY, MODEL_ID)
├── app/                 (Flutter project)
├── data/                (synthetic data generator)
└── docs/
```

## Phase 1 Quickstart (Backend)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
python data/generate_synthetic.py
python -m backend.app
```

Run tests:

```bash
pytest backend/tests
```
