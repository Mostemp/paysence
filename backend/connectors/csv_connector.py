from __future__ import annotations

import csv
import io
import re
from datetime import datetime
from typing import TextIO

from backend.connectors.base import (
    ConnectorValidationError,
    NormalizedTransaction,
    TransactionConnector,
)

REQUIRED_COLUMNS = {"date", "description", "amount", "direction", "balance"}

DATE_FORMATS = (
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y",
)

DIRECTION_MAP = {
    "in": "in",
    "credit": "in",
    "cr": "in",
    "cashin": "in",
    "out": "out",
    "debit": "out",
    "dr": "out",
    "cashout": "out",
}

PHONE_PATTERN = re.compile(r"\b(?:\+?263|0)?7[1378]\d{7}\b")


def parse_timestamp(raw: str) -> str:
    """Parse common date/datetime strings into ISO-8601 format."""
    cleaned = raw.strip()
    if not cleaned:
        raise ConnectorValidationError("Empty date value")
    try:
        return datetime.fromisoformat(cleaned).strftime("%Y-%m-%dT%H:%M:%S")
    except ValueError:
        pass
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).strftime("%Y-%m-%dT%H:%M:%S")
        except ValueError:
            continue
    raise ConnectorValidationError(f"Unrecognized date format: '{raw}'")


def extract_counterparty(description: str) -> str:
    """Extract a stable counterparty key (phone number if present, else normalized description)."""
    match = PHONE_PATTERN.search(description)
    if match:
        digits = re.sub(r"\D", "", match.group(0))
        if digits.startswith("263"):
            digits = "0" + digits[3:]
        return digits
    return " ".join(description.lower().split()[:4])


class CSVConnector(TransactionConnector):
    """Parses and validates mobile money transactions from a CSV export."""

    def __init__(self, csv_source: str | TextIO):
        self._csv_source = csv_source

    def fetch_transactions(self) -> list[NormalizedTransaction]:
        if isinstance(self._csv_source, str):
            text = self._csv_source.strip()
            if not text:
                raise ConnectorValidationError("CSV file is empty")
            stream: TextIO = io.StringIO(text)
        else:
            stream = self._csv_source

        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ConnectorValidationError("CSV file has no header row")

        normalized_headers = {h.strip().lower(): h for h in reader.fieldnames if h}
        missing = REQUIRED_COLUMNS - set(normalized_headers.keys())
        if missing:
            raise ConnectorValidationError(
                f"CSV missing required columns: {', '.join(sorted(missing))}"
            )

        transactions: list[NormalizedTransaction] = []
        for idx, row in enumerate(reader, start=2):
            ts_raw = (row.get(normalized_headers["date"]) or "").strip()
            desc = (row.get(normalized_headers["description"]) or "").strip()
            amt_raw = (row.get(normalized_headers["amount"]) or "").strip()
            dir_raw = (row.get(normalized_headers["direction"]) or "").strip().lower()
            bal_raw = (row.get(normalized_headers["balance"]) or "").strip()

            if not desc:
                raise ConnectorValidationError(f"Row {idx}: description is required")

            ts = parse_timestamp(ts_raw)

            try:
                amount = float(amt_raw)
            except ValueError as exc:
                raise ConnectorValidationError(f"Row {idx}: invalid amount '{amt_raw}'") from exc
            if amount <= 0:
                raise ConnectorValidationError(f"Row {idx}: amount must be positive")

            direction = DIRECTION_MAP.get(dir_raw)
            if direction is None:
                raise ConnectorValidationError(
                    f"Row {idx}: invalid direction '{dir_raw}' (expected 'in' or 'out')"
                )

            try:
                balance = float(bal_raw)
            except ValueError as exc:
                raise ConnectorValidationError(f"Row {idx}: invalid balance '{bal_raw}'") from exc

            transactions.append(
                NormalizedTransaction(
                    ts=ts,
                    description=desc,
                    amount=round(amount, 2),
                    direction=direction,
                    balance_after=round(balance, 2),
                    counterparty_raw=extract_counterparty(desc),
                )
            )

        if not transactions:
            raise ConnectorValidationError("CSV file contains no transaction rows")

        return transactions
