from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


class ConnectorValidationError(ValueError):
    """Raised when imported transaction data fails validation."""


@dataclass(frozen=True)
class NormalizedTransaction:
    """Canonical transaction record returned by any connector."""

    ts: str
    description: str
    amount: float
    direction: str  # 'in' or 'out'
    balance_after: float
    counterparty_raw: str


class TransactionConnector(ABC):
    """Abstract interface for transaction data sources (CSV, EcoCash mock, live EcoCash)."""

    @abstractmethod
    def fetch_transactions(self) -> list[NormalizedTransaction]:
        """Return validated, normalized transactions."""
