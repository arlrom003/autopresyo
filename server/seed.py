"""Idempotently load the reviewed 51-record snapshot into PostgreSQL."""

import hashlib
import json
from datetime import date
from pathlib import Path

from server.db import connect, migrate


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/facebook/listings-demo.json"
VERSION = "facebook-public-sample-2026-12-08-v6"


def seed():
    migrate()
    if not SOURCE.is_file():
        print("Private reviewed listing export is absent; database schema is ready without research listings")
        return 0
    content = SOURCE.read_bytes()
    records = json.loads(content)
    if len(records) != 51 or len({row["id"] for row in records}) != len(records):
        raise ValueError("Reviewed snapshot count or IDs changed; update the seed deliberately")
    with connect() as connection:
        digest = hashlib.sha256(content).hexdigest()
        old = connection.execute("SELECT source_sha256 FROM dataset_versions WHERE version = %s", (VERSION,)).fetchone()
        if old and old["source_sha256"] != digest:
            raise ValueError("Dataset version already exists with a different source hash")
        connection.execute(
            "INSERT INTO dataset_versions (version, observed_on, source_sha256) VALUES (%s, %s, %s) "
            "ON CONFLICT (version) DO NOTHING", (VERSION, date(2026, 12, 8), digest),
        )
        for row in records:
            connection.execute(
                """INSERT INTO vehicle_listings (
                    id, dataset_version, make, model, year, asking_price_centavos,
                    mileage_km, mileage_stated, transmission, fuel, location_stated,
                    source_group, source_post_url, commerce_url, observed_on,
                    claims, issues, tag_ids, quality_flags, price_evidence, local_photo_path
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s, %s
                ) ON CONFLICT (id) DO NOTHING""",
                (
                    row["id"], VERSION, row["make"], row["model"], row["year"],
                    row["asking_price_centavos"], row["mileage_km"], row["mileage_stated"],
                    row["transmission"], row["fuel"], row["location_stated"],
                    row["source_group"], row["source_post_url"], row["commerce_url"],
                    row["observed_on"], json.dumps(row["seller_reported_claims"]),
                    json.dumps(row["seller_reported_issues"]), json.dumps(row["seller_reported_tag_ids"]),
                    json.dumps(row["quality_flags"]), row["source_price_evidence"],
                    row["local_photo_path"],
                ),
            )
    return len(records)


if __name__ == "__main__":
    print(f"Seeded {seed()} reviewed listing records")
