from __future__ import annotations

from pathlib import Path

from backend.connectors.base import NormalizedTransaction, TransactionConnector
from backend.connectors.csv_connector import CSVConnector


DEFAULT_SAMPLE_CSV = Path(__file__).resolve().parents[2] / "data" / "sample_trader_90d.csv"


class EcoCashMockConnector(TransactionConnector):
    """Mocked EcoCash connector backed by synthetic 90-day trader data."""

    def __init__(self, sample_path: Path | None = None):
        self.sample_path = sample_path or DEFAULT_SAMPLE_CSV

    def fetch_transactions(self) -> list[NormalizedTransaction]:
        content = self.sample_path.read_text(encoding="utf-8")
        return CSVConnector(content).fetch_transactions()
