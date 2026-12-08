"""Generate a batch of synthetic Kitebridge transactions and save it as a CSV."""

import argparse
import csv
import os
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from faker import Faker

BATCH_SIZE = 500
BATCH_ID_FORMAT = "batch_%Y%m%d_%H%M%S"   # e.g. batch_20261208_101500

CSV_COLUMNS = [
    "transaction_id", "batch_id", "customer_id", "transaction_type",
    "amount", "currency", "status", "transaction_time",
]

TRANSACTION_TYPES = ["deposit", "transfer", "bill_payment", "airtime", "card_payment"]
TYPE_WEIGHTS = [20, 25, 15, 15, 25]

STATUSES = ["completed", "pending", "failed"]
STATUS_WEIGHTS = [92, 5, 3]

# Typical amount range per type, expressed in USD terms
AMOUNT_RANGES = {
    "deposit": (10, 1000),
    "transfer": (5, 500),
    "bill_payment": (5, 200),
    "airtime": (1, 20),
    "card_payment": (2, 300),
}
# Scale USD-style amounts to realistic local values (approximate, for realism only)
CURRENCY_SCALE = {"NGN": 1500, "ZAR": 18, "USD": 1}

NUM_CUSTOMERS = 2000


def currency_for_customer(customer_id: int) -> str:
    """A customer always transacts in the same currency."""
    if customer_id <= 1000:
        return "NGN"
    if customer_id <= 1600:
        return "ZAR"
    return "USD"


def default_data_dir() -> Path:
    """Use DATA_DIR if set, otherwise the project's data/ folder."""
    env_dir = os.environ.get("DATA_DIR")
    if env_dir:
        return Path(env_dir)
    return Path(__file__).resolve().parent.parent / "data"


def generate_batch(batch_id: str, n_rows: int = BATCH_SIZE, output_dir=None):
    """Create n_rows transactions for batch_id. Returns (csv_path, rows_written)."""
    batch_time = datetime.strptime(batch_id, BATCH_ID_FORMAT)
    window_start = batch_time - timedelta(minutes=5)

    # Seeding with batch_id means the same batch_id always produces the same data
    rng = random.Random(batch_id)
    fake = Faker()
    fake.seed_instance(rng.randint(0, 2**32 - 1))

    out_dir = Path(output_dir) if output_dir else default_data_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    final_path = out_dir / f"transactions_{batch_id}.csv"
    temp_path = out_dir / f"transactions_{batch_id}.csv.tmp"

    with open(temp_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        for _ in range(n_rows):
            customer_id = rng.randint(1, NUM_CUSTOMERS)
            currency = currency_for_customer(customer_id)
            txn_type = rng.choices(TRANSACTION_TYPES, weights=TYPE_WEIGHTS)[0]
            low, high = AMOUNT_RANGES[txn_type]
            amount = round(rng.uniform(low, high) * CURRENCY_SCALE[currency], 2)
            status = rng.choices(STATUSES, weights=STATUS_WEIGHTS)[0]
            txn_time = fake.date_time_between(start_date=window_start, end_date=batch_time)
            txn_id = str(uuid.UUID(int=rng.getrandbits(128), version=4))

            writer.writerow([
                txn_id, batch_id, customer_id, txn_type,
                f"{amount:.2f}", currency, status,
                txn_time.strftime("%Y-%m-%d %H:%M:%S"),
            ])

    # Rename only after the file is fully written, so no one ever sees a half-written CSV
    os.replace(temp_path, final_path)
    return final_path, n_rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate one batch of transactions")
    parser.add_argument("--batch-id", default=None, help="e.g. batch_20261208_101500")
    args = parser.parse_args()

    batch_id = args.batch_id or datetime.now(timezone.utc).strftime(BATCH_ID_FORMAT)
    path, count = generate_batch(batch_id)
    print(f"Wrote {count} rows to {path}")