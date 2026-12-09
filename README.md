# PulseStream

A self-running data pipeline for **Kitebridge Payments**, a fictional fintech company.
Every 5 minutes it generates 500 synthetic transactions, loads them into MySQL in a
single safe transaction, and verifies the result. The whole system starts with
`docker compose up -d`.

**Stack:** Python · Faker · Apache Airflow 3.4 · MySQL 8 · PyMySQL · Docker Compose

## The problem

Kitebridge's process was manual: an engineer ran a script by hand to copy transactions
into a database. That broke in predictable ways: a script that stopped halfway left
half-written data, running it twice created duplicates, failures went unnoticed, and
amounts in different currencies were added together.

## What PulseStream guarantees

| Guarantee | How it is done |
|---|---|
| Self-running | An Airflow DAG runs every 5 minutes, one run at a time (`max_active_runs=1`) |
| Repeatable runs | The batch ID comes from the run's scheduled time and the generator is deterministic, so clearing and re-running replaces the batch instead of duplicating it |
| Safe loads | Delete + insert + commit happen in one MySQL transaction; a failure rolls everything back |
| Verified loads | The `verify` task compares CSV row count with MySQL row count and fails on any mismatch |
| One-command setup | Docker Compose starts MySQL, phpMyAdmin, Airflow and its database; the table is created on first start |

## Architecture

```mermaid
flowchart LR
    subgraph Airflow["Airflow: every 5 min, max 1 active run"]
        G[generate] --> L[load] --> V[verify]
    end
    G -->|writes| CSV[(CSV batch file)]
    CSV -->|read by| L
    L -->|"DELETE + INSERT in one transaction"| DB[(MySQL: transactions)]
    DB -->|row count| V
    CSV -->|row count| V
    PMA[phpMyAdmin] --> DB
    META[(Postgres: Airflow metadata)] --- Airflow
```

![Airflow grid](docs/images/airflow-grid.png)

## Quick start

Requires Docker Desktop (about 4 GB of memory available to Docker) and Git.

```bash
git clone https://github.com/Echinel/pulsestream.git
cd pulsestream
cp .env.example .env
```

Edit `.env`: choose passwords (letters and numbers only) and generate a secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Paste the result as `AIRFLOW_JWT_SECRET`. Then start everything:

```bash
docker compose up -d
```

The first run builds the Airflow image and may take several minutes. After that:

| Service | URL |
|---|---|
| Airflow | http://localhost:8080 |
| phpMyAdmin | http://localhost:8081 (log in with `MYSQL_USER` / `MYSQL_PASSWORD`) |

A first batch of 500 rows appears within about 5 minutes.
To stop: `docker compose down`. To wipe all data: `docker compose down -v`.

## How it works

1. **generate**: `scripts/generate_transactions.py` creates 500 transactions and writes a
   CSV (to a temporary file first, then renames it, so no half-written file is ever visible).
   The data is derived from the batch ID, so the same batch ID always gives the same rows.
2. **load**: `scripts/load_transactions.py` deletes the batch's rows, inserts the new ones
   and commits in a single transaction, using PyMySQL.
3. **verify**: `scripts/verify_transactions.py` compares the CSV row count with the rows in
   MySQL for that batch and raises an error on any difference.

Every row carries `batch_id` and `loaded_at`. Amounts are stored as `DECIMAL(14,2)`
with a `currency` column (NGN, ZAR, USD), so totals are always grouped by currency.

## Testing

| Test | Result |
|---|---|
| Clear and re-run `load` | Batch stays at 500 rows, newer `loaded_at`; no duplicates |
| Delete 3 rows, re-run `verify` | Task fails immediately with a count mismatch; re-running `load` repairs it |
| Corrupt the CSV with a duplicate ID, re-run `load` | Load fails on the unique key; rollback leaves the previous batch untouched |
| `docker compose down -v` then `up -d` | Table, unpaused DAG and a new batch all appear without manual steps |

![Failed verify task](docs/images/verify-failure.png)

Business questions are in `sql/business_questions.sql`.

![Totals per currency](docs/images/currency-totals.png)

## Project structure

```
dags/        Airflow DAG (schedule and task order)
scripts/     generate, load and verify logic (runnable without Airflow)
sql/init/    table definition, run automatically on MySQL's first start
sql/         business-question queries
data/        generated CSVs (not committed)
```

## Limitations and next steps

- Verification checks row counts, not values. Next step: compare per-currency amount sums.
- No alerting yet; a failed run is visible in the Airflow UI but nobody is notified.
- `LocalExecutor` runs on one machine and suits this workload, not large scale.
- Rows accumulate forever; a real system needs a retention policy.
- Schema changes after first start need a migration tool; the init script runs only on an empty database.
- Authentication in Airflow is disabled for local use. Do not expose this setup to a network.