"""PostgreSQL connection and a single repeatable schema migration for the first API slice."""

import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row


def connect():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is required")
    return psycopg.connect(url, row_factory=dict_row, prepare_threshold=None, connect_timeout=8)


def migrate():
    schema = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    with connect() as connection:
        connection.execute(schema)


if __name__ == "__main__":
    migrate()
    print("Database schema is ready")
