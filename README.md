# PulseStream

A self-running data pipeline for Kitebridge Payments (a fictional fintech).
Every 5 minutes it generates 500 synthetic transactions, loads them into
MySQL in a single safe transaction, and verifies the result.

**Stack:** Python, Faker, Apache Airflow, MySQL, PyMySQL, Docker Compose

_Work in progress._