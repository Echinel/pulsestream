"""PulseStream: generate -> load -> verify, every 5 minutes."""

from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

BATCH_ID_FORMAT = "batch_%Y%m%d_%H%M%S"


@dag(
    dag_id="pulsestream_pipeline",
    description="Generate 500 transactions, load them into MySQL, verify the load",
    schedule="*/5 * * * *",                      # every 5 minutes
    start_date=pendulum.datetime(2026, 12, 1, tz="UTC"),
    catchup=False,                               # don't replay missed intervals
    max_active_runs=1,                           # only one run at a time
    default_args={
        "retries": 2,
        "retry_delay": timedelta(seconds=30),
        "execution_timeout": timedelta(minutes=4),   # must finish before the next tick
    },
    tags=["pulsestream", "kitebridge"],
)
def pulsestream_pipeline():

    @task
    def generate(**context):
        # Heavy imports live inside tasks so the DAG file parses quickly
        from generate_transactions import generate_batch

        # The batch comes from the run's scheduled time, not from "now".
        # Clearing and retrying a run therefore recreates the SAME batch.
        run_time = context["logical_date"]
        batch_id = run_time.strftime(BATCH_ID_FORMAT)

        path, count = generate_batch(batch_id)
        print(f"Wrote {count} rows to {path}")
        return batch_id                          # small string -> passed on via XCom

    @task
    def load(batch_id: str):
        from generate_transactions import default_data_dir
        from load_transactions import load_batch

        path = default_data_dir() / f"transactions_{batch_id}.csv"
        count = load_batch(batch_id, path)
        print(f"Loaded {count} rows for {batch_id}")
        return batch_id

    @task(retries=0)                             # a mismatch should fail immediately
    def verify(batch_id: str):
        from generate_transactions import default_data_dir
        from verify_transactions import verify_batch

        path = default_data_dir() / f"transactions_{batch_id}.csv"
        count = verify_batch(batch_id, path)     # raises VerificationError on mismatch
        print(f"VERIFY OK: {count} rows for {batch_id}")

    verify(load(generate()))


pulsestream_pipeline()