"""Synthetic 90-day mobile money transaction generator for Paysence.

Generates realistic Zimbabwean tuckshop/market trader EcoCash-style history
with columns: date, description, amount, direction, balance.
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path


DEFAULT_OUTPUT = Path(__file__).resolve().parent / "sample_trader_90d.csv"


def generate_transactions(
    days: int = 90,
    start_balance: float = 420.0,
    seed: int = 42,
    end_date: datetime | None = None,
) -> list[dict[str, str | float]]:
    """Generate a chronological list of synthetic mobile money transactions."""
    rng = random.Random(seed)
    anchor_end = end_date or datetime(2026, 12, 5, 18, 0, 0)
    start_date = (anchor_end - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)

    balance = round(start_balance, 2)
    rows: list[tuple[datetime, str, float, str]] = []

    customers = [
        ("Tendai Moyo", "0772111222"),
        ("Chipo Ncube", "0773222333"),
        ("Tatenda Sibanda", "0712333444"),
        ("Rumbidzai Chikwanda", "0782444555"),
        ("Farai Mutasa", "0774555666"),
        ("Kudzai Ndlovu", "0715666777"),
    ]
    suppliers = [
        ("Mbare Wholesale Depot", "0771900100"),
        ("Harare Metro Cash & Carry", "0772900200"),
        ("Delta Beverages Agent", "0712900300"),
    ]

    for day_offset in range(days):
        day = start_date + timedelta(days=day_offset)
        dow = day.weekday()  # 0=Mon .. 6=Sun
        is_peak_day = dow in (4, 5) or day.day >= 25

        # Daily sales income (3 to 7 incoming payments)
        num_sales = rng.randint(5, 8) if is_peak_day else rng.randint(2, 5)
        for _ in range(num_sales):
            hour = rng.randint(7, 19)
            minute = rng.randint(0, 59)
            ts = day.replace(hour=hour, minute=minute, second=rng.randint(0, 59))
            cust_name, cust_phone = rng.choice(customers)
            amt = round(rng.uniform(4.0, 28.0) * (1.25 if is_peak_day else 1.0), 2)
            desc = f"EcoCash CashIn from {cust_name} {cust_phone} - shop sales"
            rows.append((ts, desc, amt, "in"))

        # Occasional other income (mobile money agent commission or side service)
        if day_offset % 10 == 4:
            ts = day.replace(hour=16, minute=rng.randint(0, 59))
            rows.append((ts, "EcoCash Merchant Commission payout", round(rng.uniform(12.0, 22.0), 2), "in"))

        # Stock purchases every 3-4 days
        if day_offset % 3 == 1:
            ts = day.replace(hour=rng.randint(8, 11), minute=rng.randint(0, 59))
            sup_name, sup_phone = rng.choice(suppliers)
            amt = round(rng.uniform(55.0, 120.0), 2)
            rows.append((ts, f"Payment to {sup_name} {sup_phone} stock restock", amt, "out"))

        # Transport (commuter / delivery)
        if day_offset % 2 == 0:
            ts = day.replace(hour=rng.randint(6, 17), minute=rng.randint(0, 59))
            rows.append((ts, "Kombi transport fare Harare CBD", round(rng.uniform(2.0, 5.0), 2), "out"))

        # Airtime & data bundles
        if day_offset % 4 == 0:
            ts = day.replace(hour=rng.randint(9, 18), minute=rng.randint(0, 59))
            rows.append((ts, "Econet Airtime & Data Bundle self", round(rng.uniform(2.0, 5.0), 2), "out"))

        # Utilities (ZESA / ZINWA) weekly
        if day_offset % 7 == 2:
            ts = day.replace(hour=10, minute=rng.randint(0, 59))
            rows.append((ts, "ZESA Prepaid Electricity Token", round(rng.uniform(10.0, 18.0), 2), "out"))

        # Rent on the 1st of each month
        if day.day == 1:
            ts = day.replace(hour=9, minute=15)
            rows.append((ts, "Tuckshop Rent payment to Landlord 0778000111", 95.00, "out"))

        # School fees once a month on the 5th
        if day.day == 5:
            ts = day.replace(hour=11, minute=30)
            rows.append((ts, "School Fees payment Primary School", 65.00, "out"))

        # Personal spending
        if day_offset % 5 == 3:
            ts = day.replace(hour=18, minute=rng.randint(0, 59))
            rows.append((ts, "Groceries & personal household items", round(rng.uniform(6.0, 15.0), 2), "out"))

    # Inject known synthetic anomalies for testing & demo (if days >= 30)
    if days >= 30:
        # 1. Exact duplicate within 10 minutes
        dup_day = start_date + timedelta(days=days - 12)
        rows.append((dup_day.replace(hour=14, minute=10), "Payment to Mbare Wholesale Depot 0771900100 stock", 45.00, "out"))
        rows.append((dup_day.replace(hour=14, minute=14), "Payment to Mbare Wholesale Depot 0771900100 stock", 45.00, "out"))

        # 2. Unusually large amount (>5x median)
        big_day = start_date + timedelta(days=days - 7)
        rows.append((big_day.replace(hour=15, minute=20), "Payment to Harare Metro Cash & Carry 0772900200 bulk order", 380.00, "out"))

        # 3. Unusual hour + new counterparty with large amount
        night_day = start_date + timedelta(days=days - 3)
        rows.append((night_day.replace(hour=2, minute=35), "Transfer to Unknown Agent 0779998887 urgent", 210.00, "out"))

    # Sort chronologically and compute running balance
    rows.sort(key=lambda item: item[0])
    formatted: list[dict[str, str | float]] = []
    for ts, desc, amt, direction in rows:
        if direction == "in":
            balance = round(balance + amt, 2)
        else:
            # Keep balance realistic (prevent deep negative if random draw runs low)
            if balance - amt < 15.0 and "bulk order" not in desc and "urgent" not in desc:
                continue
            balance = round(balance - amt, 2)
        formatted.append(
            {
                "date": ts.strftime("%Y-%m-%dT%H:%M:%S"),
                "description": desc,
                "amount": f"{amt:.2f}",
                "direction": direction,
                "balance": f"{balance:.2f}",
            }
        )
    return formatted


def write_csv(rows: list[dict[str, str | float]], output_path: Path) -> None:
    """Write generated transactions to a CSV file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["date", "description", "amount", "direction", "balance"]
    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic Paysence trader CSV data.")
    parser.add_argument("--days", type=int, default=90, help="Number of days of history (default: 90)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output CSV path")
    args = parser.parse_args()

    rows = generate_transactions(days=args.days, seed=args.seed)
    write_csv(rows, args.output)
    print(f"Generated {len(rows)} transactions across {args.days} days -> {args.output}")


if __name__ == "__main__":
    main()
