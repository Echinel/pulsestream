"""Verify that a batch was loaded completely: CSV rows must equal MySQL rows."""

import argparse
import csv
import sys
from pathlib import Path

from load_transactions import get_connection


class VerificationError(Exception):
    """Raised when loaded data does not match generated data."""


def count_csv_rows(csv_path):
    """Count data rows in the CSV (the header is not counted)."""
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader, None)                 # skip header
        return sum(1 for _ in reader)


def count_db_rows(batch_id):
    """Count rows MySQL holds for this batch."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM transactions WHERE batch_id = %s", (batch_id,)
            )
            return cur.fetchone()[0]
    finally:
        conn.close()


def verify_batch(batch_id, csv_path):
    """Return the row count if CSV and database agree, otherwise raise."""
    expected = count_csv_rows(csv_path)
    actual = count_db_rows(batch_id)

    if expected == 0:
        raise VerificationError(f"{batch_id}: the CSV has no data rows")
    if actual != expected:
        raise VerificationError(
            f"{batch_id}: row count mismatch. CSV has {expected}, MySQL has {actual}"
        )
    return actual


if __name__ == "__main__":
    from dotenv import load_dotenv
    from generate_transactions import default_data_dir

    load_dotenv()
    parser = argparse.ArgumentParser(description="Verify one loaded batch")
    parser.add_argument("--batch-id", required=True, help="e.g. batch_20261208_101500")
    args = parser.parse_args()

    path = default_data_dir() / f"transactions_{args.batch_id}.csv"
    try:
        count = verify_batch(args.batch_id, path)
    except VerificationError as e:
        print(f"VERIFY FAILED: {e}")
        sys.exit(1)                        # non-zero exit code = failure
    print(f"VERIFY OK: {count} rows in CSV and in MySQL for {args.batch_id}")