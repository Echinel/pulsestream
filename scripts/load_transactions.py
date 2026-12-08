"""Load one batch CSV into MySQL in a single transaction."""

import argparse
import csv
import os
from pathlib import Path

import pymysql

DELETE_SQL = "DELETE FROM transactions WHERE batch_id = %s"

INSERT_SQL = """
    INSERT INTO transactions
        (transaction_id, batch_id, customer_id, transaction_type,
         amount, currency, status, transaction_time)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

CSV_COLUMNS = [
    "transaction_id", "batch_id", "customer_id", "transaction_type",
    "amount", "currency", "status", "transaction_time",
]


def get_connection():
    """Open a MySQL connection using environment variables."""
    return pymysql.connect(
        host=os.environ.get("MYSQL_HOST", "localhost"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.environ["MYSQL_DATABASE"],
        charset="utf8mb4",
        autocommit=False,   # we control the transaction ourselves
    )


def read_batch_csv(csv_path):
    """Read the CSV into a list of tuples, in the column order of INSERT_SQL."""
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [tuple(row[col] for col in CSV_COLUMNS) for row in reader]


def load_batch(batch_id, csv_path):
    """Replace all rows of batch_id with the rows in csv_path. Returns rows loaded."""
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    rows = read_batch_csv(csv_path)
    if not rows:
        raise ValueError(f"CSV has no data rows: {csv_path}")

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(DELETE_SQL, (batch_id,))
            cur.executemany(INSERT_SQL, rows)
        conn.commit()          # delete + insert become permanent together
    except Exception:
        conn.rollback()        # undo both, leaving the table as it was
        raise
    finally:
        conn.close()

    return len(rows)


if __name__ == "__main__":
    from dotenv import load_dotenv
    from generate_transactions import default_data_dir

    load_dotenv()   # reads .env when running by hand
    parser = argparse.ArgumentParser(description="Load one batch CSV into MySQL")
    parser.add_argument("--batch-id", required=True, help="e.g. batch_20261208_101500")
    args = parser.parse_args()

    path = default_data_dir() / f"transactions_{args.batch_id}.csv"
    count = load_batch(args.batch_id, path)
    print(f"Loaded {count} rows for {args.batch_id}")