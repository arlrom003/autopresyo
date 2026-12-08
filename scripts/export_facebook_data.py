"""Export browser-observed, manually reviewed vehicle samples for the demo."""

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "facebook"
source_path = DATA / "source-records.json"
source = json.loads(source_path.read_text(encoding="utf-8"))
records = source["records"]
if len({r["id"] for r in records}) != len(records):
    raise ValueError("Duplicate record IDs")
post_urls = [r["post_url"] for r in records if r.get("post_url")]
if len(set(post_urls)) != len(post_urls):
    raise ValueError("Duplicate source post URLs")

normalized = []
for record in records:
    review = record["review"]
    accepted = review["status"] == "accepted_sample"
    price = review.get("price_php")
    if accepted and (not isinstance(price, int) or price <= 0):
        raise ValueError(f"Accepted record lacks a positive price: {record['id']}")
    normalized.append({
        "id": record["id"],
        "source": "facebook_public_group",
        "source_group": record["group"],
        "source_group_url": record["group_url"],
        "source_post_url": record.get("post_url"),
        "commerce_url": record.get("commerce_url"),
        "local_photo_path": record.get("local_photo_path"),
        "observed_on": source["observation_date"],
        "observed_at": None,
        "posted_at": None,
        "post_date_label": record.get("post_date_label"),
        "make": review.get("make"),
        "model": review.get("model"),
        "year": review.get("year"),
        "asking_price_centavos": price * 100 if accepted else None,
        "currency": "PHP",
        "price_type": "asking" if accepted else "unresolved_or_excluded",
        "source_price_php": price,
        "source_price_evidence": review.get("price_evidence", record.get("commerce_price_label")),
        "down_payment_php": review.get("down_payment_php"),
        "platform_displayed_price_php": review.get("platform_displayed_price_php"),
        "mileage_km": review.get("mileage_km"),
        "mileage_stated": review.get("mileage_stated"),
        "transmission": review.get("transmission"),
        "fuel": review.get("fuel"),
        "location_stated": review.get("location_stated"),
        "seller_reported_claims": review.get("claims", []),
        "seller_reported_issues": review.get("issues", []),
        "seller_reported_tag_ids": review.get("tags", []),
        "review_status": review["status"],
        "eligible_for_price_sample": accepted,
        "possible_duplicate_of": review.get("possible_duplicate_of"),
        "quality_flags": review.get("flags", []),
        "source_text_complete": record["text_complete"],
    })


def write_json(name, value):
    (DATA / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_csv(name, rows):
    with (DATA / name).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(normalized[0]))
        writer.writeheader()
        for row in rows:
            serialized = {}
            for key, value in row.items():
                if isinstance(value, list):
                    value = json.dumps(value, ensure_ascii=False)
                elif isinstance(value, bool):
                    value = str(value).lower()
                elif value is None:
                    value = ""
                if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
                    value = "'" + value
                serialized[key] = value
            writer.writerow(serialized)


accepted = [r for r in normalized if r["eligible_for_price_sample"]]
review = [r for r in normalized if not r["eligible_for_price_sample"]]
write_json("listings-all.json", normalized)
write_json("listings-demo.json", accepted)
write_json("review-queue.json", review)
write_csv("listings-all.csv", normalized)
write_csv("listings-demo.csv", accepted)
write_csv("review-queue.csv", review)
manifest = {
    "schema_version": 1,
    "dataset_version": "facebook-public-sample-2026-12-08-v6",
    "observation_date": source["observation_date"],
    "exported_at": datetime.now(timezone.utc).isoformat(),
    "source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
    "total_posts": len(records),
    "accepted_asking_price_samples": len(accepted),
    "accepted_samples_with_local_photo": sum(bool(r.get("local_photo_path")) for r in records if r["review"]["status"] == "accepted_sample"),
    "accepted_samples_missing_local_photo": sum(not r.get("local_photo_path") for r in records if r["review"]["status"] == "accepted_sample"),
    "records_with_local_photo": sum(bool(r.get("local_photo_path")) for r in records),
    "not_accepted": len(review),
    "status_counts": dict(Counter(r["review_status"] for r in normalized)),
    "group_counts": dict(Counter(r["source_group"] for r in normalized)),
    "collection_complete": False,
    "blocker": "Partial, bounded browser snapshot; not a complete archive. Some feed entries did not expose a record-specific post permalink.",
    "contains_prior_assessment_samples": True,
    "pii_policy": "No seller names, phones, profiles or comments in normalized outputs. Matched listing photos are stored locally by relative path; source excerpts omit contact details.",
    "reuse_license": "Not established; public accessibility is not an open-data license.",
    "minimum_public_statistic_sample": 10,
    "meets_minimum_sample": len(accepted) >= 10,
    "suitable_for_ml": False,
    "suitable_for_historical_trends": False,
}
write_json("manifest.json", manifest)
print(json.dumps(manifest, indent=2))
