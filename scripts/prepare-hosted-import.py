"""Prepare the reviewed research snapshot for Supabase Table Editor CSV import."""

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/facebook/listings-demo.json"
OUTPUT = ROOT / "tmp/hosted-vehicle-listings.csv"
VERSION = "facebook-public-sample-2026-12-08-v6"
FIELDS = (
    "id", "dataset_version", "make", "model", "year", "asking_price_centavos",
    "mileage_km", "mileage_stated", "transmission", "fuel", "location_stated",
    "source_group", "source_post_url", "commerce_url", "observed_on", "claims",
    "issues", "tag_ids", "quality_flags", "price_evidence", "local_photo_path",
)


def main():
    records = json.loads(SOURCE.read_text(encoding="utf-8"))
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for row in records:
            writer.writerow({
                "id": row["id"],
                "dataset_version": VERSION,
                "make": row["make"],
                "model": row["model"],
                "year": row["year"],
                "asking_price_centavos": row["asking_price_centavos"],
                "mileage_km": row["mileage_km"],
                "mileage_stated": row["mileage_stated"],
                "transmission": row["transmission"],
                "fuel": row["fuel"],
                "location_stated": row["location_stated"],
                "source_group": row["source_group"],
                "source_post_url": row["source_post_url"],
                "commerce_url": row["commerce_url"],
                "observed_on": row["observed_on"],
                "claims": json.dumps(row["seller_reported_claims"]),
                "issues": json.dumps(row["seller_reported_issues"]),
                "tag_ids": json.dumps(row["seller_reported_tag_ids"]),
                "quality_flags": json.dumps(row["quality_flags"]),
                "price_evidence": row["source_price_evidence"],
                "local_photo_path": row["local_photo_path"],
            })
    print(f"Prepared {len(records)} records at {OUTPUT}")


if __name__ == "__main__":
    main()
